"""Packet #102 (PH1 seal-and-continue and B11 record-only for grading; beekeeper 2026-12-21, cartan 2311/2323): a paper halt seals that
paper and the run goes on; only the run ceiling, the Gemini dollar cap and the Gemini token ceiling stop the papers after it; a grading
call with num_turns > 1 is recorded and listed in the report, never a halt; extraction keeps B11. Stub executables and fakes only.
Run ONLY under boxrun, L3_REPO set."""
import importlib.util, json  # noqa: E401
from pathlib import Path

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

T77 = _load("test_r1.2a_r77.py", "t77_r102")
T85 = _load("test_r1.2a_r85.py", "t85_r102")
e2e, run, rows, count = T77.e2e, T77.run, T77.rows, T77.count
LOOP, P = T85.LOOP, T85.P

def test_a_grading_call_with_two_turns_is_recorded_and_listed_not_halted(e2e):
    rj = run(e2e, STUB_TURNS_AT="2")  # stub call 2 is the opus S1 grading call (r87's numbering)
    assert rj["run_halt"] is None and not any(p.get("halted") for p in rj["papers"]), rj  # TH3/TH4/TH5-anchor
    cost = [json.loads(s) for s in (e2e["out"] / "cost.jsonl").read_text().splitlines()]
    two = [r for r in cost if r.get("num_turns") == 2]
    assert len(two) == 1 and two[0]["stage"] != "extract" and two[0]["step"] == "s1", two
    rep = json.loads((e2e["out"] / "P1" / "report.json").read_text())
    ml = rep["multi_turn_grading_calls"]
    assert [m["key"] for m in ml] == [two[0]["key"]] and ml[0]["num_turns"] == 2 and ml[0]["usage"] == two[0]["usage"], ml  # NT1-anchor
    assert json.loads((e2e["out"] / "P2" / "report.json").read_text())["multi_turn_grading_calls"] == []

def test_an_extraction_call_with_two_turns_still_halts_its_paper_only(e2e):
    rj = run(e2e, STUB_TURNS_AT="1")
    assert rj["run_halt"] is None and "num_turns 2" in rj["papers"][0]["paper_halt"] and not rj["papers"][1].get("halted"), rj
    assert [r for r in rows(e2e) if r.get("paper") == "P1"][0]["num_turns"] == 2

def test_the_gemini_token_ceiling_is_run_wide_the_next_paper_is_not_run(tmp_path):
    class Cost: run_wide_halt = None  # noqa: E701
    class C: halt = None; paper_halt = None; cost = Cost()  # noqa: E701,E702
    ctx = C()
    gg = P.PC.GeminiGate(type("K", (), {"gemini_spent": 5, "run_wide_halt": None})(), 10, 1, 1, 1, rate="1")
    def per(pid, od):
        try: gg.check(f"{pid}/gemini/1", "x" * 20)
        except P.PC.Halt as h: ctx.cost.run_wide_halt = gg.cost.run_wide_halt; raise  # noqa: E702
    out = LOOP.run_loop(["P1", "P2"], run_dir=tmp_path / "r", ctx=ctx, per_paper=per, report=lambda p, o: "sha", meta={})
    assert gg.cost.run_wide_halt.startswith("gemini ceiling:"), gg.cost.run_wide_halt  # PH9-anchor: GeminiGate flags it, typed
    assert out["run_halt"] and "gemini ceiling" in out["run_halt"] and out["papers"][1] == {"paper": "P2", "not_run": out["run_halt"]}, out  # PH6-anchor

def test_a_gemini_ceiling_that_is_not_crossed_flags_nothing():
    k = type("K", (), {"gemini_spent": 0, "run_wide_halt": None})()
    P.PC.GeminiGate(k, 10 ** 9, 1, 1, 1, rate="1").check("P1/gemini/1", "x")
    assert k.run_wide_halt is None

def test_a_halt_on_the_last_call_is_a_seal_in_the_sealed_log_and_the_manifest(tmp_path):
    class C: halt = None; paper_halt = None  # noqa: E701,E702
    ctx = C()
    def per(pid, od):  # the paper ran to completion; its LAST call hit max_tokens (V5 sets paper_halt after the call returns)
        if pid == "P1": ctx.paper_halt = "P1/opus/9: stop_reason max_tokens (a result, never repaired)"
        return {"paper": pid, "halted": None}
    out = LOOP.run_loop(["P1", "P2"], run_dir=tmp_path / "r", ctx=ctx, per_paper=per, report=lambda p, o: "sha", meta={})
    assert out["papers"][0]["halted"]["stage"] == "post-call" and "max_tokens" in out["papers"][0]["halted"]["reason"], out  # PH8-anchor
    sealed = [json.loads(x) for x in (tmp_path / "r" / "sealed.jsonl").read_text().splitlines()]
    assert sealed[0]["halted"] and sealed[1]["halted"] is None, sealed
    m = json.loads((tmp_path / "r" / "P1" / "manifest.json").read_text())
    assert m["halted"] == out["papers"][0]["halted"] and m["sealed_by"] == "run_loop"
    assert out["run_halt"] is None and not (tmp_path / "r" / "P2" / "manifest.json").exists()

def test_the_report_marks_a_sealed_paper_unmeasured(tmp_path):
    LOGS = _load("r1.2a_run_logs.py", "logs_r102")
    pd = tmp_path / "P1"; pd.mkdir()  # noqa: E702
    (pd / "manifest.json").write_text(json.dumps({"halted": {"stage": "post-call", "reason": "x: max_tokens"}}))
    pred = {"sha256": "s", "stages": {}, "total": None}
    rep = lambda: json.loads((pd / "report.json").read_text())  # noqa: E731
    LOGS.paper_report("P1", pd, cost_path=tmp_path / "c", calls_path=tmp_path / "k", pred=pred, price_in="2", price_out="12")
    assert rep()["measured"] is False and rep()["halted"]["reason"] == "x: max_tokens"
    (pd / "manifest.json").write_text(json.dumps({"halted": None}))
    LOGS.paper_report("P1", pd, cost_path=tmp_path / "c", calls_path=tmp_path / "k", pred=pred, price_in="2", price_out="12")
    assert rep()["measured"] is True and rep()["halted"] is None

def test_a_paper_halt_never_carries_into_the_next_paper(tmp_path):
    seen = []
    class C: halt = None; paper_halt = None  # noqa: E701,E702
    ctx = C()
    def per(pid, od):
        seen.append((pid, ctx.paper_halt))
        if pid == "P1":
            ctx.paper_halt = "P1: stop_reason max_tokens"
            raise P.PC.Halt("C", "x", key="k")
        return {"halted": None}
    out = LOOP.run_loop(["P1", "P2", "P3"], run_dir=tmp_path / "r", ctx=ctx, per_paper=per, report=lambda p, o: "sha", meta={})
    assert seen == [("P1", None), ("P2", None), ("P3", None)], seen  # PH5-anchor
    assert out["run_halt"] is None and out["papers"][0]["paper_halt"] == "P1: stop_reason max_tokens" and "paper_halt" not in out["papers"][1], out  # PH7-anchor

T76 = _load("test_r1.2a_r76.py", "t76_r102")

def test_an_s4_grading_call_with_two_turns_is_recorded_not_halted(e2e):
    rj = run(e2e, STUB_TURNS_AT="8")  # stub call 8 is P1's first S4 call (file route)
    assert "--system-prompt-file" in T77.recs(e2e)[7]["argv"]
    assert rj["run_halt"] is None and not any(p.get("halted") for p in rj["papers"]), rj  # TH2/TH5-anchor
    cost = [json.loads(s) for s in (e2e["out"] / "cost.jsonl").read_text().splitlines()]
    assert [(r["step"], r["num_turns"]) for r in cost if r.get("num_turns") == 2] == [("s4", 2)], cost
    assert len(json.loads((e2e["out"] / "P1" / "report.json").read_text())["multi_turn_grading_calls"]) == 1

def test_a_grading_call_over_the_output_cap_ends_that_paper_s_calls_and_p2_goes_on(e2e):
    rj = run(e2e, STUB_OUT_AT="2")  # stub call 2: the opus S1 grading call reports 128,001 output tokens
    p1 = [r for r in rows(e2e) if r.get("paper") == "P1"]
    assert len(p1) == 2 and "128001" in rj["papers"][0]["paper_halt"], (p1, rj)  # PH3-anchor: no P1 call after the halt
    assert rj["run_halt"] is None and any(r.get("paper") == "P2" for r in rows(e2e)) and not rj["papers"][1].get("halted"), rj

def test_the_gemini_dollar_cap_is_run_wide_a_paper_level_stop_is_not(tmp_path):
    c = T76.ctx(tmp_path, 10 ** 9, cap="0.002")
    r = T76.go(LOOP_Wrap(c, "gemini", "gemini", sys_chars=5000))
    assert r and "gemini dollar cap" in r and c.halt and c.paper_halt is None, (r, c.halt, c.paper_halt)  # PH4-anchor
    (tmp_path / "x").mkdir()
    c2 = T76.ctx(tmp_path / "x", 10 ** 9)
    w = LOOP_Wrap(c2, "opus", "claude", s4=True)  # an S4 call without L3's projection: refused, this paper only
    assert "without L3's projection" in (T76.go(w) or "") and c2.halt is None and c2.paper_halt, (c2.halt, c2.paper_halt)

def LOOP_Wrap(ctx, name, provider, sys_chars=0, s4=False):
    return T76.LOOP.Wrap(name, provider, T76.Fake(), ctx, "C", sys_chars=sys_chars, s4=s4)

def test_after_a_paper_halt_the_next_call_of_that_paper_is_refused_before_the_stub(tmp_path):
    c = T76.ctx(tmp_path, 10 ** 9)
    f = T76.Fake()
    w = T76.LOOP.Wrap("opus", "claude", f, c, "C")
    c.paper = "P1"; c.paper_halt = "P1/opus/1: stop_reason max_tokens"  # noqa: E702
    r = T76.go(w)
    assert r and r.startswith("paper halted (") and f.calls == 0 and c.halt is None, (r, f.calls, c.halt)
