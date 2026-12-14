"""Tests for r61 G4 (packet #64): the S4 layout wired into r1.2a_l3_flow (grade_step / run_paper):
system = assembled grader system + the paper block, user = ONE claim; strict per-grader sequence;
cold-then-cached projection at the stop gate; call and system file shas in the cost log. Fake
grader only: no model call, no network. Run ONLY under boxrun, --import-mode=importlib."""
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


TF = _load("test_r1.2a_l3_flow.py", "test_r1_2a_l3_flow_s4f")
LOG = _load("r1.2a_l3_log.py", "r1_2a_l3_log_s4f")
F, H = TF.F, TF.H
WANT_SYS = TF.ASM + b"\n\n---\n\n" + H.TEXT.encode("utf-8")


def h(b):
    return hashlib.sha256(b).hexdigest()


class Seen(F.NullHooks):
    def __init__(self):
        self.seen = []

    def before(self, paper_id, key, projected_x10=0):
        self.seen.append((key, projected_x10))


def test_s4flow_runner_system_is_assembled_plus_paper_no_claim(monkeypatch):
    r, rn = TF.run(monkeypatch, TF.MOVE2)
    assert rn.systems == [("opus", WANT_SYS), ("gemini", WANT_SYS)]
    assert len(rn.s4calls) == 4 and all(t.strip() not in s for _, t in rn.s4calls for _, s in rn.systems)
    for g in ("opus", "gemini"):
        assert sorted(TF.rows_at(r, "s4", g)) == [2, 4]


def test_s4flow_paper_block_differing_refused(monkeypatch):
    rs = H.recs()
    rs[3]["s4"] = [[0, 10]]
    with pytest.raises(F.S4L.Refusal, match="paper block differs"):
        TF.run(monkeypatch, TF.MOVE2, rs=rs)


def test_s4flow_one_grader_calls_back_to_back(monkeypatch):
    r, rn = TF.run(monkeypatch, TF.MOVE2)
    assert [g for g, _ in rn.s4calls] == ["opus", "opus", "gemini", "gemini"]
    assert [g for g, _ in rn.calls][-4:] == ["opus", "opus", "gemini", "gemini"]  # S4 not split by other calls


def test_s4flow_first_call_cold_then_cached(monkeypatch):
    hk = Seen()
    r, rn = TF.run(monkeypatch, TF.MOVE2, hooks=hk)
    proj = [e for e in r["log"] if e["event"] == "s4-projection"]
    assert [(e["grader"], e["phase"]) for e in proj] == [("opus", "cold"), ("opus", "cached"),
                                                       ("gemini", "cold"), ("gemini", "cached")]
    est = {(e["grader"], e["n"]): e["estimate"] for e in r["log"] if e["event"] == "s4-call"}
    gs = {"opus": H.opus(), "gemini": TF.gem()}
    for e, (_, t) in zip(proj, rn.s4calls):
        g, total = gs[e["grader"]], est[e["grader"], e["n"]]
        line = g["fixed"] + (g["milli_per_char"] * len(t.decode("utf-8")) + 999) // 1000 + g["out_per_claim"]
        assert e["projected_x10"] == (10 * total if e["phase"] == "cold" else 10 * line + total - line + 10 * 6918)  # r69: + S4_UNCACHED_PER_CALL
    assert [p for k, p in hk.seen if k.startswith("s4/")] == [e["projected_x10"] for e in proj]


def test_s4flow_stop_gate_halts_on_cold_projection(monkeypatch, tmp_path):
    hk = LOG.CostLog(tmp_path / "cost.jsonl", stop=10000)  # fake usage is 0; the cold S4 estimate is over 10000
    r, rn = TF.run(monkeypatch, TF.MOVE2, hooks=hk)
    assert r["halted"] is True and rn.s4calls == []


def test_s4flow_not_old_shape(monkeypatch):
    r, rn = TF.run(monkeypatch, TF.MOVE2)
    assert len(rn.systems) == 2 and len(rn.s4calls) == 4
    for _, t in rn.s4calls:
        assert t.count(b"\n") == 1 and "context" not in json.loads(t) and H.TEXT.encode("utf-8") not in t


def test_s4flow_no_leak_each_line_from_own_record(monkeypatch):  # r45 item 1c through the flow
    rs = H.recs()
    for x in rs:
        x["span_check"] = f"SC-{x['id']}"
    r, rn = TF.run(monkeypatch, TF.MOVE2, rs=rs)
    assert len(rn.s4calls) == 4
    for _, t in rn.s4calls:
        assert t.count(b"\n") == 1
        o = json.loads(t)
        assert o["span_check"] == f"SC-{o['n']}"


def test_s4flow_cost_log_carries_call_and_system_file_sha(monkeypatch, tmp_path):
    hk = LOG.CostLog(tmp_path / "cost.jsonl", stop=10 ** 9)
    r, rn = TF.run(monkeypatch, TF.MOVE2, hooks=hk)
    s4 = [json.loads(x) for x in (tmp_path / "cost.jsonl").read_text().splitlines() if '"step": "s4"' in x]
    assert [x["call_sha256"] for x in s4] == [h(t) for _, t in rn.s4calls]
    assert [x["system_file_sha256"] for x in s4] == [h(WANT_SYS)] * 4
    cost = [e for e in r["log"] if e["event"] == "s4-cost"]
    assert [(e["call_sha256"], e["system_file_sha256"]) for e in cost] == [(h(t), h(WANT_SYS)) for _, t in rn.s4calls]


def test_s4flow_two_s4_claims_two_keys_two_seals(monkeypatch):  # packets #65-#67, mutant F7 (cartan 1818/1830/1834)
    got, real = [], F.State.seal

    def spy(self, key, data):
        got.append((key, data))
        return real(self, key, data)
    monkeypatch.setattr(F.State, "seal", spy)
    base, _ = TF.run(monkeypatch)  # the unmoved fixture: its own S4 claims and S1/S2 keys
    direct = [n for n in rows_at_ns(base, "opus")]
    s12_base = [k for k, _ in got if k.split("/")[0] in ("s1", "s2")]
    got.clear()
    r, rn = TF.run(monkeypatch, TF.MOVE2)  # the fixture's move-up sends a second claim through S4
    want = sorted(direct + [int(k) for k in TF.MOVE2["gemini"]["FAKE_L3_MOVEUP"]])
    assert len(want) == 2 and len(set(want)) == 2  # the fixture really has TWO S4 claims
    keys = [k for k, _ in got]
    assert len(keys) == len(set(keys))  # every seal key unique
    s12 = [k for k in keys if k.split("/")[0] in ("s1", "s2")]
    assert s12 == s12_base  # S1/S2 keys: exact ordered match
    assert [k.rsplit("/", 1)[0] for k in s12] == ["s1/opus", "s1/gemini", "s2/opus", "s2/gemini"]
    for g in ("opus", "gemini"):
        ns = sorted(e["n"] for e in r["log"] if e["event"] == "s4-call" and e["grader"] == g)
        assert ns == want  # n read from the run's s4-call events EQUALS the fixture's S4 claims (multiset)
        s4 = [(k, d) for k, d in got if k.startswith(f"s4/{g}/")]
        assert sorted(k for k, _ in s4) == sorted(f"s4/{g}/{n}" for n in ns)  # two distinct keys
        assert len({d for _, d in s4}) == 2  # two distinct seals


def rows_at_ns(r, g):
    return sorted(TF.rows_at(r, "s4", g))


FL69 = _load("r1.2a_l3_flow.py", "r1_2a_l3_flow_r69")


def test_r69_warm_projection_carries_uncached_per_call(monkeypatch):  # packet #69 item 2, mutant F9
    monkeypatch.setattr(FL69.L3, "estimate", lambda g, chars, k: 1000)
    call = {"estimate": 50000, "text": b"claim"}
    assert FL69._s4_projection({}, call, True) == 10 * 1000 + 49000 + 10 * 6918  # old figure + n=1 constant


def test_r69_cold_projection_unchanged(monkeypatch):  # packet #69 item 2: the first call stays cold
    monkeypatch.setattr(FL69.L3, "estimate", lambda g, chars, k: 1000)
    assert FL69._s4_projection({}, {"estimate": 50000, "text": b"claim"}, False) == 500000
