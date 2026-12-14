# Token ledger: estimate vs actual, every spike token line

**Why:** token estimates kept missing in both directions, and each miss became a halt, a re-grant or a void. Every token line gets a row here **before** its pilot's results note or report closes (1.2a pre-reg §4 rule 12). The next estimate is calibrated from these rows, not guessed. Owner of the method: qbp-architecture (spike-seed-corpus-s4 seq 768/773). Checked at gate 7 by deming.

**Measures.** For a seat or sub-agent, the measure is **weighted** (deming, spike-seed-corpus-s4 seq 810): per assistant message, `input + cache_creation + output + 0.1 × cache_read`, read from the session transcript, with the raw four fields reported next to it. For a direct API run, the measure is API usage with its fields named.

**Rules a row must satisfy** (1.2a pre-reg §4 rules 10–11; beekeeper: *"paper sized before we size the grant"*):
- the **measure** is named before the ask (API usage with its fields, or harness count), and the actual is reported on that same measure;
- the **inputs were measured** before the ask, not estimated;
- **per-agent and per-call overhead** comes from the last real run;
- **re-reads are assumed**, not zero.
- **a kill condition is set on a number the seat can see AND that is on the named measure** (deming seq 867): a harness token total that omits cache writes is neither;
- **cache writes are sized from what the agent will read** (files and tool results), not guessed;
- **the unit is API calls, not turns** (deming seq 834): every tool call re-reads the whole context, so a seat's cost ≈ calls × context × 0.1 + writes + outputs. A foreman above ~100k context is the dominant cost; dispatch builders from a small-context seat, and set the kill condition on something the seat can count.

## Rows

Seed rows: deming's evidence table, spike-seed-corpus-s4 seq 768.

| Spike / round | Line | Measure | Estimate / cap | Granted by | Actual | Ratio | Why it missed | Source |
|---|---|---|---|---|---|---|---|---|
| contextus-seed-corpus r1 | Opus extraction arm | not named | ≈0.9M | beekeeper, cap-90dc4922 (1.5M, 2026-11-14; re-granted to 2.2M, 2026-11-16) | 515,528 | 0.57× | over-estimated, not measured | seq 107 → 113 |
| contextus-seed-corpus r1 | grading, 20 graders | not named | 20 × 30k = 0.6M | beekeeper, cap-90dc4922 (as above) | 972,086 | 1.6× | per-call overhead left out | seq 107 → 224 |
| contextus-seed-corpus r1 | per-grader stop | not named | 39k | beekeeper, cap-90dc4922 (the 39k stop sat inside the 1.5M grant) | 88,615 / 83,088 | 2.2× | ~20k base overhead unmeasured (seq 203/206) | seq 199 |
| contextus-seed-corpus r1 | phase overhead | not named | — | beekeeper, cap-729c82ba (envelope 2.2M + 0.5M overhead, 2026-11-11; the 0.5M is the cap that fired) | the kill fired | — | the driver's accumulated context (~4.1M) was never sized | seq 46 |
| contextus-seed-corpus r1.1 | Opus line | four-field | 3.75M, re-granted to 4.65M | beekeeper (re-grant, second ask) | 4.06M | 1.08× vs the original | resized mid-round (a second beekeeper ask) | seq 432 |
| contextus-seed-corpus r1.2a | vocabulary scan | API usage (larger of two, after the fact) | ≈0.5M | beekeeper (seq 696) | 403,705 API / 312,338 harness | 0.8× / 0.6× | two counters, neither named before the run | seq 703 → 722 |
| contextus-seed-corpus r1.2a | reserve scan (VOID) | API usage, named before the run | ≈0.4M (budget 596,295) | beekeeper's 1.0M scan line (seq 696); its coverage of the reserve run ruled by deming (seq 726) | 732,020 API / 404,696 harness | 1.8× vs the estimate | 26 Reads against 3 planned: long papers re-read in pages | seq 729 → 738 |
| contextus-seed-corpus r1.2a | contextus-spike boot + coordination (no line) | weighted (deming seq 810) | none: never sized | none (no line) | 704k weighted at 39 turns | — | boot brief said to read the channel in full from seq 768 (~180k context); fix: brief from a packet (deming seq 813) | seq 811 → 813 |
| contextus-seed-corpus r1.2a | gate 3 Wyrd-load harness build (one builder + foreman) | weighted | ≈393k point, cap 490k; kill at 15 builder turns | deming, under the 500k rule (seq 813) | ≈1.06M (builder 172k over 6 calls; foreman 887k over 38 calls) | 2.7× point / 2.2× cap | estimated in turns, but the cost driver is API calls × context: "5 foreman turns" became 38 calls at ~230–250k context; the kill condition couldn't fire, since the seat can't see its own call count. Accepted as spent (beekeeper, relayed by deming seq 849) | seq 811 → 849 |
| contextus-seed-corpus r1.2a | contextus-spike after the gate 3 build, incl. the amendment 2 replay (no line) | weighted | none: never sized | none (no line) | 215,365 weighted over 8 calls | — | ran after the build and before deming's stop, with no line; its waiter delivered the stop late (~3 min) | seq 834 → 843 |
| contextus-seed-corpus r1.2a | T-G3FIX: gate 3 fix round (one builder + foreman) | weighted | point ≈280k (corrected by deming from the transcript: post-compact context ~91–98k), cap 350k; kill at 12 foreman calls, builder 20 calls / 150k | deming, under the 500k rule (seq 855) | 476,213 (foreman 98,393 over 8 calls; builder 377,820 over 17 calls, of which 250,127 cache writes) | 1.36× cap / 1.7× point | builder cache writes sized at ~50k, actually 250k (its context grew as it read files); the builder kill was set on the harness token count, which leaves out cache writes, so it isn't the named measure and couldn't fire. Goes to the beekeeper | seq 852 → 867 |
| contextus-seed-corpus r1.2a | round cap (every line to round close: L4, remaining lines, freeze revision, chunker, L5, measured probe, run and grading, report) | weighted | 2.1M, raised to 4.1M (2,042,831 left at that raise), then to **7.1M** (4,222,417 left at that raise); reserve ≥10%; any single line over 500k goes to the beekeeper; unneeded budget stays unspent; **no run money until the one-paper measured probe is done and the run is re-priced from it**, and a measured price that does not fit goes back to the beekeeper with the cut options before anything is spent | beekeeper, 2026-12-13, relayed by deming: first 1M (seq 1558, "1 mil added to its token usage budget"), then 4.1M on contextus-impl's request for a second 1M (seq 1571), approved by the beekeeper ("Spike- seed-corpus4.1 Approved", seq 1576), then 7.1M on contextus-impl's request for 3M (seq 1616), confirmed by the beekeeper ("Confirmed 7.1", seq 1618) with the probe-first condition | open: 2,057,169 spent at the 4.1M raise; 2,877,583 spent at the 7.1M raise | — | — (open; closes at round close) | seq 1558 → 1571 → 1576 → 1616 → 1618 |

## How to add a row

Open the row when the line is confirmed (estimate, cap, granted by), and close it when the actual is posted: the spike and round, the line, the named measure, the estimate (with its inputs' sha), who granted it (the beekeeper, deming under the 500k rule, the pre-reg grant at freeze, or "none"), the actual on the same measure, the ratio, and one line on why it missed (or "within margin"). Spend that ran under no line gets a row too, marked "none (no line)".

**At round close** (deming, seq 854, at the beekeeper's direction): the round's results report carries a token section with each line's grant against its actual, the round total, and the unlined spend called out. deming checks it at close alongside gate 7. Grants from before this ledger existed are taken from deming's capacity ledger and cited by cap id (seq 857).
