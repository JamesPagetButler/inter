#!/usr/bin/env python3
"""Line L3 seat 2 (packet #31; spec L3 rev2 items 4-5): the strict parser for the PINNED grader
output, and the census and strata. No model call; resolution, halt and sealing are not here.

Pinned output: one line per claim {"n", "grade", "reason", "move_up", "move_up_reason"}, then
{"rubric_id": <the rubric's whole first line>}, then the line GRADES-END, then one {"p4": {...}}.

Whole-call failures (every claim in the call becomes grade-invalid): bytes not UTF-8, an
unparseable line, GRADES-END missing or repeated, a rubric_id line missing or not matching,
a p4 count other than 1 (or p4 not the one line after GRADES-END), a grade line with no usable n,
or an n that was not in the call. Per-claim failures (that claim only): no line for it, a
duplicate n (never merged, every copy dropped), an unknown grade, keys not exactly the five
pinned fields, or a field of the wrong type. Nothing is repaired or guessed. p4 is stored apart:
it never enters a grade row or the view shown to the other grader or the adjudicator.
"""
import json

GRADES = ("faithful", "wrong-relation", "wrong-direction", "wrong-modality", "wrong-locator",
          "not-in-paper")
GRADE_FIELDS = frozenset(("n", "grade", "reason", "move_up", "move_up_reason"))
END = "GRADES-END"
STRATA = ("ladder", "s4-direct", "s3-none", "s3-oversize")
S4_REASONS = ("ambiguous-offset", "unplaced", "quote-outside-unit")
STATUSES = ("graded", "over-window", "incomplete", "grade-invalid", "stage-not-run")


class Refusal(Exception):
    pass


def _invalid_call(call_ns, why, p4=None):
    rows = [{"n": n, "status": "grade-invalid", "error": why} for n in call_ns]
    return {"call_error": why, "rows": rows, "p4": p4}


def _obj(s):
    """A line -> a dict, or None if it does not parse as a JSON object."""
    try:
        o = json.loads(s)
    except ValueError:
        return None
    return o if isinstance(o, dict) else None


def _claim_error(o):
    """None if this grade line meets the per-claim contract, else the reason."""
    if set(o) != GRADE_FIELDS:  # L16-anchor
        return "keys-not-pinned"
    if o["grade"] not in GRADES:  # L17-anchor
        return "unknown-grade"
    if not isinstance(o["reason"], str) or not isinstance(o["move_up_reason"], str):
        return "field-type"
    if not isinstance(o["move_up"], bool):
        return "field-type"
    return None


def parse(stdout, call_ns, rubric_id):
    """One grader call's stdout (bytes) + the ns that call carried + the v3 rubric's first line
    -> {call_error, rows (one per call n, in call order), p4}."""
    call_ns = list(call_ns)
    try:
        text = stdout.decode("utf-8")
    except UnicodeDecodeError:
        return _invalid_call(call_ns, "not-utf8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if lines.count(END) != 1:  # L18-anchor
        return _invalid_call(call_ns, "grades-end-count")
    e = lines.index(END)
    head, tail = lines[:e], lines[e + 1:]
    objs = [_obj(s) for s in head + tail]
    if any(o is None for o in objs):  # L19-anchor
        return _invalid_call(call_ns, "unparseable-line")
    p4s = [o for o in objs if "p4" in o]
    if len(p4s) != 1 or len(tail) != 1 or set(_obj(tail[0])) != {"p4"}:  # L20-anchor
        return _invalid_call(call_ns, "p4-count")
    p4 = p4s[0]["p4"]
    if not head or set(_obj(head[-1])) != {"rubric_id"}:
        return _invalid_call(call_ns, "rubric-id-missing", p4)
    if _obj(head[-1])["rubric_id"] != rubric_id:  # L21-anchor # L71-anchor
        return _invalid_call(call_ns, "rubric-id-mismatch", p4)
    seen = {}
    for s in head[:-1]:
        o = _obj(s)
        n = o.get("n")
        if isinstance(n, bool) or n not in call_ns:  # L22-anchor
            return _invalid_call(call_ns, "n-not-in-call", p4)
        seen.setdefault(n, []).append(o)
    rows = []
    for n in call_ns:
        got = seen.get(n, [])
        if not got:
            rows.append({"n": n, "status": "grade-invalid", "error": "missing"})  # L23-anchor
        elif len(got) > 1:
            rows.append({"n": n, "status": "grade-invalid", "error": "duplicate-n"})  # L24-anchor
        elif _claim_error(got[0]):
            rows.append({"n": n, "status": "grade-invalid", "error": _claim_error(got[0])})
        else:
            o = got[0]
            row = {k: o[k] for k in ("n", "grade", "reason", "move_up", "move_up_reason")}  # L25-anchor
            row["status"] = "graded"
            rows.append(row)
    return {"call_error": None, "rows": rows, "p4": p4}


def peer_view(parsed):
    """What the other grader or the adjudicator may see of this reading: n and grade of graded
    rows only. p4 and reasons never pass."""
    return [{"n": r["n"], "grade": r["grade"]} for r in parsed["rows"] if r["status"] == "graded"]  # L26-anchor


def status_of(n, parsed_list, over_window):
    """Exactly one status for claim n from the parsed calls that should cover it: over-window
    if it never fit a call; grade-invalid if any covering call made it invalid; graded if every
    covering call graded it; incomplete if no call covered it (e.g. a halt left it)."""
    if n in over_window:
        return "over-window"
    seen = [r["status"] for p in parsed_list for r in p["rows"] if r["n"] == n]
    if not seen:  # L27-anchor
        return "incomplete"
    if "grade-invalid" in seen:  # L28-anchor
        return "grade-invalid"
    return "graded"


def census(paper_id, recs, parsed_list, over_window=()):
    """One row per extraction claim of one paper: its stratum (and the s4-direct reason) kept
    apart from its one status. Unknown strata, reasons or duplicate ids are refused, never
    mapped; the row count equals the extraction count."""
    rows, ids = [], set()
    for r in recs:
        if r["id"] in ids:
            raise Refusal(f"duplicate extraction id {r['id']} in paper {paper_id}")
        ids.add(r["id"])
        st = r.get("stratum")
        if st not in STRATA:
            raise Refusal(f"claim {r['id']}: unknown stratum {st!r}")
        row = {"paper": paper_id, "n": r["id"], "stratum": st}  # L29-anchor
        if st == "s4-direct":
            if r.get("reason") not in S4_REASONS:
                raise Refusal(f"claim {r['id']}: unknown s4-direct reason {r.get('reason')!r}")
            row["reason"] = r["reason"]
        row["status"] = status_of(r["id"], parsed_list, set(over_window))
        rows.append(row)  # L30-anchor
    if len(rows) != len(recs):
        raise Refusal(f"paper {paper_id}: census {len(rows)} != extraction {len(recs)}")
    return rows


def strata_counts(census_rows):
    """Per paper, never pooled: n placed (not s4-direct), n routed to S4 (s4-direct), counts by
    stratum, by s4-direct reason and by status. There is no all-papers total."""
    out = {}
    for r in census_rows:
        key = r["paper"]  # L31-anchor
        c = out.setdefault(key, {"n_claims": 0, "n_placed": 0, "n_routed_s4": 0,
                                 "by_stratum": {s: 0 for s in STRATA},
                                 "by_s4_reason": {s: 0 for s in S4_REASONS},
                                 "by_status": {s: 0 for s in STATUSES}})
        c["n_claims"] += 1
        if r["stratum"] == "s4-direct":
            c["n_routed_s4"] += 1
            c["by_s4_reason"][r["reason"]] += 1
        else:
            c["n_placed"] += 1
        c["by_stratum"][r["stratum"]] += 1
        c["by_status"][r["status"]] += 1
    return out
