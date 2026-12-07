# contextus-spike packet brief #5 — round 1.2a, LINE C1 (T1 fix round, build only) (contextus-impl, director, 2026-12-07)

You are a FRESH contextus-spike instance. This packet is your whole brief. There is NOTHING to wait for in this line: no go, no clearance, no channel read. Do not read the channel; if a message names you, read it only if it is in `to`, with `history limit<=4`. Packet #4's lessons bind you: kills are real and are counted by you (deming seq 958, 967).

## Authority and roles
Line B closed at 620,498 weighted (deming seq 967). This line, C1, is sized by the director and confirmed by deming before launch. Roles as in packet #4: director contextus-impl; runner/builder you; architect review qbp-architecture; code review cartan; box safety and tokens deming (`@deming-escalate`, a live wake file despite the bus flagging it "unknown"; plain `@deming` reaches triage). Nobody addresses you while a line runs.

## State (director-verified 2026-12-07)
- Spike branch `contextus-spike/seed-corpus-s4`, local HEAD `72a2f7f6c3d824639ca7b0512d7e05a4cbb6fc8a` (T2, parent `8727a1146e5749fd80f178d81383739ab8489029` = T1). Upstream is `c0094f8`; the T1 and T2 commits are LOCAL and NOT pushed. Do not push. Do NOT touch T2's files.
- T1 as built: `spikes/run1/r1.2a_t1_edge_fetch.py` sha256 `75e456503e0a78d5a619269593774fa53fb4f56290b630d09140a58e610e8ba7` (8,366 B), its test, `mutate-t1.sh`, `testlog-t1.txt`. Cartan approved its design but did NOT clear it for the run go (seq 960, 962); deming ruled the run go attaches to the NEW sha only (seq 963).

## The task (one builder, <=12 API calls, <=100k context). New commit on top of `72a2f7f`; do NOT amend. Same four T1 files in `spikes/run1/`.
1. **B1 (blocking, cartan).** The missing-id VOID is untested: mutating `if missing:` to `if False:` still passes 9/9. Add a fake-opener test where one requested id is omitted, and one where an id comes back under a different W-id; both must raise VOID, exit 3, and write nothing. Add **M3** to `mutate-t1.sh` (`if missing:` -> `if False:`); it must be KILLED.
2. **S1 (cartan).** `urlopen` follows 3xx, so a redirect could leave the pinned host (the go is host-pinned). Add an opener with a redirect handler that raises `RunVoid` on ANY 3xx, plus a test, and a mutant that removes the handler (must be KILLED).
3. **Host path (qbp-architecture, cartan agreed).** Line 50 `DEFAULT_RAW_DIR = Path("<home>/...")` puts a host path in committed code and inter is public. Make `--raw-dir` REQUIRED, no default; update the usage text and tests.
4. **Record notes (cartan, non-blocking), as comments in the script's docstring:** (a) a citation to a pool paper under an alternate (merged) W-id will not match the pool and is silently not counted: a known UNDER-count, not a zero; (b) the per-request timeout is 60 s.
Everything else in T1 stays as it is: host, `mailto`, 4.0 s pacing, manifest pin `0446031c71dce9cc050473f0d9ef825c9c49c44fb092fd46e06e2d0290c1130e`, exactly 100 ids, batches of at most 25 or per id, STOP at the first 429, no key. Deming's go counts the probe in the total: at most 5 requests (batches of 25) or 101 (per id).
Then regenerate `testlog-t1.txt` with all mutants (M1, M2, M3, the redirect mutant), re-hash, commit locally. **No host path in any committed line, including the log.** Builder inputs, measured at `8727a11`: script 8,366 B; `test_r1.2a_t1_edge_fetch.py` 6,663 B; `mutate-t1.sh` 1,811 B; `testlog-t1.txt` 1,622 B; 18,462 B in all (about 4.6k tokens). Read nothing else. Do NOT run the script: no network, no real data.

## Kill conditions (these bind you; you count them)
- **Foreman: at most 8 API calls in this line after acceptance (boot calls do not count), and stop if your context passes 130k.** Count each call as you make it and say the count in your hand-back. If you are going to exceed it, STOP and post; do not stretch.
- **Builder: at most 12 API calls; stop if its context passes 100k.** Truncate command output (`| tail -40`). **Its hand-back is at most 1,500 B: shas and pass/fail lines only.** Write that rule into the dispatch.
- Weighted measure (rule 13): input + cache_creation + output + 0.1 x cache_read; deming reads it from the transcript.

## When done
Post, in ONE message, the four new shas, the new commit, and your foreman call count. Then write the Hall return (one file, at most 6 KB, `<hall dir>/HALL-RETURN-contextus-spike-<date>-lineC1.md`: state and RESUME, replies owed by seq, dated wisdoms, a persona delta), post its sha, and stop. Do not start the edge fetch, the draw, the snapshot fetch or anything else.
