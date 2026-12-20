#!/usr/bin/env python3
"""Round 1.2a line L5 seat 1 (packet #46; spec L5 rev3 items 1, 6, 7, 11): the projection stop gate,
the purpose rule, the preselection guard and the run manifest.

BUILD ONLY: no model call, no network.
  * Item 1 (cartan seq 1655): BEFORE each call the gate checks spent + projected(this call) <= stop
    and never tops up. projected = 12,028 + ceil(chars x rate) + the output reserve; rate is an
    argument (default the pre-reg's 0.454 tokens per character), kept exact as a decimal string.
    The spent figure is read from the cost log (r1.2a_l3_log.CostLog, exact as weighted_x10).
  * Item 7: grading refuses unless audit-preselection.json exists.
  * Item 11: purpose is "probe" or "pilot", required, never defaulted.
  * Item 6: canonical bytes (sorted keys, fixed separators, no timestamp) and their sha256.
"""
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

FIXED = 12028
RATE_DEFAULT = "0.454"
PURPOSES = ("probe", "pilot")


class PilotRefusal(Exception):
    pass


class StageHalt(Exception):
    is_halt = True  # r85 (cartan 2039): every module copy is caught by duck-typing  # IH1-anchor
    def __init__(self, stage, reason, **extra):
        super().__init__(f"stage {stage}: {reason}")
        self.stage, self.reason, self.extra = stage, reason, extra


def sha256(b):
    if isinstance(b, str):
        b = b.encode("utf-8")
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    b = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    return b, hashlib.sha256(b).hexdigest()


def write_canonical(path, obj):
    b, sha = canonical(obj)
    Path(path).write_bytes(b)
    return sha


def projected(chars, rate=RATE_DEFAULT, reserve=30000):
    """The next call's projected weighted tokens: 12,028 + ceil(chars x rate) + the output reserve."""
    return FIXED + math.ceil(Fraction(str(rate)) * int(chars)) + int(reserve)


def check_purpose(purpose):
    if purpose not in PURPOSES: raise PilotRefusal(f"purpose must be one of {PURPOSES} (required, never defaulted), got {purpose!r}")  # G3-anchor
    return purpose


def require_preselection(path):
    """Item 7: the grading stage refuses without the committed audit preselection."""
    if not Path(path).exists(): raise PilotRefusal(f"grading refuses: {Path(path).name} is missing (the preselection precedes grading)")  # G4-anchor
    return sha256(Path(path).read_bytes())


class Gate:
    """The per-paper projection stop gate. `cost` is a CostLog (or anything with .spent[paper] in x10)."""

    def __init__(self, cost, paper_id, stop, rate=RATE_DEFAULT, reserve=30000):
        if not stop or stop <= 0:
            raise PilotRefusal("the per-paper stop (weighted tokens) is a required argument")
        self.cost, self.paper_id, self.stop = cost, paper_id, int(stop)
        self.rate, self.reserve = str(rate), int(reserve)
        self.prev = None
        self.checks = []
        self.xproj = None  # r96: stage A routes its extraction projection here; check() clears it

    def check(self, stage, key, chars):
        xp, self.xproj = getattr(self, "xproj", None), None  # CL96-anchor
        proj = projected(chars, self.rate, self.reserve)  # G2-anchor
        if xp is not None: proj = int(xp)  # r95 F1 / r96: stage A routes the extraction projection via gate.xproj
        self.prev = proj
        spent10 = self.cost.spent.get(self.paper_id, 0)
        self.checks.append({"key": key, "spent_x10": spent10, "projected": proj, "stop": self.stop})
        if spent10 + 10 * proj > 10 * self.stop: raise StageHalt(stage, f"stop gate: spent {spent10 / 10} + projected {proj} > stop {self.stop} before {key}", key=key)  # G1-anchor
        return proj


def manifest(*, paper_id, purpose, head, stop, rate, reserve, S, W, W_source, model, inputs_sha256,
             stages, stages_run, halted, gate_checks, outputs_sha256, result_sha256):
    """The run manifest (item 6): every input's sha256, the git HEAD argument, the stop, the stages
    run, purpose and the result sha. No host path, no timestamp."""
    if not head:
        raise PilotRefusal("the git HEAD is a required argument")
    return {"paper": paper_id, "purpose": check_purpose(purpose), "head": head, "stop": stop,
            "rate": str(rate), "reserve": reserve, "S": S, "W": W, "W_source": W_source, "model": model,
            "inputs_sha256": dict(sorted(inputs_sha256.items())), "stages_requested": list(stages),
            "stages_run": list(stages_run), "halted": halted, "gate": gate_checks,
            "outputs_sha256": dict(sorted(outputs_sha256.items())), "result_sha256": result_sha256}
