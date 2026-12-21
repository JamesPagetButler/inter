#!/usr/bin/env python3
"""Round 1.2a line L5 seat 1 (packet #46; spec L5 rev3 items 1, 2, 3, 6, 7, 11): the pilot driver's
stages A (extraction) and B (ladder records) and run_probe.

BUILD ONLY: no model call, no network. The runners are INJECTED:
  runners = {"extract": f, "opus": f, "gemini": f}, each f(text_bytes) -> (rc, out_bytes, usage).
Seat 2 writes the real ones; fake_pilot.py has the fakes.
  * Item 1: strictly sequential, never a retry. A failed call (rc != 0) is logged with its exit code
    and the stage halts; a call whose usage cannot be read halts the stage (a stop, not a zero).
    The projection gate (r1.2a_pilot_gate.Gate) runs BEFORE every call.
  * Item 2: a paper at most S tokens is one call; over S the chunker's parts (r1.2a_chunk.plan),
    one call each, then r1.2a_chunk.merge. Each part's output is checked by `check` against THAT
    part's text; make_check wraps r1.2a_x1_extract.check_output with the pinned blobs.
  * Item 3: ladder_s1_s2 per claim, S3 where defined (r1.2a_s3.s3_build), S4 the whole text for
    every claim, strata per claim; the record count must equal the extraction count.
  * Item 6: extraction.json, ladder.json, cost.jsonl (r1.2a_l3_log.CostLog, the L3 hook interface:
    after(paper, rec)), manifest.json; canonical bytes, byte-identical on the same inputs.
  * Item 7: audit-preselection.json (r1.2a_l4_audit.write_preselection) is written BEFORE grading
    and grading refuses without it. Stage C itself is seat 2's.
  * Item 11: purpose ("probe" | "pilot") is required and recorded in the manifest.
"""
import importlib.util
import json
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CK = _load("r1.2a_chunk.py", "r1_2a_chunk_pl")
X = CK.X
L = _load("r1.2a_ladder.py", "r1_2a_ladder_pl")
S3 = _load("r1.2a_s3.py", "r1_2a_s3_pl")
A = _load("r1.2a_l4_audit.py", "r1_2a_l4_audit_pl")
LOG = _load("r1.2a_l3_log.py", "r1_2a_l3_log_pl")
G = _load("r1.2a_pilot_gate.py", "r1_2a_pilot_gate_pl")
PC = _load("r1.2a_pilot_cost.py", "r1_2a_pilot_cost_pl")
FLOW = _load("r1.2a_l3_flow.py", "r1_2a_l3_flow_pl")

PROVIDERS = {"extractor": "claude", "opus": "claude", "gemini": "gemini"}
GRADING_REQUIRED = ("graders", "rid", "max_step", "gemini_token_ceiling", "gemini_price_per_mtok_in",
                    "gemini_price_per_mtok_out", "gemini_max_output", "sampling", "thinking_budget")
STAGE_C_MSG = "stage C needs the grading arguments: " + ", ".join(GRADING_REQUIRED)


def make_check(rubric_first_line, validator, registry, normalise):
    """The real per-part check: r1.2a_x1_extract.check_output with the pinned blobs."""
    def check(result_text, part_text):
        return X.check_output(result_text, part_text, rubric_first_line, validator, registry, normalise)
    return check


def _call(runner, text, clock):
    t0 = clock()
    rc, out, usage = runner(text.encode("utf-8"))
    return rc, out, usage, clock() - t0


_XP = []


def _xproj(n, chars, reserve):
    """r95 F1 (cartan 2127): stage A's stop gate uses the SAME extraction projection as the plan total and
    the run-ceiling gate (r1.2a_pilot_run.extract_projected, loaded once on first use). Grading stays flat."""
    if not _XP: _XP.append(_load("r1.2a_pilot_run.py", "r1_2a_pilot_run_xp"))
    return _XP[0].extract_projected(n, chars, reserve)


def stage_a(pid, bm, *, runner, gate, cost, check, normalise, W, W_source, S, model, clock):
    text = bm["text"]
    pl = CK.plan(bm, W, W_source, S)
    parts, calls = pl["log"]["parts"], pl["calls"]
    rec = {"paper": pid, "plan_log_sha256": pl["log_sha256"], "chunked": pl["log"]["chunked"],
           "k": len(parts), "S": S, "parts": [], "claims": None, "merge": None, "halted": None}
    claim_lists = []
    try:
        for i, (p, call) in enumerate(zip(parts, calls), 1):  # P4-anchor
            key = f"A/part-{i}"
            gate.xproj = _xproj(len(call), p["end"] - p["start"], getattr(gate, "reserve", 30000))  # SG95-anchor
            gate.check("A", key, len(call))  # r96 (director): routed by gate.xproj, check keeps 3 args
            rc, out, usage, wall = _call(runner, call, clock)
            prec = {"i": i, "call_sha256": CK.sha256(call), "rc": rc, "usage_read": usage is not None,
                    "checks": None, "n_claims": None}
            rec["parts"].append(prec)
            sr = (getattr(runner, "last", None) or {}).get("stop_reason")
            crec = {"key": key, "stage": "extract", "grader": "extractor", "model": model, "step": "extract",
                    "call_sha256": prec["call_sha256"], "usage": usage, "wall": wall, "rc": rc, "stop_reason": sr,
                    "num_turns": (getattr(runner, "last", None) or {}).get("num_turns"),  # N3-anchor
                    "err_tail": (getattr(runner, "last", None) or {}).get("err_tail")}
            cost.write(pid, crec)  # P10-anchor
            lh = (getattr(runner, "last", None) or {}).get("halt")  # r82: inner continuation or a failed child
            if lh: raise G.StageHalt("A", f"{key}: {lh}", key=key)
            if sr == "max_tokens": raise G.StageHalt("A", f"{key}: stop_reason max_tokens: a result, never repaired, never continued", key=key)  # U5-anchor
            if usage is None: raise G.StageHalt("A", f"{key}: usage unreadable, logged usage null (a stop, not a zero)", key=key)  # P1-anchor
            if rc != 0: raise G.StageHalt("A", f"{key}: exit {rc}, never retried", key=key, rc=rc)  # P2-anchor
            part_text = text[p["start"]:p["end"]]
            checks, lines = check(out.decode("utf-8"), part_text)  # P3-anchor # P9-anchor
            claims = [json.loads(s) for s in lines]
            prec["checks"], prec["n_claims"] = checks, len(claims)
            if isinstance(checks, dict) and checks.get("rubric_echo_ok", True) is not True: raise G.StageHalt("A", f"{key}: rubric_echo_ok false: the extractor did not echo the pinned rubric id; halted before any grading call (r82)", key=key)  # B7-anchor
            claim_lists.append(claims)
    except Exception as h:  # r85 (cartan 2039): duck-typed; G.StageHalt here may be another module copy
        if not getattr(h, "is_halt", False): raise  # SA1-anchor
        rec["halted"] = {"stage": "A", "reason": getattr(h, "reason", str(h))}
        return rec
    if rec["chunked"]:
        m = CK.merge(text, parts, claim_lists, normalise)
        claims = m["claims"]
        for c in claims:
            p = parts[c["part"] - 1]
            c["part_span"] = [p["start"], p["end"]]
        rec["merge"] = {"counts": m["counts"], "seam_recall": m["seam_recall"],
                        "confirmations": len(m["confirmations"]),
                        "seam_disagreements": len(m["seam_disagreements"])}
    else:
        claims = [dict(c, orig_n=c.get("n"), n=j) for j, c in enumerate(claim_lists[0], 1)]
    rec["claims"] = claims
    return rec


def stage_b(pid, bm, claims, normalise):
    paper = L.Paper(bm, normalise)
    n = len(paper.text)
    recs = []
    for c in claims:  # P5-anchor
        span = c.get("part_span")
        r = L.ladder_s1_s2(paper, {"id": c["n"], "quote": c.get("quote") or "",
                                   "part_span": tuple(span) if span else None})
        S3.s3_build(paper, r, c.get("locator") or "")
        r["s4"] = [[0, n]]
        recs.append(r)
    if len(recs) != len(claims): raise G.PilotRefusal(f"paper {pid}: census {len(recs)} ladder records != {len(claims)} extracted claims")  # P6-anchor
    strata = []
    for r in recs:
        st = {"id": r["id"], "stratum": r["stratum"], "span_check": r["span_check"], "reason": r.get("reason"), "s3_stratum": r.get("s3_stratum")}  # P7-anchor
        strata.append(st)
    counts = sorted([list(k) + [v] for k, v in L.stratum_counts(recs).items()])
    return {"paper": pid, "records": recs, "strata": strata,
            "census": {"n_claims": len(claims), "n_records": len(recs), "stratum_counts": counts}}


def stage_c_l3(ctx, grading):
    """Item D (packet #48): L3's run_paper to grading["max_step"] with the two runners behind the
    Claude projection gate (seat 1) and the Gemini ceiling gate (item 10); every call logged by
    the PilotCost hooks (item 9). Grader texts carry no part_span (cartan 1665 ii)."""
    missing = [k for k in GRADING_REQUIRED if grading.get(k) is None]
    if missing:
        raise G.PilotRefusal(f"{STAGE_C_MSG} (missing: {', '.join(missing)})")
    runners, cost, gate, pid = ctx["runners"], ctx["cost"], ctx["gate"], ctx["paper_id"]
    gg = PC.GeminiGate(cost, grading["gemini_token_ceiling"], grading["gemini_price_per_mtok_in"],
                       grading["gemini_price_per_mtok_out"], grading["gemini_max_output"],
                       grading.get("gemini_rate", G.RATE_DEFAULT), getattr(runners["gemini"], "count_tokens", None))
    seq = []

    def run(g, text):
        key = f"C/{g['name']}/{len(seq) + 1}"
        seq.append(key)
        if g["name"] == "gemini":
            gg.check(key, text)
        else:
            try:
                gate.check("C", key, len(text))
            except G.StageHalt as h:
                raise PC.Halt("C", h.reason, key=key)
        got = runners[g["name"]](text)
        run.stop_reason = (getattr(runners[g["name"]], "last", None) or {}).get("stop_reason")
        run.num_turns = (getattr(runners[g["name"]], "last", None) or {}).get("num_turns")  # N4-anchor
        return got

    claims = [{k: v for k, v in c.items() if k != "part_span"} for c in ctx["extraction"]["claims"]]
    # seat 4 (cartan 1682): L3 grades s3-none / s3-oversize at S1/S2 itself; records as stage B made them.
    recs = ctx["ladder"]["records"]
    res = FLOW.run_paper(pid, L.Paper(ctx["paper"], ctx["normalise"]), claims, recs,
                         grading["graders"], run, FLOW.State(), grading["rid"], ctx["normalise"], cost,
                         max_step=grading["max_step"], check_call=grading.get("check_call"), s4=grading.get("s4"))
    sha = LOG.write_output(res, ctx["out_dir"] / "l3-result.json")
    summary = {"max_step": grading["max_step"], "check_call": grading.get("check_call"),
               "graders": [{"name": g["name"], "model": g["model"]} for g in grading["graders"]],
               "sampling": grading["sampling"], "thinking_budget": grading["thinking_budget"],
               "gemini": gg.summary(), "halted": res["halted"],
               "stage_not_run": res.get("stage_not_run"), "l3_result_sha256": sha}
    return summary


def run_probe(paper_id, paper, *, out_dir, runners, stop, purpose, normalise, check, W, W_source,
              head, inputs_sha256, seed, S=CK.S_DEFAULT, rate=G.RATE_DEFAULT, reserve=X.OUTPUT_RESERVE,
              model=X.DEFAULT_MODEL, stages=("A", "B", "C"), stage_c=None, cost=None, clock=None,
              grading=None):
    """One paper, strictly sequential: A, B, then (seat 2) C. `paper` is the block map {text, elems}."""
    purpose = G.check_purpose(purpose)
    if set(runners) != {"extract", "opus", "gemini"}:
        raise G.PilotRefusal("runners must be exactly {extract, opus, gemini}")
    if not head:
        raise G.PilotRefusal("the git HEAD is a required argument")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    clock = clock or time.monotonic
    cost = cost or PC.PilotCost(out / "cost.jsonl", stop, PROVIDERS, clock)
    gate = G.Gate(cost, paper_id, stop, rate, reserve)
    run, halted, lad, outs, cres = [], None, None, {}, None
    ext = stage_a(paper_id, paper, runner=runners["extract"], gate=gate, cost=cost, check=check,
                  normalise=normalise, W=W, W_source=W_source, S=S, model=model, clock=clock)
    outs["extraction.json"] = G.write_canonical(out / "extraction.json", ext)
    run.append("A")
    halted = ext["halted"]
    if halted is None and "B" in stages:
        lad = stage_b(paper_id, paper, ext["claims"], normalise)
        outs["ladder.json"] = G.write_canonical(out / "ladder.json", lad)
        run.append("B")
    if halted is None and "C" in stages:
        census = [{"paper": paper_id, "n": c["n"]} for c in ext["claims"]]
        pre = out / "audit-preselection.json"
        A.write_preselection(pre, seed, census, [out / "l3-result.json"])  # P8-anchor
        outs["audit-preselection.json"] = G.require_preselection(pre)
        if stage_c is None:
            if grading is None:
                raise G.PilotRefusal(STAGE_C_MSG)
            stage_c = lambda ctx: stage_c_l3(ctx, grading)  # noqa: E731
        cres = stage_c({"paper_id": paper_id, "paper": paper, "extraction": ext, "ladder": lad,
                        "runners": runners, "cost": cost, "gate": gate, "out_dir": out, "normalise": normalise,
                        "preselection_sha256": outs["audit-preselection.json"]})
        run.append("C")
        if cres:
            outs["l3-result.json"] = cres["l3_result_sha256"]
            if cres["halted"]:
                halted = {"stage": "C", "reason": "L3 halted (see l3-result.json log)"}
    cpath = out / "cost.jsonl"
    if cpath.exists():
        outs["cost.jsonl"] = G.sha256(cpath.read_bytes())
    cres = cres if "C" in run else None
    _, result_sha = G.canonical({"extraction": ext, "ladder": lad, **({"l3_sha256": cres["l3_result_sha256"]} if cres else {})})
    ins = dict(inputs_sha256, paper_text=G.sha256(paper["text"]))
    man = G.manifest(paper_id=paper_id, purpose=purpose, head=head, stop=stop, rate=rate, reserve=reserve,
                     S=S, W=W, W_source=W_source, model=model, inputs_sha256=ins, stages=stages,
                     stages_run=run, halted=halted, gate_checks=gate.checks, outputs_sha256=outs,
                     result_sha256=result_sha)
    if cres:
        man["grading"] = {k: v for k, v in cres.items() if k != "l3_result_sha256"}
    G.write_canonical(out / "manifest.json", man)
    return man
