#!/usr/bin/env python3
"""Round 1.1 analysis under amendment 8: the frozen analysis_r11.py functions, run on the coverage
that exists. analysis_r11.py is imported, never edited. Only the full-coverage assertions are
replaced, by NAMED exclusions that must match exactly (A8-1). Run under boxrun.

CLI: analysis_r11_a8.py build <repo>        -> the bundle (inputs only) to stdout
     analysis_r11_a8.py run <bundle.json>   -> the A8 results to stdout
"""
import json, sys, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis_r11 as A  # noqa: E402  (frozen)
import sampler  # noqa: E402
import l0_checks  # noqa: E402

W182 = "W1820708574"
EXCL_VERIFIER = {"W4235693166": "budget-incomplete (3 calls, 133,289 four-field > 110k per-run stop)"}
EXCL_CHECKER = {"W3134337821": "checker L0 reject (one-ended fence, frozen parser)"}
AUDIT_REF = "origin/contextus-spike/seed-corpus-s4"


def must(c, m):
    A.must(c, m)


# ---------------- core (pure; tested) ----------------

def coverage(rows, ver, chk_all, dg, excl_v=EXCL_VERIFIER, excl_c=EXCL_CHECKER):
    """A8-1: the gaps must be exactly the named papers' claims."""
    miss_v = sorted(set(rows) - set(ver))
    must(set(ver) <= set(rows), "verifier grade for an unkeyed claim")
    must(miss_v == sorted(c for c in rows if c[0] in excl_v), f"verifier gaps != named exclusions: {miss_v[:5]}")
    miss_c = sorted(set(dg) - set(chk_all))
    must(miss_c == sorted(c for c in dg if c[0] in excl_c), f"checker gaps != named exclusions: {miss_c[:5]}")
    both = [c for c in dg if c in ver and c in chk_all]
    return {"missing_verifier": miss_v, "missing_checker_in_120": miss_c, "both_graded": both}


def blocks(rows, cont, ver, chk_all, dg, audit, labs, drop_paper=None, B=A.B, seed=A.SEED,
           excl_v=EXCL_VERIFIER, excl_c=EXCL_CHECKER):
    keep = (lambda c: c[0] != drop_paper) if drop_paper else (lambda c: True)
    rows_k = {c: r for c, r in rows.items() if keep(c)}
    ver_k = {c: v for c, v in ver.items() if keep(c)}
    dg_k = [c for c in dg if keep(c)]
    cov = coverage(rows_k, ver_k, chk_all, dg_k, excl_v, excl_c)
    both = cov["both_graded"]
    chk = {c: chk_all[c] for c in both}
    res = {"dropped_paper": drop_paper, "coverage": {"double_graded": len(dg_k), "both_graded": len(both),
           "missing_verifier": [list(c) for c in cov["missing_verifier"]],
           "missing_checker_in_120": [list(c) for c in cov["missing_checker_in_120"]]}}
    res["kappa_both_graded"] = A._kappa_with_ci(both, ver_k, chk, B, seed)
    both_x = [c for c in both if c[0] != A.W716]
    res["kappa_without_W7160385925"] = A._kappa_with_ci(both_x, ver_k, chk, B, seed)

    # A8-4 audit
    items = [(a["paper"], int(a["n"])) for a in audit if keep((a["paper"], int(a["n"])))]
    agreed = {(a["paper"], int(a["n"])): a["agreed_grade"] for a in audit}
    parity, lab = {}, {}
    for side in ("labeller_a", "labeller_b"):
        ls = labs.get(side) or {"labeller": side, "header": {}, "records": []}
        recs = [dict(r, n=int(r["n"])) for r in ls.get("records") or [] if keep((r["paper"], int(r["n"])))]
        ls = dict(ls, records=recs)
        expected = set(items) if side == "labeller_a" else {(r["paper"], r["n"]) for r in recs}
        chkd = l0_checks.check_labeller_set(ls, A.PINNED_RUBRIC_SHA, expected)
        must(chkd["status"] != "reject", f"{side}: {chkd.get('errors')}")
        parity[side] = chkd
        lab[side] = {(r["paper"], r["n"]): r["grade"] for r in recs}
    for c in items:
        must(c in chk and ver_k[c]["grade"] == chk[c] == agreed[c], f"audit item {c} is not an agreed item")
        must(c not in cont, f"audit item {c} is contaminated")
    usable = [c for c in items if c in lab["labeller_a"] and c in lab["labeller_b"]]
    conf = sum(lab["labeller_a"][c] == agreed[c] and lab["labeller_b"][c] == agreed[c] for c in usable)
    g2 = (conf >= 17) if len(usable) == 20 else None
    if any(v["status"] == "void" for v in parity.values()):
        g2 = "void"
    res["audit"] = {"n_items": len(items), "usable_both_labellers": len(usable), "confirmed_by_both": conf,
                    "unusable": [list(c) for c in items if c not in usable],
                    "labeller_parity": {k: {"status": v["status"], "void_reasons": v.get("void_reasons", [])}
                                        for k, v in parity.items()},
                    "g2_pass": g2,
                    "g2_reading": "void (R2)" if g2 == "void" else
                                  (f"inconclusive ({len(usable)} of 20 usable)" if g2 is None else g2)}

    lean = {c: r["grade"] for c, r in rows_k.items()}
    head = sorted(c for c in rows_k if c not in cont and c in ver_k)
    contam = sorted(c for c in rows_k if c in cont and c in ver_k)
    res["precision_headline"] = A._precision_block(head, rows_k, ver_k, lean)
    res["precision_headline"]["excluded_ungraded"] = {arm: sum(1 for c in rows_k if c not in cont and c not in ver_k
                                                               and rows_k[c]["arm"] == arm) for arm in ("haiku", "opus")}
    res["contaminated_62"] = A._precision_block(contam, rows_k, ver_k, lean)
    res["contaminated_62"]["label"] = A.CONTAMINATED_LABEL
    hk = res["precision_headline"]
    pooled_v1 = hk["arms"]["haiku"]["precision"]
    pooled_drop = hk["round1_same_claims"]["haiku"]["precision"] - pooled_v1
    wc = [c for c in head if c[0] == A.W716 and rows_k[c]["arm"] == "haiku"]
    w_v1 = A._stats([ver_k[c]["grade"] for c in wc])["precision"]
    w_r1 = A._stats([lean[c] for c in wc])["precision"]
    res["predictions"] = {
        "P1": {"haiku_headline_precision_v1": pooled_v1, "threshold": A.ROUND1_HAIKU_PRECISION,
               "holds": pooled_v1 < A.ROUND1_HAIKU_PRECISION},
        "P2": {"pooled_drop": pooled_drop, "W7160385925_haiku_headline_n": len(wc),
               "W7160385925_drop": (w_r1 - w_v1) if wc else None,
               "holds": ((w_r1 - w_v1) > pooled_drop) if wc else None}}
    doubted = sum(v["doubt"] for v in ver_k.values())
    res["load"] = {"verifier_graded": len(ver_k), "doubted": doubted, "doubt_rate": doubted / len(ver_k)}
    k, kx = res["kappa_both_graded"], res["kappa_without_W7160385925"]
    lb = lambda b: b["bootstrap"]["ci95"][0] if b["bootstrap"]["ci95"] else None
    res["decision"] = A.decide(False, lb(k), k["kappa"], g2, lb(kx),
                               g1_inconclusive=k["bootstrap"]["drops_exceed_ceiling"],
                               g3_inconclusive=kx["bootstrap"]["drops_exceed_ceiling"])
    res["decision"]["g1_label"] = f"G1 on {len(both)} of {len(dg_k)} (coverage-reduced)"
    return res


def analyse_a8(bundle, run1=A.RUN1, B=A.B, seed=A.SEED, excl_v=EXCL_VERIFIER, excl_c=EXCL_CHECKER):
    rows = {(r["paper"], r["n"]): r for r in A._round1_rows(Path(run1))}
    claims, cont = sampler.load_inputs(Path(run1))
    must(set(claims) == set(rows) and len(rows) == 387, "keyed claim set")
    ver = {(p, int(n)): v for p, d in bundle["verifier"].items() for n, v in d.items()}
    for c, v in ver.items():
        must(v.get("grade") in A.GRADES and isinstance(v.get("doubt"), bool), f"verifier {c}: {v}")
    dg = sorted((p, int(n)) for p, n in bundle["double_graded"])
    must(dg == sampler.draw(claims, cont, seed=A.SEED)["double_graded"], "double_graded != the committed §4 draw")
    chk_all = {(p, int(n)): g for p, d in bundle["checker"].items() for n, g in d.items()}
    must(set(chk_all) <= set(rows) and all(g in A.GRADES for g in chk_all.values()), "checker grades")
    chk_all = {c: g for c, g in chk_all.items() if c in set(dg)}  # amendment 2/3: only the 120
    out = {"amendment": "amend-8", "frozen_script_sha": A.sha(HERE / "analysis_r11.py")}
    for name, drop in (("with_W1820708574", None), ("without_W1820708574", W182)):
        out[name] = blocks(rows, cont, ver, chk_all, dg, bundle["audit"], bundle["audit_labellers"],
                           drop_paper=drop, B=B, seed=seed, excl_v=excl_v, excl_c=excl_c)
    out["routing_and_tokens"] = bundle.get("routing_and_tokens")
    d1, d2 = out["with_W1820708574"]["decision"]["outcome"], out["without_W1820708574"]["decision"]["outcome"]
    out["c1_decisions_agree"] = d1 == d2
    return out


# ---------------- bundle build (reads committed raw outputs only) ----------------

def build(repo):
    import audit_draw as D
    run1 = Path(repo) / "spikes" / "run1"
    vg, incomplete = D.verifier_grades(run1)
    must(sorted(incomplete) == sorted(EXCL_VERIFIER), f"budget-incomplete != named: {incomplete}")
    doubts = {}
    for p in vg:
        f = (run1 / "s5_r1.1_run" / ("verifier" if p == W182 else "verifier_v2") / f"{p}.out")
        for line in f.read_text().splitlines():
            if line.strip() == "GRADES-END":
                break
            o = json.loads(line)
            if "n" in o:
                doubts[(p, o["n"])] = bool(o.get("doubt"))
    ver = {p: {str(n): {"grade": g, "doubt": doubts[(p, n)]} for n, g in d.items()} for p, d in vg.items()}
    claims, cont = sampler.load_inputs(run1)
    dg = sampler.draw(claims, cont, seed=A.SEED)["double_graded"]
    parse = D.load_parser(repo)
    chk = {}
    for p in sorted({c[0] for c in dg}):
        if p in EXCL_CHECKER:
            continue
        ns = [c[1] for c in dg if c[0] == p]
        chk[p] = {str(n): g for n, g in D.checker_grades(repo, p, parse, ns).items()}
    ad = json.loads((run1 / "s5_r1.1_run" / "audit_draw_r11.json").read_text())
    audit = [{"paper": i["paper"], "n": i["n"], "agreed_grade": i["agreed_grade"]} for i in ad["items"]]
    la = json.loads((run1 / "s5_r1.1_run" / "audit_labels" / "oppenheimer_audit_labels_r11.json").read_text())
    lab_a = {"labeller": la["header"]["labeller"], "header": la["header"], "records": la["records"]}
    recs_b, hdr_b = [], None
    for p in sorted({a["paper"] for a in audit}):
        g = subprocess.run(["git", "-C", str(repo), "show", f"{AUDIT_REF}:spikes/run1/s5_r1.1_audit/{p}.grades.json"],
                           capture_output=True, text=True)
        if g.returncode != 0:
            continue  # PARSE_FAILED paper: no grades file (listed as unusable in the output)
        m = json.loads(subprocess.run(["git", "-C", str(repo), "show", f"{AUDIT_REF}:spikes/run1/s5_r1.1_audit/{p}.meta.json"],
                                      check=True, capture_output=True, text=True).stdout)
        h = {"labeller": "gemini-audit-labeller-v1", "blind": m["blind"], "rubric_sha": m["rubric_sha"], "prompt_sha": m["prompt_sha"]}
        must(hdr_b in (None, h), "labeller_b headers differ across papers")
        hdr_b = h
        recs_b += [{"paper": p, "n": int(n), "grade": gr} for n, gr in json.loads(g.stdout).items()]
    lab_b = {"labeller": "gemini-audit-labeller-v1", "header": hdr_b or {}, "records": recs_b}
    return {"verifier": ver, "checker": chk, "double_graded": [list(c) for c in dg], "audit": audit,
            "audit_labellers": {"labeller_a": lab_a, "labeller_b": lab_b}}


def main(argv):
    if len(argv) >= 3 and argv[1] == "build":
        sys.stdout.write(json.dumps(build(argv[2]), indent=1, sort_keys=True) + "\n"); return 0
    if len(argv) >= 3 and argv[1] == "run":
        b = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        sys.stdout.write(json.dumps(analyse_a8(b), indent=1, sort_keys=True) + "\n"); return 0
    sys.stderr.write(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
