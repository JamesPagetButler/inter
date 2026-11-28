#!/usr/bin/env python3
"""Round 1.1 agreed-item audit draw (pre-reg C4 / G2; director ruling, spike channel seq 413; cartan gate-8 list seq 415).

Agreed = verifier grade == checker double-graded grade exactly (A-R2), over the double-graded claims that have both.
Excluded: budget-incomplete papers, and papers whose checker answer the frozen parser rejects (L0 reject, listed). W1820708574 (verifier-v1 dispatch, C1) is included and flagged.
Draw: sort agreed (paper, n); numpy.default_rng(SEED).choice(len, 20, replace=False); output sorted.
The draw reads grade values only to compute the agreed flag; the output carries only (paper, n, agreed_grade, flags).
"""
import hashlib, json, subprocess, sys, tempfile, importlib.util
from pathlib import Path
import numpy as np

SEED = 251117
K = 20
RUN1 = Path(__file__).resolve().parent.parent
PARSER_COMMIT, PARSER_PATH = "4448e85", "spikes/run1/checker_v1.py"
PARSER_SHA = "5f2997e15f2e87ab6f36d386197994b3b61e6ebaa09b5a996cc7e736290d0eb5"
CHECKER_COMMIT = "839468d"
V1_FLAGGED = {"W1820708574"}


def load_parser(repo):
    src = subprocess.run(["git", "-C", str(repo), "show", f"{PARSER_COMMIT}:{PARSER_PATH}"], check=True, capture_output=True).stdout
    if hashlib.sha256(src).hexdigest() != PARSER_SHA:
        raise SystemExit("checker_v1.py parser sha mismatch")
    d = tempfile.mkdtemp(); p = Path(d) / "checker_v1.py"; p.write_bytes(src)
    spec = importlib.util.spec_from_file_location("checker_v1_pinned", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.parse_grade_lines


def verifier_grades(run1):
    out, incomplete = {}, []
    files = {}
    for meta in sorted((run1 / "s5_r1.1_run" / "verifier_v2").glob("*.meta.json")):
        m = json.loads(meta.read_text()); files[m["paper"]] = (meta.with_name(m["paper"] + ".out"), m)
    m = json.loads((run1 / "s5_r1.1_run" / "verifier" / "W1820708574.meta.json").read_text())
    files["W1820708574"] = (run1 / "s5_r1.1_run" / "verifier" / "W1820708574.out", m)
    for p, (f, m) in files.items():
        if m["api_calls"] > 2 or m["sum_all"] > 110000:
            incomplete.append(p); continue
        g = {}
        for line in f.read_text().splitlines():
            if line.strip() == "GRADES-END": break
            o = json.loads(line)
            if "n" in o: g[o["n"]] = o["grade"]
        out[p] = g
    return out, sorted(incomplete)


def checker_grades(repo, paper, parse, ns):
    txt = subprocess.run(["git", "-C", str(repo), "show", f"{CHECKER_COMMIT}:spikes/run1/s5_r1.1_checker/{paper}.answer_RAW.txt"],
                         check=True, capture_output=True, text=True).stdout
    grades, _ = _parse_subset(parse, txt, ns)
    return grades


def _parse_subset(parse, txt, ns):
    # The checker graded every claim in the input; parse with the full n-set it emitted, then keep the double-graded ns.
    import re
    all_ns = {int(x) for x in re.findall(r'"n"\s*:\s*(\d+)', txt.split("GRADES-END")[0])}
    grades, defenced = parse(txt, all_ns)
    return {n: grades[n] for n in ns}, defenced


def agreed_items(dg, ver, chk):
    items = []
    for p, n in sorted(dg):
        if p not in ver or n not in ver[p] or p not in chk: continue
        if ver[p][n] == chk[p][n]:
            items.append((p, n, ver[p][n]))
    return items


def draw(items, seed=SEED, k=K):
    items = sorted(items)
    if len(items) < k:
        raise SystemExit(f"only {len(items)} agreed items (< {k}); stop")
    idx = np.random.default_rng(seed).choice(len(items), size=k, replace=False)
    return sorted(items[i] for i in idx)


def main(argv):
    repo = RUN1.parent.parent
    samples = json.loads(subprocess.run(["git", "-C", str(repo), "show", "d4360f6:spikes/run1/r1.1/samples_r1.1.json"], check=True, capture_output=True, text=True).stdout)
    dg = [tuple(x) for x in samples["double_graded"]]
    ver, incomplete = verifier_grades(RUN1)
    parse = load_parser(repo)
    papers = sorted({p for p, _ in dg} - set(incomplete))
    chk, checker_l0_reject = {}, []
    for p in papers:
        try:
            chk[p] = checker_grades(repo, p, parse, {n for q, n in dg if q == p})
        except SystemExit as e:  # frozen parser rejects (e.g. a one-ended fence): L0 reject, recorded, never repaired
            checker_l0_reject.append({"paper": p, "reason": str(e)[:160]})
    agreed = agreed_items(dg, ver, chk)
    both = sum(1 for p, n in dg if p in ver and n in ver[p] and p in chk)
    picked = draw(agreed)
    out = {"seed": SEED, "k": K, "both_graded": both, "agreed_count": len(agreed), "budget_incomplete": incomplete, "checker_l0_reject": checker_l0_reject,
           "items": [{"paper": p, "n": n, "agreed_grade": g, "c1_v1_flag": p in V1_FLAGGED} for p, n, g in picked]}
    Path(argv[1]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "items"}), "drawn", len(picked))


if __name__ == "__main__":
    main(sys.argv)
