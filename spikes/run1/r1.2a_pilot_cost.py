#!/usr/bin/env python3
"""Round 1.2a line L5 seat 2 (packet #48; spec L5 rev3 items 9 and 10): the dual-provider per-call
cost log and the Gemini ceiling.

BUILD ONLY: no model call.
  * Item 9 (deming seq 1653): PilotCost extends r1.2a_l3_log.CostLog (the L3 hooks interface:
    before/after/clock, .spent in weighted x10 for the Claude projection gate). One JSONL record
    per call for BOTH providers, written (and flushed) at once, so BEFORE the next call: paper,
    stage, step, grader, model, provider, key, call_sha256, rc, wall and the usage. Claude adds
    weighted_x10 = 10 x (input + cache_creation + output) + cache_read (weighted = that / 10).
    Gemini keeps usage_metadata as returned plus gemini_units = prompt + thoughts + candidates
    (round 1.1's unit rule: the cached count is a SUBSET of the prompt, never added), and is NEVER
    folded into weighted. A call whose usage cannot be read is logged with usage null, then the
    stage halts (after() raises UsageNull; stage A calls write() and halts itself).
  * Item 10 (deming 1653, cartan 1658): GeminiGate takes gemini_token_ceiling and the per-Mtok
    in/out prices as REQUIRED arguments. Before each Gemini call it stops if spent + projected
    > ceiling, where spent sums gemini_units over the log and projected = the API's count_tokens
    on the call text when the call path has one, else ceil(chars x rate), plus the maximum
    output (thoughts included). It never tops up. dollars() prices prompt at the input price and
    thoughts + candidates at the output price.
"""
import importlib.util
import json
import math
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


LOG = _load("r1.2a_l3_log.py", "r1_2a_l3_log_pc")
G = _load("r1.2a_pilot_gate.py", "r1_2a_pilot_gate_pc")
CLAUDE = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
PROVIDERS = ("claude", "gemini")


class Halt(G.StageHalt):
    """A stop the L3 flow treats as a halt (is_halt) and stage A treats as a StageHalt."""
    is_halt = True


class UsageNull(Halt):
    pass


def gemini_units(u):
    return int(u.get("prompt_token_count") or 0) + int(u.get("thoughts_token_count") or 0) + int(u.get("candidates_token_count") or 0)  # C7-anchor


class PilotCost(LOG.CostLog):
    def __init__(self, path, stop, providers, clock=None):
        if not stop or stop <= 0:
            raise LOG.Refusal("the per-paper stop (weighted tokens) is a required argument")
        if not providers or any(v not in PROVIDERS for v in providers.values()):
            raise LOG.Refusal(f"providers maps each grader name to one of {PROVIDERS}")
        self.path, self.stop, self.providers = Path(path), stop, dict(providers)
        self.clock_fn = clock or LOG.time.monotonic
        self.spent, self.halted, self.gemini_spent, self.n = {}, set(), 0, 0
        self.gemini_in, self.gemini_out = 0, 0
        self.run_wide_halt = None  # PH6: set by GeminiGate when the Gemini token ceiling stops; run_loop turns it into the run halt
        if self.path.exists():
            for s in self.path.read_text(encoding="utf-8").splitlines():
                self._count(json.loads(s))

    def _count(self, r):
        self.n += 1
        if r.get("weighted_x10") is not None:
            self.spent[r["paper"]] = self.spent.get(r["paper"], 0) + r["weighted_x10"]
        if r.get("gemini_units") is not None:
            self.gemini_spent += r["gemini_units"]
            self.gemini_in += int(r["usage"].get("prompt_token_count") or 0)
            self.gemini_out += r["gemini_units"] - int(r["usage"].get("prompt_token_count") or 0)

    def _emit(self, line):
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, sort_keys=True) + "\n")
            f.flush()
        self._count(line)

    def write(self, paper_id, rec):
        prov = self.providers.get(rec["grader"])
        if prov is None:
            raise LOG.Refusal(f"grader {rec['grader']!r} has no provider")
        u = rec.get("usage")
        line = {"paper": paper_id, "stage": rec.get("stage", "grade"), "step": rec["step"], "key": rec["key"],
                "grader": rec["grader"], "model": rec["model"], "provider": prov,
                "call_sha256": rec["call_sha256"], "rc": rec["rc"], "wall": round(rec["wall"], 6),
                "usage": None}
        if prov == "claude":
            line["stop_reason"] = rec.get("stop_reason")  # r73: every Claude row carries the envelope's stop_reason
            line["num_turns"] = rec.get("num_turns")  # N2-anchor (contextus#51): the envelope's turn count, None when absent
        if u is not None and prov == "claude":
            cu = {k: int(u[k]) for k in CLAUDE}
            w10 = 10 * (cu["input_tokens"] + cu["cache_creation_input_tokens"] + cu["output_tokens"]) + cu["cache_read_input_tokens"]  # C2-anchor # C3-anchor
            line.update(usage=cu, weighted_x10=w10, weighted=w10 / 10)
        elif u is not None:
            line["usage"] = dict(u)
            line["gemini_units"] = gemini_units(u)  # C4-anchor
        self._emit(line)  # C1-anchor # C6-anchor
        return line

    def after(self, paper_id, rec):
        line = self.write(paper_id, rec)
        if line["usage"] is None: raise UsageNull("C", f"{rec['key']}: usage unreadable, logged usage null (a stop, not a zero)", key=rec["key"])  # C5-anchor


class GeminiGate:
    def __init__(self, cost, gemini_token_ceiling, gemini_price_per_mtok_in, gemini_price_per_mtok_out,
                 max_output, rate=G.RATE_DEFAULT, count_tokens=None):
        for name, v in (("gemini_token_ceiling", gemini_token_ceiling), ("gemini_price_per_mtok_in", gemini_price_per_mtok_in),
                        ("gemini_price_per_mtok_out", gemini_price_per_mtok_out), ("max_output", max_output)):
            if v is None or Fraction(str(v)) <= 0: raise G.PilotRefusal(f"{name} is a required argument (> 0)")  # D4-anchor
        self.cost, self.ceiling = cost, int(gemini_token_ceiling)
        self.price_in, self.price_out = str(gemini_price_per_mtok_in), str(gemini_price_per_mtok_out)
        self.max_output, self.rate, self.count_tokens = int(max_output), str(rate), count_tokens
        self.checks = []

    def projected(self, text):
        n = self.count_tokens(text) if self.count_tokens else None
        src = "count_tokens" if n is not None else "chars_x_rate"
        if n is None:
            n = math.ceil(Fraction(self.rate) * len(text))
        return n + self.max_output, src  # D2-anchor

    def check(self, key, text):
        proj, src = self.projected(text)
        spent = self.cost.gemini_spent
        self.checks.append({"key": key, "spent": spent, "projected": proj, "source": src, "ceiling": self.ceiling})
        msg = f"gemini ceiling: spent {spent} + projected {proj} > {self.ceiling} before {key}"
        if spent + proj > self.ceiling: self.cost.run_wide_halt = getattr(self.cost, "run_wide_halt", None) or msg  # PH9-anchor
        if spent + proj > self.ceiling: raise Halt("C", msg, key=key)  # D1-anchor
        return proj

    def dollars(self, tokens_in, tokens_out):
        d = Fraction(int(tokens_in)) * Fraction(self.price_in) / 10 ** 6 + Fraction(int(tokens_out)) * Fraction(self.price_out) / 10 ** 6  # D3-anchor
        return str(round(d, 6))

    def summary(self):
        return {"gemini_token_ceiling": self.ceiling, "gemini_price_per_mtok_in": self.price_in,
                "gemini_price_per_mtok_out": self.price_out, "max_output": self.max_output, "rate": self.rate,
                "spent_units": self.cost.gemini_spent, "spent_usd": self.dollars(self.cost.gemini_in, self.cost.gemini_out),
                "ceiling_usd_at_out_price": self.dollars(0, self.ceiling), "checks": self.checks}
