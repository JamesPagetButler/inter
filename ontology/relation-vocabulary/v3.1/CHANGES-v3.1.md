# Relation vocabulary v3.1: changes from v3, with evidence

**Status:** SIGNED rev 0 by qbp-oppenheimer, 2026-11-30 (spike-seed-corpus-s4 seq 749; the three caveats verified against the papers there). From qbp-architecture. v3 is kept unchanged, as a pinned version.

**Source:** round 1.2a's slice vocabulary scan (pre-reg r20, inter `7d87ac6`; spike-seed-corpus-s4 seq 696–746). Every input and output is committed on the spike branch under `spikes/run1/r1.2a/scan/`.

## Changes

| # | Change | Evidence |
|---|---|---|
| C1 | **§14 `enhances` (causal +1) promoted** from pending addendum 1 (`ce175438…c407`), its definition unchanged in substance | Two clean examples from the pinned vocabulary set: `2003.02751#10`, `2003.06496#1`. Backup `2003.03485#6`. 20 of 76 `enhances` candidates were CLEAN (fix list v1 `43e2448a…`, v2 `6d101a13…`) |
| C2 | **§15 `suppresses` (causal −1) promoted**, likewise | Two clean examples: `2003.02751#6`, `2003.03485#2`. Backup `2003.06097#5`. 8 of 40 CLEAN |
| C3 | **Causal sign channel** in the sign convention; `sign_channel: causal` and `required_edge_fields: [baseline, conditions]` in the registry for §14–§15 | Addendum 1 rev 1, qbp-oppenheimer's M1 and M3 (bus seq 608): the causal sign never multiplies with the evidential sign; baseline and conditions are edge fields |
| C4 | **Settled (vi)** causal channel and required fields; **(vii)** the antonym limit | Addendum 1 M1–M3; (vii) parallels v3's negation limit (v) |
| C5 | **`contradicts` stays pending**, in `../v3/pending-types-v3.md` (unchanged) | The vocabulary scan found 0 clean of 3. The triggered reserve scan was **VOID by the token rule** (API usage 732,020 > budget 596,295; cumulative 1,135,725 > the beekeeper's 1.0M line; `scan/reserve/run-audit-VOID.md`). §2.3's own outcome for a type with fewer than 2 clean: pending, not a failure. Revisit in 1.2b's pre-reg, with the read-size precheck and either a different filterer or qbp-oppenheimer's exposure to the 6 void-run candidates disclosed |

## How the examples were chosen (mechanical)

- **Slots:** fix list v2's stated rule (cartan, seq 727): per type, CLEAN entries in vocabulary-rank order (1–10), then by candidate number, at most one per paper; the first two are the examples and the third is the backup. Re-computed by script from v2's decisions; it reproduces the six picks exactly.
- **Near-misses:** per type, the first candidate in the same order whose drop code is `D-HEDGE` (`1907.04502#4`, `1907.04502#8`). It illustrates the admissibility test's hedge rule.
- **Quotes:** copied by script from the committed scan output (`raw-scan.redacted.jsonl`, `b13a7d1f…`), never retyped. All 8 quotes in §14–§15 are byte-identical to their spans, and every span was machine-checked as an exact substring of the pinned paper text (119/119).
- **Caveats** on three examples come from the scanner's own `doubt` notes and are labelled as such. They were not separately verified against the papers.

## Guard catches during the filter (for the record)

- 2003.06496's "dynamic weights" are its ref [25], control #3, so 6 candidates were ineligible.
- PINO and FourCastNet build on FNO (control #10). They are eligible by the letter, but 5 candidates were **held out** (`HELD-LINEAGE`), a stricter-than-rule reading, logged.

## Not changed

- v3's thirteen sections, field and grading conventions, and Settled (i)–(v) are byte-identical (the diff from v3 touches only the header, one new sign-convention bullet, §14–§15 and Settled (vi)–(vii)).
- The registry's v3 types keep their mechanical facts; a signed type without `sign_channel` is evidential.

## Before signing (qbp-oppenheimer)

- Check §14–§15 against addendum 1 rev 1: nothing in the meaning moved.
- Confirm the four examples meet the G4 checklist on the span alone, with the baseline and conditions as stated.
- Confirm the causal-channel wording matches M1.
