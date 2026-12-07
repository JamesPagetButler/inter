#!/usr/bin/env python3
"""r1.2a T4 -- snapshot-plan adapter (build only; fixture-tested, NOT run on real data).

Bridges the T2 draw result (draw_result.json: halves["cal-in"/"cal-out"], each exactly 7 rows
{rank, id, role, seed, link}; ranks 1-5 role "paper", ranks 6-7 role "reserve") to the input
format of r1.2a/snapshot_fetch.py: {"vocabulary": [rows], "reserve": [rows]}, rows
{"rank", "wid", "arxiv": [arxiv_id]} (the fetch tool fetches r["arxiv"][0] and copies rank + wid
into its manifest). Each emitted row is {rank, wid, arxiv: [id], half, draw_rank, link}; ranks are
the draw's own ranks, never renumbered.

arXiv ids: taken from the ROUND-1 mapping spikes/run1/text_cache_manifest.jsonl and used AS-IS.
Only openalex_id -> arxiv_id is read (the "https://openalex.org/" prefix is stripped); the
mapping's `status` field is NEVER read. A draw id with no row, a null/missing arxiv_id, or
several rows giving different values is a refusal. Both inputs are pinned by size AND sha256.

Binding notes for the run:
 (a) the "vocabulary" key in every output file is a FORMAT key of snapshot_fetch.py only; it is
     NOT section 2.3's vocabulary set.
 (b) reserves are fetched only to replace a paper that the fetch tool ITSELF logged
     `unavailable`, and at most 4 reserves are fetched in total (deming seq 896/993).
 (c) the 10 papers and 4 reserves in fetch_plan.json are the whole fetch; no other id is fetched.

Run recipe (not executed by this build):
  1. python3 spikes/run1/r1.2a_t4_snapshot_plan.py --draw <draw_result.json> \
        --draw-size <bytes> --draw-sha256 <hex> --out <fresh-plan-dir>
     (refuses if <fresh-plan-dir> exists; prints fetch_plan.json's sha256 -- record it.)
  2. For each half H in cal-in, cal-out: run snapshot_fetch.py's run mode on
     <plan-dir>/papers-H.json into snapshots-cal/H-papers (a fresh, empty dir).
  3. Only for a paper of half H that step 2 logged `unavailable`: a reserve may only replace a
     paper in its OWN half, in rank order (6 then 7): fetch reserve-H-6.json into
     snapshots-cal/H-reserve-6, and reserve-H-7.json into snapshots-cal/H-reserve-7 only if a
     second paper of H is unavailable (or reserve 6 itself is). Never more than 4 reserves.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

OA = "https://openalex.org/"
HALVES = ("cal-in", "cal-out")
K, N_PAPER = 7, 5
DEFAULT_MAP = "spikes/run1/text_cache_manifest.jsonl"
DEFAULT_MAP_SIZE = 37474
DEFAULT_MAP_SHA = "0d98966d972d9d87cc5d6caf4457a70db57aa5886f57feb8f26d2f3cd6d4636f"
SNAP_ROOT = "snapshots-cal"
MAX_RESERVES = 4


def refuse(msg: str):
    print(f"refusing: {msg}", file=sys.stderr)
    sys.exit(2)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def wid_of(x) -> str:
    if not isinstance(x, str) or not x:
        refuse(f"bad OpenAlex id {x!r}")
    return x[len(OA):] if x.startswith(OA) else x


def load_mapping(b: bytes) -> dict:
    m: dict = {}
    for n, line in enumerate(b.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            refuse(f"mapping line {n} is not JSON")
        if not isinstance(row, dict) or "openalex_id" not in row:
            refuse(f"mapping line {n} has no openalex_id")
        wid = wid_of(row["openalex_id"])
        aid = row.get("arxiv_id")  # openalex_id -> arxiv_id ONLY; `status` is never read
        if aid is not None and not isinstance(aid, str):
            refuse(f"mapping line {n}: arxiv_id is not a string")
        m.setdefault(wid, set()).add(aid)  # M2-anchor
    return m


def resolve(m: dict, wid: str) -> str:
    if wid not in m:
        refuse(f"{wid}: no row in the round-1 mapping (missing)")
    vals = m[wid]
    if None in vals:  # M1-anchor
        refuse(f"{wid}: null or missing arxiv_id in the round-1 mapping")
    if len(vals) != 1:
        refuse(f"{wid}: conflicting arxiv_id values {sorted(vals)}")
    return next(iter(vals))


def load_draw(b: bytes) -> dict:
    try:
        dr = json.loads(b)
    except json.JSONDecodeError:
        refuse("draw result is not JSON")
    halves = dr.get("halves") if isinstance(dr, dict) else None
    if not isinstance(halves, dict) or sorted(halves) != sorted(HALVES):
        refuse(f"draw result halves must be exactly {list(HALVES)}")
    seen = set()
    for tag in HALVES:
        rows = halves[tag]
        if not isinstance(rows, list) or len(rows) != K:
            refuse(f"{tag} has {len(rows) if isinstance(rows, list) else '?'} rows (need exactly {K})")
        if not all(isinstance(r, dict) and type(r.get("rank")) is int for r in rows):
            refuse(f"{tag}: every row needs an int rank")
        if sorted(r["rank"] for r in rows) != list(range(1, K + 1)):
            refuse(f"{tag}: ranks must be exactly 1..{K}")
        for r in rows:
            want = "paper" if r["rank"] <= N_PAPER else "reserve"
            if r.get("role") != want:
                refuse(f"{tag} rank {r['rank']}: role {r.get('role')!r} inconsistent (expected {want})")
            if not isinstance(r.get("link"), str):
                refuse(f"{tag} rank {r['rank']}: no link")
            wid = wid_of(r.get("id"))
            if wid in seen:
                refuse(f"{wid} appears twice in the draw")
            seen.add(wid)
    return halves


def build(halves: dict, m: dict) -> list:
    files = []
    for tag in HALVES:
        by_rank = sorted(halves[tag], key=lambda r: r["rank"])

        def row(r, tag=tag):
            wid = wid_of(r["id"])
            aid = resolve(m, wid)
            return {"rank": r["rank"], "wid": wid,
                    "arxiv": [aid],  # M5-anchor
                    "half": tag, "draw_rank": r["rank"], "link": r["link"]}

        papers = [r for r in by_rank if r["role"] == "paper"]  # M3-anchor
        reserves = [r for r in by_rank if r["role"] == "reserve"]  # M3b-anchor
        files.append((f"papers-{tag}.json", tag, "paper", f"{tag}-papers", [row(r) for r in papers]))
        for r in reserves:
            files.append((f"reserve-{tag}-{r['rank']}.json", tag, "reserve", f"{tag}-reserve-{r['rank']}", [row(r)]))
    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="T4 snapshot-plan adapter (draw_result.json -> snapshot_fetch.py inputs)")
    ap.add_argument("--draw", required=True)
    ap.add_argument("--draw-size", type=int, required=True)
    ap.add_argument("--draw-sha256", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mapping", default=DEFAULT_MAP)
    ap.add_argument("--mapping-size", type=int, default=DEFAULT_MAP_SIZE)
    ap.add_argument("--mapping-sha256", default=DEFAULT_MAP_SHA)
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists():
        refuse(f"out dir {out.name} already exists (need a fresh dir)")
    try:
        draw_b = Path(a.draw).read_bytes()
        map_b = Path(a.mapping).read_bytes()
    except OSError as e:
        refuse(f"cannot read input: {e.strerror}")
    if len(draw_b) != a.draw_size:
        refuse(f"draw result is {len(draw_b)} B, pinned {a.draw_size} B")
    if sha(draw_b) != a.draw_sha256:  # M6-anchor
        refuse("draw result sha256 does not match its pin")
    if len(map_b) != a.mapping_size or sha(map_b) != a.mapping_sha256:
        refuse("round-1 mapping size/sha256 does not match its pin")
    halves = load_draw(draw_b)
    m = load_mapping(map_b)
    files = build(halves, m)  # every id resolved before anything is written
    out.mkdir(parents=True)
    entries = []
    for name, tag, role, od, rows in files:
        body = (json.dumps({"vocabulary": rows, "reserve": []}, indent=1) + "\n").encode("utf-8")
        (out / name).write_bytes(body)
        entry = {"file": name, "half": tag, "role": role,
                 "ranks": [r["rank"] for r in rows], "link": [r["link"] for r in rows],
                 "wid": [r["wid"] for r in rows], "arxiv": [r["arxiv"][0] for r in rows],
                 "planned_out_dir": f"{SNAP_ROOT}/{od}", "sha256": sha(body)}
        if role == "reserve":
            entry["may_replace_paper_of_half"] = tag  # M4-anchor
        entries.append(entry)
    order = {h: [e["file"] for e in entries if e.get("may_replace_paper_of_half") == h] for h in HALVES}
    plan = {"tool": "r1.2a_t4_snapshot_plan.py",
            "arxiv_source": "round-1 mapping text_cache_manifest.jsonl (openalex_id -> arxiv_id only; status not read); ids used as-is",
            "inputs": {"draw_result": {"name": Path(a.draw).name, "bytes": len(draw_b), "sha256": sha(draw_b)},
                       "mapping": {"name": Path(a.mapping).name, "bytes": len(map_b), "sha256": sha(map_b)}},
            "notes": ["(a) 'vocabulary' is a FORMAT key of snapshot_fetch.py only, not section 2.3's vocabulary set",
                      "(b) a reserve is fetched only to replace a paper the fetch tool itself logged unavailable; at most 4 in total (deming seq 896/993)",
                      "(c) the 10 papers and 4 reserves are the whole fetch; no other id",
                      "a reserve may only replace a paper in its OWN half, in rank order (6 then 7)"],
            "snapshot_root": SNAP_ROOT, "max_reserves_fetched": MAX_RESERVES,
            "files": entries, "replacement_order": order}
    pb = (json.dumps(plan, indent=1) + "\n").encode("utf-8")
    (out / "fetch_plan.json").write_bytes(pb)
    print("arXiv ids: from the round-1 mapping text_cache_manifest.jsonl, used as-is")
    print(f"fetch_plan.json sha256 {sha(pb)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
