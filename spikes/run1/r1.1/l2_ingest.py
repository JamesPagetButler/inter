#!/usr/bin/env python3
"""Round 1.1 L2 ingest (inter#224; amendment 6 H6/H7). Pure code, no model call.

Reads one L2 output directory against an L2 plan directory (written by l2_build.py) and returns one
outcome per planned item, mapped back to (paper, n).

L2 output directory layout (one pair per planned session k; names fixed here):
  session_<k>.verifier.out            the L2 verifier's (Opus, verifier-v1 + l2-addendum-v1) raw text
  session_<k>.checker.answer_RAW.txt  the L2 checker's (Gemini, checker-v1 + l2-addendum-v1) raw answer
A session with neither file is "pending" (amendment 6 H2.4: a session that hit its stop leaves its
items pending at L2, named, no imputation). A session with only one file is also "pending", with the
missing side named: a missing output is not an L0 reject, because no answer was produced to judge.

H7 (amendment 6, L2 outputs only), applied to each side's raw text before its L0 parse:
  (a) Fence. If any line's content starts with ``` the text is "fenced". A fenced text is repaired
      only when: the first non-blank line is exactly ```json or ```; exactly one later line is
      exactly ```; no other line starts with ```; there is exactly one GRADES-END line; that closing
      line lies before GRADES-END; only blank lines lie between them. Then both fence lines are
      dropped (nothing else). Any other fenced shape raises H7Reject -> L0 reject.
  (b) Backslash. One forward pass over the text before the GRADES-END line: a backslash followed by
      one of  " \\ / b f n r t  is kept (both characters consumed); a backslash followed by u and
      exactly 4 hex digits is kept (all six consumed); any other backslash is doubled.
  Then the side's frozen L0 parse runs with expected n-set 1..m (m = the session's item count):
    checker:  parse_grade_lines from checker_v1.py at contextus-spike 4448e85, loaded by verified
              sha (l1_ingest.load_pinned_parser), never reimplemented.
    verifier: l0_checks.check_verifier_output (the frozen verifier-v1 output contract: doubt fields,
              rubric_id echo before GRADES-END, one p4 line after). See interpretation J1.

Outcome per item (amendment 6 H6):
  converged  both sides parse and the two grades are equal -> settled with that grade;
  impasse    otherwise: reason "grade-split", or "L0-reject:<side>" when one side failed L0
             ("L0-reject:checker,verifier" when both did). A format failure never counts as agreement.
  pending    a session output is missing (above).
  no-passage an item listed in the plan's no_passage.json (M+ plans): never sent to L2; reported as an
             impasse with reason "no-passage", routed to L3, session None.
  rule_meaning = either parsed L2 reason starts with "RULE-MEANING:".
Counts are reported overall, per session, by passage rule (q / l / fallback, and by exact rule set),
and the same without W1820708574 (C1).

Interpretations (spec silent or in tension; listed in the round's report):
  J1 "Then parse with the pinned parser" is read per role. The L2 verifier runs the frozen verifier-v1
     prompt, whose output contract (doubt/doubt_reason keys, rubric echo, p4 line after GRADES-END) the
     checker parser rejects by construction, so the verifier side goes through the frozen verifier L0
     format check instead. Its C3 leg (a), the dispatch rubric sha, is a dispatch-record fact this
     component does not see: it is passed the pinned sha, so only the echo leg (b) is checked here.
     Meta/prompt parity for L2 runs is NOT checked by this component.
  J2 The reason for each grade is read from the same normalised text after the frozen parser has
     accepted it (the parser returns grades only); the re-read grades must equal the parser's.

CLI: l2_ingest.py --plan PLAN_DIR --l2-dir L2_DIR --out OUT.json
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import l0_checks  # noqa: E402
import l1_ingest  # noqa: E402

GRADES_END = "GRADES-END"
FENCE_OPEN = ("```json", "```")
FENCE_CLOSE = "```"
SIMPLE_ESCAPES = frozenset('"\\/bfnrt')
HEX4 = re.compile(r"[0-9a-fA-F]{4}")
RULE_MEANING = "RULE-MEANING:"
B1_KEPT_PAPER = l1_ingest.B1_KEPT_PAPER
SIDES = ("verifier", "checker")
L2_FILES = {"verifier": "session_{k}.verifier.out", "checker": "session_{k}.checker.answer_RAW.txt"}


class L2IngestError(Exception):
    pass


class H7Reject(L2IngestError):
    pass


class PlanIntegrityError(L2IngestError):
    pass


# ---------------- H7 ----------------

def _content(line):
    return line.rstrip("\r\n")


def h7_fence(text):
    """(text, fence_dropped). Raises H7Reject for any fenced shape other than the one repaired."""
    lines = text.splitlines(keepends=True)
    fence_idx = [i for i, ln in enumerate(lines) if _content(ln).lstrip().startswith("```")]
    if not fence_idx:
        return text, False
    nonblank = [i for i, ln in enumerate(lines) if _content(ln).strip()]
    first = nonblank[0]
    if _content(lines[first]) not in FENCE_OPEN:
        raise H7Reject(f"H7 fence: first non-blank line is not exactly ```json or ```: {_content(lines[first])[:60]!r}")
    ends = [i for i, ln in enumerate(lines) if _content(ln) == GRADES_END]
    if len(ends) != 1:
        raise H7Reject(f"H7 fence: expected exactly one {GRADES_END} line, found {len(ends)}")
    end = ends[0]
    later = [i for i in fence_idx if i > first]
    closers = [i for i in later if _content(lines[i]) == FENCE_CLOSE]
    if len(later) != 1 or len(closers) != 1:
        raise H7Reject(f"H7 fence: need exactly one later line exactly ``` and no other fence line, "
                       f"found fence lines at {[i + 1 for i in fence_idx]}")
    close = closers[0]
    if not close < end:
        raise H7Reject("H7 fence: closing fence is not before GRADES-END")
    if any(_content(lines[j]).strip() for j in range(close + 1, end)):
        raise H7Reject("H7 fence: non-blank text between the closing fence and GRADES-END")
    return "".join(ln for i, ln in enumerate(lines) if i not in (first, close)), True


def h7_backslash(text):
    """(text, n_doubled). Single forward pass over the text before the GRADES-END line."""
    m = re.search(r"(?m)^GRADES-END\r?$", text)
    cut = m.start() if m else len(text)
    head, tail = text[:cut], text[cut:]
    out, i, doubled = [], 0, 0
    while i < len(head):
        c = head[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        nxt = head[i + 1] if i + 1 < len(head) else ""
        if nxt and nxt in SIMPLE_ESCAPES:
            out.append(head[i:i + 2])
            i += 2
        elif nxt == "u" and HEX4.fullmatch(head[i + 2:i + 6] or ""):
            out.append(head[i:i + 6])
            i += 6
        else:
            out.append("\\\\")
            doubled += 1
            i += 1
    return "".join(out) + tail, doubled


def h7_normalise(text):
    """(normalised_text, info). Raises H7Reject on an unrepairable fenced shape."""
    t, fenced = h7_fence(text)
    t, doubled = h7_backslash(t)
    return t, {"fence_dropped": fenced, "backslashes_doubled": doubled}


# ---------------- per-side L0 parse ----------------

def _read_reason_lines(text):
    """{n: (grade, reason)} from the grade lines before GRADES-END of text a frozen parser accepted."""
    out = {}
    for ln in text.splitlines():
        if ln == GRADES_END:
            break
        s = ln.strip()
        if not s or s in FENCE_OPEN:
            continue
        o = json.loads(s)
        if isinstance(o, dict) and "n" in o and "grade" in o:
            out[o["n"]] = (o["grade"], o["reason"])
    return out


def parse_checker_text(text, expected_ns, parse):
    """(grades {n: (grade, reason)}, defenced_by_parser). SystemExit from the frozen parser propagates."""
    grades, defenced = parse(text, expected_ns)
    rr = _read_reason_lines(text)
    if {n: g for n, (g, _) in rr.items()} != grades:
        raise L2IngestError("reason re-read disagrees with the pinned parser's grades")
    return {n: rr[n] for n in grades}, defenced


def _pinned_rubric():
    rid = l1_ingest.PINNED_RUBRIC_FILE.read_text(encoding="utf-8").splitlines()[0]
    return l1_ingest.PINNED_RUBRIC_SHA, rid


def parse_side(side, raw, expected_ns, parse):
    """{"status": "ok"|"reject", "grades": {n: (grade, reason)}, "errors": [...], "h7": {...}}."""
    try:
        text, info = h7_normalise(raw)
    except H7Reject as e:
        return {"status": "reject", "grades": {}, "errors": [str(e)], "h7": None}
    if side == "checker":
        try:
            grades, _ = parse_checker_text(text, expected_ns, parse)
        except SystemExit as e:
            return {"status": "reject", "grades": {}, "errors": [str(e)], "h7": info}
        return {"status": "ok", "grades": grades, "errors": [], "h7": info}
    if side == "verifier":
        sha, rid = _pinned_rubric()
        r = l0_checks.check_verifier_output(text, set(expected_ns), sha, sha, rid)
        if r["status"] != "ok":
            return {"status": "reject", "grades": {}, "errors": r["errors"] + r["void_reasons"], "h7": info}
        return {"status": "ok", "grades": {g["n"]: (g["grade"], g["reason"]) for g in r["grades"]},
                "errors": [], "h7": info}
    raise ValueError(f"unknown side {side!r}")


# ---------------- outcome ----------------

def item_outcome(v, c):
    """v, c: per-side results for one item: None (missing output), or {"status", "grade", "reason"}."""
    missing = [s for s, r in (("verifier", v), ("checker", c)) if r is None]
    if missing:
        return {"outcome": "pending", "reason": "missing:" + ",".join(missing), "grade": None,
                "rule_meaning": False}
    rm = any(r["status"] == "ok" and r["reason"].startswith(RULE_MEANING) for r in (v, c))
    bad = sorted(s for s, r in (("verifier", v), ("checker", c)) if r["status"] != "ok")
    if bad:
        return {"outcome": "impasse", "reason": "L0-reject:" + ",".join(bad), "grade": None, "rule_meaning": rm}
    if v["grade"] == c["grade"]:
        return {"outcome": "converged", "reason": None, "grade": v["grade"], "rule_meaning": rm}
    return {"outcome": "impasse", "reason": "grade-split", "grade": None, "rule_meaning": rm}


def _side_item(res, n):
    if res is None:
        return None
    if res["status"] != "ok":
        return {"status": "reject", "grade": None, "reason": None}
    g, r = res["grades"][n]
    return {"status": "ok", "grade": g, "reason": r}


# ---------------- plan ----------------

def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_plan(plan_dir):
    plan_dir = Path(plan_dir)
    man = json.loads((plan_dir / "manifest.json").read_text(encoding="utf-8"))
    for name, sha in man["files"].items():
        got = sha256_file(plan_dir / name)
        if got != sha:
            raise PlanIntegrityError(f"plan file {name}: sha {got} != manifest {sha}")
    sessions = json.loads((plan_dir / "sessions.json").read_text(encoding="utf-8"))
    rules = {(r["paper"], r["n"]): r for r in
             json.loads((plan_dir / "passage_rules.json").read_text(encoding="utf-8"))}
    no_passage = []
    if "no_passage.json" in man["files"]:
        no_passage = json.loads((plan_dir / "no_passage.json").read_text(encoding="utf-8"))
    if {(r["paper"], r["n"]) for r in no_passage} & {(p, n) for rows in sessions.values() for _, p, n in rows}:
        raise PlanIntegrityError("a no-passage item is also in an L2 session")
    return sessions, rules, man, no_passage


def _rule_key(r):
    if r.get("no_passage"):
        return "no-passage"
    return "+".join(k for k in ("q", "l", "fallback") if r[k]) or "c-only"


def _count(items):
    out = {"items": len(items), "converged": 0, "impasse": 0, "pending": 0, "rule_meaning": 0,
           "impasse_grade_split": 0, "impasse_l0_reject": 0, "impasse_no_passage": 0}
    for it in items:
        out[it["outcome"]] += 1
        out["rule_meaning"] += bool(it["rule_meaning"])
        if it["outcome"] == "impasse":
            out[{"grade-split": "impasse_grade_split", "no-passage": "impasse_no_passage"}.get(
                it["reason"], "impasse_l0_reject")] += 1
    return out


def _counts_block(items):
    by_session = {}
    for it in items:
        if it["session"] is not None:   # no-passage items never reach an L2 session
            by_session.setdefault(it["session"], []).append(it)
    by_rule = {k: _count([i for i in items if i["passage_rules"][k]]) for k in ("q", "l", "fallback")}
    combos = {}
    for it in items:
        combos.setdefault(_rule_key(it["passage_rules"]), []).append(it)
    return {"overall": _count(items),
            "no_passage": sum(it["reason"] == "no-passage" for it in items),
            "per_session":{s: _count(v) for s, v in sorted(by_session.items(), key=lambda kv: int(kv[0]))},
            "by_passage_rule": by_rule,
            "by_passage_rule_set": {k: _count(v) for k, v in sorted(combos.items())}}


def ingest(plan_dir, l2_dir, parse=None):
    sessions, rules, man, no_passage = load_plan(plan_dir)
    parse = parse or l1_ingest.load_pinned_parser()
    l2_dir = Path(l2_dir)
    items, side_reports = [], {}
    for k in sorted(sessions, key=int):
        rows = sessions[k]
        m = len(rows)
        if [r[0] for r in rows] != list(range(1, m + 1)):
            raise PlanIntegrityError(f"session {k}: item numbers are not 1..{m}")
        res = {}
        for side in SIDES:
            p = l2_dir / L2_FILES[side].format(k=k)
            res[side] = parse_side(side, p.read_text(encoding="utf-8"), range(1, m + 1), parse) \
                if p.is_file() else None
        side_reports[k] = {s: (None if r is None else {"status": r["status"], "errors": r["errors"], "h7": r["h7"]})
                           for s, r in res.items()}
        for sn, paper, n in rows:
            v, c = _side_item(res["verifier"], sn), _side_item(res["checker"], sn)
            o = item_outcome(v, c)
            pr = rules[(paper, n)]
            items.append(dict(o, paper=paper, n=n, session=k, session_n=sn,
                              passage_rules={x: pr[x] for x in ("q", "l", "fallback")},
                              l2={"verifier": v, "checker": c}))
    for r in no_passage:   # M+ plans: nothing matched; never sent to L2, an impasse routed to L3
        items.append({"outcome": "impasse", "reason": "no-passage", "grade": None, "rule_meaning": False,
                      "paper": r["paper"], "n": r["n"], "session": None, "session_n": None,
                      "passage_rules": {"q": False, "l": False, "fallback": False, "no_passage": True},
                      "l2": None})
    without = [i for i in items if i["paper"] != B1_KEPT_PAPER]
    summary = {"counts": _counts_block(items), "counts_without_" + B1_KEPT_PAPER: _counts_block(without),
               "sides": side_reports, "plan_manifest_sha256": sha256_file(Path(plan_dir) / "manifest.json"),
               "parser_pin": {"commit": l1_ingest.PARSER_COMMIT, "sha256": l1_ingest.PARSER_SHA}}
    return items, summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", required=True)
    ap.add_argument("--l2-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    items, summary = ingest(a.plan, a.l2_dir)
    Path(a.out).write_text(json.dumps({"items": items, "summary": summary}, sort_keys=True, indent=1) + "\n",
                           encoding="utf-8")
    print(json.dumps(summary["counts"]["overall"], sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
