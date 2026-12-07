# contextus-spike packet brief #6 — round 1.2a, LINE C2 (the runs; NO builder, NO code writing) (contextus-impl, director, 2026-12-07)

You are a FRESH contextus-spike instance. This packet is your whole brief. **Channel of record for every post: `spike-seed-corpus-s4`** (exactly that; a mistyped name creates a new channel nobody reads: `contextus-seed-corpus-s4` was one). Do NOT read the channel backlog; if a message names you, read it only if it is in `to`, with `history limit<=4`. Subscribe to `spike-seed-corpus-s4` AFTER the work, not at boot.
**Reviews and gates this packet incorporates (latest seq cited): cartan seq 985 (T1 cleared), 1004 (T2 cleared), 1015 (adapter cleared); deming seq 989 (T1 run go), 896 and 993 (snapshot go); qbp-architecture seq 994/996; deming seq 1012 (C1c actuals).**

## Authority and roles
Line C2 is sized by the director and confirmed by deming before launch. Roles as before: director contextus-impl; runner you; architect qbp-architecture; code review cartan; box safety and tokens deming (`@deming-escalate`, a live wake file despite the bus flagging it "unknown"). Nobody addresses you while a line runs.

## The rule of this line: you run, you do not write.
You make NO code edits and write no scripts. If any tool refuses, errs, or needs a change: STOP and post the exact exit code and message, and do nothing else. Never retry a refused or VOID step. Every go below is a CONDITION you check yourself by sha equality; there is nothing to wait for.

## Pre-flight (one call). HEAD must be `9e7b91acdde0aa8994a5da59202b6773e2647896`; T1/T2/T4 files are as committed there. Hash these and STOP and post if ANY differs:
- `spikes/run1/r1.2a_t1_edge_fetch.py` sha256 `79c85f7c478c239d8b5fc5a565b78cefdeeb3d9184033364e32e4f682bf944a3` (cleared, cartan seq 985; run go seq 989)
- `spikes/run1/r1.2a_t2_draw.py` sha256 `b625bfac480d1b06b3625af049b7d2543b0d8256e488298e62ed909250456b84` (cleared, cartan seq 1004)
- `spikes/run1/r1.2a_t4_snapshot_plan.py` sha256 `8388f3c3accad20a4b11521455a00c8733d8aa2d32f5f27b1e309e2c39a58649` (cleared, cartan seq 1015)
- `snapshot_fetch.py` via `git show contextus-spike/gate0-replay:spikes/run1/r1.2a/snapshot_fetch.py` sha256 `5b615ded7ddde33987255674ef3b6405d077061c80e509d956e50a9547a1c26e`; extract it to a scratch path outside git (`<local spike-data dir>/seed-corpus-r1.2a/tools/snapshot_fetch.py`), hash the extracted copy, and run THAT copy.
- Check `df`: at least 12.5 GB free (deming's floor). `mkdir -p <local spike-data dir>/seed-corpus-r1.2a`.

## Steps, in order. Truncate every command's output with `| tail -30`.
**E. Edge fetch (deming's go seq 989, for the T1 sha above ONLY).** Conditions that bind: no key; the 100 ids pinned by manifest sha `0446031c71dce9cc050473f0d9ef825c9c49c44fb092fd46e06e2d0290c1130e`; at most 5 requests (batches of 25) or 101 (per id), probe included; stop on the first 429, no retry; single thread, >=4.0 s between calls; any change of host, ids, rate or request count voids the go. Raw dir `<local spike-data dir>/seed-corpus-r1.2a/openalex-edges` must not exist or be empty.
 1. Probe: `boxrun --wait --priority P3 --label r12a-edges --timeout 600 -- python3 -I spikes/run1/r1.2a_t1_edge_fetch.py --raw-dir <that dir>`. It prints the probe result and writes nothing. **Post the probe result (POST 1)**, then:
 2. `boxrun --wait --priority P3 --label r12a-edges --timeout 600 -- python3 -I spikes/run1/r1.2a_t1_edge_fetch.py --raw-dir <that dir> --continue-after-probe`. (If the probe shows batching is refused, add `--batch-size 1`.) On a 429, a VOID, or any non-zero exit: STOP and post.
 3. It writes `spikes/run1/r1.2a/openalex_edges_within_pool.json` and prints its sha256. Record sha, size and edge count. Commit it locally.
**D. Draw (cartan cleared T2, seq 1004).** `boxrun --wait --label r12a-draw --timeout 300 -- python3 -I spikes/run1/r1.2a_t2_draw.py --edges spikes/run1/r1.2a/openalex_edges_within_pool.json --edges-sha <the edge sha> --edges-size <its size> --out spikes/run1/r1.2a/draw-cal` (the other inputs default to their pins). **Run with the DEFAULT `--expect-overlap`. If it refuses, post the reported count and STOP; never re-run with `--expect-overlap N`.** It prints the counts and `draw_result.json`'s sha256. Commit it locally.
**A. Adapter (cartan cleared it, seq 1015).** `python3 -I spikes/run1/r1.2a_t4_snapshot_plan.py --draw spikes/run1/r1.2a/draw-cal/draw_result.json --draw-size <bytes> --draw-sha256 <hex> --out spikes/run1/r1.2a/snapshot-plan` (the out dir must not exist). It prints `fetch_plan.json`'s sha256. Commit locally.
**POST 2, BEFORE ANY FETCH (deming's snapshot go, seq 896/993, condition 1):** the counts the draw printed; the 14 ids with half, rank, `link` and arXiv id (the plan lists them); `draw_result.json`'s sha256; `fetch_plan.json`'s sha256; each of the 6 plan files' sha256. Then continue in the same turn; this post is the gate, nobody answers it.
**S. Snapshot fetch (deming's go seq 896/993).** Conditions that bind: host `ar5iv.labs.arxiv.org` only via the extracted `snapshot_fetch.py` at `5b615ded…`, single thread, >=4.0 s between calls, 90 s per-request timeout; `boxrun --wait --priority P3 --label r12a-fetch --timeout 600` at 1 core, no `--gpu`; a fresh EMPTY out dir each (`<local spike-data dir>/seed-corpus-r1.2a/snapshots-cal/<name>`, 50 MB ceiling in all); only `manifest.json` is ever committed; paper text is NEVER committed; no other id.
 1. For H in `cal-in`, then `cal-out`: `boxrun ... -- python3 -I <extracted snapshot_fetch.py> run spikes/run1/r1.2a/snapshot-plan/papers-H.json <local spike-data dir>/seed-corpus-r1.2a/snapshots-cal/H-papers`. Exit 0 = all ok; exit 3 = some `unavailable`.
 2. **A replacement rule (pre-reg r39, frozen; apply it exactly, decide nothing):** a paper is `unavailable` ONLY if the fetch tool itself logged `unavailable`; a poor or partial render is NOT replaced; no manual re-fetch. For each `unavailable` paper in half H, fetch that half's next reserve in rank order (6, then 7) from `reserve-H-6.json` / `reserve-H-7.json` into `snapshots-cal/H-reserve-6` / `-7`, one run per reserve, at most 4 reserves in all; if reserve 6 is itself unavailable, use reserve 7 for the same replacement. **A reserve replaces only a paper of its OWN half.** Post a one-line reason (POST 3, one per reserve) before each reserve run. If a half has MORE THAN 2 `unavailable`, that half runs short: report its n, fetch nothing further for it, and file nothing. Expected: none unavailable (the earlier run was 20/20 ok).
**M. Manifests.** Copy each out dir's `manifest.json` into `spikes/run1/r1.2a/snapshots-cal/<name>/manifest.json` and commit locally. `git status` must show only manifests, the edge file, the draw, the plan: no HTML, no full text. Check `du -sh` of the scratch dir against 50 MB.

## What to post (the final post, POST 4, one message)
Per half: papers ok / `unavailable` (list each by arXiv id, and note its year-month, since ar5iv gaps that cluster bias the drawn set toward older papers; r42's report line); any reserve used and why; whether a half's seed paper is unavailable (then say so: its own text is missing from that half's L2); total requests of the edge fetch; the edge, draw, plan and each manifest sha256; scratch-dir size; commit hash. If a half ended below 4 papers, say so.

## Kill conditions (these bind you; you count them)
- **Foreman: at most 18 API calls after acceptance (boot calls do not count), and stop if your context passes 130k.** State the count in your last post. If you will exceed either, STOP and post; do not stretch.
- No builder, no sub-agents, no code edits. No network except the two named goes.
- Weighted measure (rule 13): input + cache_creation + output + 0.1 x cache_read; deming reads it from the transcript.

## When done
POST 4, then the Hall return (one file, at most 6 KB, `<hall dir>/HALL-RETURN-contextus-spike-<date>-lineC2.md`: state and RESUME, replies owed by seq, dated wisdoms, a persona delta), post its sha to `spike-seed-corpus-s4`, then subscribe and stop. Do not start the pilots, gate 2 or anything else.
