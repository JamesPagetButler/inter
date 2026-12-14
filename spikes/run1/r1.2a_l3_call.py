#!/usr/bin/env python3
"""Round 1.2a line L3 seat 1, G1 (packet #29; spec L3 rev2 items 1-3): the grader call builder.

BUILD ONLY: no model call is made here; tests drive fake_grader_l3.py.
  * Inputs are pinned (r48): grader, resolution and adjudicator prompts and the v3 rubric are
    passed as file ARGUMENTS and refused on any sha256 mismatch. Each grader's system message =
    the grader prompt, a line `---`, then the rubric; the assembled bytes' sha256 is computed,
    logged and pinned for BOTH graders. Sampling is recorded per grader (Opus: not settable;
    Gemini's is an argument read from its call shape). The data directory is an argument or
    CONTEXTUS_R12A_DATA, never written into a file.
  * Item 1: one call per grader per step carries ALL of that paper's claims at that step, one
    JSON line per claim (the pinned prompt's input fields), each with its OWN step context.
    Deterministic bytes; the call's sha256 is logged. The estimate is grader_estimate (fixed +
    ceil(milli x chars / 1000) + reserve per claim, constants PER GRADER) against 0.9 x W, W an
    argument per grader. A call over the bound is split: document order, greedy fill, each group
    boundary logged with its call sha; a claim whose own call cannot fit is `over-window`, kept,
    never dropped. Nothing is truncated. Text goes on stdin, never as an argument; /dev/null
    when no text is piped.
  * Item 2: a claim's line is built from that claim's record alone (no shared state).
  * Item 3: citation markers are scanned from the SAME segments as that step's context and
    travel in the hashed call as evidence, never a grade. `doubt`, `doubt_reason` and p4 never
    enter the call (allow-list). span_check is shown beside the claim and is not evidence.
"""
import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


markers = _load("r1.2a_markers.py", "r1_2a_markers_l3")
s3 = _load("r1.2a_s3.py", "r1_2a_s3_l3")

PINS = {
    "grader": "479ab6974303766415831b6300ab4f96d2279794cde982e23b8ad93900baaf73",
    "resolution": "0e8e4104eaa841f36313e1fdf8989cea074088af8b041610f2ace2166fa5193d",
    "adjudicator": "98ef09ff7a846bb4584e3c718232c8dbd61963b1c0e48c9020ade6186bed781a",
    "rubric": "8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd",
}
# grader prompt + "---" line + rubric; the same bytes for both graders, each pinned
ASSEMBLED_SHA = {
    "opus": "47075088a4019fd548cfea3540b35d43947e4772be5f03c1902f07d35b9d4d5b",
    "gemini": "47075088a4019fd548cfea3540b35d43947e4772be5f03c1902f07d35b9d4d5b",
}
SEP_LINE = b"---\n"
OPUS_SAMPLING = "not settable"
# the pinned grader prompt's input fields (sense / tail where present); never doubt, doubt_reason, p4
CLAIM_FIELDS = ("n", "subject", "relation_type", "object", "modality", "locator", "quote",
                "attribution", "sense", "tail")
STEPS = ("s1", "s2", "s3", "s4")


class Refusal(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def data_dir(arg=None):
    d = arg or os.environ.get("CONTEXTUS_R12A_DATA")
    if not d:
        raise Refusal("data directory: pass it as an argument or set CONTEXTUS_R12A_DATA")
    return d


def check_inputs(blobs):
    """{name: sha256} for the four pinned inputs; refuses on any mismatch."""
    shas = {}
    for name in sorted(PINS):
        got = sha256(blobs[name])
        if got != PINS[name]:  # L1-anchor
            raise Refusal(f"pin {name} sha256 mismatch: expected {PINS[name]}, got {got}")
        shas[name] = got
    return shas


def assemble(prompt, rubric):
    head = prompt if prompt.endswith(b"\n") else prompt + b"\n"
    return head + SEP_LINE + rubric  # L2-anchor


def load_system(paths, gemini_sampling):
    """paths: {grader, resolution, adjudicator, rubric} -> the assembled system message, its
    pinned sha per grader, the input shas, the rubric id line and the sampling record."""
    if not gemini_sampling:
        raise Refusal("gemini sampling setting (read from its call shape) is required")
    blobs = {n: Path(paths[n]).read_bytes() for n in PINS}
    shas = check_inputs(blobs)
    system = assemble(blobs["grader"], blobs["rubric"])
    got = sha256(system)
    for g in sorted(ASSEMBLED_SHA):
        if got != ASSEMBLED_SHA[g]:  # L3-anchor
            raise Refusal(f"assembled system message for {g}: expected {ASSEMBLED_SHA[g]}, got {got}")
    return {"system": system, "assembled_sha256": {g: got for g in sorted(ASSEMBLED_SHA)},
            "input_sha256": shas, "rubric_id": blobs["rubric"].decode("utf-8").split("\n", 1)[0],
            "sampling": {"opus": OPUS_SAMPLING, "gemini": gemini_sampling}}


def grader(name, model, window, fixed=None, milli_per_char=None, out_per_claim=None):
    """A grader's window and estimate constants. Opus defaults to grader_estimate's constants
    (r1.2a_s3); any other grader must state its own."""
    if name == "opus":
        fixed = s3.EST_FIXED if fixed is None else fixed
        milli_per_char = s3.EST_MILLI_PER_CHAR if milli_per_char is None else milli_per_char
        out_per_claim = s3.GRADER_OUT_PER_CLAIM if out_per_claim is None else out_per_claim
    if None in (fixed, milli_per_char, out_per_claim) or not window:
        raise Refusal(f"grader {name}: window and all three estimate constants are required")
    return {"name": name, "model": model, "window": window, "fixed": fixed,
            "milli_per_char": milli_per_char, "out_per_claim": out_per_claim}


def estimate(g, chars, n_claims):
    return g["fixed"] + (g["milli_per_char"] * chars + 999) // 1000 + g["out_per_claim"] * n_claims


def fits(g, est):
    return s3.FIT_DEN * est <= s3.FIT_NUM * g["window"]  # L4-anchor


def step_context(paper, segs):
    return markers.SEP.join(paper.text[s:e] for s, e in segs)


def claim_line(paper, claim, rec, step):
    """One claim's JSON line at `step`, from this claim and its own record only."""
    segs = [tuple(x) for x in rec[step]]
    line = {k: claim[k] for k in CLAIM_FIELDS if k in claim}  # L5-anchor # L15-anchor # P11-anchor
    line["span_check"] = rec["span_check"]
    line["context"] = step_context(paper, segs)
    marks = markers.scan(paper, segs)  # L6-anchor
    if marks:
        line["citation_markers"] = marks
    return json.dumps(line, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def call_text(lines):
    return ("\n".join(lines) + "\n").encode("utf-8")


def doc_order(paper, claims, by_id, step, ns=None):
    """Claims with a context at `step` (and in `ns` if given), in document order: the quote's
    start, an unplaced quote after every placed one, ties by n."""
    keep = [c for c in claims if by_id[c["n"]].get(step) and (ns is None or c["n"] in ns)]
    def key(c):
        q = by_id[c["n"]].get("quote")
        return (q[0][0] if q else len(paper.text), c["n"])
    return sorted(keep, key=key)


def build_step(paper, claims, recs, step, g, ns=None):
    """All of one paper's claims at `step` for grader g -> {calls, over_window, log}. Each call:
    {group, ns, text (bytes), sha256, chars, estimate}."""
    if step not in STEPS:
        raise Refusal(f"unknown step {step}")
    by_id = {r["id"]: r for r in recs}
    order = doc_order(paper, claims, by_id, step, ns)
    calls, over, log = [], [], [{"event": "order", "step": step, "ns": [c["n"] for c in order]}]
    cur = []

    def est_of(lines):
        t = call_text(lines).decode("utf-8")
        return len(t), estimate(g, len(t), len(lines))

    def close(group):
        lines = [ln for _, ln in group]
        text = call_text(lines)
        chars, est = est_of(lines)
        call = {"group": len(calls), "ns": [n for n, _ in group], "text": text,
                "sha256": sha256(text), "chars": chars, "estimate": est}
        calls.append(call)
        boundary = {"event": "group-boundary", "step": step, "grader": g["name"],
                    "group": call["group"], "ns": call["ns"], "call_sha256": call["sha256"],
                    "estimate": est, "bound_x10": s3.FIT_NUM * g["window"]}
        log.append(boundary)  # L7-anchor

    for c in order:
        ln = claim_line(paper, c, by_id[c["n"]], step)  # L8-anchor
        _, alone = est_of([ln])
        if not fits(g, alone):
            over.append(c["n"])  # L9-anchor
            log.append({"event": "over-window", "step": step, "grader": g["name"], "n": c["n"],
                        "estimate": alone})
            continue
        trial = cur + [(c["n"], ln)]
        if fits(g, est_of([x for _, x in trial])[1]):  # L10-anchor
            cur = trial
        else:
            close(cur)
            cur = [(c["n"], ln)]  # L11-anchor
    if cur:
        close(cur)
    return {"calls": calls, "over_window": over, "log": log}


def run_grader(argv, text, timeout=600):
    """Run a grader command; the call text goes on stdin (never argv), /dev/null when none."""
    if text is None:
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    else:
        p = subprocess.run(argv, input=text, capture_output=True, timeout=timeout)  # L12-anchor
    return p.returncode, p.stdout


def evidence(call_line):
    """A graded claim's evidence: its citation markers only; span_check is shown, not evidence."""
    return {"citation_markers": call_line.get("citation_markers", [])}  # L13-anchor


def attach(parsed, call_line):
    """One parsed grade line + the claim's call line -> the result row. The grade is the
    grader's, unchanged; markers ride beside it as evidence."""
    ev = evidence(call_line)
    grade = parsed["grade"]  # L14-anchor
    return {"n": parsed["n"], "grade": grade, "evidence": ev, "span_check": call_line["span_check"]}
