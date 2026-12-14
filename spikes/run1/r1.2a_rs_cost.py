#!/usr/bin/env python3
"""Round 1.2a report statistics, part 2: the token section `cost` (packet #45). VALUES ONLY (R8):
no function returns a pass/fail, a bool verdict or an exit code.

Input: the cost log JSONL lines written by r1.2a_l3_log (fields used: weighted_x10, step, grader,
model, paper, rc, call_sha256, usage). Every weighted figure is sum(weighted_x10) / 10 exactly (the
logged integer, never recomputed from usage here). A call with rc != 0 is counted, never dropped.
The harness's one-time build cost is NOT computed here: deming's transcript tally is the only cost
of record, supplied as `build_cost_weighted` and copied through, labelled.

Choices recorded (the packet is silent): the stage of a step: extraction = a step starting
"extract"; S1/S2 grading = s1, s2; move-ups = s3, s4; tiebreak and audit = a step starting
"tiebreak" or "audit"; any other step is its own bucket "unmapped" (counted, never folded in).
Cache-read share = cache_read / (input + cache_creation + cache_read), over calls with usable Claude
usage only. Cold/warm (cartan seq 1669) by the OBSERVED cache read: cache_read_input_tokens > 0 is
warm, 0 is cold, never by position (the system message is shared across papers, so a paper's first
call can read cache); a call with no usable Claude usage (Gemini, or usage null) is counted apart as
`unclassified`. n for per_100_papers = the assembled
paper set (a paper with no call counts as 0); median and p90 (nearest rank) are over the same set.
"""
import importlib.util
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _load("r1.2a_rs_tables.py", "r1_2a_rs_tables_for_cost")
RSRefusal = T.RSRefusal
STAGES = ("extraction", "s1_s2_grading", "move_ups", "tiebreak_and_audit", "unmapped")
LABEL = "descriptive, not a forecast"
BUILD_LABEL = ("harness one-time build cost: deming's transcript tally, the only cost of record; "
               "copied through, not computed here")
CACHE_DEF = ("cache-read share = cache_read_input_tokens / (input_tokens + cache_creation_input_tokens"
             " + cache_read_input_tokens)")
COLD_DEF = ("by observed usage: cache_read_input_tokens > 0 = warm, == 0 = cold; a call with no usable "
            "Claude usage (Gemini, or usage null) = unclassified, counted apart")
WEIGHT_DEF = "weighted = sum(weighted_x10) / 10, the logged integer (r1.2a_l3_log), never recomputed"


def stage_of(step):
    if step.startswith("extract"):
        return "extraction"
    if step in ("s1", "s2"):
        return "s1_s2_grading"
    if step in ("s3", "s4"):
        return "move_ups"
    if step.startswith(("tiebreak", "audit")):
        return "tiebreak_and_audit"
    return "unmapped"


def read_cost_logs(paths):
    return [ln for p in sorted(map(str, paths)) for ln in T.read_cost_log(p)]


def _w10(ln):
    w = ln["weighted_x10"]  # RC1-anchor
    return w  # RC2-anchor


def _sum(lines):
    return sum(_w10(ln) for ln in lines) / 10


def _cache_read(ln):
    """The observed cache read of a call with usable Claude usage, else None (Gemini / usage null)."""
    u = ln.get("usage")
    cr = u.get("cache_read_input_tokens") if isinstance(u, dict) else None
    return cr if isinstance(cr, int) and not isinstance(cr, bool) else None


def _share(lines):
    u = [ln["usage"] for ln in lines if _cache_read(ln) is not None]
    rd = sum(x["cache_read_input_tokens"] for x in u)
    tot = sum(x["input_tokens"] + x["cache_creation_input_tokens"] + x["cache_read_input_tokens"] for x in u)
    return rd / tot if tot else None


def split(lines):
    """packet #52 item 0: the log by provider and usage (r1.2a_rs_tables.provider_of)."""
    out = {"claude": [], "gemini": [], "null": []}
    for ln in lines:
        out[T.provider_of(ln)].append(ln)
    return out


def gemini_block(lines):
    """Gemini usage summed apart, per step; units = prompt + thoughts + candidates. Never Claude weighted."""
    F = (("prompt", "prompt_token_count"), ("thoughts", "thoughts_token_count"),
         ("candidates", "candidates_token_count"), ("cached", "cached_content_token_count"))
    def blk(ls):
        b = {k: sum(int(ln["usage"].get(f) or 0) for ln in ls) for k, f in F}
        b["units"] = b["prompt"] + b["thoughts"] + b["candidates"]
        b["calls"] = len(ls)
        return b
    steps = {}
    for ln in lines:
        steps.setdefault(ln["step"], []).append(ln)
    return dict(blk(lines), by_step={s: blk(v) for s, v in sorted(steps.items())})


def _group(lines, key):
    g = {}
    for ln in lines:
        g.setdefault(key(ln), []).append(ln)
    return {k: {"calls": len(v), "nonzero_rc": sum(x["rc"] != 0 for x in v), "weighted": _sum(v)}
            for k, v in sorted(g.items())}


def _p90(vals):
    s = sorted(vals)
    return s[math.ceil(0.9 * len(s)) - 1] if s else None


def _per_paper(lines, ids):
    return [_sum([ln for ln in lines if ln["paper"] == p]) for p in ids]


def cost(lines, claims_carried, paper_ids, build_cost_weighted=None):
    lines = list(lines)  # RC3-anchor
    parts = split(lines)
    claude, gem = parts["claude"], gemini_block(parts["gemini"])
    total = _sum(claude)  # RC6-anchor
    ids = sorted(paper_ids)
    unknown = sorted({ln["paper"] for ln in lines} - set(ids))
    if unknown:
        raise RSRefusal(f"cost log papers not in the paper set: {unknown}")
    n = len(ids)  # RC4-anchor
    by_stage = {}
    for s in STAGES:
        sl = [ln for ln in claude if stage_of(ln["step"]) == s]
        pp = _per_paper(sl, ids)
        by_stage[s] = {"calls": len(sl), "nonzero_rc": sum(x["rc"] != 0 for x in sl), "weighted": _sum(sl),
                       "cache_read_share": _share(sl),
                       "per_100_papers": sum(pp) / n * 100 if n else None,
                       "per_paper_median": statistics.median(pp) if pp else None, "per_paper_p90": _p90(pp)}
    pp = _per_paper(claude, ids)
    cold, warm, uncl = [], [], []
    for ln in lines:
        cr = _cache_read(ln)
        if cr is None:
            uncl.append(ln)
            continue
        (warm if cr > 0 else cold).append(ln)  # RC5-anchor
    batched = {}
    for s in ("s1", "s2"):
        sl = [ln for ln in claude if ln["step"] == s]
        out_t = sum(ln["usage"]["output_tokens"] for ln in sl)
        grades = sum(claims_carried.get(ln["call_sha256"], 0) for ln in sl)
        batched[s] = {"calls": len(sl), "output_tokens": out_t, "grades_carried": grades,
                      "output_tokens_per_grade": out_t / grades if grades else None}
    return {
        "total_weighted": total, "calls": len(lines), "claude_calls": len(claude),
        "gemini": gem, "unreadable_calls": {"calls": len(parts["null"]),
                                            "steps": sorted({ln["step"] for ln in parts["null"]})},
        "nonzero_rc": sum(ln["rc"] != 0 for ln in lines),
        "by_step": _group(claude, lambda x: x["step"]), "by_grader": _group(claude, lambda x: x["grader"]),
        "by_paper": _group(claude, lambda x: x["paper"]), "by_model": _group(claude, lambda x: x["model"]),
        "per_claim_by_step": T.cost_per_claim(lines, claims_carried),
        "per_100_papers": {"value": sum(pp) / n * 100 if n else None, "n_papers": n, "label": LABEL,
                           "per_paper_median": statistics.median(pp) if pp else None,
                           "per_paper_p90": _p90(pp), "by_stage": by_stage},
        "named_outputs_r46": {
            "b_batched_s1_s2_output_tokens_per_grade": batched,
            "c_move_up_rate": "the report's `move_up` key (S1/S2 rows, per grader, per half, with/without)",
            "d_cache_read_share_cold_warm": {"cold": {"calls": len(cold), "cache_read_share": _share(cold)},
                                             "warm": {"calls": len(warm), "cache_read_share": _share(warm)},
                                             "unclassified": {"calls": len(uncl)},
                                             "definition": COLD_DEF},
            "forecast_unit": "per_100_papers.by_stage (cost per 100 papers by stage; cache_read_share its own column)"},
        "definitions": {"weighted": WEIGHT_DEF, "cache_read_share": CACHE_DEF},
        "build_cost_weighted": {"value": build_cost_weighted, "label": BUILD_LABEL},
    }
