# Relation vocabulary v2: changes from v1, with evidence

**Status:** DRAFT rev 1 (rev 0 plus qbp-oppenheimer's fixes F1–F3, inter#318 issuecomment-7266673793), from qbp-architecture (the round 1.1 director). The meaning is for qbp-oppenheimer to sign, as the v1 signer. Nothing here re-scores round 1.1: every change applies forward, from round 2 on.

**Evidence base:**
- the round 1.1 report, `spikes/contextus-seed-corpus-r1.1-report.md` (inter `1ef3fb7`, sha `351c9714…e265`);
- the L2–L5 record, `spikes/run1/s5_r1.1_l2/`, with final grades in `l5_result.json` (`05eb1302…313e`);
- the beekeeper's five L5 answers (Q-A to Q-E, bus seq 521);
- the L4 readers' proposed rules, from all four L4 readers:
  - `l4_rulings_qbp-architecture*.md` (R-a … R-i);
  - `l4_reveal/l4_rulings_qbp-oppenheimer.json` (`v2_text`);
  - `l4_reveal/l4_cartan_readings_B.md`;
  - `l4_reveal/l4_cth-implementor.md`.

Item ids (A1–A13, B1–B13) are the L5 batch's.

## Changes

| # | Where | Change | Evidence | Kind |
|---|---|---|---|---|
| C1 | Field conventions | A noun phrase is a statement when it carries the whole assertion. A phrase that names only a kind of result ("explicit formula for X") is not | L5 Q-E; L4 R-d / R-h; oppenheimer Q3 `v2_text`; B9 (faithful, fix round); A11 (wrong-relation, all four readers) | beekeeper answer |
| C2 | Field conventions | Labels are labels: an extractor's gloss is never on its own grounds for `not-in-paper`. Exception: a `defines` term must be introduced in the text | L5 Q-A; L4 R-b; oppenheimer Q2 `v2_text` | beekeeper answer |
| C3 | Field conventions; §5 test | In an equations-only passage, the displayed equations are the quote, and a premise is invoked if the head follows from it in the displayed chain | L5 Q-A; L4 R-a; A3–A8, B2–B7 | beekeeper answer |
| C4 | Field conventions | Locator: a "cf. Prop. N" cross-reference counts only if Prop. N's own body asserts the claim. Range locators: any asserting equation inside the range. Compound locators: every part must be correct | L5 Q-C fix round (amend-7): all four readers graded B8 wrong-locator once Prop. 2.1.2's body was visible. **This overturns the panel's own L4 rule** (R-i / oppenheimer Q4), which had accepted the cf. tag without the body. Range and compound clauses: oppenheimer Q4 `v2_text` | fix-round result |
| C5 | Field conventions | Evidence sized to the claim: no grading from a pointer when the located passage is missing. Set `doubt` with `evidence-missing:` and send the item to a full-text fix round | L5 Q-C ("evidence sized to the claim"); inter#327; inter#326 row 1 | beekeeper answer |
| C6 | Grading conventions (new) | The precedence order, stated in the rubric so every rater shares it; report the highest-ranked defect only | Checker-v1 precedence (it was only in the prompts); cth-implementor's B1 proposal | made explicit |
| C7 | Grading conventions | **The flip rule:** swap subject and object (head and tail) before grading wrong-relation; if the swapped claim passes, the grade is wrong-direction | L5 Q-D; A9 (RCA item 16); cth-implementor's A9 proposal | beekeeper answer |
| C8 | Grading conventions; §1 | Object in the subject slot of `proves` → wrong-relation, rewrite as `has-property`. New `proves` example (c) and a form-only near-miss | Round 1.1 tally: 40 of 41 `proves` wrong-relation grades have this shape. The v1 test already said it, but it sat only in §1 | made explicit |
| C9 | §3 `defines` | Both shapes admitted: (i) definition → term; (ii) term → defining content. A subject that only repeats the term is degenerate. First introduction by `=` in a display, or "where X is", counts as introducing. New example (c), B10 | L5 Q-B; L4 R-c / R-g; oppenheimer Q1 `v2_text`; B1, B10, B11, B12. Tally: `defines` caused 8 of the 15 faithful/not-faithful disagreements on the double-graded set, and 5 of those 8 were faithful vs wrong-direction (the Q-B shape) | beekeeper answer |
| C10 | §5 `depends-on` test | A hypothesis of the head's own statement is a premise, as well as a step of its proof | L4 R-b; A10 (faithful, all four readers); cth-implementor's A10 proposal | L4 settled |
| C11 | §6 `generalises` | A defined notion is an object, even when it is a broader notion plus a hypothesis; type the inclusion of their categories as `subobject-of`. Near-miss A1 | A1 (wrong-relation, all four readers); L4 R-e; cth-implementor's A1 proposal. Tally: 5 of the 6 `specialises` wrong-relation grades have this shape | L4 settled |
| C12 | Settled (ii) | The `has-property` threshold is still open. Round 1.1 could not measure it: its claims predate the type, so its share is 0% in all 19 papers. It is measured in round 2 | Round 1.1 tally (descriptive, from the committed grader inputs) | data gap |

## Rev 1 (qbp-oppenheimer's fix list, seq 554)
- **F1:** the A11 near-miss says "Prop. 4.7's displayed equation", because the label "(4.20)" isn't in the graded text.
- **F2:** the flip rule's A9 example now says why the flipped edge passes: its tail reads as the hypothesis "A is an AC G_2-instanton" (C10). The §5 RCA item 16 near-miss is marked wrong-direction (flip rule).
- **F3:** the §3 Direction line names the two admitted shapes directly.
- **O1** (statements cached without proofs or nearby prose, so attribution can be missed, as with B13) goes to inter#327, not to the rubric.

## Not changed, and why
- **A separate "form-only" grade** (L4 R-d): adding a grade changes the grade set and κ's categories. That is a round 2 pre-reg decision, not rubric text. v2 grades form-only defects wrong-relation (C1).
- **A theory-level head for `depends-on`** ("foundational to theory Y", cth-implementor's A2 proposal): v1 example (a), Nöbeling → solid abelian groups, already admits this shape. No new rule.
- **Physics relations** (`predicts`, `constrains`, `measures`; inter#300 Q2) and the Mathlib-declaration object kind (inter#317) stay open, as in v1.
- **The `quote` field as required:** this is round 2 extraction-schema scope, as the v1 README says.

## Before signing
1. The signer re-checks every **[r1.1 final]** example against the paper text, as was done for v1 rev 3.
2. The signed file is renamed `relation-definitions-v2-SIGNED.md`. Then `relation-types-v2.yaml`, `.json` and `relation-rubric-v2.txt` are generated by the spike-branch generator.
   - No generator change is needed: the new conventions sit inside the "Field conventions" block, which the generator copies byte for byte.
   - The registry needs no change either: types, arity and rewrites are as in v1.
3. **A calibration check before freeze** (proposed for the round 2 pre-reg). A fresh verifier, under v2, grades the 26 L4/L5 items.
   - It should reproduce the final grades.
   - Any item it misses points to v2 text to fix.
   - These items are contaminated by the rule-making, so they are calibration only and never enter a headline.
