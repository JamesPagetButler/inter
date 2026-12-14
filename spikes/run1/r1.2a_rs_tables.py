#!/usr/bin/env python3
"""Round 1.2a report statistics, part 1: the count tables (packet #44; spec L4 item 6). VALUES
ONLY: no function returns a pass/fail, a bool verdict or an exit code (R8).

Inputs. A "paper" is as in r1.2a_rs_kappa ({"paper", "half", "chunked", "result"}) plus
"claims": the extraction claims [{"n", "relation_type", ...}]. `audit` is the joined audit list
[{"paper", "n", "agreed_grade", "adjudicator_grade", "span_check"}] (one item per AUDITED claim;
the caller joins the ingest verdicts to the agreed grades). Sealed grades are read through
r1.2a_rs_kappa.sealed_grades (never `final`, never revised) wherever a figure needs them.

Every table figure is reported WITH and WITHOUT the span_check_fail items (the resolution rows'
`span_check_fail` log events and the audit items with span_check == "fail"), per half, never
pooled across halves (`with_without`). The ingest counts, per-paper strata and the cost per claim
are reported once (they are not per-claim figures that an exclusion can act on).
"""
import importlib.util
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


K = _load("r1.2a_rs_kappa.py", "r1_2a_rs_kappa_for_tables")
RSRefusal = K.RSRefusal
TIEBREAK_DEF = ("tiebreak call rate = census claims whose final outcome is `unresolved` / all census "
                "claims; `grade-invalid` is counted apart and is not a tiebreak call")
AGREE_DEF = ("post-resolution agreement = final rows `agreed` or `resolved` / final rows that are not "
             "`grade-invalid`")
AUDIT_DEF = "audit error rate = audited claims whose adjudicator grade differs from the agreed grade / AUDITED claims"


def span_fail_ids(papers, audit=()):
    ids = set()
    for p in papers:
        for e in p["result"].get("log", []):
            if e.get("event") == "span_check_fail":
                ids.add((p["paper"], e["n"]))
    for a in audit:
        if a.get("span_check") == "fail":
            ids.add((a["paper"], a["n"]))
    return ids


def with_without(fn, papers, audit=()):
    """{half: {with_span_check_fail, without_span_check_fail, n_span_check_fail_items}}."""
    ids = span_fail_ids(papers, audit)
    half = {p["paper"]: p["half"] for p in papers}
    out = {}
    for h in K.HALVES:
        ps = [p for p in papers if p["half"] == h]  # RT13-anchor
        au = [a for a in audit if half.get(a["paper"]) == h]
        out[h] = {"with_span_check_fail": fn(ps, au, set()),
                  "without_span_check_fail": fn(ps, au, ids),  # RT5-anchor
                  "n_span_check_fail_items": len([i for i in ids if half.get(i[0]) == h])}
    return out


def post_resolution_agreement(papers, audit, excl):
    c = Counter()
    for p in papers:
        for f in p["result"]["final"]:
            if (p["paper"], f["n"]) not in excl:
                c[f["outcome"]] += 1
    nv = c["agreed"] + c["resolved"] + c["unresolved"]
    return {"n_final": sum(c.values()), "agreed": c["agreed"], "resolved": c["resolved"],
            "unresolved": c["unresolved"], "grade_invalid": c["grade-invalid"],
            "post_resolution_agreement": (c["agreed"] + c["resolved"]) / nv if nv else None,  # RT1-anchor
            "definition": AGREE_DEF}


def change_rate(papers, audit, excl):
    """Per grader, over the disputed final rows: the change rate and each change's direction
    (toward the other grader's sealed grade, or to a third grade)."""
    res = {}
    for p in papers:
        r = p["result"]
        ga, gb = r["graders"]
        for f in r["final"]:
            if (p["paper"], f["n"]) in excl or "revised_changed" not in f:
                continue
            sg = K.sealed_grades(r, f["step"])
            for g, o in ((ga, gb), (gb, ga)):
                d = res.setdefault(g, {"n_disputed": 0, "n_changed": 0, "toward_other": 0, "to_third_grade": 0})
                d["n_disputed"] += 1
                if f["revised_changed"][g]:
                    d["n_changed"] += 1
                    if f["revised"][g] == sg[o].get(f["n"]): d["toward_other"] += 1  # RT2-anchor
                    else: d["to_third_grade"] += 1
    for d in res.values():
        d["change_rate"] = d["n_changed"] / d["n_disputed"]  # RT3-anchor
    return dict(sorted(res.items()))


def move_up(papers, audit, excl):
    """At S1 and S2 (sealed rows): the move-up rate per grader and the graders' agreement on
    `move_up` itself (raw agreement and the pinned binary kappa on move_up)."""
    kappa = K.pinned()["kappa"]
    out = {}
    for s in K.PLACED_STEPS:
        per, pairs = {}, []
        for p in papers:
            r = p["result"]
            ga, gb = r["graders"]
            rows = {g: {x["n"]: x for x in r["rows"].get(s, {}).get(g, []) if x.get("status") == "graded"}
                    for g in (ga, gb)}
            for g in (ga, gb):
                for n, x in rows[g].items():
                    if (p["paper"], n) not in excl:
                        d = per.setdefault(g, {"n": 0, "moved_up": 0})
                        d["n"] += 1
                        d["moved_up"] += int(x["move_up"] is True)
            for n in sorted(set(rows[ga]) & set(rows[gb])):
                if (p["paper"], n) not in excl:
                    pairs.append((int(rows[ga][n]["move_up"] is True), int(rows[gb][n]["move_up"] is True)))  # RT4-anchor
        for d in per.values():
            d["move_up_rate"] = d["moved_up"] / d["n"]
        n = len(pairs)
        out[s] = {"per_grader": dict(sorted(per.items())),
                  "agreement_on_move_up": {"n": n, "raw_agreement": sum(a == b for a, b in pairs) / n if n else None,
                                           "kappa_binary": kappa([a for a, _ in pairs], [b for _, b in pairs])}}
    return out


def tiebreak_rate(papers, audit, excl):
    n_census = unresolved = invalid = 0
    for p in papers:
        fmap = {f["n"]: f["outcome"] for f in p["result"]["final"]}
        for c in p["result"]["census"]:
            if (p["paper"], c["n"]) in excl:
                continue
            n_census += 1
            o = fmap.get(c["n"])
            if o == "unresolved": unresolved += 1  # RT7-anchor
            elif o == "grade-invalid": invalid += 1
    return {"n_census": n_census, "unresolved": unresolved, "grade_invalid": invalid,
            "tiebreak_call_rate": unresolved / n_census if n_census else None, "definition": TIEBREAK_DEF}


def audit_error_rate(papers, audit, excl):
    items = [a for a in audit if (a["paper"], a["n"]) not in excl]
    n_claims = sum(1 for p in papers for c in p["result"]["census"] if (p["paper"], c["n"]) not in excl)
    err = sum(a["adjudicator_grade"] != a["agreed_grade"] for a in items)
    out = {"n_audited": len(items), "errors": err, "n_claims_context": n_claims, "definition": AUDIT_DEF}
    out["error_rate"] = err / len(items) if items else None  # RT8-anchor
    return out


def relation_split(papers, audit, excl):
    """`has-property` against all others: share of claims, agreement (final outcome `agreed` over
    graded final rows), correctness (final grade faithful over rows with a final grade), and the
    wrong-relation rate on `has-property`."""
    grp, total = {"has-property": Counter(), "other": Counter()}, 0
    for p in papers:
        fmap = {f["n"]: f for f in p["result"]["final"]}
        for c in p["claims"]:
            if (p["paper"], c["n"]) in excl:
                continue
            total += 1
            k = grp["has-property" if c["relation_type"] == "has-property" else "other"]
            k["claims"] += 1
            f = fmap.get(c["n"])
            if f is None or f["outcome"] == "grade-invalid":
                continue
            k["graded"] += 1
            k["agreed"] += f["outcome"] == "agreed"
            if f["grade"] is not None:
                k["final_graded"] += 1
                k["faithful"] += f["grade"] == "faithful"
                k["wrong_relation"] += f["grade"] == "wrong-relation"
    out = {}
    for name, k in grp.items():
        out[name] = {"n_claims": k["claims"], "share_of_claims": k["claims"] / total if total else None,
                     "n_graded": k["graded"], "agreement": k["agreed"] / k["graded"] if k["graded"] else None,
                     "n_with_final_grade": k["final_graded"],
                     "correctness": k["faithful"] / k["final_graded"] if k["final_graded"] else None}
    hp = grp["has-property"]
    out["has-property"]["wrong_relation_rate"] = hp["wrong_relation"] / hp["final_graded"] if hp["final_graded"] else None  # RT9-anchor
    return out


def disagreement_matrix(papers, audit, excl):
    """Descriptive: sealed grade of the first grader (rows) by the second (columns), over final rows
    whose two sealed grades differ at their final step. The round-1.1 cause taxonomy is NOT
    defined here."""
    m = {a: {b: 0 for b in K.GRADES} for a in K.GRADES}
    for p in papers:
        r = p["result"]
        ga, gb = r["graders"]
        for f in r["final"]:
            if (p["paper"], f["n"]) in excl:
                continue
            sg = K.sealed_grades(r, f["step"])
            n = f["n"]
            if n in sg[ga] and n in sg[gb] and sg[ga][n] != sg[gb][n]:
                m[sg[ga][n]][sg[gb][n]] += 1  # RT10-anchor
    return {"rows": "first grader (sealed)", "columns": "second grader (sealed)",
            "n_disagreements": sum(v for row in m.values() for v in row.values()), "matrix": m,
            "note": "descriptive; the round-1.1 cause taxonomy is not defined here"}


def ingest_counts(counts):
    return {"evidence_missing": counts["evidence_missing"],  # RT6-anchor
            "span_check_none": counts["span_check_none"],
            "span_check_fail": counts["span_check_fail"]}


def per_paper_strata(papers):
    out = {}
    for p in papers:
        s = p["result"]["strata"][p["paper"]]
        out[p["paper"]] = {"half": p["half"],
                           "n_placed": s["n_placed"],  # RT12-anchor
                           "n_routed_s4": s["n_routed_s4"]}
    return dict(sorted(out.items()))


def read_cost_log(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


GEMINI_KEYS = ("prompt_token_count", "candidates_token_count")


def provider_of(ln):
    """packet #52 item 0: "claude" (weighted_x10 present), "gemini" (usage metadata, never a Claude
    weighted), "null" (usage null: unreadable, counted apart, never a zero); anything else refused."""
    if ln.get("weighted_x10") is not None:
        return "claude"
    u = ln.get("usage")
    if u is None: return "null"  # RC7-anchor
    if isinstance(u, dict) and all(k in u for k in GEMINI_KEYS) and ln.get("weighted") is None:
        return "gemini"
    raise RSRefusal(f"cost line {ln.get('call_sha256')}: neither Claude (weighted_x10), Gemini (usage "
                    f"metadata) nor usage null")


def cost_per_claim(cost_lines, claims_carried):
    """Per step: weighted tokens / the claims the calls carried, CLAUDE lines only (Gemini and usage
    null lines are never in the Claude figure). `claims_carried` maps each call's call_sha256 to the
    number of claims that call carried; a Claude call missing from it is refused."""
    per = {}
    for ln in cost_lines:
        if provider_of(ln) != "claude":
            continue
        k = claims_carried.get(ln["call_sha256"])
        if not k:
            raise RSRefusal(f"call {ln['call_sha256']}: claims carried unknown")
        d = per.setdefault(ln["step"], {"calls": 0, "claims": 0, "weighted": 0.0})
        d["calls"] += 1
        d["claims"] += k
        d["weighted"] += ln["weighted_x10"] / 10
    for d in per.values():
        d["weighted_per_claim"] = d["weighted"] / d["claims"]  # RT11-anchor
    return dict(sorted(per.items()))
