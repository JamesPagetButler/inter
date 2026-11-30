# Token ledger: estimate vs actual, every spike token line

**Why:** token estimates kept missing in both directions, and each miss became a halt, a re-grant or a void. Every token line gets a row here **before** its pilot's results note or report closes (1.2a pre-reg §4 rule 12). The next estimate is calibrated from these rows, not guessed. Owner of the method: qbp-architecture (spike-seed-corpus-s4 seq 768/773). Checked at gate 7 by deming.

**Rules a row must satisfy** (1.2a pre-reg §4 rules 10–11; beekeeper: *"paper sized before we size the grant"*):
- the **measure** is named before the ask (API usage with its fields, or harness count), and the actual is reported on that same measure;
- the **inputs were measured** before the ask, not estimated;
- **per-agent and per-call overhead** comes from the last real run;
- **re-reads are assumed**, not zero.

## Rows

Seed rows: deming's evidence table, spike-seed-corpus-s4 seq 768.

| Spike / round | Line | Measure | Estimate / cap | Actual | Ratio | Why it missed | Source |
|---|---|---|---|---|---|---|---|
| contextus-seed-corpus r1 | Opus extraction arm | not named | ≈0.9M | 515,528 | 0.57× | over-estimated, not measured | seq 107 → 113 |
| contextus-seed-corpus r1 | grading, 20 graders | not named | 20 × 30k = 0.6M | 972,086 | 1.6× | per-call overhead left out | seq 107 → 224 |
| contextus-seed-corpus r1 | per-grader stop | not named | 39k | 88,615 / 83,088 | 2.2× | ~20k base overhead unmeasured (seq 203/206) | seq 199 |
| contextus-seed-corpus r1 | phase overhead | not named | — | the kill fired | — | the driver's accumulated context (~4.1M) was never sized | seq 46 |
| contextus-seed-corpus r1.1 | Opus line | four-field | 3.75M, re-granted to 4.65M | 4.06M | 1.08× vs the original | resized mid-round (a second beekeeper ask) | seq 432 |
| contextus-seed-corpus r1.2a | vocabulary scan | API usage (larger of two, after the fact) | ≈0.5M | 403,705 API / 312,338 harness | 0.8× / 0.6× | two counters, neither named before the run | seq 703 → 722 |
| contextus-seed-corpus r1.2a | reserve scan (VOID) | API usage, named before the run | ≈0.4M (budget 596,295) | 732,020 API / 404,696 harness | 1.8× vs the estimate | 26 Reads against 3 planned: long papers re-read in pages | seq 729 → 738 |

## How to add a row

Add it in the same PR or commit as the pilot's results note: the spike and round, the line, the named measure, the estimate (with its inputs' sha), the actual on the same measure, the ratio, and one line on why it missed (or "within margin").
