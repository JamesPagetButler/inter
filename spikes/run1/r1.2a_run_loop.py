#!/usr/bin/env python3
"""Round 1.2a packet #75 (R73 G3, Commit 2): THE RUN LOOP of the real-run entry r1.2a_pilot_run.py.
  * Papers in LIST ORDER (the first paper runs first); each paper is the library's run_probe (stage A,
    stage B, the L3 ladder through --max-step, S4 on the file route grouped by paper) with every runner,
    S4's inner runners included, wrapped in Wrap; one PilotCost is shared by the whole run.
  * Wrap: before EVERY Claude call ceiling_gate(run-wide spent, projection, ceiling); before every
    Gemini call the dollar cap (the token ceiling is GeminiGate's, on the shared cost). The per-paper
    Claude stop stays the library's Gate. A max_tokens stop on ANY call sets the run halt: no later
    call of any stage goes out. Every call writes one calls.jsonl row: stop_reason, S4 cache reads and
    created, the wall-clock gap from the previous call of the same paper and grader (cartan 1879).
  * A paper is SEALED (sealed.jsonl) once it has run, halted or not; a sealed paper is never re-called
    on resume. A halt is a result: run.json records it and the run stops.
BUILD ONLY: the tests use fakes; no model call, no network."""
import json
from fractions import Fraction
from pathlib import Path


class Ctx:
    """Run-wide state shared by every Wrap."""
    def __init__(self, *, cost, gate, projected, ceiling, gemini_cap, price_in, price_out, gemini_rate,
                 gemini_max_output, calls_path, clock, halt_cls, projected_a=None):
        self.cost, self.gate, self.projected, self.ceiling = cost, gate, projected, ceiling
        self.projected_a = projected_a  # r93: an extraction call's projection (n, text chars); None = projected(n)
        self.gemini_cap, self.price_in, self.price_out = str(gemini_cap), str(price_in), str(price_out)
        self.gemini_rate, self.gemini_max_output = str(gemini_rate), int(gemini_max_output)
        self.calls_path, self.clock, self.halt_cls = Path(calls_path), clock, halt_cls
        self.paper, self.halt, self.prev, self.n = None, None, {}, 0
        self.paper_halt = None  # PH2: a halt that ends THIS paper only; self.halt is the RUN-wide halt

    def stop(self, stage, reason, key, run_wide=False):
        if run_wide: self.halt = self.halt or reason  # PH2-anchor
        else: self.paper_halt = self.paper_halt or reason
        raise self.halt_cls(stage, reason, key=key)


class Wrap:
    def __init__(self, name, provider, inner, ctx, stage, sys_chars=0, s4=False):
        """r76 F1 (cartan 1918): sys_chars = the system text the inner runner sends (counted in every
        projection); s4 = a Claude S4 file-route runner, projected ONLY by L3's _s4_projection, which
        L3 hands over as pending_x10 just before the call (cold or warm, S4_UNCACHED_PER_CALL in)."""
        self.inner, self.name, self.provider, self.ctx, self.stage = inner, name, provider, ctx, stage
        self.sys_chars, self.s4, self.pending_x10 = int(sys_chars), bool(s4), None
        self.last = {"stop_reason": None}

    def __getattr__(self, k):  # meta, count_tokens: the inner runner's
        return getattr(self.__dict__["inner"], k)

    @property
    def count_tokens(self):  # r89 (cartan 2067): present only when the inner runner has one
        f = getattr(self.inner, "count_tokens")  # AttributeError -> getattr(w, "count_tokens", None) is None

        def guarded(*a, **k):  # after a run halt nothing reaches an external API, count_tokens included
            c = self.ctx
            if c.halt or c.paper_halt: c.stop(self.stage, f"halted ({c.halt or c.paper_halt}); {c.paper}/{self.name} count_tokens not called", f"{c.paper}/{self.name}/{c.n + 1}", run_wide=bool(c.halt))  # CT1-anchor
            return f(*a, **k)
        return guarded

    def __call__(self, text):
        c = self.ctx
        t = text.decode("utf-8") if isinstance(text, bytes) else text
        key = f"{c.paper}/{self.name}/{c.n + 1}"
        if c.halt: c.stop(self.stage, f"run halted ({c.halt}); {key} not called", key, run_wide=True)
        if c.paper_halt: c.stop(self.stage, f"paper halted ({c.paper_halt}); {key} not called", key)  # PH3-anchor
        pend, self.pending_x10 = self.pending_x10, None
        if self.provider == "claude":
            if self.s4 and pend is None: c.stop(self.stage, f"S4 call {key} without L3's projection: refused", key)
            n = len(t) + self.sys_chars  # W1-anchor
            ea = c.projected_a if self.stage == "A" else None  # r93 (cartan 2111): extraction calls only
            spent, proj = sum(c.cost.spent.values()), pend if self.s4 else 10 * (ea(n, len(t)) if ea else c.projected(n))
            if not c.gate(spent, proj, c.ceiling): c.stop(self.stage, f"run ceiling: spent_x10 {spent} + projected_x10 {proj} > 10 x {c.ceiling} before {key}", key, run_wide=True)  # V1-anchor
        else:
            g = len(t) + self.sys_chars  # W2-anchor
            proj = int(Fraction(c.gemini_rate) * g) + c.gemini_max_output
            usd = (c.cost.gemini_in * Fraction(c.price_in) + (c.cost.gemini_out + proj) * Fraction(c.price_out)) / 10 ** 6
            if usd > Fraction(c.gemini_cap): c.stop(self.stage, f"gemini dollar cap: {float(usd):.4f} > {c.gemini_cap} before {key}", key, run_wide=True)  # PH4-anchor
        prev, t0 = c.prev.get((c.paper, self.name)), c.clock()
        got = self.inner(text)
        c.prev[(c.paper, self.name)], c.n = c.clock(), c.n + 1
        self.last = dict(getattr(self.inner, "last", None) or {"stop_reason": None})
        sr, u = self.last.get("stop_reason"), (got[2] if len(got) > 2 else None) or {}
        row = {"paper": c.paper, "grader": self.name, "provider": self.provider, "n": c.n, "stop_reason": sr,
               "cache_read": u.get("cache_read_input_tokens"), "cache_created": u.get("cache_creation_input_tokens"),
               "num_turns": self.last.get("num_turns")}  # N1-anchor (contextus#51)
        row["gap_s"] = None if prev is None else round(t0 - prev, 6)  # V3-anchor
        row["system_route"] = (getattr(self.inner, "meta", None) or {}).get("system_route")  # Y9-anchor
        row["err_tail"] = self.last.get("err_tail")  # B13-anchor
        with c.calls_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, sort_keys=True) + "\n")
        if sr == "max_tokens": c.paper_halt = c.paper_halt or f"{key}: stop_reason max_tokens (a result, never repaired)"  # V5-anchor
        if self.last.get("halt"): c.paper_halt = c.paper_halt or f"{key}: {self.last['halt']}"  # r82
        return got


def wrap_all(runners, ctx, providers, sys_chars=None):
    return {n: Wrap(n, providers[{"extract": "extractor"}.get(n, n)], r, ctx, "A" if n == "extract" else "C",
                    sys_chars=(sys_chars or {}).get(n, 0))
            for n, r in runners.items()}


def sealed(path):
    p = Path(path)
    return {json.loads(s)["paper"] for s in p.read_text(encoding="utf-8").splitlines() if s.strip()} if p.exists() else set()


def run_loop(ids, *, run_dir, ctx, per_paper, report, meta):
    """per_paper(pid, out_dir) -> the paper's manifest; report(pid, out_dir) -> the report's sha256."""
    rd = Path(run_dir)
    rd.mkdir(parents=True, exist_ok=True)
    sp, rows = rd / "sealed.jsonl", []
    done = sealed(sp)  # Y4-anchor
    for pid in ids:
        if pid in done:  # V2-anchor
            rows.append({"paper": pid, "sealed_before": True})
            continue
        if ctx.halt:
            rows.append({"paper": pid, "not_run": ctx.halt})
            continue
        ctx.paper, ctx.paper_halt = pid, None  # PH5-anchor: a paper halt never carries into the next paper
        try:
            man = per_paper(pid, rd / pid)
        except Exception as e:  # r85 (cartan 2042): THE one place any halt becomes a paper-plus-run halt
            if not getattr(e, "is_halt", False): raise  # a real crash stays a crash  # HB1-anchor
            man = {"paper": pid, "halted": {"stage": getattr(e, "stage", "?"), "reason": getattr(e, "reason", str(e))}, "sealed_by": "run_loop"}
            (rd / pid).mkdir(parents=True, exist_ok=True)
            (rd / pid / "manifest.json").write_text(json.dumps(man, sort_keys=True, indent=1) + "\n", encoding="utf-8")
        if ctx.paper_halt and not man.get("halted"):  # PH8-anchor (cartan 2330 F1): a V5 or r82 halt on the LAST call is a seal too
            man = dict(man, halted={"stage": "post-call", "reason": ctx.paper_halt}, sealed_by="run_loop")
            (rd / pid).mkdir(parents=True, exist_ok=True)
            (rd / pid / "manifest.json").write_text(json.dumps(man, sort_keys=True, indent=1) + "\n", encoding="utf-8")
        with sp.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"paper": pid, "halted": man.get("halted")}, sort_keys=True) + "\n")
        rows.append({"paper": pid, "halted": man.get("halted"), "report_sha256": report(pid, rd / pid)})
        if ctx.paper_halt: rows[-1]["paper_halt"] = ctx.paper_halt  # PH7-anchor: the halt reason text rides on the paper's row
        # PH1 (beekeeper 2026-12-21, cartan 2311): a paper halt SEALS that paper (halt recorded, rows kept, never repaired) and the run
        # goes on; only the run ceiling, the Gemini dollar cap and the Gemini token ceiling stop the papers after it.
        # the old rule (any paper halt stops the run) sat on the next line and is gone
        pass  # PH1-anchor
        rw = getattr(getattr(ctx, "cost", None), "run_wide_halt", None)
        if rw and not ctx.halt:  # PH6-anchor: typed (cartan 2330): the Gemini token ceiling is set on the shared cost by GeminiGate
            ctx.halt = f"paper {pid}: {rw}"
    out = dict(meta, papers=rows, run_halt=ctx.halt)
    (rd / "run.json").write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return out
