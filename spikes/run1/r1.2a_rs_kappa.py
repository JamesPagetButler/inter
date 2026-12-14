#!/usr/bin/env python3
"""Round 1.2a report statistics, part 1: kappa and the paper-clustered interval (packet #44; spec L4
item 6). VALUES ONLY: no function here returns a pass/fail, a bool verdict or an exit code (R8).

The pinned statistics are LOADED, never re-implemented: round 1.1's spikes/run1/r1.1/analysis_r11.py
at commit PIN["commit"], whole-file sha256 PIN["sha256"] (refused otherwise). With `ast` the exact
source segments of NAMES are taken out and exec'd in a fresh namespace holding only the builtins
and numpy (`np`); the module itself is never imported (it has load-time side effects). This is the
pattern of r1.2a_quote_norm.load.

Decision recorded for cartan, NOT claimed as settled: the PRIMARY kappa is binary faithful-vs-not
(the round-1.1 definition, the pinned `kappa`). A six-category Cohen kappa over the v3 grades is
ALSO reported, labelled descriptive; it is this module's own function (`kappa6`).

Input contract (a "paper"): {"paper": id, "half": "in-sample" | "out-of-sample", "chunked": bool,
"result": the L3 run_paper result}. Grades come from the SEALED rows only,
result["rows"][step][grader]; never `final`, never the revised grades. Halves are reported apart and
never pooled; chunked papers (r51: a different extraction condition) get their own kappa and n.
"""
import ast
import builtins
import hashlib
import os
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PIN = {"commit": "7163c7f", "path": "spikes/run1/r1.1/analysis_r11.py",
       "sha256": "b86fe1db7e0067be747091e09493605391c53b4a02fee05e7f18d742fffaf06e"}
NAMES = ("SEED", "B", "DROP_CEILING_PCT", "INCONCLUSIVE", "kappa", "percentile_ci",
         "drops_exceed_ceiling", "cluster_bootstrap_kappa")
ALLOWED_FREE = ("np",)
GRADES = ("faithful", "wrong-relation", "wrong-direction", "wrong-modality", "wrong-locator", "not-in-paper")
HALVES = ("in-sample", "out-of-sample")
CONDITIONS = ("unchunked", "chunked")
BY_RULE = ("s4-direct", "s3-none", "s3-oversize")
PLACED_STEPS = ("s1", "s2")
MOVE_UP_STEPS = ("s3", "s4")


class RSRefusal(Exception):
    pass


# ---------------- the pinned statistics, loaded ----------------

def extract_segments(src):
    """{name: exact source segment} for NAMES, from the pinned source text."""
    segs = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.FunctionDef) and node.name in NAMES:
            segs[node.name] = ast.get_source_segment(src, node)
        elif (isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id in NAMES):
            segs[node.targets[0].id] = ast.get_source_segment(src, node)
    missing = [n for n in NAMES if n not in segs]
    if missing:
        raise RSRefusal(f"pinned segments missing: {missing}")
    return segs


def free_names(segs):
    """Names the segments load that none of them binds and that are not builtins."""
    loaded, bound = set(), set(NAMES)
    for seg in segs.values():
        for node in ast.walk(ast.parse(seg)):
            if isinstance(node, ast.Name):
                (loaded if isinstance(node.ctx, ast.Load) else bound).add(node.id)
            elif isinstance(node, ast.arg):
                bound.add(node.arg)
    return sorted(n for n in loaded - bound if not hasattr(builtins, n))


def load(src_bytes):
    """The pinned namespace {name: object} for NAMES, after the whole-file sha check."""
    got = hashlib.sha256(src_bytes).hexdigest()
    if got != PIN["sha256"]:  # RK6-anchor
        raise RSRefusal(f"pin analysis_r11.py sha256 mismatch: expected {PIN['sha256']}, got {got}")
    segs = extract_segments(src_bytes.decode("utf-8"))
    extra = [n for n in free_names(segs) if n not in ALLOWED_FREE]
    if extra:
        raise RSRefusal(f"pinned segments need other free names: {extra}")
    ns = {"__builtins__": builtins, "np": np}
    for name in NAMES:  # definition order: the constants before the functions that default to them
        exec(compile(segs[name], f"<pinned analysis_r11.py:{name}>", "exec"), ns)
    return {n: ns[n] for n in NAMES}


def pinned_source():
    """The pinned file's bytes from the git object store (L3_REPO names the repo; default: this tree)."""
    repo = os.environ.get("L3_REPO") or str(HERE.parents[1])
    r = subprocess.run(["git", "-C", repo, "show", f"{PIN['commit']}:{PIN['path']}"],
                       capture_output=True)
    if r.returncode != 0:
        raise RSRefusal(f"git show {PIN['commit']}:{PIN['path']} failed: {r.stderr.decode(errors='replace')}")
    return r.stdout


_PINNED = {}


def pinned():
    if "ns" not in _PINNED:
        _PINNED["ns"] = load(pinned_source())
    return _PINNED["ns"]


# ---------------- kappa ----------------

def _bin(pair):
    """faithful = 1, every other grade = 0 (the round-1.1 binary)."""
    return (int(pair[0] == "faithful"), int(pair[1] == "faithful"))


def kappa6(pairs):
    """Six-category Cohen kappa over the v3 grades: DESCRIPTIVE, not the pinned statistic."""
    n = len(pairs)
    if n == 0:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[g] * cb[g] for g in GRADES) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def kappa_block(pairs):
    """pairs: [(grade of grader A, grade of grader B)], SEALED v3 grades. Values only."""
    for a, b in pairs:
        if a not in GRADES or b not in GRADES:
            raise RSRefusal(f"grade outside the six: {(a, b)!r}")
    P = pinned()
    a = [_bin(p)[0] for p in pairs]
    b = [_bin(p)[1] for p in pairs]
    n = len(pairs)
    out = {"kappa_binary": P["kappa"](a, b),
           "raw_agreement_binary": (sum(x == y for x, y in zip(a, b)) / n) if n else None,
           "prevalence_faithful": ((sum(a) + sum(b)) / (2 * n)) if n else None,
           "kappa_6cat_descriptive": kappa6(pairs),  # RK7-anchor
           "raw_agreement_6cat": (sum(x == y for x, y in pairs) / n) if n else None}
    out["n"] = n  # RK5-anchor
    return out


def paper_interval(pairs_by_paper, B=None, seed=None):
    """The paper-clustered percentile interval (pinned cluster_bootstrap_kappa; default B and seed
    are the pinned constants) on the binary kappa, with the pinned drop rule shown beside it.
    Papers with no pairs at this step are not clusters. None when no paper has a pair."""
    P = pinned()
    B = P["B"] if B is None else B  # RK8-anchor
    seed = P["SEED"] if seed is None else seed
    pbp = {p: [_bin(x) for x in prs] for p, prs in sorted(pairs_by_paper.items()) if prs}  # RK2-anchor
    if not pbp: return None  # RK12-anchor
    r = P["cluster_bootstrap_kappa"](pbp, B=B, seed=seed)
    drop = P["INCONCLUSIVE"] if P["drops_exceed_ceiling"](r["undefined"], B) else None  # RK11-anchor
    return {"method": "paper-clustered percentile bootstrap (pinned analysis_r11.py)",
            "B": r["B"], "seed": r["seed"], "n_clusters": len(pbp), "undefined": r["undefined"],
            "ci95": r["ci95"], "drop_rule": drop}


# ---------------- populations ----------------

def sealed_grades(result, step):
    """{grader: {n: sealed grade}} at `step`, graded rows only. Never `final`, never revised."""
    out = {}
    for g in result["graders"]:
        rows = result["rows"].get(step, {}).get(g, [])
        out[g] = {r["n"]: r["grade"] for r in rows if r.get("status") == "graded"}  # RK4-anchor
    return out


def strata(result):
    return {r["n"]: r for r in result["census"]}


def split(papers):
    """{half: {condition: [papers]}}; an unknown half or a non-bool chunked flag is refused."""
    out = {h: {c: [] for c in CONDITIONS} for h in HALVES}
    for p in papers:
        if p.get("half") not in HALVES:
            raise RSRefusal(f"paper {p.get('paper')}: half {p.get('half')!r} not in {HALVES}")
        if not isinstance(p.get("chunked"), bool):
            raise RSRefusal(f"paper {p.get('paper')}: chunked flag missing")
        cond = "chunked" if p["chunked"] else "unchunked"  # RK9-anchor
        out[p["half"]][cond].append(p)  # RK1-anchor
    return out


def step_pairs(paper, step, keep):
    res = paper["result"]
    ga, gb = res["graders"]
    sg = sealed_grades(res, step)
    return [(sg[ga][n], sg[gb][n]) for n in sorted(set(sg[ga]) & set(sg[gb])) if keep(n)]


def _report(groups, step, keep_for, B, seed):
    rep = {}
    for h in HALVES:
        rep[h] = {}
        for c in CONDITIONS:
            by_paper = {p["paper"]: step_pairs(p, step, keep_for(p)) for p in groups[h][c]}
            pairs = [x for k in sorted(by_paper) for x in by_paper[k]]
            rep[h][c] = {"n_papers": len(groups[h][c]), **kappa_block(pairs),
                         "interval": paper_interval(by_paper, B, seed)}
    return rep


def by_step(papers, step, placed_only=True, B=None, seed=None):
    """Kappa at S1 or S2 over the PLACED ladder claims (census stratum present and not s4-direct)."""
    if step not in PLACED_STEPS:
        raise RSRefusal(f"by_step is for {PLACED_STEPS}, not {step!r}")

    def keep_for(p):
        st = strata(p["result"])
        return lambda n: (not placed_only) or st.get(n, {}).get("stratum") not in (None, "s4-direct")  # RK10-anchor

    return {"step": step, "grades": "SEALED",
            "population": "placed ladder claims" if placed_only else "all graded claims",
            "halves": _report(split(papers), step, keep_for, B, seed)}


def by_rule_counts(papers):
    """The by-rule strata as their own counts (never pooled into the move-up kappa)."""
    counts, reasons = {s: 0 for s in BY_RULE}, Counter()
    for p in papers:
        for r in p["result"]["census"]:
            if r["stratum"] in BY_RULE:
                counts[r["stratum"]] += 1
                if r["stratum"] == "s4-direct":
                    reasons[r.get("reason")] += 1
    return {"counts": counts, "s4_direct_reasons": dict(sorted(reasons.items()))}


def conditional_move_up(papers, step, B=None, seed=None):
    """Kappa at S3 or S4 conditional on move-up: the claims graded there whose stratum is not a
    by-rule stratum, n stated; the by-rule strata reported beside it as counts."""
    if step not in MOVE_UP_STEPS:
        raise RSRefusal(f"conditional_move_up is for {MOVE_UP_STEPS}, not {step!r}")

    def keep_for(p):
        st = strata(p["result"])
        return lambda n: st.get(n, {}).get("stratum") not in BY_RULE + (None,)  # RK3-anchor

    groups = split(papers)
    rep = _report(groups, step, keep_for, B, seed)
    for h in HALVES:
        for c in CONDITIONS:
            rep[h][c]["n_moved"] = rep[h][c]["n"]
            rep[h][c]["by_rule"] = by_rule_counts(groups[h][c])
    return {"step": step, "grades": "SEALED", "population": "claims that moved up (by-rule strata apart)",
            "halves": rep}
