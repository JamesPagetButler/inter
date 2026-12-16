"""Tests for packet #93 (R93 G1; cartan 2108, 2111, 2113): the 128,000 output pin, ONE extraction-call
projection rule (output max(reserve, part_out_high(chars)) plus the rubric input allowance) used by BOTH the
plan total and the per-call gate, and the density re-fit. Fakes only: no model call, no network. Run ONLY
under boxrun with --import-mode=importlib."""
import importlib.util
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TR = _load("test_r1.2a_pilot_run.py", "test_r1_2a_pilot_run_for_r93")
RN = _load("r1.2a_runners.py", "r1_2a_runners_r93")
RUN = TR.RUN
env = TR.env  # the G1 fixture (stub binaries, synthetic prompts)


class Halt(Exception):
    def __init__(self, stage, reason, key=None):
        super().__init__(reason)


class Cost:
    spent = {"claude": 0}


def gate_call(tmp_path, chars, ceiling):
    """One extraction call of `chars` characters through the real Wrap and the entry's gate projections;
    the gate must halt BEFORE the call. Returns what the inner (stub) runner saw: [] = never called."""
    seen = []
    g, ea = RUN.gate_projections(30000)
    ctx = RUN.LOOP.Ctx(cost=Cost(), gate=RUN.ceiling_gate, projected=g, projected_a=ea, ceiling=ceiling,
                       gemini_cap="18", price_in="2", price_out="12", gemini_rate="1", gemini_max_output=1,
                       calls_path=tmp_path / "calls.jsonl", clock=lambda: 0.0, halt_cls=Halt)
    w = RUN.LOOP.Wrap("extract", "claude", lambda t: seen.append(t), ctx, "A")
    with pytest.raises(Halt, match="run ceiling"):
        w("x" * chars)
    return seen


def test_pin_is_128000_guard_and_env(env):
    assert RN.MAX_OUTPUT_TOKENS == 128000 and RN.check_max_output(128000) == "128000"
    over = RN.continuation({"output_tokens": 128001}, {})
    assert "output_tokens 128001 > CLAUDE_CODE_MAX_OUTPUT_TOKENS 128000" in over
    assert RN.continuation({"output_tokens": 128000}, {}) is None
    with pytest.raises(RN.RunnerRefusal):
        RN.check_max_output(32000)
    assert TR.dry(env)[1]["claude_env"] == {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "128000"}


def test_density_refit():
    # part 2 of 2011.08808: 39,695 output tokens from 30,404 chars; 30,404 x 1.31 = 39,829.24 -> 39,830
    assert RUN.HIGH_OUT_PER_10K_CHARS == 13100 and RUN.PART_OUT_MAX_HIGH == 120000
    assert RUN.part_out_high(30404) == 39830 >= 39695
    # 120,000 / 1.31 = 91,603.05: 91,603 chars within; 91,604 over (refused in the plan: U1, test_r1.2a_r73.py)
    assert not RUN.part_out_over(91603) and RUN.part_out_over(91604)


def test_extract_output_term_larger_in_plan_and_gate(env, monkeypatch, tmp_path):
    # the gate: 30,404 chars -> output 39,830 > the 30,000 reserve (oracle: G.projected on literals)
    P = RUN.G.projected(30404, RUN.G.RATE_DEFAULT, 39830) + 11000
    assert RUN.extract_projected(30404, 30404, 30000) == P
    assert gate_call(tmp_path, 30404, P - 1) == []  # halted before the call: the stub never ran
    assert RUN.gate_projections(30000)[0](30404) == RUN.G.projected(30404, RUN.G.RATE_DEFAULT, 30000)  # grading: flat
    # the plan: an output term 5 over the reserve raises every extraction call by exactly 5, grading unchanged
    monkeypatch.setattr(RUN, "part_out_high", lambda chars: 0)
    rc0, p0 = TR.dry(env)[:2]
    monkeypatch.setattr(RUN, "part_out_high", lambda chars: 30005)
    rc1, p1 = TR.dry(env)[:2]
    a, b = p0["papers"][0], p1["papers"][0]
    assert rc0 == rc1 == 0 and [y - x for x, y in zip(a["projected"], b["projected"])] == [5] * a["k"]
    assert b["grading_projected"] == a["grading_projected"] and b["projected_sum"] - a["projected_sum"] == 5 * a["k"]


def test_rubric_allowance_in_plan_and_gate(env, monkeypatch, tmp_path):
    assert RUN.RUBRIC_INPUT_ALLOWANCE == 11000
    rc1, p1 = TR.dry(env)[:2]
    # the gate: a ceiling 1 under the projection halts; without the 11,000 the call would be inside it
    P = RUN.extract_projected(1000, 1000, 30000)
    assert P == RUN.G.projected(1000, RUN.G.RATE_DEFAULT, 30000) + 11000
    assert gate_call(tmp_path, 1000, P - 1) == []
    monkeypatch.setattr(RUN, "RUBRIC_INPUT_ALLOWANCE", 0)
    rc0, p0 = TR.dry(env)[:2]
    a, b = p0["papers"][0], p1["papers"][0]
    assert rc0 == rc1 == 0 and b["projected_sum"] - a["projected_sum"] == 11000 * a["k"]
    assert [y - x for x, y in zip(a["projected"], b["projected"])] == [11000] * a["k"]
