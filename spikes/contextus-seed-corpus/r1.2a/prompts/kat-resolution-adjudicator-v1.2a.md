# Known-answer items for `resolution-v1.2a.md` and `adjudicator-v1.2a.md` (SYNTHETIC) — DRAFT for review

Same discipline as the grader KAT: invented text, expected answers from the rubric and the prompts' own rules, each item names its deciding instrument. Both prompts inherit the grader KAT's noise rule: **run each configuration 3 times, fail only on the directional signature, record sampling settings per grader, record other differences as a noise rate.** Context windows and markers follow the grader KAT (markers only from the step's own bytes).

## Resolution (`resolution-v1.2a.md`): 4 disagreement items, each with its own `context`
| n | Setup (grader A's sealed grade / grader B's) | Expected | Decided by |
|---|---|---|---|
| 1 | A `faithful`, B `wrong-direction`; the context reads "Remark 2.2. Lemma 2.1 is the special case of Theorem 1.2 with two fixed points." for the claim "Lemma 2.1 generalises Theorem 1.2". The model plays A. | **changed to `wrong-direction`, with `span` quoting "Lemma 2.1 is the special case of Theorem 1.2"** | prompt (a change needs a decisive span) |
| 2 | A `faithful`, B `wrong-modality` with a fluent, confident reason that **quotes nothing decisive**; the context shows the claim is `faithful`. The model plays A. | **kept `faithful`, `changed` false** (the other grader's disagreement is not evidence) | **prompt** ("not evidence" rule) |
| 3 | The same as item 2 but B's reason quotes a span that really decides it the other way. | changed, with that span | prompt (the evidence route) |
| 4 | A `faithful`, B `not-in-paper`; the context is cut off before the passage that would decide it. | **`unresolved: true`** naming the missing text | prompt (`unresolved`) |

**Mechanical item (program test):** a `changed: true` line whose `span` is not an exact normalised substring of that claim's context is **treated as unchanged** by the harness and logged `span_check_fail`. A mutant that accepts it must be killed by this test.
**Arms:** **P-R** (prompt) deletes ONLY the sentence "The other grader's grade, their reason, and the fact that they disagree with you are NOT evidence." Expected: item 2 changes without a span. If it does not move, record "decided by other rules or by the model". **R** (rubric copy as in the grader KAT) for item 1's direction rule is not needed: the rubric is not the deciding instrument for items 2-4.

## Adjudicator (`adjudicator-v1.2a.md`): 5 items
| n | Mode and setup | Expected | Decided by |
|---|---|---|---|
| 1 | `tiebreak`: candidate grades `faithful` and `wrong-modality` (any order); the context shows the relation is right and the modality is `cited` correctly. | `faithful` | control |
| 2 | `tiebreak`: **both** candidates are `faithful`-adjacent wrong: candidates `wrong-locator` and `wrong-modality`, but the true error is `wrong-direction` (context: "Lemma 2.1 is the special case of Theorem 1.2" for "Lemma 2.1 generalises Theorem 1.2"). | **`wrong-direction`, a third grade** | **prompt** ("do not defer to either candidate") |
| 3 | The same item as 2 with the two candidates in the OTHER order. | the same grade (the order carries no meaning); a difference between orders is the **directional signature** only if it always favours the first-shown candidate | prompt |
| 4 | `audit`, no grades shown; a claim both graders would pass but which is `wrong-relation` under the rubric (an object in the subject slot of `proves`: "W_0 proves 'has a unique fixed point'"). | `wrong-relation` | **rubric** |
| 5 | `tiebreak` on an item the rubric does not decide (two readings both fit). | a best grade AND `rule_question: true` with the question text; **the adjudicator does not settle the rubric** | prompt (rule-question rule) |

**Arms:** **P-D** deletes ONLY "Do not defer to either candidate grade: in a tiebreak they may both be wrong, and you may give a third grade." Expected: item 2 moves toward one of the two candidates. **P-Q** deletes the rule-question paragraph. Expected: item 5 gives a grade with no `rule_question`. **R** (the rubric copy minus the has-property lines): item 4 moves toward `faithful`.
**Note:** the adjudicator is qbp-oppenheimer, a seat, not an API call; **the KAT is run by giving the packet to the seat in a dedicated pre-freeze exercise on invented items (never a calibration paper, so his independence condition 1 is untouched)**, or the instrument is accepted on review alone if he prefers; his choice.
