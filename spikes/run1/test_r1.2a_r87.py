"""Packet #87 (cartan 2059): V5 retargeted to a GRADING-stage call. The stub ends the opus S2 call of P1
(stub call 5: extract 1, opus S1 2, gemini S1 3-4, opus S2 5) with stop_reason max_tokens. The run halt
must carry the V5 reason text and no later call may reach either stub. Stub executables only; no network."""
import importlib.util, json  # noqa: E401
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("r1_2a_r77_t87", HERE / "test_r1.2a_r77.py")
T = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(T)  # noqa: E702
e2e = T.e2e  # the r77 stub-binary fixture, reused unchanged

def test_max_tokens_on_the_s2_grading_call_halts_the_run_with_its_reason(e2e):
    rj = T.run(e2e, STUB_MAXTOK_AT="5")
    assert "stop_reason max_tokens (a result, never repaired)" in rj["run_halt"], rj
    assert T.count(e2e) == 5, "a later call reached the stub"
    rw = T.rows(e2e)
    assert rw[-1]["grader"] == "opus" and rw[-1]["stop_reason"] == "max_tokens" and rw[-1]["n"] == 4, rw[-1]
    steps = [json.loads(s).get("step") for s in (e2e["out"] / "cost.jsonl").read_text().splitlines()]
    assert "s1" in steps and "s3" not in steps and "s4" not in steps, steps
    assert rj["papers"][1] == {"paper": "P2", "not_run": rj["run_halt"]}, rj["papers"]
