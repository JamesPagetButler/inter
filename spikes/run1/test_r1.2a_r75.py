"""Packet #75 (R73 G3): the run loop and the logs on a three-paper FAKE list (fake runners, the real PilotCost).
No model call, no network. Run ONLY under boxrun with --import-mode=importlib and L3_REPO set."""
import hashlib, importlib.util, itertools, json  # noqa: E401
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

LOOP = _load("r1.2a_run_loop.py", "r1_2a_run_loop_t")
LOGS = _load("r1.2a_run_logs.py", "r1_2a_run_logs_t")
P = _load("r1.2a_pilot.py", "r1_2a_pilot_t75")
IDS = ("P1", "P2", "P3")
PRED = "- **Extraction:** x = **0.1k** (low 0.05k, high 0.1k).\n- **S1 [M]:** central **200k** (107k to 297k).\n"
REAL_PRED = HERE.parents[2] / "Contextus-packets" / "prediction-one-paper-2011.08808.md"
REAL_PRED_SHA = "b78628251a4917bdc4fa239fd5b841a6d35541866998c2a2e30840aea9074ca3"

class FakeClaude:
    def __init__(self, stops=()):
        self.stops, self.calls, self.last = list(stops), 0, {"stop_reason": None}
    def __call__(self, text):
        self.calls += 1
        self.last = {"stop_reason": self.stops.pop(0) if self.stops else "end_turn"}
        return 0, b"ok", {"input_tokens": 100, "cache_creation_input_tokens": 50, "output_tokens": 10, "cache_read_input_tokens": 400}

def setup(tmp_path, ceiling=10 ** 6, ext_stops=(), opus_stops=(), script=(("extract", "extraction"), ("opus", "s1"))):
    cost = P.PC.PilotCost(tmp_path / "cost.jsonl", 10 ** 6, P.PROVIDERS)
    clock = itertools.count(1.0)
    ctx = LOOP.Ctx(cost=cost, gate=lambda s, p, c: s + p <= 10 * c, projected=lambda n: 1000, ceiling=ceiling,
                   gemini_cap="18", price_in="1", price_out="10", gemini_rate="0.25", gemini_max_output=100,
                   calls_path=tmp_path / "calls.jsonl", clock=lambda: next(clock), halt_cls=P.PC.Halt)
    fakes = {"extract": FakeClaude(ext_stops), "opus": FakeClaude(opus_stops)}
    wr = LOOP.wrap_all(fakes, ctx, P.PROVIDERS)

    def per(pid, od):
        od.mkdir(parents=True, exist_ok=True)
        (od / "extraction.json").write_text(json.dumps({"merge": {"counts": {"exact_duplicates_dropped": 3}}, "claims": [
            {"n": 1, "part": 1, "offset": [90, 120], "part_span": [0, 100]}, {"n": 2, "part": 1, "offset": [5, 9], "part_span": [0, 100]}]}))
        for name, step in script:
            try:
                rc, _, u = wr[name]("t" * 100)
            except P.PC.Halt as h:
                return {"halted": h.reason}
            cost.write(pid, {"key": f"{pid}/{name}/{step}", "stage": "extract" if name == "extract" else "grade", "model": "m",
                             "grader": {"extract": "extractor"}.get(name, name), "step": step, "call_sha256": "0",
                             "usage": u, "wall": 0.0, "rc": rc, "stop_reason": wr[name].last["stop_reason"]})
            if wr[name].last["stop_reason"] == "max_tokens":
                return {"halted": "max_tokens"}
        return {"halted": None}

    (tmp_path / "pred.md").write_text(PRED)
    pred = LOGS.read_prediction(tmp_path / "pred.md", hashlib.sha256(PRED.encode()).hexdigest())
    rep = lambda pid, od: LOGS.paper_report(pid, od, cost_path=tmp_path / "cost.jsonl", calls_path=tmp_path / "calls.jsonl",  # noqa: E731
                                            pred=pred, price_in="1", price_out="10")
    go = lambda: LOOP.run_loop(IDS, run_dir=tmp_path / "run", ctx=ctx, per_paper=per, report=rep, meta={"m": 1})  # noqa: E731
    return go, fakes

def test_clean_pass_three_papers_in_order_with_reports(tmp_path):
    go, fakes = setup(tmp_path)
    res = go()
    assert [r["paper"] for r in res["papers"]] == list(IDS) and res["run_halt"] is None and fakes["extract"].calls == 3
    rep = json.loads((tmp_path / "run" / "P1" / "report.json").read_text())
    assert rep["merge_dedup"] == 3 and [c["n"] for c in rep["quotes_crossing_part_boundary"]] == [1]
    assert rep["vs_prediction"]["extraction"]["above_high"] and not rep["vs_prediction"]["s1"]["above_high"]
    assert rep["claude"]["s1"]["calls"][0]["stop_reason"] == "end_turn" and rep["calls"][0]["cache_read"] == 400

def test_ceiling_gate_halts_the_run(tmp_path):
    go, fakes = setup(tmp_path, ceiling=1500)
    res = go()
    assert res["run_halt"].startswith("run ceiling") and fakes["extract"].calls + fakes["opus"].calls == 3
    assert res["papers"][2] == {"paper": "P3", "not_run": res["run_halt"]}

def test_max_tokens_on_a_grading_call_seals_the_paper_and_the_run_goes_on(tmp_path):
    go, fakes = setup(tmp_path, opus_stops=("end_turn", "max_tokens"))
    res = go()
    hs = [p for p in res["papers"] if p.get("halted")]
    assert res["run_halt"] is None and len(hs) == 1 and "max_tokens" in hs[0]["paper_halt"], res  # PH1
    assert fakes["extract"].calls == 3 and not any("not_run" in p for p in res["papers"]), res

def test_sealed_paper_never_recalled_on_resume(tmp_path):
    go, fakes = setup(tmp_path)
    (tmp_path / "run").mkdir()
    (tmp_path / "run" / "sealed.jsonl").write_text('{"paper": "P1", "halted": null}\n')
    res = go()
    assert res["papers"][0] == {"paper": "P1", "sealed_before": True} and fakes["extract"].calls == 2

def test_gap_from_previous_call_of_same_paper_and_grader(tmp_path):
    go, _ = setup(tmp_path, script=(("extract", "extraction"), ("opus", "s1"), ("opus", "s4")))
    go()
    rows = [json.loads(s) for s in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert [r["gap_s"] for r in rows[:3]] == [None, None, 1.0] and rows[3]["gap_s"] is None

def test_prediction_sha_checked_and_real_file_parsed(tmp_path):
    (tmp_path / "p.md").write_text(PRED)
    with pytest.raises(LOGS.PredictionRefusal):
        LOGS.read_prediction(tmp_path / "p.md", "0" * 64)
    if REAL_PRED.exists():
        st = LOGS.read_prediction(REAL_PRED, REAL_PRED_SHA)["stages"]
        assert sorted(st) == sorted(LOGS.STAGES) and st["extraction"] == {"central": 435000, "high": 493000}
        assert st["s4"] == {"central": 625000, "high": 1067000}
