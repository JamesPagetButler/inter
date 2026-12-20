"""Tests for packet #95 (R95 G1; cartan 2127 F1): stage A's per-paper stop gate uses the SAME extraction
projection (r1.2a_pilot_run.extract_projected: output max(reserve, part_out_high(part chars)) plus the 11,000
rubric allowance) as the plan total and the run-ceiling gate; grading keeps the flat rule. Fakes only: no model
call, no network. Run ONLY under boxrun with --import-mode=importlib."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("r1.2a_pilot.py", "r1_2a_pilot_r95")
RUN = _load("r1.2a_pilot_run.py", "r1_2a_pilot_run_r95")
N, M = 30404, 31000  # the part's characters; the extraction call's characters (the part plus its framing)


def _stage_a(monkeypatch, stop):
    plan = {"log": {"parts": [{"start": 0, "end": N}], "chunked": False}, "log_sha256": "0" * 64, "calls": ["x" * M]}
    monkeypatch.setattr(P.CK, "plan", lambda bm, W, W_source, S: plan)
    ran = []

    def runner(b):
        ran.append(len(b))
        return 0, b"", None

    cost = SimpleNamespace(spent={}, write=lambda *a, **k: None)
    gate = P.G.Gate(cost, "p1", stop, P.G.RATE_DEFAULT, 30000)
    rec = P.stage_a("p1", {"text": "y" * N}, runner=runner, gate=gate, cost=cost, check=None, normalise=None,
                    W=1, W_source="t", S=1, model="m", clock=lambda: 0.0)
    return rec, ran, gate


def test_stage_a_stop_gate_uses_extract_projection(monkeypatch):
    # oracle on literals: 31,000 x 0.454 = 14,074; output max(30,000, ceil(30,404 x 1.31) = 39,830); + 11,000
    new = 12028 + 14074 + 39830 + 11000
    flat = 12028 + 14074 + 30000
    assert RUN.extract_projected(M, N, 30000) == new and P.G.projected(M, P.G.RATE_DEFAULT, 30000) == flat
    assert flat < new - 1  # the stop below sits between the flat rule and the extraction projection
    rec, ran, gate = _stage_a(monkeypatch, new - 1)
    assert ran == [] and rec["halted"]["stage"] == "A" and "stop gate" in rec["halted"]["reason"], rec
    assert gate.checks[-1]["projected"] == new  # halted at stage A BEFORE the call
    rec, ran, gate = _stage_a(monkeypatch, new)  # at the projection the one call goes ahead
    assert ran == [M] and gate.checks[-1]["projected"] == new


def test_grading_check_after_stage_a_keeps_flat_rule(monkeypatch):
    # r96 (director): the stage-A projection is routed by gate.xproj and CLEARED by check, so a following
    # grading-stage check on the same Gate uses the flat rule. Oracle on literals.
    new, flat = 12028 + 14074 + 39830 + 11000, 12028 + 14074 + 30000
    rec, ran, gate = _stage_a(monkeypatch, new)
    assert ran == [M] and gate.checks[-1]["projected"] == new and gate.xproj is None
    assert gate.check("B", "B/x", M) == flat and gate.checks[-1]["projected"] == flat
