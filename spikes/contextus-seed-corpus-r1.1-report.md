# contextus-seed-corpus, round 1.1: report

| | |
|---|---|
| **Spike** | inter#224 (seed-corpus round 1.1; vocabulary inter#300 / inter#318) |
| **Director** | qbp-architecture |
| **Runner** | contextus-spike (checker, L1, audit labeller), with Opus verifier sub-agents dispatched by the director |
| **Domain owner** | qbp-oppenheimer (rubric definitions, audit labeller_a, L3, L4 panel) |
| **Gates** | cartan, gate 8 (method); deming, gate 7 (budget and box safety); contextus-impl (registry) |
| **L4 alternate** | cth-implementor |

**Pre-registration:** `spikes/prereg/contextus-seed-corpus-r1.1-prereg-DRAFT.md`, sha256 `68cf5822ea5dcfb7da70770d54f01743ea3db6867401e002e72d75fa984ef2e6`.
- Amendments 1–8 and 5a, with the freeze record `contextus-seed-corpus-r1.1-FREEZE-RECORD.md`.
- Amendment 8 (`ccca03a8…8f16`) governs how the analysis was run on the coverage that actually exists.

**Results of record:** `spikes/run1/s5_r1.1_run/analysis_results_a8.json`, sha256 `dcdf257df5b7187399d46558db2732ec597659b8f5e1789683535aa7230b1209` (inter `2656bf6`).
- Produced by `run1/r1.1/analysis_r11_a8.py` (`c4b16ebb…5dd4`) over the frozen `analysis_r11.py` (`b86fe1db…f06e`, unchanged).
- Input bundle `s5_r1.1_run/analysis_bundle_a8.json` (`b71eca89…a4a0`).
- **One run**, after gate 8 (seq 546) and gate 7 (seq 545). Committed before it was read.

**Escalation record (L2–L5):** `run1/s5_r1.1_l2/`; the final grades are in `l5_result.json` (`05eb1302…313e`, inter `ccc1ca6`).

**Status: DRAFT for review.** Cartan reviews it as a checking job.

---

## 1. Verdict

**Outcome under §8: "G1 fail, point κ ≥ 0.6", that is, *inconclusive (underpowered)*.** The judging side is **not** claimed validated. Per the §8 table, round 1.2's double-graded set is sized from 1.1's measured variance (owners: qbp-architecture and deming; §6 below). The decision is the same with and without W1820708574 (C1).

| Gate | With W1820708574 | Without W1820708574 (C1) | Bar | Reading |
|---|---|---|---|---|
| **G1**, κ verifier v1 vs checker v1 on the double-graded set | κ **0.696** on 108 of 120 (18 papers); raw 0.861, prevalence 0.653; 95% CI **[0.532, 0.856]** | κ **0.713** on 102 of 114 (17 papers); CI [0.533, 0.880] | lower bound ≥ 0.6 | **fail** (point ≥ 0.6, so inconclusive) |
| **G2**, audit: both labellers confirm the agreed grade | **void** under R2 (labeller_a's header sha is abbreviated) | void | ≥ 17 of 20 | **void**; also only 8 of 20 items are usable (§3) |
| **G3**, G1 without W7160385925 | κ 0.690 on 102 (17 papers); CI [0.516, 0.862] | κ 0.706 on 96; CI [0.510, 0.889] | lower bound ≥ 0.6 | not evaluated (lower bound below bar; `decide()` stops at G1) |
| Validity (C3 sha, safety stop, kill) | not void | not void | | valid |

**Bootstrap:** paper-cluster, B = 10,000, seed 251117. **0 undefined replicates** in all four intervals, so R6 doesn't fire.

**Coverage, under amendment 8 (A8-1/A8-2):** 12 of the 120 pairs are missing. They are two whole papers:
- **W4235693166:** budget-incomplete, 3 calls, 133,289 four-field against the 110k per-run stop. All 20 of its claims are ungraded.
- **W3134337821:** the checker's answer was rejected at L0 (a one-ended fence).

They are not missing at random, so the 108 are not claimed to stand for the 120.

## 2. What the κ says, and what it doesn't
- **The point estimate is above the bar,** at about 0.70 under the generated v1 rubric, against round 1's 0.494. That is **consistent with** the RCA reading that vocabulary drove the round 1 disagreement. It is not a demonstrated cause: the comparison crosses rounds, rests on coverage-reduced data, and has no interval on the difference.
- **The interval is too wide to decide.** The lower bound is 0.53, against a bar of 0.6.
  - The width comes from clustering: 18 papers carry the variance, not 108 claims.
  - The point estimate is stable when W7160385925 is dropped (0.690). **G3 is not evaluated:** its lower bound, 0.516 (0.510 without C1), is below the bar, and `decide()` stops at G1. The H1-breadth worry from round 1 is therefore not answered either way.
- **Agreement is not validity.** The validity check (G2) is void, so nothing here says the agreed grades are *correct*. Only that two raters from different families converge on them.

## 3. G2: the audit
- **Headline: void.**
  - R2 (amendment 1), as frozen: "a missing or mismatched sha voids that labeller's set".
  - qbp-oppenheimer's label file header carries `"rubric_sha": "f950c385…ed23"`, an abbreviation, not the pinned 64-character value.
  - cartan confirmed the reading at gate 8 (seq 546). No repair was made.
  - **G2-void did not reach the "not listed → L4 → beekeeper" route** (A8-4). The frozen `decide()` checks G1 first, and G1 failed, so the decision was taken there. G2 is reported here as void, but it played no part in the outcome.
- **Independently inconclusive:** the Gemini labeller (labeller_b) parsed on only 5 of its 11 audit papers.
  - That leaves 8 usable items; the other 12 were PARSE_FAILED, including a new LaTeX-backslash failure mode.
  - G2 can't reach 17 of 20 on 8 items (ruling at seq 427/432).
- **Sensitivity line, non-headline (cartan seq 546), "if R2 had accepted the abbreviation":**
  - both labellers confirm the agreed grade on **8 of 8** usable items;
  - qbp-oppenheimer alone matches the agreed grade on **18 of 20**. The 2 misses are W2085099209 n16 (equations-only input) and W7168273025 n6.

  This reads as encouraging, not as a pass.

## 4. Precision under rubric v1 (single verifier, unaudited, amendment 1 R4)
Headline claims are graded by one verifier, with no audit coverage beyond the 20, so these figures are labelled **unaudited**. Excluded as ungraded (W4235693166): 6 Haiku and 10 Opus headline claims.

| Arm | v1 faithful | Wilson 95% | Round 1 (lean grader, same claims) |
|---|---|---|---|
| Haiku | 83 / 129 = **0.643** | [0.558, 0.721] | 0.922 |
| Opus | 141 / 180 = **0.783** | [0.718, 0.837] | 0.939 |

- **Without W1820708574:** Haiku 0.645 (78/121), Opus 0.800 (136/170).
- **By domain, Haiku / Opus faithful:**
  - maths 43/61 and 77/91;
  - physics 40/68 and 64/89.
- **The contaminated 62 are circular** (the rules were written while reading them): Haiku 28/51, Opus 1/7. They are reported only and enter no gate.
- **Predictions (directional, not gates):**
  - **P1 holds:** pooled Haiku headline precision is 0.643, below 0.889.
  - **P2 holds, narrowly and on n = 7:** W7160385925's Haiku drop is 0.286, against a pooled drop of 0.279.

  Both are consistent with the RCA reading that R-proves and the stricter Kinds tests reject much of what the lean grader passed. Because G1 is inconclusive, this is **not** validated evidence that the extractor is ~64% faithful.

## 5. Load, escalation and cost
- **Doubt rate:** 78 of 367 = **21.3%**, against a 15% planning figure. That is a deviation, recorded at `b9c9722`: L1 scope was all 78 doubts, with fresh per-paper checker calls.
- **The ladder:**

| Layer | Reached | Outcome |
|---|---|---|
| L1 (checker second opinion) | 78 | 316 of 367 settled after L1; 8 stay **pending at L1** (W1778604937 and W3134337821 answers were L0-rejected; amend-6 H3, named); 43 split → L2 |
| L2 (fresh verifier + checker, both positions) | 43 | 12 converged; 31 impasse (29 grade splits, 2 no-passage); 0 L0-reject |
| L3 (qbp-oppenheimer, budget 30) | 18 | 5 settled; 13 referred to L4 as rule-meaning |
| L4 (panel + cartan; cth-implementor unexposed alternate) | 26 | 6 settled (all four readers agree); 20 → L5 |
| L5 (beekeeper, batched) | 20 | Q-A, Q-B and Q-D settle 17 (12 + 4 + 1); Q-E admitted B13's object form, and the panel then settled it by fact-check (wrong-modality); Q-C sent B8 and B9 to the fix round (amendment 7), settled unanimously |

- **Final grades for the 26 L4/L5 items:**
  - **Scope:** these are calibration and rubric-v2 input. All L3, L4 and L5 rulings apply forward only.
  - **The B8/B9 re-score** (by beekeeper direction) changes only those two items' L4/L5 grades. **It enters no headline figure:** κ, G1–G3, the audit and precision all use the verifier and checker grades, as frozen.
  - **The grades are:**
  - faithful 11
  - wrong-relation 9
  - wrong-modality 4
  - wrong-direction 1
  - wrong-locator 1
- **Tokens,** of record in `s5_r1.1_run/token_totals_r11.json`, produced by `r1.1/token_totals_r11.py`:
  - **Opus:** 4,059,507 four-field (probe 1,373,127; run 2,686,380) against the 4.65M line (amendment 6). This is `opus_ledger.py`'s own output.
  - **Gemini:** 1,353,923 three-field against the 2.1M line. That is the pinned shared guard's `cumulative_gemini_spend()` (1,225,446), run on the state-of-record ref `7d29d4e`, plus the 128,477-token PARSE_FAILED addendum.
  - Both are within grant. L3–L5 and the fix round were seat reads only.
  - The analysis results' `routing_and_tokens` field is `null`: the bundle didn't carry them. This file is the record (A8-6).

## 6. Consequence and next step
- **§8 row: "G1 fail, point κ ≥ 0.6".** The required action is: "Inconclusive (underpowered). Not claimed validated. 1.2's double-graded set is sized from 1.1's measured variance." Owners: qbp-architecture; deming.
- **Sizing (deming, seq 548, correcting the director's first napkin):**
  - **The base:** the interval's half-width is 0.162 at 18 papers, and the width scales roughly as 1/√papers.
  - **The first napkin was too small, and is a floor at most:** a half-width of 0.10 needs about 47 papers. The CI is also asymmetric, with a lower gap of 0.164 (cartan seq 550). At a true κ of 0.70, that puts the *expected* lower bound exactly on 0.6, so it clears the bar only about half the time.
  - **For ~80% power** (one-sided α 0.025), the half-width must be ≤ 0.07, which needs **about 95–100 papers**.
  - **If the true κ is 0.65,** the same power needs about 4× that. So lean toward the upper end, or pre-register an interim look at about 50 papers, with a stop rule.
  - **Assumptions to state in the pre-reg:**
    - the per-paper variance seen at 18 papers carries over;
    - size on papers, not claims, because claims within a paper correlate;
    - n = 18 is a small base for the variance itself, so ±20% on n is noise.
  - **Cost is about 5× round 1.1's grading spend.** The pre-reg needs a ledger line priced from 1.1's measured per-paper cost before freeze, which deming checks at gate 7.
- **G2 for the next round:** labeller headers carry the full 64-character sha, checked at L0 time, not at analysis (inter#326). The Gemini labeller's format failures need the H7-style repair rule, or a different labeller, before the audit can reach 20.
- **Rubric v2 (inter#318):** the five L5 answers (gloss = label; term↔definition both admitted, with an example; the flip rule; noun-phrase assertions admitted; evidence sized to the claim), plus the L3/L4 proposed rules.
- **Tooling:** inter#327 (the text cut and source snapshots). inter#326 is the learnings register, and includes the beekeeper's antifragile claim-fix-round proposal.
- **The next round is directed by contextus-impl** (beekeeper ruling, relayed by deming).

## 7. Disclosures
1. **The analysis ran on coverage-reduced data** under amendment 8, which was frozen and gate-signed before any number was computed. Counts already public at freeze are disclosed in the amendment.
2. **W1820708574** was rated under the verifier-v1 dispatch, before the read plan (amendment 5 E4). Every headline figure is given with and without it (C1), and the decision doesn't change.
3. **Input quality:**
   - W2085099209's grader input is equations only, with no prose (L5 Q-A).
   - W3162009980 was cut at 40,000 characters (L5 Q-C, inter#327).
   - A 2026-11-29 re-fetch showed ar5iv render drift: 99.634% token match, render-only.
4. **Independence at L4:** cartan's part A readings were posted in full on the channel (seq 500), so every panel reader was exposed before ruling. cth-implementor was the unexposed leg, sealed as sha-only. The six settled L4 items have all four readers agreeing.
5. **Director errors, on the record:**
   - session sizing and the full-text fallback (halt #1); claims-section leakage into excerpts (halt #2);
   - the item 5 L4 reason (erratum `d82be21`);
   - overstated independence (corrected at seq 503);
   - an ~18 h delay before calling the L4 reveal (cartan's halt, seq 512);
   - a stale ledger test known-answer.

   They are logged for deming's RCA and in inter#326.
6. **G2 void is a format defect, not a disagreement.** The sensitivity line (§3) is given for transparency and is not a gate.
7. **One analysis run.** Known-answer tests passed before it (6/6, 5/5 mutants KILLED), and there was no re-run. The log, re-run at the run's commit, is `s5_r1.1_run/analysis_a8_tests.log`; the mutant script is `r1.1/mutants_analysis_r11_a8.py`.

## 8. Record convention (inter#224 items 4–6)
- **Claims:**
  - *Grounded:*
    - the escalation ladder runs end to end and closes every item that entered L2–L5 (L3 within budget); 8 stay pending at L1 (L0-rejected, named);
    - the cost is measured and within grant (`token_totals_r11.json`).
  - *Unverified / inconclusive:*
    - that the generated v1 rubric *raised* agreement. The point estimate, about 0.70 against round 1's 0.494 and stable without W7160385925 and W1820708574, is consistent with the RCA. But the comparison crosses rounds, rests on coverage-reduced data and has no interval on the difference;
    - whether agreement clears 0.6 (lower bound 0.53);
    - whether agreed grades are correct (G2 void, and 8 of 20 usable);
    - v1 precision (single verifier, unaudited).
  - *Mislabeled risk:*
    - reading κ 0.70 as "the judging side is validated";
    - reading 0.64 / 0.78 as "the extractor is 64% / 78% faithful".

    Neither is supported until G1 and G2 pass on an adequately sized round.
- **Fired planning row:** §8 "G1 fail, point κ ≥ 0.6", whose consequence is to size 1.2 from 1.1's variance (§6). The "every outcome" row also applies: round 1's record is unchanged; 1.1 grades are additive; L3/L4 rulings and P4 clusters feed the refinement queue; known gaps are stated.
- **Lock:** none. This is a spike, nothing merges to main, and there is no CI drift-gate.

E-grade: no move is claimed for faithfulness. The agreement point estimate is recorded as `consistent` with the vocabulary RCA, but not as `validated`. F = napkin.
