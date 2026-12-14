"""Line L4 item 1 (packet #41; spec L4 rev3 item 1): the seeded audit preselection.

Over the extraction CENSUS, claim_id = paper + "/" + str(n); a claim is preselected when the first
8 hex digits of sha256(SEED + "audit" + claim_id), as an integer / 16**8, are < THRESHOLD (0.10).
The SEED is an argument, never written to a file (only its sha256). `write_preselection` writes
audit-preselection.json (rule, seed sha256, census sha256 over the sorted ids, the preselected ids,
the threshold) and REFUSES if any grading output path already exists: it is committed before
grading. The audit set = the preselected claims whose final outcome is `agreed` (a function over
L3 results); the sealed-agreement count is reported alongside. Build only: no model call, and no
statistic is computed here."""
import hashlib
import json
from pathlib import Path

THRESHOLD = 0.10  # A5-anchor
TAG = "audit"  # A2-anchor
RULE = ("preselected iff int(sha256(SEED + 'audit' + claim_id)[:8], 16) / 16**8 < 0.10; "
        "claim_id = paper + '/' + str(n); over the extraction census; committed before grading")


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")  # D1-anchor


def _h(seed, tag, i):
    return hashlib.sha256((seed + tag + i).encode("utf-8")).hexdigest()


def claim_id(paper, n):
    return f"{paper}/{n}"


def census_ids(census):
    ids = [claim_id(r["paper"], r["n"]) for r in census]
    if len(set(ids)) != len(ids):
        raise ValueError("census: duplicate claim id")
    return sorted(ids)  # A1-anchor


def u(seed, cid):
    return int(_h(seed, TAG, cid)[:8], 16) / 16 ** 8


def preselect(seed, census):
    if not isinstance(seed, str) or not seed:
        raise ValueError("SEED required (an argument, never a file)")
    return [c for c in census_ids(census) if u(seed, c) < THRESHOLD]


def preselection_record(seed, census):
    ids = census_ids(census)
    return {"rule": RULE, "domain_tag": TAG, "threshold": THRESHOLD,
            "seed_sha256": sha256(seed.encode("utf-8")), "census_n": len(ids),
            "census_sha256": sha256("\n".join(ids).encode("utf-8")),
            "preselected": preselect(seed, census)}


def write_preselection(path, seed, census, grading_outputs):
    """Write audit-preselection.json; refuse once grading has produced any output."""
    if not grading_outputs:
        raise ValueError("grading output paths required (the preselection precedes grading)")
    for g in grading_outputs:
        if Path(g).exists():  # A4-anchor
            raise FileExistsError(f"grading output {g} exists: the preselection must be committed before grading")
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} exists: written once")
    b = canonical(preselection_record(seed, census))
    path.write_bytes(b)
    return sha256(b)


def agreed(results):
    """{paper: L3 run_paper result} -> claim ids whose final outcome is `agreed`."""
    out = set()
    for p, r in results.items():
        for row in r["final"]:
            if row["outcome"] == "agreed":  # A3-anchor
                out.add(claim_id(p, row["n"]))
    return out


def audit_set(pre, results):
    ag = agreed(results)
    return [c for c in pre if c in ag]


def sealed_agreement(pre, results):
    """Preselected claims whose two SEALED grades at the final step are equal (before resolution)."""
    pres, n = set(pre), 0
    for p, r in results.items():
        for row in r["final"]:
            if claim_id(p, row["n"]) not in pres:
                continue
            gs = [{x["n"]: x for x in r["rows"][row["step"]][g]}.get(row["n"], {}) for g in r["graders"]]
            if all(x.get("status") == "graded" for x in gs) and len({x["grade"] for x in gs}) == 1:
                n += 1
    return n


def audit_report(pre, results):
    s = audit_set(pre, results)
    return {"preselected_n": len(pre), "audit_n": len(s), "audit": s,
            "sealed_agreement_n": sealed_agreement(pre, results)}
