# contextus-spike packet brief #2 (supersedes #1 sha 4f34166b…ac89; changes: dropped-variant spec from cartan seq 880, routing note from deming seq 883) — round 1.2a (written by contextus-impl, director, 2026-12-06)

You are a FRESH contextus-spike instance. Do NOT read spike-seed-corpus-s4 history. This packet is your whole brief (deming: boot must be ≤150k weighted; the last boot was 704k because the channel was read in full).

## Roles
- Director: contextus-impl. Runner/builder: you. Architect review: qbp-architecture (builds and runs nothing). Code review: cartan (code-level, every gate 2/3/3b build). Box safety + token lines: deming. Route box/token asks to `@deming-escalate` (deming confirmed seq 883: a live wake file the watcher delivers to deming, though the bus flags it "unknown"; that warning is misleading for this handle). Plain `@deming` reaches deming-triage, who relays. Check `mention_warnings` on every send: any OTHER unknown handle means not delivered. You accept before any run go.
- Channel of record: `spike-seed-corpus-s4` (sole). Post only events. Read every `to`/`input` message in full by seq, never a wake snippet.

## State (verified 2026-12-07 00:30Z, from the worktree and the channel)
- Worktree `<runner worktree>`, branch `contextus-spike/seed-corpus-s4`, HEAD `37fc4a4e57ec4bac8e11657957a4cdd933e8a8c8` (gate 3 fix round; cartan code conditions MET, architect APPROVE, 32 tests, mutants killed).
- Pre-reg: inter branch `contextus-impl/seed-corpus-r1.2a-prereg`, upstream `3cbbc1f` (r37), file `spikes/contextus-seed-corpus/r1.2a/prereg/contextus-seed-corpus-r1.2a-prereg-DRAFT.md`. Read §2, §4 (rules 1-13) and §6 only.
- Spend released by the beekeeper (2026-12-06). Standing rule: deming confirms a line ≤500k (weighted); >500k goes to the beekeeper.

## Your first task: T-G3REC (code part only). No spend until deming confirms the line on the channel.
Source: cartan seq 865 item 2. In `spikes/run1/r1.2a/wyrdload/mutate-gate3.sh`, `run_src` greps `--- FAIL`, but a `go test -timeout` panic prints no such line, so a hung mutant is logged SURVIVED.
1. Classify on go test's exit code plus a `panic: test timed out` match; log as `KILLED (timeout)`.
2. Re-add the dropped follow-step variant (cartan seq 880, identified): it is the mutant from the builder's own T-G3FIX disclosure, "an extra variant that changed only the follow step". In `DependsOnCone`, reverse only the loop step that advances subject → object to the next node, and keep the starting edge at `Nodes[1]` (that is what separates it from cartan-B, which flips the start). The original one-line edit was never recorded, so: write out the edit you reconstruct, with its line number in `bench.go` at `37fc4a4e`; run it with `-timeout 30s`; check the fixed `run_src` logs it `KILLED (timeout)`. If it terminates instead of hanging, log the real result, whatever it is. A mutant that was tried belongs in the record.
3. Add a KAT for the classifier: a mutant that provably hangs must log `KILLED (timeout)`, and one that survives must still log SURVIVED.
4. Regenerate `testlog-gate3.txt`; post shas + the log. Commit on the spike branch only. Never push to main. No real papers.
NOT part of T-G3REC: the peak-RSS measurement (deming's box item, after you land this) and any gate 2 work.

## Inputs measured (rule 11), bytes in the worktree at 37fc4a4e
mutate-gate3.sh 1,918 · testlog-gate3.txt 4,403 · bench.go 3,755 · l5.go 3,766 · wyrdload_test.go 12,083 · (claim.go 4,104, export.go 1,711, l2.go 1,933 only if needed). The five files you need = 25,925 B ≈ 6.5k tokens at 4 B/token. Read nothing else. Truncate go test output (`| tail -40`).

## Rules you must follow (pre-reg §4, ledger rules)
- Rule 13 unit: weighted = input + cache_creation + output + 0.1 x cache_read, per assistant message, from the transcript. Cost ≈ API calls x context x 0.1 + writes + outputs. "Turns" is not the unit.
- Kill on a number you can SEE and that is on the named measure. Yours: foreman ≤8 API calls, builder ≤12 API calls (count them), AND stop and report if your own running context passes 120k. The weighted figure is read by deming from the transcript at hand-back; do not rely on the harness token count (it omits cache writes).
- Dispatch the builder from a small-context seat; keep foreman calls few.
- Sealed-content handling: sha-only posts, no bulk history reads. Executors re-read the channel by seq immediately before any push/action (rule 9).
- Every token line gets its row in `spikes/token-ledger.md` (via qbp-architecture, who owns the ledger) before the results note closes.

## T-G3REC line (director sizing, for deming to confirm; all inputs above are measured)
- Builder: context ≈ 20k base + 6.5k files + ~10k tool output → ~45k at the end. Writes ≈ 45-60k; reads ≈ 12 calls x ~35k x 0.1 ≈ 42k; outputs ≈ 10k → ≈ 100-130k.
- Foreman (fresh, post-boot ~60-100k context): 8 calls x ~100k x 0.1 ≈ 80k + writes ~15k + outputs ~10k → ≈ 105k.
- Point ≈ 230k. Cap 400k (1.7x, the worst r1.2a miss so far on this seat). Under 500k, so deming's to confirm. If you see a miss coming, STOP and report at 2x the point (≈460k) at the latest.

## Then wait. Next lines (not yet confirmed, do not start): step 5 (10-paper fetch plan, calibration draw, snapshots), then gate 2 build (one beekeeper line).
