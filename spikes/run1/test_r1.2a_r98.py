"""Packet #98 (cartan 2142, cleared 2214; binding line contextus-impl seq 2215): the 128k-output test.
The gates test the PROJECTION P before a call; one call can really cost up to the 128,000 output pin,
so one allowed call overshoots by at most 128,000 - out_P, and the gates then refuse the next call.

ASSUMPTION (the input side, explicit): the bound real <= P + (128,000 - out_P) holds ONLY IF the call's
real input + cache_creation <= the projected input term 12,028 + ceil(0.454 n) + 11,000. It rests on the
0.454 tokens-per-character calibration and the 11,000 rubric input allowance. An input overrun of k
tokens adds k to the bound, so 1,098,000 (ceiling 1,000,000) is NOT unconditional. The bound also breaks
if the output pin is raised above 128,000. Expected numbers are written out here; module functions are
compared once, never used as oracles. In-process, no subprocess, no stub, no model call. boxrun only."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


G = _load("r1.2a_pilot_gate.py", "gate_r98")
R = _load("r1.2a_pilot_run.py", "pilot_run_r98")
RN = _load("r1.2a_runners.py", "runners_r98")
PIN, RESERVE, OLD_PIN = 128000, 30000, 32000
N = CHARS = 1000  # a small part: part_out_high(1000) = ceil(1000 x 1.31) = 1,310 < the 30,000 reserve
P = 12028 + 454 + 30000 + 11000  # 12,028 + ceil(0.454 x 1000) + out_P (= reserve) + rubric allowance
OVER = PIN - RESERVE  # the worst real overshoot of one allowed call: output at the pin, not out_P


def test_numbers_written_out():
    assert P == 53482 and OVER == 98000
    assert R.extract_projected(N, CHARS, RESERVE) == P  # the one comparison with the module
    assert RN.MAX_OUTPUT_TOKENS == PIN  # a pin above 128,000 widens every bound here: this fails first


def test_per_paper_gate_bounds_a_128k_call():
    stop = 200000
    cost = SimpleNamespace(spent={"P1": 10 * (stop - P) + 1})  # weighted x10: one unit over
    gate = G.Gate(cost, "P1", stop, reserve=RESERVE)
    gate.xproj = P
    with pytest.raises(G.StageHalt, match="stop gate"):
        gate.check("A", "P1/extract/1", CHARS)
    cost.spent["P1"] -= 1  # spent + P == stop
    gate.xproj = P
    assert gate.check("A", "P1/extract/1", CHARS) == P  # equal passes
    cost.spent["P1"] += 10 * (P + OVER)  # booked: input as projected, output at the 128,000 pin
    total = cost.spent["P1"] / 10
    assert total == stop + 98000 and total <= stop + OVER
    gate.xproj = P
    with pytest.raises(G.StageHalt, match="stop gate"):
        gate.check("A", "P1/extract/2", CHARS)
    gate.xproj = 1  # even the smallest next projection is refused
    with pytest.raises(G.StageHalt, match="stop gate"):
        gate.check("A", "P1/extract/2", CHARS)


def test_run_wide_ceiling_gate_bounds_a_128k_call():
    ceiling = 1_000_000
    spent = 10 * (ceiling - P)
    assert R.ceiling_gate(spent, 10 * P, ceiling) is True  # equal passes
    assert R.ceiling_gate(spent + 1, 10 * P, ceiling) is False  # one more unit is refused
    spent += 10 * (P + OVER)
    assert spent == 10 * 1_098_000 and spent <= 10 * (ceiling + OVER)
    assert R.ceiling_gate(spent, 10 * P, ceiling) is False
    assert R.ceiling_gate(spent, 1, ceiling) is False


def test_input_overrun_k_adds_k_to_the_bound():
    ceiling, k = 1_000_000, 5000
    spent = 10 * (ceiling - P)
    assert R.ceiling_gate(spent, 10 * P, ceiling) is True
    spent += 10 * (P + k + OVER)  # real input k over the projected input term, output at the pin
    assert spent == 10 * (ceiling + 98000 + k)  # the overrun k adds k to the bound
    assert spent > 10 * (ceiling + OVER)  # so 1,098,000 does NOT hold under an input overrun
    assert R.ceiling_gate(spent, 1, ceiling) is False


def test_refusal_cap_boundary_overshoot_8000():
    assert 91603 * 13100 == 1_199_999_300 <= 1_200_000_000 < 91604 * 13100 == 1_200_012_400
    assert R.part_out_over(91603) is False and R.part_out_high(91603) == 120000
    assert R.part_out_over(91604) is True
    assert PIN - 120000 == 8000  # the accepted-case overshoot at the 120,000 cap


def test_pin_not_baked_in_old_32k_pin_gives_2000():
    # with the OLD 32,000 pin the same call overshoots by 2,000, not 98,000: the bound is PIN - out_P,
    # and it breaks only if the pin rises above 128,000 (test_numbers_written_out pins it).
    assert OLD_PIN - RESERVE == 2000 != OVER
