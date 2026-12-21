"""Packet #84 (R82 round 3): (1) ANY paper halt stops the run (cartan 1990 item 3; 2030); (2) the
extract-only mode (--max-step extract) end to end, the REAL entry launched as a PROCESS (cartan 2020).
STUB executables only (stub_run_bins.py): no model call, no network. Run ONLY under boxrun, L3_REPO set."""
import importlib.util, json, re  # noqa: E401
from pathlib import Path

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

T82 = _load("test_r1.2a_r82.py", "t82_r84")
T77 = T82.T77
e2e = T77.e2e
go, recs, count, logl = T82.go, T82.recs, T82.count, T82.logl
LOOP = _load("r1.2a_run_loop.py", "loop_r84")


def test_loop_paper_halt_seals_the_paper_and_the_run_goes_on(tmp_path):
    """PH1 (beekeeper 2026-12-21): a paper halt at stage A seals that paper; P2 IS called; no run halt."""
    called = []
    class C: halt = None; paper_halt = None  # noqa: E701,E702
    def per(pid, od):
        called.append(pid)
        return {"halted": {"stage": "A", "reason": "x: rubric_echo_ok false"} if pid == "P1" else None}
    out = LOOP.run_loop(["P1", "P2"], run_dir=tmp_path / "r", ctx=C(), per_paper=per, report=lambda p, o: "sha", meta={})
    assert called == ["P1", "P2"], called  # PH1-anchor
    assert out["run_halt"] is None and "not_run" not in json.dumps(out), out
    assert out["papers"][0]["halted"]["stage"] == "A" and out["papers"][1]["halted"] is None, out
    assert out["papers"][0]["report_sha256"] == "sha"  # the halted paper is still reported
    sealed = [json.loads(s) for s in (tmp_path / "r" / "sealed.jsonl").read_text().splitlines()]
    assert [s["paper"] for s in sealed] == ["P1", "P2"], sealed


def test_e2e_echo_halt_seals_both_papers_each_after_one_call(e2e):
    rj = go(e2e, STUB_RUBRIC_ID="not-the-pinned-rubric-id")
    assert count(e2e) == 2 and [r["kind"] for r in recs(e2e)] == ["claude", "claude"], recs(e2e)
    assert rj["run_halt"] is None and all("rubric_echo_ok" in p["halted"]["reason"] for p in rj["papers"]), rj


def xo(e, **kw):
    e["a"]["max-step"] = "extract"
    e["a"].update(kw)
    return e


def test_e2e_extract_only_no_grading(e2e):
    rj = go(xo(e2e))
    assert rj["run_halt"] is None and rj["max_step"] == "extract" and rj["runners_live"] == ["extract"], rj
    rs = recs(e2e)
    assert rs and not [r for r in rs if r["kind"] == "gemini"], rs  # (a) the Gemini stub is never run
    assert {r["sys_sha256"] for r in rs} == {T82.ext_sha()}, rs  # (a) only extraction reaches the Claude stub
    assert not [ln for ln in logl(e2e) if re.search(r'"s[1-4]/', ln)], logl(e2e)  # (b)
    sealed = [json.loads(s) for s in (e2e["out"] / "sealed.jsonl").read_text().splitlines()]
    assert [(s["paper"], s["halted"]) for s in sealed] == [("P1", None), ("P2", None)], sealed  # (e)


def test_e2e_extract_only_report_states_stage_a(e2e):
    go(xo(e2e))
    n = 0
    for pid in ("P1", "P2"):
        pd = e2e["out"] / pid
        assert (pd / "extraction.json").exists(), sorted(p.name for p in pd.iterdir())  # (c) the stage-A output
        rep = json.loads((pd / "report.json").read_text())
        ex = rep["claude"]["extraction"]
        assert ex["calls"] and all(c["stop_reason"] == "end_turn" and c["weighted_x10"] for c in ex["calls"]), ex
        assert set(rep["claude"]) == {"extraction"}, rep["claude"]
        echo = rep["stage_a"]["echo_per_part"]
        assert echo and all(v is True for v in echo) and len(echo) == len(ex["calls"]), rep["stage_a"]
        n += len(ex["calls"])
    assert n == count(e2e)


def test_e2e_extract_only_paper_stop_before_call(e2e):
    """r85 (a): --stop 1 is refused at PLAN time; a stop the plan accepts, crossed by a huge call 2."""
    rj = go(xo(e2e, stop="70000", **{"run-ceiling": "1000000000000000"}), STUB_HUGE_AT="2")
    assert count(e2e) == 2, recs(e2e)  # the per-paper stop fires BEFORE the next call: no later call (P1 one call, P2 the huge one)
    hs = [p for p in rj["papers"] if p.get("halted")]
    assert len(hs) == 1 and hs[0]["paper"] == "P2" and hs[0]["halted"]["stage"] == "A" and "stop gate" in hs[0]["halted"]["reason"], rj
    assert rj["run_halt"] is None, rj  # PH1: the per-paper stop seals P2 only (the last paper)


def test_e2e_stage_a_run_ceiling_p2_halted_cleanly(e2e):
    """r85 (b): the run ceiling crossing at P2's STAGE-A call (a PC.Halt from Wrap): P2 HALTED at stage A,
    a paper halt, not not_run; no traceback (go() asserts the entry's documented exit 0); run.json written."""
    rj = go(xo(e2e), STUB_HUGE_AT="1")
    assert count(e2e) == 1, recs(e2e)  # the crossing call never reached the stub
    assert "run ceiling" in (rj["run_halt"] or ""), rj
    p2 = rj["papers"][1]
    assert p2["paper"] == "P2" and p2["halted"]["stage"] == "A" and "run ceiling" in p2["halted"]["reason"] and p2["report_sha256"], rj
    assert [json.loads(s)["paper"] for s in (e2e["out"] / "sealed.jsonl").read_text().splitlines()] == ["P1", "P2"]
    assert any('"P1"' in ln for ln in logl(e2e, "cost.jsonl")), logl(e2e, "cost.jsonl")  # completed call's row intact
