"""Tests for the L5 pilot driver's stages A and B (packet #46; spec L5 rev3 items 1-3), on a synthetic
LaTeXML-style paper and fake runners (fake_pilot.py); no pinned real paper, no model call. Oracles
(projections, usage, part slices) are computed here from the fixture, never read from the module under
test. Run ONLY under boxrun, with --import-mode=importlib; L3_REPO names the git repo holding the
pinned normalise (default: this checkout)."""
import importlib.util
import json
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("r1.2a_pilot.py", "r1_2a_pilot_t")
F = _load("fake_pilot.py", "fake_pilot_t")
G, CK = P.G, P.CK
TS = CK.TS
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
NORM = CK.load_normalise(REPO)
W, WSRC = 1_000_000, "test: synthetic W"
S_SMALL = 12028 + 700  # forces the fixture (~2.9k chars) into several parts


def named(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:  # an exception is reported as a NAMED failure, never a bare error
        pytest.fail(f"NAMED {name}: raised {type(e).__name__}: {e}")


def run(tmp, runner=None, check=None, **kw):
    runner, check = runner or F.FakeRunner(), check or F.FakeCheck()
    bm = F.bm_of(TS, F.sections())
    args = dict(out_dir=tmp, runners=F.runners(runner), stop=10_000_000, purpose="probe", normalise=NORM,
                check=check, W=W, W_source=WSRC, head="f15022b", inputs_sha256={"prompt": "0" * 64},
                seed="test-seed", stages=("A", "B"), clock=F.Clock())
    args.update(kw)
    man = P.run_probe("P1", bm, **args)
    return man, runner, check, bm


def proj(chars, reserve=30000):  # the pre-reg's 12,028 + ceil(0.454 x chars) + reserve, written here
    return 12028 + -(-454 * chars // 1000) + reserve


def read(tmp, name):
    return json.loads((Path(tmp) / name).read_text(encoding="utf-8"))


# ---- item 2: stage A
def test_a_unchunked_one_call_checked_against_the_paper(tmp_path):
    man, runner, check, bm = named("unchunked-run", run, tmp_path)
    ext = read(tmp_path, "extraction.json")
    assert len(runner.calls) == 1, "NAMED one-call: an unchunked paper is exactly one call"
    assert check.seen == [bm["text"]], "NAMED unchecked-output: the output is checked against the paper"
    assert ext["parts"][0]["checks"] is not None, "NAMED unchecked-output: checks recorded"
    assert [c["n"] for c in ext["claims"]] == list(range(1, 10)), "NAMED claims: one per paragraph, renumbered"


def test_a_chunked_every_part_called_and_checked_against_that_part(tmp_path):
    bm = F.bm_of(TS, F.sections())
    pl = CK.plan(bm, W, WSRC, S_SMALL)
    k = len(pl["log"]["parts"])
    assert k >= 2, "fixture: the small S must chunk the paper"
    slices = [bm["text"][p["start"]:p["end"]] for p in pl["log"]["parts"]]
    man, runner, check, _ = named("chunked-run", run, tmp_path, S=S_SMALL)
    ext = read(tmp_path, "extraction.json")
    assert len(runner.calls) == k, f"NAMED part-skipped: {len(runner.calls)} calls for {k} parts"
    assert [b.decode("utf-8") for b in runner.calls] == pl["calls"], "NAMED part-skipped: call texts are the plan's"
    assert len(check.seen) == k, "NAMED unchecked-output: every part's output is checked"
    assert check.seen == slices, "NAMED checked-against-whole: each part is checked against THAT part's text"
    assert all(p["checks"] is not None for p in ext["parts"]), "NAMED unchecked-output: checks recorded per part"
    assert ext["chunked"] is True and ext["merge"] is not None, "NAMED merged: a chunked paper is merged"
    assert sorted({c["subject"] for c in ext["claims"]}) == sorted(f"s{s}p{p}" for s in (1, 2, 3) for p in (1, 2, 3)), \
        "NAMED part-skipped: every paragraph's claim survives the merge"


# ---- item 1: never a retry, usage null halts, the gate before the first call
def test_a_failed_call_never_retried_and_stage_halts(tmp_path):
    runner = F.FakeRunner(fail_at=1)
    man, _, _, _ = named("failed-call", run, tmp_path, runner=runner, S=S_SMALL)
    assert len(runner.calls) == 1, f"NAMED retry-after-failure: {len(runner.calls)} calls after a failed first call"
    assert man["halted"] and "exit 3" in man["halted"]["reason"], "NAMED halt-on-failure: the stage halts with the exit code"
    assert man["stages_run"] == ["A"] and not (tmp_path / "ladder.json").exists(), "NAMED halt-on-failure: B not run"
    lines = (tmp_path / "cost.jsonl").read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["rc"] == 3, "NAMED failed-call-logged: logged with its exit code"


def test_a_usage_null_halts(tmp_path):
    runner = F.FakeRunner(usage_none_at=1)
    man, _, _, _ = named("usage-null-not-halted", run, tmp_path, runner=runner, S=S_SMALL)
    assert len(runner.calls) == 1, "NAMED usage-null-not-halted: no call after an unreadable usage"
    assert man["halted"] and "usage unreadable" in man["halted"]["reason"], "NAMED usage-null-not-halted: halt reason"
    ext = read(tmp_path, "extraction.json")
    assert ext["parts"][0]["usage_read"] is False, "NAMED usage-null-recorded"


def _part_out_high(part_chars):  # r97: the pre-reg's high density 13,100 per 10k chars, rounded up; NO cap
    return -(-13100 * part_chars // 10000)  # (PART_OUT_MAX_HIGH is a refusal in part_out_over, not a clamp)


def _px(n, part_chars, reserve):  # r97: the extraction projection, written out here (not imported)
    return 12028 + -(-454 * n // 1000) + max(reserve, _part_out_high(part_chars)) + 11000


def test_gate_halts_before_the_first_call(tmp_path):
    import inspect
    bm = F.bm_of(TS, F.sections())
    sig = inspect.signature(P.run_probe).parameters
    reserve = sig["reserve"].default if "reserve" in sig else inspect.signature(G.Gate).parameters["reserve"].default
    pl = CK.plan(bm, W, WSRC, sig["S"].default)
    assert len(pl["log"]["parts"]) == 1, "fixture: the default S leaves the paper unchunked"
    part = pl["log"]["parts"][0]
    n, part_chars = len(pl["calls"][0]), part["end"] - part["start"]
    px = _px(n, part_chars, reserve)
    RUN = _load("r1.2a_pilot_run.py", "r1_2a_pilot_run_gate_t")
    assert px == RUN.extract_projected(n, part_chars, reserve), "NAMED gate-projection: P_x is the run's extraction rule"
    runner = F.FakeRunner()
    man, _, _, _ = named("gate-before-call", run, tmp_path, runner=runner, stop=px - 1)
    assert runner.calls == [], "NAMED gate-ignores-projection: no call when spent + projected > stop"
    assert man["halted"] and "stop gate" in man["halted"]["reason"], "NAMED gate-halt-reason"
    runner2 = F.FakeRunner()
    named("gate-equal-sent", run, tmp_path / "eq", runner=runner2, stop=px)
    assert len(runner2.calls) == 1, "NAMED gate-equal: spent + projected == stop is sent"


def test_cost_log_one_record_per_call_weighted_exact(tmp_path):
    man, runner, _, _ = named("cost-log", run, tmp_path, S=S_SMALL)
    lines = [json.loads(s) for s in (tmp_path / "cost.jsonl").read_text().splitlines()]
    assert len(lines) == len(runner.calls), "NAMED record-dropped: one cost record per call"
    for rec, b in zip(lines, runner.calls):
        u = F.usage_of(b.decode("utf-8"))
        w10 = 10 * (u["input_tokens"] + u["cache_creation_input_tokens"] + u["output_tokens"]) + u["cache_read_input_tokens"]
        assert rec["weighted_x10"] == w10, "NAMED weighted: input + cache_creation + output + 0.1 x cache_read"
        assert rec["step"] == "extract" and rec["rc"] == 0, "NAMED cost-fields"


# ---- item 3: stage B
def test_b_every_claim_a_record_with_its_stratum(tmp_path):
    runner = F.FakeRunner(unplaced=True)
    man, _, _, bm = named("stage-b", run, tmp_path, runner=runner)
    ext, lad = read(tmp_path, "extraction.json"), read(tmp_path, "ladder.json")
    n = len(ext["claims"])
    assert n == 10, "fixture: nine placed claims and one unplaced"
    assert lad["census"]["n_records"] == n == lad["census"]["n_claims"], "NAMED claim-dropped: census = extraction count"
    assert [r["id"] for r in lad["records"]] == [c["n"] for c in ext["claims"]], "NAMED claim-dropped: one record per claim"
    assert all(s.get("stratum") is not None for s in lad["strata"]), "NAMED stratum-lost: every claim carries its stratum"
    by = {s["id"]: s for s in lad["strata"]}
    assert by[10].get("stratum") == "s4-direct" and by[10]["reason"] == "unplaced", "NAMED stratum-lost: the unplaced claim is s4-direct"
    assert by[1].get("stratum") in ("ladder", "s3-none", "s3-oversize"), "NAMED stratum-lost: a placed claim keeps its ladder stratum"
    assert all(r["s4"] == [[0, len(bm["text"])]] for r in lad["records"]), "NAMED s4-whole: S4 is the whole text for every claim"
    assert lad["records"][0]["s1"] is not None, "NAMED ladder: a placed claim has S1"
