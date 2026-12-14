"""Tests for line L3 seat 3b, G4 (packet #33; spec L3 rev2 items 9-10): r1.2a_l3_log.py with
r1.2a_l3_flow.py on the fake grader. Run ONLY under boxrun. L3_REPO as in the flow tests."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _load("test_r1.2a_l3_flow.py", "test_r1_2a_l3_flow_h4")
F = T.F
LOG = _load("r1.2a_l3_log.py", "r1_2a_l3_log_t")
USE = {"input_tokens": 100, "cache_creation_input_tokens": 20, "output_tokens": 5,
       "cache_read_input_tokens": 50}  # weighted 100 + 20 + 5 + 5 = 130
KEYS = {"paper", "key", "grader", "model", "step", "call_sha256", "usage", "weighted_x10",
        "weighted", "wall", "rc"}


def ticker():
    t = [0]

    def f():
        t[0] += 1
        return t[0] * 0.25
    return f


def logged(p):
    return [json.loads(s) for s in Path(p).read_text(encoding="utf-8").splitlines()]


def go(monkeypatch, path, stop=10 ** 9, state=None):
    rn = T.Runner(usage=USE)
    r, _ = T.run(monkeypatch, runner=rn, state=state, hooks=LOG.CostLog(path, stop=stop, clock=ticker()))
    return r, rn


# ---- item 9: cost log ----
def test_g4_cost_record_per_call(monkeypatch, tmp_path):
    r, rn = go(monkeypatch, tmp_path / "cost.jsonl")
    recs = logged(tmp_path / "cost.jsonl")
    assert len(recs) == len(rn.calls) == 6 and not r["halted"]
    for rec, (g, text) in zip(recs, rn.calls):
        # r61 G4 (packet #64, rulings 1812/1813): an S4 record carries exactly one extra key, system_file_sha256;
        # a non-S4 record keeps the exact KEYS (it must NOT carry it).
        assert set(rec) == (KEYS | {"system_file_sha256"} if rec["step"] == "s4" else KEYS)
        assert rec["usage"] == USE and rec["weighted_x10"] == 1300 and rec["weighted"] == 130.0
        assert rec["rc"] == 0 and rec["wall"] == 0.25 and rec["paper"] == "p1"
        assert rec["grader"] == g and rec["call_sha256"] == hashlib.sha256(text).hexdigest()
        assert rec["model"] == {"opus": "claude-opus-5-5", "gemini": "gemini-test"}[g]
    # r61 G4 (cartan 1818): S1/S2 keys an exact ordered match; an S4 key is s4/<grader>/<n>, n READ from
    # the S4 call's own fixture claim (one claim per S4 call), never a literal.
    ns = [e["n"] for e in r["log"] if e["event"] == "s4-call" and e["grader"] == "opus"]
    assert len(ns) == 1 and ns[0] in {c["n"] for c in T.H.claims()}
    keys = [x["key"] for x in recs]
    assert keys[:4] == ["s1/opus/0", "s1/gemini/0", "s2/opus/0", "s2/gemini/0"]
    assert keys[4:] == [f"s4/{g}/{ns[0]}" for g in ("opus", "gemini")]
    assert len(set(keys)) == len(keys)  # every seal key unique (cartan 1818)


def test_g4_stop_is_a_required_argument(tmp_path):
    with pytest.raises(LOG.Refusal):
        LOG.CostLog(tmp_path / "c.jsonl", stop=None)


# ---- item 9: stop gate, halt, census ----
def test_g4_stop_halts_never_tops_up_census_incomplete(monkeypatch, tmp_path):
    p = tmp_path / "cost.jsonl"
    r, rn = go(monkeypatch, p, stop=100)
    assert r["halted"] is True and len(rn.calls) == 1 and r["final"] == []
    assert [c["n"] for c in r["census"]] == [1, 2, 3, 4]
    assert [c["status"] for c in r["census"]] == ["incomplete"] * 4
    assert r["strata"]["p1"]["by_status"]["incomplete"] == 4
    again = LOG.CostLog(p, stop=100)
    with pytest.raises(LOG.Halt):
        again.before("p1", "s1/gemini/0")


# ---- item 9: seals, resume ----
def test_g4_seal_never_overwritten():
    st = F.State()
    st.seal("k", b"a")
    with pytest.raises(F.Refusal):
        st.seal("k", b"b")
    assert st.reveal(["k"]) == {"k": b"a"}


def test_g4_resume_reuses_seals_never_regrades(monkeypatch, tmp_path):
    fresh, frn = go(monkeypatch, tmp_path / "a.jsonl")
    st = F.State()
    r1, rn1 = go(monkeypatch, tmp_path / "b.jsonl", stop=300, state=st)
    assert r1["halted"] and len(rn1.calls) == 3
    st2 = F.State.from_json(st.to_json())
    r2, rn2 = go(monkeypatch, tmp_path / "c.jsonl", state=st2)
    assert not r2["halted"]
    assert rn1.calls + rn2.calls == frn.calls  # no sealed key called twice, nothing missed
    assert LOG.canonical(r2) == LOG.canonical(fresh)


# ---- item 10: determinism ----
def test_g4_two_runs_byte_identical(monkeypatch, tmp_path):
    outs = []
    for k in ("a", "b"):
        r, _ = go(monkeypatch, tmp_path / f"{k}.jsonl")
        sha = LOG.write_output(r, tmp_path / f"{k}.json")
        outs.append(((tmp_path / f"{k}.json").read_bytes(), sha))
    assert outs[0] == outs[1]
    assert outs[0][1] == hashlib.sha256(outs[0][0]).hexdigest()
    assert (tmp_path / "a.json.sha256").read_text().split()[0] == outs[0][1]
    assert (tmp_path / "a.jsonl").read_bytes() == (tmp_path / "b.jsonl").read_bytes()


def test_g4_halt_after_s1_marks_every_claim_incomplete(monkeypatch, tmp_path):
    # L54: halt AFTER s1 is revealed, so parsed rows exist and status_of alone
    # would say graded; the halted overlay must mark every claim incomplete.
    r, rn = go(monkeypatch, tmp_path / "h.jsonl", stop=300)
    assert r["halted"] is True and len(rn.calls) == 3
    assert [x["key"] for x in logged(tmp_path / "h.jsonl")][:2] == ["s1/opus/0", "s1/gemini/0"]
    statuses = [c["status"] for c in r["census"]]
    assert len(r["census"]) == 4  # the fixture's 4 extraction claims, none dropped by the halt
    assert statuses == ["incomplete"] * 4
    assert "graded" not in statuses
    assert r["strata"]["p1"]["by_status"]["incomplete"] == 4
