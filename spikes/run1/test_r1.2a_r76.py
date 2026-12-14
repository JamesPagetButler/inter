"""Packet #76 (R76 G1): F1, the run-wide projection counts the SYSTEM bytes (grading system, Gemini system,
S4 through L3's own _s4_projection); F2, the plan prints the prediction and refuses a ceiling below its
pass line. Fakes only: no model call, no network. Run ONLY under boxrun with --import-mode=importlib."""
import hashlib, importlib.util, io, json, types  # noqa: E401
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

LOOP = _load("r1.2a_run_loop.py", "r1_2a_run_loop_t76")
FL = _load("r1.2a_l3_flow.py", "r1_2a_l3_flow_t76")
P = _load("r1.2a_pilot.py", "r1_2a_pilot_t76")
TP = _load("test_r1.2a_pilot_run.py", "test_r1_2a_pilot_run_for_r76")
env = TP.env
TOTAL = ("- **TOTAL Claude weighted: central 1,848k; low 1,086k; high 2,825k. Upper bound (the pass line): "
         "2,900,000.** (Low and high are stacks.)\n")

class Fake:
    def __init__(self): self.calls, self.last = 0, {"stop_reason": "end_turn"}  # noqa: E704
    def __call__(self, text):
        self.calls += 1
        return 0, b"ok", {"input_tokens": 10, "output_tokens": 1}

def ctx(tmp_path, ceiling, cap="18"):
    return LOOP.Ctx(cost=P.PC.PilotCost(tmp_path / "cost.jsonl", 10 ** 9, P.PROVIDERS), gate=lambda s, p, c: s + p <= 10 * c,
                    projected=lambda n: n, ceiling=ceiling, gemini_cap=cap, price_in="0", price_out="1",
                    gemini_rate="1", gemini_max_output=0, calls_path=tmp_path / "calls.jsonl", clock=lambda: 1.0,
                    halt_cls=P.PC.Halt)

def go(w):
    try:
        w("t" * 100)
        return None
    except P.PC.Halt as h:
        return h.reason

def test_grading_call_system_chars_cross_ceiling(tmp_path):
    f = Fake()
    assert go(LOOP.Wrap("opus", "claude", f, ctx(tmp_path, 1000), "C")) is None and f.calls == 1  # user text alone: goes
    f = Fake()
    r = go(LOOP.Wrap("opus", "claude", f, ctx(tmp_path, 1000), "C", sys_chars=5000))
    assert r and "run ceiling" in r and f.calls == 0, r  # the system counted: refused BEFORE the stub

def test_gemini_dollar_check_counts_system_text(tmp_path):
    f = Fake()
    assert go(LOOP.Wrap("gemini", "gemini", f, ctx(tmp_path, 10 ** 9, cap="0.002"), "C")) is None and f.calls == 1
    f = Fake()
    r = go(LOOP.Wrap("gemini", "gemini", f, ctx(tmp_path, 10 ** 9, cap="0.002"), "C", sys_chars=5000))
    assert r and "gemini dollar cap" in r and f.calls == 0, r

def s4_run(tmp_path, ceiling):
    """One cold S4 call through L3's REAL _s4_maker: L3 projects it (_s4_projection), the Wrap gates it."""
    f, text = Fake(), b"the S4 question"
    g = FL.L3.grader("opus", "m", 200000)
    call = {"estimate": 139000, "text": text, "ns": [1]}
    cx = types.SimpleNamespace(s4_runners={}, s4_warm=set(), paper_id="P1", log=[], last=(0, {}),
                               s4={"make_runner": lambda g_, s, sha: LOOP.Wrap("opus", "claude", f, ctx(tmp_path, ceiling), "C", s4=True)},
                               s4_pending={("opus", FL.sha256(text)): ("P1/opus/s4/1", call)},
                               state=types.SimpleNamespace(seal=lambda k, o: None))
    cx.call = lambda g_, key, step, t, run, projected_x10, extra: run(g_, t)
    run = FL._s4_maker(cx, g)(b"SYSTEM with the paper", "0" * 64)
    try:
        run(text)
        return None, f.calls, cx.log
    except P.PC.Halt as h:
        return h.reason, f.calls, cx.log

def test_cold_s4_call_over_ceiling_refused_before_stub(tmp_path):
    r, n, log = s4_run(tmp_path, 100000)  # 10 x 139,000 cold > 10 x 100,000
    assert r and "run ceiling" in r and "projected_x10 1390000" in r and n == 0, r
    assert log[0]["phase"] == "cold" and log[0]["projected_x10"] == 1390000
    r, n, _ = s4_run(tmp_path, 139000)
    assert r is None and n == 1, r

def test_file_runner_meta_exposes_system_size(tmp_path):
    SF = _load("r1.2a_sysfile.py", "r1_2a_sysfile_t76")
    d = tmp_path / "sys"; d.mkdir()  # noqa: E702
    sysb = b"x" * 1000
    run = SF.opus_file_runner(str(tmp_path / "no-claude"), d, sysb, hashlib.sha256(sysb).hexdigest(), "m", 5, [])
    assert run.meta["system_bytes"] == 1000 and run.meta["system_tokens_est"] == 454

def pred(e, ceiling):
    p = e["tmp"] / "pred.md"
    p.write_text(TOTAL)
    buf = io.StringIO()
    rc = TP.RUN.main(TP.args(e, dry_run=True, prediction=str(p),
                            prediction_sha256=hashlib.sha256(TOTAL.encode()).hexdigest(), run_ceiling=str(ceiling)), out=buf)
    ls = [x for x in buf.getvalue().splitlines() if x.strip()]
    return rc, json.loads(ls[0])["totals"], ls[2:]

def test_plan_prints_prediction_and_refuses_ceiling_below_pass_line(env):
    rc, tot, bad = pred(env, 2899999)
    assert rc == 3 and any("below the prediction's pass line 2900000" in b for b in bad), bad
    assert tot["prediction"] == {"central": 1848000, "high": 2825000, "pass_line": 2900000}
    rc, tot, bad = pred(env, 2900000)
    assert rc == 0 and not bad and tot["run_ceiling"] == 2900000, bad
