#!/usr/bin/env python3
"""Round 1.2a line L3 seat 3b, G4 (packet #33; spec L3 rev2 items 9-10): cost and stop log,
determinism.

BUILD ONLY: no model call. CostLog is the hooks object r1.2a_l3_flow.run_paper calls around
every (strictly sequential) grader call:
  * Item 9: after each call one plain JSONL record: paper, key, grader, model, step, the call's
    sha256, the four usage fields, the weighted figure (input + cache_creation + output + 0.1 x
    cache_read, kept exactly as weighted_x10 and shown as weighted), wall time and exit code.
    Before each call the per-paper stop gate (`stop`, an argument, in weighted tokens, about 2x
    the per-paper line) halts the paper once its spend reaches the stop; it never tops up. The
    spend is re-read from an existing log, so a resume under the same stop halts again. Halted
    claims keep census records marked incomplete; a resume re-uses seals and never re-calls a
    sealed key (r1.2a_l3_flow).
  * Item 10: canonical() gives the output's bytes and sha256; two runs on the same inputs and
    the same fake outputs give byte-identical bytes. write_output records the sha beside it.
"""
import hashlib
import json
import time
from pathlib import Path

USAGE = ("input_tokens", "cache_creation_input_tokens", "output_tokens", "cache_read_input_tokens")


class Refusal(Exception):
    pass


class Halt(Exception):
    is_halt = True


class CostLog:
    def __init__(self, path, stop, clock=None):
        if not stop or stop <= 0:
            raise Refusal("the per-paper stop (weighted tokens) is a required argument")
        self.path, self.stop = Path(path), stop
        self.clock_fn = clock or time.monotonic
        self.spent, self.halted = {}, set()
        if self.path.exists():
            for s in self.path.read_text(encoding="utf-8").splitlines():
                r = json.loads(s)
                self.spent[r["paper"]] = self.spent.get(r["paper"], 0) + r["weighted_x10"]

    def clock(self):
        return self.clock_fn()

    def before(self, paper_id, key, projected_x10=0):
        """The stop gate, before every call: halt, never top up. r61 G4: an S4 call brings its
        projection (cold or cached); it halts when spend + projection would pass the stop."""
        spent = self.spent.get(paper_id, 0)
        if spent >= 10 * self.stop or (projected_x10 and spent + projected_x10 > 10 * self.stop):  # L53-anchor
            self.halted.add(paper_id)  # L59-anchor
            raise Halt(f"paper {paper_id}: weighted spend {spent / 10} >= stop {self.stop} before {key}")

    def after(self, paper_id, rec):
        u = {k: int(rec["usage"].get(k, 0)) for k in USAGE}
        w10 = 10 * (u["input_tokens"] + u["cache_creation_input_tokens"] + u["output_tokens"]) + u["cache_read_input_tokens"]  # L51-anchor
        line = {"paper": paper_id, "key": rec["key"], "grader": rec["grader"], "model": rec["model"],
                "step": rec["step"], "call_sha256": rec["call_sha256"], "usage": u,
                "weighted_x10": w10, "weighted": w10 / 10, "wall": round(rec["wall"], 6)}
        line["rc"] = rec["rc"]  # L52-anchor
        if "system_file_sha256" in rec:
            line["system_file_sha256"] = rec["system_file_sha256"]
        self.spent[paper_id] = self.spent.get(paper_id, 0) + w10
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, sort_keys=True) + "\n")


def canonical(result):
    """The output's deterministic bytes and their sha256."""
    body = result  # L58-anchor
    b = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    return b, hashlib.sha256(b).hexdigest()


def write_output(result, path):
    b, sha = canonical(result)
    p = Path(path)
    p.write_bytes(b)
    Path(str(p) + ".sha256").write_text(f"{sha}  {p.name}\n", encoding="utf-8")
    return sha
