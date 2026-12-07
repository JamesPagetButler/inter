#!/usr/bin/env python3
"""Round 1.2a line B, T2: calibration draw (pre-reg s2.1 + r40 + r41, frozen; director packet transcription).

Two halves, cal-in and cal-out. For each half, the half's own pool is ordered by
sha256(SEED + tag + id) ascending (hex digest of the UTF-8 concatenation). Rank 1 = the
cluster seed; then the seed's UNDIRECTED in-pool citation neighbours (an edge in either
direction), in that same hash order; then the non-neighbours ("fallback"), in hash order.
7 ids per half: ranks 1-5 paper, ranks 6-7 reserve.

Pools:
  cal-in  = the ids in r1.2a_calin_18_ids.txt
  cal-out = the 100-id manifest, minus round 1.1's double_graded papers (analysis_bundle_a8.json),
            minus the EXCLUSION SET (union of W-ids in the three r1.2a draw_result.json files and
            snapshots-1/manifest.json; arXiv-form records are normalised by their own `wid` field).

Every input is a pinned file, read by sha256 (and size where pinned). Any mismatch REFUSES:
non-zero exit, no output written. No network. Standard library only.
An input source is a filesystem path or `git:<ref>:<path>` (read with `git show`, never a checkout).

Refusals also cover (T2 fix round): a draw_result.json already present in --out (never overwritten),
and an edge file whose `host` is not https://api.openalex.org/works or whose `n_ids` is not 100.

Record notes:
  (a) The `git:` default sources name LOCAL branches (`contextus-spike/gate0-replay`,
      `qbp-architecture/r11-components`). On a fresh clone they fail closed (REFUSE: cannot read)
      until those refs exist locally. Create/fetch the refs; never repoint the pins.
  (b) --expect-overlap defaults to 0 and is the operator's argument. Run recipe: run with the
      default; if it refuses, post the reported overlap count; never re-run with
      --expect-overlap N without a ruling.

Usage:
  r1.2a_t2_draw.py --edges PATH --edges-sha SHA [--edges-size N] --out DIR
                   [--calin SRC --calin-sha SHA --calin-size N|-]
                   [--manifest SRC --manifest-sha SHA --manifest-size N|-]
                   [--a8 SRC --a8-sha SHA --a8-size N|-]
                   [--excl SRC SHA SIZE|-]x4   (given -> replaces all four defaults)
                   [--expect-overlap N]        (exclusion-set overlap with the manifest; default 0)
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

SEED = "7553adf79b678a7a"
TAG_IN, TAG_OUT = "cal-in", "cal-out"
K, N_PAPER = 7, 5
RUN1 = Path(__file__).resolve().parent
REPO = RUN1.parent.parent
_G0 = "git:contextus-spike/gate0-replay:spikes/run1/r1.2a/"

# Default pins (the real inputs). Size None = not pinned by the pre-reg packet.
PIN_CALIN = (str(RUN1 / "r1.2a_calin_18_ids.txt"), "996f174bec74731f14841a60a4d879006d5af5fc60028ecc553c21c5da769d8a", None)
PIN_MANIFEST = (str(RUN1 / "s4_corpus_manifest_100.json"), "0446031c71dce9cc050473f0d9ef825c9c49c44fb092fd46e06e2d0290c1130e", None)
PIN_A8 = ("git:qbp-architecture/r11-components:spikes/run1/s5_r1.1_run/analysis_bundle_a8.json",
          "b71eca89478949c872e5521360a5e43ca7de5b2607cd34f38a0469c89715a4a0", 34676)
PIN_EXCL = (
    (_G0 + "draw/out/draw_result.json", "71542af3725112386a06a066ad204316f9cbe4bfb9ba6bb897be55321329b722", 10253),
    (_G0 + "draw/out-a1/draw_result.json", "542711375b877c2df26dfb168e1ba001868c9dd6c18781226f7f5de68ad77e12", 11147),
    (_G0 + "draw/out-a2/draw_result.json", "3e39de35bb25c66bd36df2e64166fe38cef1a2341686d2934e61ee2dcbec6a1f", 11893),
    (_G0 + "snapshots-1/manifest.json", "dfea5b6810e824f10264400d678300e4de37619ecfaa7d1226a20ec8c506b256", 12220),
)
_WID = re.compile(r"^(?:https://openalex\.org/)?(W\d+)$")


def refuse(msg):
    sys.stderr.write("REFUSE: " + msg + "\n")
    raise SystemExit(2)


def read_pinned(src, sha, size):
    if src.startswith("git:"):
        ref, _, path = src[4:].partition(":")
        r = subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:{path}"], capture_output=True)
        if r.returncode != 0:
            refuse(f"cannot read {src}")
        b = r.stdout
    else:
        try:
            b = Path(src).read_bytes()
        except OSError as e:
            refuse(f"cannot read {src}: {e}")
    if size is not None and len(b) != int(size):
        refuse(f"size mismatch {src}: {len(b)} != {size}")
    if hashlib.sha256(b).hexdigest() != sha:
        refuse(f"sha256 mismatch {src}")
    return b


def wid(x, where):
    m = _WID.match(x) if isinstance(x, str) else None
    if not m:
        refuse(f"not a W-id in {where}: {str(x)[:40]}")
    return m.group(1)


def exclusion_ids(obj, where):
    out, stack = set(), [obj]
    while stack:
        o = stack.pop()
        if isinstance(o, dict):
            if "wid" in o:
                out.add(wid(o["wid"], where))
            elif "arxiv" in o:
                refuse(f"arXiv-form record without its own wid in {where}")
            stack.extend(o.values())
        elif isinstance(o, list):
            stack.extend(o)
    return out


def _h(tag, i):
    return hashlib.sha256((SEED + tag + i).encode("utf-8")).hexdigest()


def order(pool, tag):
    return sorted(pool, key=lambda i: _h(tag, i))


def draw_half(pool, tag, edges):
    o = order(pool, tag)
    if len(o) < K:
        refuse(f"{tag} pool has {len(o)} ids (< {K})")
    seed = o[0]
    nb = {b for a, b in edges if a == seed} | {a for a, b in edges if b == seed}
    nb = (nb & pool) - {seed}
    nb_ranked = [i for i in o[1:] if i in nb]  # M7-anchor: neighbours in HASH order, never id order
    ranked = [seed] + nb_ranked + [i for i in o[1:] if i not in nb]
    picked = ranked[:K]
    items = []
    for r, i in enumerate(picked, 1):
        items.append({"rank": r, "id": i, "role": "paper" if r <= N_PAPER else "reserve",
                      "seed": r == 1, "link": "seed" if r == 1 else ("neighbour" if i in nb else "fallback")})
    return items, len(nb)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--edges", required=True); ap.add_argument("--edges-sha", required=True); ap.add_argument("--edges-size")
    ap.add_argument("--out", required=True)
    for n, (src, sha, size) in (("calin", PIN_CALIN), ("manifest", PIN_MANIFEST), ("a8", PIN_A8)):
        ap.add_argument(f"--{n}", default=src); ap.add_argument(f"--{n}-sha", default=sha)
        ap.add_argument(f"--{n}-size", default="-" if size is None else str(size))
    ap.add_argument("--excl", nargs=3, action="append", metavar=("SRC", "SHA", "SIZE"))
    ap.add_argument("--expect-overlap", type=int, default=0)
    a = ap.parse_args(argv)
    sz = lambda s: None if s in (None, "-") else int(s)
    excl_pins = [tuple(x) for x in a.excl] if a.excl else [tuple(x) for x in PIN_EXCL]
    if len(excl_pins) != 4:
        refuse(f"exclusion set needs exactly 4 files, got {len(excl_pins)}")
    if (Path(a.out) / "draw_result.json").exists():  # M8-anchor
        refuse("draw_result.json already exists in --out; refusing to overwrite")

    calin_b = read_pinned(a.calin, a.calin_sha, sz(a.calin_size))
    man_b = read_pinned(a.manifest, a.manifest_sha, sz(a.manifest_size))
    a8_b = read_pinned(a.a8, a.a8_sha, sz(a.a8_size))
    excl_b = [read_pinned(s, h, sz(n)) for s, h, n in excl_pins]
    edges_b = read_pinned(a.edges, a.edges_sha, sz(a.edges_size))

    cin_list = [wid(x, "cal-in list") for x in calin_b.decode().split()]
    man = json.loads(man_b)
    man_list = [wid(x, "manifest") for x in man["math"] + man["physics"]]
    if len(set(cin_list)) != len(cin_list) or len(set(man_list)) != len(man_list):
        refuse("duplicate ids in cal-in list or manifest")
    cin, man_ids = set(cin_list), set(man_list)
    dg = {wid(p, "a8 double_graded") for p, _n in json.loads(a8_b)["double_graded"]}
    excl = set()
    for (s, _h2, _n), b in zip(excl_pins, excl_b):
        excl |= exclusion_ids(json.loads(b), s)
    ej = json.loads(edges_b)
    if not (isinstance(ej, dict) and {"fetched_utc", "host", "n_ids", "edges"} <= set(ej)):
        refuse("edge file is not in the T1 artifact format")
    if ej["host"] != "https://api.openalex.org/works" or ej["n_ids"] != 100:  # M9-anchor
        refuse(f"edge file host/n_ids wrong: host={str(ej['host'])[:60]!r} n_ids={str(ej['n_ids'])[:20]}")
    edges = [(wid(c, "edges"), wid(d, "edges")) for c, d in ej["edges"]]

    overlap = len(excl & man_ids)
    if overlap != a.expect_overlap:  # (a)
        refuse(f"exclusion-set overlap with manifest is {overlap}, expected {a.expect_overlap}")
    cout = man_ids - dg - excl
    both = cin & cout
    if both:  # (b)
        refuse(f"cal-in and cal-out pools are not disjoint ({len(both)} shared)")

    in_items, in_nb = draw_half(cin, TAG_IN, edges)
    out_items, out_nb = draw_half(cout, TAG_OUT, edges)
    counts = {"cal_in_pool": len(cin), "manifest_ids": len(man_ids), "r11_double_graded_papers": len(dg),
              "r11_removed_from_manifest": len(dg & man_ids), "exclusion_ids": len(excl),
              "exclusion_overlap_with_manifest": overlap, "cal_out_pool": len(cout),
              "cal_in_cal_out_overlap": len(both), "edges": len(edges),
              "cal_in_seed_neighbours_in_pool": in_nb, "cal_out_seed_neighbours_in_pool": out_nb}
    result = {"rule": "pre-reg s2.1 + r40 + r41: sha256(seed+tag+id) asc; seed, undirected in-pool neighbours, fallback; 5 paper + 2 reserve",
              "seed": SEED, "k": K,
              "inputs": {"calin": [a.calin_sha], "manifest": [a.manifest_sha], "a8": [a.a8_sha],
                         "exclusion": [h for _s, h, _n in excl_pins], "edges": [a.edges_sha]},
              "assertions": {"a_exclusion_overlap_with_manifest": overlap, "a_expected": a.expect_overlap,
                             "b_pools_disjoint": True, "c_pool_counts": {"cal-in": len(cin), "cal-out": len(cout)}},
              "counts": counts, "halves": {TAG_IN: in_items, TAG_OUT: out_items}}
    data = (json.dumps(result, indent=1, sort_keys=True) + "\n").encode()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "draw_result.json").write_bytes(data)
    print(json.dumps(counts, sort_keys=True))
    print("draw_result.json sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
