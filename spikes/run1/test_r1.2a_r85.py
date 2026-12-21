"""Packet #85 + the boot-brief lines (contextus-impl 2043/2044; cartan 2039/2042): a halt from ANY module
copy is caught by duck-typing (is_halt), and run_loop's per_paper boundary is the one place a halt becomes a
paper-plus-run halt; a real crash stays a crash. Fakes only: no model call, no network. Run ONLY under boxrun."""
import importlib.util, json  # noqa: E401
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

P = _load("r1.2a_pilot.py", "pilot_r85")            # its own G (gate copy) and PC (pilot_cost copy)
PCOST = _load("r1.2a_pilot_cost.py", "pcost_r85")   # pilot_cost as loaded on its own: another gate copy
LOOP = _load("r1.2a_run_loop.py", "loop_r85")
KINDS = {"pilot-StageHalt": lambda s: P.G.StageHalt(s, "injected halt", key="k"),
         "pilot-PC-Halt": lambda s: P.PC.Halt(s, "injected halt", key="k"),
         "cost-StageHalt": lambda s: PCOST.G.StageHalt(s, "injected halt", key="k"),
         "cost-Halt": lambda s: PCOST.Halt(s, "injected halt", key="k")}


def test_module_copies_are_distinct_classes():
    """The diagnosis: the StageHalt stage_a used to catch is NOT a base of the Halt that Wrap raises."""
    assert P.G.StageHalt not in P.PC.Halt.__mro__ and P.PC.Halt.is_halt and P.G.StageHalt.is_halt


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_stage_a_catches_halt_from_each_copy(monkeypatch, kind):
    monkeypatch.setattr(P.CK, "plan", lambda *a: {"log": {"parts": [{"start": 0, "end": 1}], "chunked": False},
                                                  "log_sha256": "x", "calls": ["t"]})
    class Gt:
        def check(self, stage, key, n): raise KINDS[kind]("A")  # noqa: E704
    rec = P.stage_a("P1", {"text": "t"}, runner=None, gate=Gt(), cost=None, check=None, normalise=None,
                    W=1, W_source="w", S=1, model="m", clock=lambda: 0)
    assert rec["halted"] == {"stage": "A", "reason": "injected halt"}, rec


class Ctx:
    def __init__(self): self.halt, self.paper, self.paper_halt = None, None, None  # noqa: E702,E704


def loop(tmp_path, exc):
    called = []
    def per(pid, od):
        called.append(pid); raise exc  # noqa: E702
    out = LOOP.run_loop(["P1", "P2"], run_dir=tmp_path / "r", ctx=Ctx(), per_paper=per, report=lambda p, o: "sha", meta={})
    assert called == ["P1", "P2"], called  # PH1: P2 is called too
    return out


def loop_with(tmp_path, exc, called_expected):
    called = []
    def per(pid, od):
        called.append(pid); raise exc  # noqa: E702
    out = LOOP.run_loop(["P1", "P2"], run_dir=tmp_path / "r", ctx=Ctx(), per_paper=per, report=lambda p, o: "sha", meta={})
    assert called == called_expected, called
    return out


def effect(tmp_path, out, stage):
    assert out["papers"][0]["halted"] == {"stage": stage, "reason": "injected halt"}, out
    assert out["run_halt"] is None and out["papers"][1]["halted"] == out["papers"][0]["halted"], out  # PH1: no run halt
    assert json.loads((tmp_path / "r" / "run.json").read_text())["run_halt"] is None
    assert json.loads((tmp_path / "r" / "P1" / "manifest.json").read_text())["sealed_by"] == "run_loop"
    assert [json.loads(s)["paper"] for s in (tmp_path / "r" / "sealed.jsonl").read_text().splitlines()] == ["P1", "P2"]


@pytest.mark.parametrize("stage", ["A", "C"])
@pytest.mark.parametrize("kind", sorted(KINDS))
def test_boundary_seals_halt_from_each_copy(tmp_path, kind, stage):
    effect(tmp_path, loop(tmp_path, KINDS[kind](stage)), stage)


def test_boundary_outside_stage_a(tmp_path):
    """A PC.Halt raised by a stub per_paper outside stage A: sealed as halted, the run goes on (PH1)."""
    effect(tmp_path, loop(tmp_path, P.PC.Halt("B", "injected halt", key="k")), "B")


def test_boundary_does_not_catch_a_crash(tmp_path):
    with pytest.raises(ZeroDivisionError):
        loop(tmp_path, ZeroDivisionError("a real crash"))
    assert not (tmp_path / "r" / "run.json").exists()
