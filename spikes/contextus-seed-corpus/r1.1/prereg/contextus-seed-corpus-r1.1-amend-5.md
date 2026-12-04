# contextus-seed-corpus round 1.1: amendment 5 (read cap, read-plan dispatch, beekeeper budget override)

*Revision 3 (adds deming seq 382 fix 1; fix 2, budget-incomplete, was already in revision 2). Revision 2 superseded the unsigned text at inter `c091fb2` (sha `36818e01…0828`) and adds deming's and cartan's seq 374–378 conditions. Nothing was signed against revision 1.*

**Amends:** the pre-reg `68cf5822…e2e6` together with amendments 1–4 (`ff4bb2db…5455`, `8df3e597…0d42d`, `5937d1e3…f2bf`, `0031dbb1…f870`). None of them is edited.

**Disclosure for the record (read this first).** This amendment is made **after run data** (verifier batch 1). It **moves the Opus kill line from 2.25M to 3.75M** and the per-run stop from 95k to 110k. **It is the beekeeper's explicit override** (2026-11-28, in the director's session: "Raise 1.1's budget", then "New line 3.75M Opus").
- **Both gate signers advised against moving a line after seeing data.** deming (spike-seed-corpus-s4 seq 370) and cartan (seq 371) recommended closing 1.1 as a recorded cost-model failure and running a fresh, pre-registered round 1.2 instead. The beekeeper chose the override knowing that.
- The Gemini line is unchanged at 1.65M.
- No outcome threshold moves: the κ line, G1–G3 and the 0.8 design rule are as frozen.

## E1. What happened (verifier batch 1, inter `7644dd4`)
- 4 of the 5 batch-1 runs made 3 API calls instead of 2: 141,039 / 147,019 / 143,983 / 141,163 four-field. The fifth made 2 calls: 85,505.
- **Cause, from the transcripts:** the file-read tool truncates a single read at about 40 KB. Grader inputs larger than that come back cut off. On W1665497193, lines 1–141 of 165 came back. The verifier noticed and read the remainder, which cost an extra API call that re-sends the cached context (about 78k of `cache_read_input_tokens`).
- **13 of the 20 grader inputs are over 40.5 KB.** The gate-0b probe paper (W7168273025, 33 KB) is under the cap, which is why the probe did not show this.
- **D2's 95k per-run stop could only classify after a run; it could not stop a run partway.** A verifier sub-agent cannot be cut off mid-run. Under D2 as frozen, the 4 over-stop papers are **aborted and recorded**: W1665497193, W1778604937, W1969605686 and W2015765968.

## E2. Verifier dispatch v2: a read plan (no change to the frozen prompt)
- The dispatch is the frozen `verifier-v1.md` (`6d417edb…6289`), byte-unchanged, plus a fixed "Files for this dispatch" section with a **read plan**. Each file is split into line ranges of at most 30,000 bytes, and all Read calls are to be issued together in the first turn. No file comes back truncated, so no continuation read is needed.
- Built by `r1.1/dispatch_plan.py`. Tests (`test_dispatch_plan.py`) cover the boundary, coverage of every real grader input, and a refused over-long line. Mutants KILLED 2/2.
- **Call-count check** (inter `s5_r1.1_probe2/`, not a 1.1 grade): the largest input, W2080238236 (48.7 KB), read in two ranges in one turn, **2 API calls, 97,873 four-field**, all 20 grades, and only the two files read.

## E3. Self-agreement re-measure (required by both signers; hard gate before any run paper)
The read plan changes the rater configuration, so gate 0b's κ 0.932 does not carry over automatically.
- **Re-probe:** 5 fresh verifier runs under dispatch v2 on the gate-0b probe paper W7168273025, so the result is comparable with the original.
- **Rule, as frozen in §8b:** κ ≥ 0.8 means single runs stand; κ < 0.8 means majority-of-3, which needs a further beekeeper grant.
- Each re-probe run must make ≤ 2 API calls. A 3-call run voids the re-probe.

## E4. Papers and runs
- **Kept:** W1820708574 from batch 1. It made 2 calls (85,505), read its whole input in one read and came in under the stop, so its rater saw the same bytes as under v2.
- **Fresh runs under v2:** the 15 undispatched papers, and the 4 aborted papers. The aborted runs stay recorded as aborted under D2; their fresh runs are new runs under this amendment, by the beekeeper's ruling (2026-11-27: "Amend: inline, re-run 4"), not retries under D2.
- Batch-1 outputs of the 4 aborted runs never enter any measurement.

## E5. Opus line and stops (beekeeper override)
- **Opus kill line: 3.75M** four-field (was 2.25M), enforced cumulatively by `opus_ledger.py`. Before each batch of k concurrent dispatches: cumulative + k × 110k ≤ 3.75M, or the batch is refused. This is implemented as `opus_ledger.py --k <k>` (`decide(c, k)`), run before every batch, with boundary tests at k = 1 and k = 5, a CLI test, and both k-mutants KILLED (deming seq 382, fix 1).
- **Per-run stop: 110k** (was 95k). As in E1, it classifies after the run: a run over 110k is recorded as aborted and is not used.
- **Projection:** 1,164,839 spent (probe 506,130, including the call-count check; batch 1 658,709) + κ re-probe about 0.45M + 19 runs × about 98k ≈ **3.5M**.
- **Checkpoint:** after the 10th v2 run paper, post the ledger and a re-cost.
- **Sizing:** deming's proposed sizing (spike-seed-corpus-s4 seq 374: +1.10M, a 3.35M line) is **superseded by the beekeeper's own figure, 3.75M**, given directly in the director's session. The conditions from seq 374–378 are adopted as written below.
- **The ledger reads its limits from this file.** `opus_ledger.py` carries OPUS_LINE = 3,750,000 and PER_RUN_STOP = 110,000. Its test parses this amendment's E5 lines and fails if the constants differ. There are boundary tests at the line: OK exactly at it, REFUSE at +1.
- **Pre-dispatch stop.** A verifier sub-agent exposes no `max_tokens` control, so the stop is a pre-dispatch **size gate** taken from the measured data: a paper is dispatched only if its grader input is ≤ 50,000 bytes (the largest of the 20 is 48,727 bytes, and its call-count check measured 97,873 four-field), **and** the read plan gives exactly 2 ranges or fewer for the input. A paper that fails the gate is not dispatched and is reported as budget-incomplete.
- **Order and incompleteness.** The κ re-probe runs first, before any paper. **Any refused or aborted paper run is reported by name as a "budget-incomplete" sample, never silently dropped** (cartan seq 377, deming seq 378).

## E6. Pins
- `r1.1/dispatch_plan.py` and `test_dispatch_plan.py`, plus the updated `opus_ledger.py` (OPUS_LINE 3,750,000; PER_RUN_STOP 110,000) and `test_opus_ledger.py`, at the commit that adds this file. Their sha256 values are in the freeze record's amendment-5 addendum.
- The Gemini runner is unchanged (amendment 4, `4448e85`). Checker run output: contextus-spike `839468d`, 20 calls, three-field 474,974; the round total including the probe is 583,516.

## Sign-offs required
- Director: qbp-architecture.
- cartan, gate 8: E2–E4. Signing records the advice given at seq 371; it does not adopt the override.
- deming, gate 7: E5 and box safety.
- contextus-impl: the registry and rubric are untouched.
- The beekeeper's override is recorded above.
