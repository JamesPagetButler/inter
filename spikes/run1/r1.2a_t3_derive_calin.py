#!/usr/bin/env python3
"""T3: derive the usable cal-in paper ids from analysis_bundle_a8.json (stdlib only; run with python3 -I).

Rule: `double_graded` lists (paper, n) pairs; a paper is usable iff EVERY one of its
pairs has a grade in both `checker[paper][n]` (str) and `verifier[paper][n]["grade"]`.
Prints counts and ids only; never prints file contents.
"""
import hashlib, json, os, subprocess, sys

PATH = "spikes/run1/s5_r1.1_run/analysis_bundle_a8.json"
PIN_SHA = "b71eca89478949c872e5521360a5e43ca7de5b2607cd34f38a0469c89715a4a0"
PIN_SIZE = 34676
REFS = ["qbp-architecture/r11-components", "origin/qbp-architecture/r11-components"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r1.2a_calin_18_ids.txt")


def load():
    for ref in REFS:
        r = subprocess.run(["git", "show", f"{ref}:{PATH}"], capture_output=True)
        if r.returncode == 0:
            return ref, r.stdout
    sys.exit("source not found on any ref")


def graded(table, paper, n):
    # checker entries are grade strings; verifier entries are {"grade": str, "doubt": bool}.
    g = table.get(paper, {}).get(str(n))
    if isinstance(g, dict):
        g = g.get("grade")
    return isinstance(g, str) and g.strip() != ""


def main():
    ref, raw = load()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != PIN_SHA or len(raw) != PIN_SIZE:
        sys.exit(f"PIN MISMATCH: size {len(raw)} sha256 {sha}")
    d = json.loads(raw)
    checker, verifier, pairs = d["checker"], d["verifier"], d["double_graded"]
    papers = {}
    both = 0
    for paper, n in pairs:
        ok = graded(checker, paper, n) and graded(verifier, paper, n)
        both += ok
        papers.setdefault(paper, []).append(ok)
    usable = sorted(p for p, oks in papers.items() if all(oks))
    missing = sorted(p for p in papers if p not in usable)
    body = "\n".join(usable) + "\n"
    with open(OUT, "w") as f:
        f.write(body)
    print(f"source ref {ref}; sha256 OK ({sha}); size {len(raw)}")
    print(f"pairs total {len(pairs)}; graded by both {both}")
    print(f"papers total {len(papers)}; usable {len(usable)}")
    print("missing " + " ".join(missing))
    print(f"list sha256 {hashlib.sha256(body.encode()).hexdigest()}")


if __name__ == "__main__":
    main()
