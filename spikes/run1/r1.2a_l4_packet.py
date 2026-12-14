"""Line L4 items 2-3 (packet #41; spec L4 rev3 items 2-3): the blind tiebreak and audit packets.

One FILE per item, `item-<id>.json`, id = sha256(SEED + "item" + claim_id)[:12] (opaque, no route
prefix). An item holds the claim line from L3's own `claim_line` (claim fields, span_check,
context, citation_markers) at the LARGER of the two graders' stop steps (`context_step` recorded,
`context_sha256` logged), a `mode` (tiebreak / audit, the field the pinned adjudicator prompt
requires), and in tiebreak mode the two post-resolution candidates {grade, reason} in the order
of sha256(SEED + "order" + claim_id) parity, grader identity absent. Audit items carry NO grades
(the pinned prompt wins over the spec's "two identical grades"). manifest.json maps id -> packet
sha256 (and the claim it belongs to, for ingest; the manifest is never dispatched), lists items
by sha256(SEED + "list" + id), logs the seed and DISCLOSES that the route is inferable.
`assert_packet` raises on a sha mismatch and is called at dispatch. Build only: no model call."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


A = _load("r1.2a_l4_audit.py", "r1_2a_l4_audit_pk")
C = _load("r1.2a_l3_call.py", "r1_2a_l3_call_pk")
STEPS = C.STEPS
sha256 = A.sha256
EXTRA_KEYS = ("span_check", "context", "citation_markers", "context_step", "context_sha256", "mode",
              "candidates")
ITEM_KEYS = frozenset(C.CLAIM_FIELDS + EXTRA_KEYS)
ID_RULE = "id = sha256(SEED + 'item' + claim_id)[:12] (hex); opaque, no route prefix"
ORDER_RULE = ("tiebreak candidates in grader order, reversed iff int(sha256(SEED + 'order' + claim_id), 16) "
              "is odd; grader identity absent")
LIST_RULE = "items listed by sha256(SEED + 'list' + id) ascending; never grouped by route"
DISCLOSURE = ("Route disclosure (spec L4 item 3): no field names the route and ids do not encode it, "
              "but the pinned adjudicator prompt requires a `mode` field (tiebreak / audit), and a "
              "tiebreak item shows two different candidate grades while an audit item shows none, so "
              "the route is inferable by the adjudicator. This is disclosed, not claimed away.")


def item_id(seed, cid):
    return A._h(seed, "item", cid)[:12]


def stop_step(result, g, n):
    last = None
    for s in STEPS:
        if any(x["n"] == n for x in result["rows"].get(s, {}).get(g, [])):
            last = s
    return last


def context_step(result, n):
    """The larger of the two graders' stop steps (they coincide in L3's single-highest design)."""
    stops = [stop_step(result, g, n) for g in result["graders"]]
    if None in stops:
        raise ValueError(f"claim {n}: a grader has no row at any step")
    return max(stops, key=STEPS.index)  # P3-anchor


def _base(paper, claim, rec, step):
    if not rec.get(step):
        raise ValueError(f"claim {claim['n']}: no context at {step}")
    line = json.loads(C.claim_line(paper, claim, rec, step))
    line["context"] = C.step_context(paper, [tuple(x) for x in rec[step]])  # P4-anchor
    line["context_step"] = step
    line["context_sha256"] = sha256(line["context"].encode("utf-8"))
    return line


FALLBACK_NOTE = ("tiebreak claims whose L3 result carries no revised_reasons (written before the "
                 "choice-2 fix, cartan seq 1610): each candidate there shows its grader's sealed reason "
                 "at its stop step, not a resolution reason")


class Items(dict):
    """build()'s result {id: (claim_id, item)}, plus `reason_fallback`: the tiebreak claims whose
    L3 result had no revised_reasons (listed in the manifest by write_packets)."""

    def __init__(self):
        super().__init__()
        self.reason_fallback = []


def candidates(seed, cid, result, n, fallback=None):
    """The two POST-RESOLUTION grades (revised where the resolution round revised them). Each
    carries that grader's RESOLUTION reason when its `revised_changed` is True, else its sealed
    reason at its stop step (cartan seq 1610 choice 2: never a grade Y beside a reason written
    to argue X). A result with no `revised_reasons` falls back to the sealed reason and the claim
    is appended to `fallback`. Identity stripped; seeded order."""
    final = {r["n"]: r for r in result["final"]}[n]
    rr = final.get("revised_reasons")
    rc = final.get("revised_changed") or {}
    if rr is None and fallback is not None:
        fallback.append(cid)
    out = []
    for g in result["graders"]:
        row = {x["n"]: x for x in result["rows"][stop_step(result, g, n)][g]}[n]
        grade = (final.get("revised") or {}).get(g, row["grade"])
        changed = rc.get(g) is True  # P9-anchor
        reason = rr[g] if rr is not None and changed else row["reason"]  # P8-anchor
        out.append({"grade": grade, "reason": reason})  # P6-anchor
    flip = int(A._h(seed, "order", cid), 16) % 2 == 1  # P5-anchor
    return out[::-1] if flip else out


def _finish(it):
    return it  # R1-anchor


def build(seed, papers, audit):
    """papers: {paper_id: {"paper", "claims", "recs", "result"}}; audit: the audit-set claim ids.
    -> {id: (claim_id, item)}."""
    if not isinstance(seed, str) or not seed:
        raise ValueError("seed required")
    audit, items = set(audit), Items()
    for pid in sorted(papers):
        d = papers[pid]
        r = d["result"]
        by_c = {c["n"]: c for c in d["claims"]}
        by_r = {x["id"]: x for x in d["recs"]}
        for n in r["tiebreak"]:
            cid = A.claim_id(pid, n)
            iid = item_id(seed, cid)  # R2-anchor
            it = _base(d["paper"], by_c[n], by_r[n], context_step(r, n))
            it["mode"] = "tiebreak"
            it["candidates"] = candidates(seed, cid, r, n, items.reason_fallback)
            if iid in items:
                raise ValueError(f"id collision {iid}")
            items[iid] = (cid, _finish(it))
        for row in r["final"]:
            cid = A.claim_id(pid, row["n"])
            if cid not in audit:
                continue
            if row["outcome"] != "agreed":
                raise ValueError(f"{cid}: audit item not agreed ({row['outcome']})")
            iid = item_id(seed, cid)
            it = _base(d["paper"], by_c[row["n"]], by_r[row["n"]], context_step(r, row["n"]))
            it["mode"] = "audit"
            if iid in items:
                raise ValueError(f"id collision {iid}")
            items[iid] = (cid, _finish(it))
    return items


def write_packets(outdir, seed, items):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=False)
    blobs = {iid: A.canonical(it) for iid, (cid, it) in items.items()}
    order = sorted(items, key=lambda i: A._h(seed, "list", i))  # R3-anchor
    for iid in order:
        (outdir / f"item-{iid}.json").write_bytes(blobs[iid])  # P1-anchor
    man = {"items": [{"id": i, "claim": items[i][0], "sha256": sha256(blobs[i])} for i in order],
           "id_rule": ID_RULE, "order_rule": ORDER_RULE, "list_rule": LIST_RULE, "disclosure": DISCLOSURE}
    man["reason_fallback"] = {"claims": sorted(getattr(items, "reason_fallback", [])),
                              "note": FALLBACK_NOTE}
    man["seed"] = seed  # P7-anchor
    mb = A.canonical(man)
    (outdir / "manifest.json").write_bytes(mb)
    return sha256(mb)


def assert_packet(path, sha):
    got = sha256(Path(path).read_bytes())
    if got != sha:  # P2-anchor
        raise ValueError(f"packet {Path(path).name}: sha256 {got} != manifest {sha}")
    return got


def dispatch_packet(outdir, iid):
    """The packet bytes for dispatch, asserted against the manifest first."""
    outdir = Path(outdir)
    man = json.loads((outdir / "manifest.json").read_bytes())
    ent = {e["id"]: e for e in man["items"]}[iid]
    p = outdir / f"item-{iid}.json"
    assert_packet(p, ent["sha256"])
    return p.read_bytes()
