"""Tests for packet #73 Commit 1 (R73 G2, r62): the part-output bound in the entry's plan, the explicit
CLAUDE_CODE_MAX_OUTPUT_TOKENS in every Claude child's environment, and the stop_reason log with the
max_tokens halt. Fakes only: no model call, no network. Run ONLY under boxrun with --import-mode=importlib."""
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


TR = _load("test_r1.2a_pilot_run.py", "test_r1_2a_pilot_run_for_r73")
TP = _load("test_r1.2a_pilot.py", "test_r1_2a_pilot_for_r73")
RN = _load("r1.2a_runners.py", "r1_2a_runners_r73")
RUN = TR.RUN
env = TR.env  # the G1 fixture (stub binaries, synthetic prompts); no runner is created


def test_part_out_boundary():
    # r93: 91,603 chars x 13,100 / 10,000 = 119,999.93 -> 120,000 allowed; 91,604 -> 120,001.24 over
    assert RUN.part_out_high(91603) == 120000 and not RUN.part_out_over(91603)
    assert RUN.part_out_over(91604) and RUN.part_out_high(1000) == 1310


def test_part_over_bound_refused_dry_and_real(env, monkeypatch):
    rc, p, _, bad = TR.dry(env)
    assert rc == 0 and p["papers"][0]["part_out_high"] == [RUN.part_out_high(n) for n in p["papers"][0]["part_chars"]]
    assert p["part_out_max_high"] == 120000
    monkeypatch.setattr(RUN, "PART_OUT_MAX_HIGH", 1)
    rc, _, _, bad = TR.dry(env)
    assert rc == 3 and any("projected output at high density over PART_OUT_MAX_HIGH 1" in b for b in bad), bad
    TR.refused("PART_OUT_MAX_HIGH", TR.args(env))


def test_plan_pins_the_max_output_env(env):
    p = TR.dry(env)[1]
    assert p["claude_env"] == {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "128000"}


def _fake_call(seen, stop_reason):
    def invoke(argv, text, timeout):
        seen.append(os.environ.get(RN.MAX_OUTPUT_ENV))
        return {"returncode": 0, "stdout": b"{}", "stderr": b"", "timeout": False}, 0.1

    def after_call(proc, dur):
        f = {k: 1 for k in RN.CLAUDE_USAGE}
        f.update(usage_parse_failed=False, stop_reason=stop_reason)
        return {"usage": {"input_tokens": 1, "output_tokens": 1}}, "out", "ok", None, f
    return invoke, after_call


def test_child_env_carries_32000(monkeypatch):
    monkeypatch.delenv(RN.MAX_OUTPUT_ENV, raising=False)
    seen = []
    inv, ac = _fake_call(seen, "end_turn")
    monkeypatch.setattr(RN.X, "invoke", inv)
    monkeypatch.setattr(RN.X, "after_call", ac)
    run = RN.claude_argv_runner(["claude"], "m", 5)
    rc, out, usage = run(b"t")
    assert seen == ["128000"] and rc == 0 and run.last["stop_reason"] == "end_turn"
    # r83: additive-tolerant ONLY: the r82 keys must be present; no old key changed or missing
    assert {"stop_reason", "output_tokens", "num_turns", "err_tail", "halt"} <= set(run.last) and run.last["halt"] is None
    assert RN.MAX_OUTPUT_ENV not in os.environ and run.meta["max_output_tokens"] == 128000


def test_max_output_value_other_than_32000_refused():
    for bad in (127999, 32000, None, "128000"):
        with pytest.raises(RN.RunnerRefusal, match="CLAUDE_CODE_MAX_OUTPUT_TOKENS must be 128000"):
            RN.claude_argv_runner(["claude"], "m", 5, max_output=bad)


class StopAt(TP.F.FakeRunner):
    def __call__(self, b):
        got = super().__call__(b)
        self.last = {"stop_reason": "max_tokens" if len(self.calls) == 2 else "end_turn"}
        return got


def test_max_tokens_stop_halts_stage_a(tmp_path):
    runner = StopAt()
    man, _, _, _ = TP.named("max-tokens-not-halted", TP.run, tmp_path, runner=runner, S=TP.S_SMALL)
    assert len(runner.calls) == 2, f"a call after a max_tokens stop: {len(runner.calls)} calls"
    assert man["halted"] and "stop_reason max_tokens" in man["halted"]["reason"], man["halted"]
    rows = [json.loads(x) for x in (tmp_path / "cost.jsonl").read_text().splitlines()]
    assert [r["stop_reason"] for r in rows] == ["end_turn", "max_tokens"]
    assert man["stages_run"] == ["A"]
