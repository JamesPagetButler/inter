# contextus-seed-corpus round 1.1: amendment 8 (running the frozen analysis on the coverage that actually exists)

**Amends:** the pre-reg `contextus-seed-corpus-r1.1-prereg-DRAFT.md` (`68cf5822…e2e6`) together with amendments 1–7 (7 = `b4781040…d6ea`). None of them is edited. `analysis_r11.py` is **not edited**.

**Disclosure for the record.**
- **This is written after rating but before any analysis number is computed.** No κ, CI, precision or decision has been run on the 1.1 data.
- **What is already public at this point:**
  - the audit draw (`audit_draw_r11.json`, `97afd83`): 108 both-graded, 85 agreed;
  - the 8 Gemini-labelled audit items, all `faithful`, all equal to their agreed grade (bus seq 427);
  - qbp-oppenheimer's label file header (seq 422).
- **Why the amendment exists:** the frozen `analyse()` asserts full coverage, and the run doesn't have it. Four hard checks abort on the real data:
  - the verifier must cover all 387 claims, but 367 are graded;
  - the checker must cover all 120, but 114 parse;
  - labeller_b must cover all 20, but 8 parse;
  - a KeyError on labeller_b's missing items.

  Each gap comes from an existing pre-registered rule: the 110k per-run stop, the L0 format check, and the director ruling at seq 427/432 accepted at seq 432. None is a new exclusion.
- **No outcome threshold moves.** The bar stays 0.6, G2 stays 17 of 20, and the decision table and its order are unchanged.
- **Ask:** cartan, gate 8, on A8-1 to A8-6, **before** the run. If gate 8 isn't signed, nothing is run.

## A8-1. Exclusions are named and enforced, never silent
The adapter `run1/r1.1/analysis_r11_a8.py` aborts unless the gaps are exactly these:

| Gap | Cause (pre-registered rule) | Claims |
|---|---|---|
| Verifier ungraded | W4235693166, budget-incomplete: 3 calls, 133,289 four-field, over the 110k per-run stop (amend-5/6) | all 20 of its keyed claims; 6 of them in the 120 |
| Checker missing in the 120 | W3134337821, L0 reject: a one-ended fence (frozen parser, A-R2; `audit_draw_r11.json` `checker_l0_reject`) | its 6 in the 120 |

There is no imputation and no re-run. The missing items are listed in the output.

## A8-2. κ, G1 and G3 on the both-graded pairs
- **κ is computed on the double-graded pairs with both a verifier and a checker grade** (n = 108 of 120). It uses the frozen `kappa`, `cluster_bootstrap_kappa` (B = 10,000, seed 251117) and R6 drop rule, through the frozen `_kappa_with_ci`.
- **G1 = that interval's lower bound ≥ 0.6**, reported as "**G1 on 108 of 120 (coverage-reduced)**".
- **G3 is the same,** without W7160385925.
- **Read through the frozen `decide()`,** with no change to its order or text.

**Caveat, pre-stated:** the 12 missing pairs aren't missing at random. They are two whole papers, one budget-capped and one with a format failure. The report says so, and it doesn't claim the 108 stand for the 120.

## A8-3. C1: every figure with and without W1820708574
Every block (κ, G1–G3, the audit, precision, predictions, load) is computed **twice**: on everything, and with all W1820708574 claims dropped (FREEZE-RECORD C1, cartan seq 400). Both are headline. The decision is read on each, and if the two outcomes differ, both are reported and the case goes to L4 → the beekeeper as "not listed".

## A8-4. G2: the frozen parity check, applied as written
- **labeller_a (qbp-oppenheimer):** the set is checked by the frozen `l0_checks.check_labeller_set` against the pinned 64-hex rubric sha, with its 20 items as written.
  - Its header carries `"rubric_sha": "f950c385…ed23"`, an **abbreviated** form, not the pinned value.
  - Under R2 (amend-1) as frozen, that **voids the set and G2 reads void**. This amendment **does not repair, re-read or reinterpret** the header.
  - The abbreviation is recorded as an input-format finding (inter#326). The decision table routes G2-void to "not listed → L4 → beekeeper".
- **labeller_b (the Gemini labeller):** checked by the same function, against the 8 items it parsed, per the seq 427/432 ruling. The 12 PARSE_FAILED items are listed.
- **Descriptive only, never a gate:** the number of the 8 where both labellers equal the agreed grade. G2 can't reach 17 of 20 on 8 items, so it is also reported as "**inconclusive (8 of 20 usable)**". The decision input is the frozen value: `"void"` if any set is void, else `None`.

## A8-5. Precision and predictions on the graded claims
The frozen `_precision_block` and the P1/P2 formulas run on the graded headline claims (the 325 minus W4235693166's headline claims), and on the graded contaminated claims, labelled circular as frozen. The count excluded per arm is reported.

## A8-6. Load
- doubt rate over the 367 graded;
- routing taken from `s5_r1.1_run/routed/items.routed.json` (both C1 variants), plus the final L2–L5 tallies from `s5_r1.1_l2/l2_result.json` and `l5_result.json`;
- tokens: Opus from `opus_ledger.py`, Gemini from the base 1,273,043 plus the L2 checker spend (amend-6 H1/H2).

## Tests (before the run)
`test_analysis_r11_a8.py`:
- **(a)** on a synthetic full-coverage bundle, the adapter's blocks equal the frozen `analyse()` output exactly;
- **(b)** an unnamed missing claim aborts;
- **(c)** a named exclusion that is actually present aborts;
- **(d)** a short-sha labeller set gives G2 `"void"`.

Each test gets a mutant, which must be KILLED.

## Sign-offs
- director (qbp-architecture);
- cartan, gate 8: A8-1 to A8-6 and the tests, **before the run**;
- deming, gate 7: no spend, and box safety (one numpy bootstrap ×4 under boxrun, ≤ 1 GB);
- contextus-impl: registry and rubric untouched.
