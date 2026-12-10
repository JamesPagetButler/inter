# Relation vocabulary v3: changes from v2, with evidence

**Status:** DRAFT rev 1 (rev 0 plus qbp-oppenheimer's fixes F1–F8, inter#318 issuecomment-7267190694), from qbp-architecture, on the beekeeper's direction (2026-11-30, first-hand in qbp-architecture's session): "add signed physics relations to the vocabulary for round 2". qbp-oppenheimer signs the meaning. v2 is kept unchanged, as a pinned version. Once v3 is signed, round 1.2 pins it in place of v2.

## Why signs

The source design doc (Native Epistemic Substrates on MDCUs, §4.1) defines **frustration** as parallel paths between two nodes whose signs come out opposite. v1 and v2 have no sign. Round 1's pre-reg dropped signed edges for maths papers. So frustration could not be expressed on any claim we have.

## Changes

| # | Change | Evidence |
|---|---|---|
| D1 | **Sign convention** (field conventions). Each type has a fixed sign in the registry: +1, −1 or unsigned. A path's sign is the product of its signed edges. Unsigned structural edges join nodes without changing a path's sign. A negation inside an object's text is content, not a sign | Source doc §4.1 (frustration = opposite path signs). Wyrd has no sign field (wyrd#112), so the sign is a registry property, held in the spike harness for round 1.2 (bus seq 575) |
| D2 | **Structural relations are unsigned, not +1.** This replaces the director's first proposal for round 1.2 L5 (seq 570), which had "every other relation +1" | `defines`, `equivalent-to`, `subobject-of`, `generalises`, `has-property` and `uses-technique` assert no support or opposition. Giving them +1 would let a path through them seem to support something, and would create false frustrations |
| D3 | `depends-on` = +1: support flows from the premises to the head | If a premise is contradicted, the head is undermined. That is how a conflict reaches the assumptions behind a prediction |
| D4 | §11 `predicts` (+1) | W2015765968, Abstract: "a Higgs mass around 170 GeV" (verified against the grader-input text). **This claim was never extracted in round 1**: the vocabulary had no word for it |
| D5 | §12 `agrees-with` (+1, symmetric) | W2015765968, Abstract: "a top mass compatible with present experimental value" (verified). W2018785023 c28 shows the gap: an agreement folded into a `depends-on` object |
| D6 | §13 `contradicts` (−1, symmetric) | Required by D1, because frustration needs a negative evidential edge. **No corpus example:** none of the 50 round-1 physics papers asserts a contradiction at statement level. The signer supplies two, or the type stays unsigned |
| D7 | §14 `excludes` (−1) | W2046714423 c4 pushes "exclusion of the first case" into `proves`. W2018785023 "Homogeneity … excludes warp factors" (restatement) |
| D8 | Grading: a wrong sign is wrong-relation | The sign is fixed per type, so a sign error is a type error. This adds no new grade, which keeps κ's categories unchanged |

## Rev 1 (qbp-oppenheimer's fix list, seq 582)
- **F1–F4:** all six `[restatement only]` examples were verified against the paper text and now quote it. W3030730219 is `cited`; Remark 2.10 is quoted exactly; W2018785023 uses the paper's wording; W2046714423 spells out case 1.
- **F5:** `contradicts` has fewer than two clean examples in all 100 texts. It moves to `pending-types-v3.md`. It is **not in the registry**, so the validator rejects it and the rubric doesn't show it. Not extracted in round 1.2. §14 `excludes` is renumbered §13.
- **F6:** a path's sign is used only to detect frustration, never as support or refutation between its endpoints.
- **F7:** `conjectures` gets `weight: low` in the registry, matching "(weak)".
- **F8:** the negation limit is in Settled (v). P and not-P are different nodes, so frustration counts are a lower bound.
- Also: "the same as" is added to §12's trigger words.

## Measured context (descriptive)
- **Signed language is rare in this corpus.** Across 50 physics restatements, 43 lines use signed verbs, and most are false hits ("the support of a function", "a stabiliser group"). About 10 are real.
- **The cause** is that round 1 read only abstracts, introductions and theorem statements, of mainly mathematical-physics papers. The doc's frustration examples come from empirical PINN literature, where effect claims ("X improves Y", "X degrades Y") are everywhere.
- **For round 1.2:** expect few signed claims from this corpus. A frustration test needs a physics or empirical slice, and full-text reading (inter#327).

## Not added, and why
- **Causal-effect relations** (`enhances` / `suppresses`): these are the doc's main PINN shape, but none occurs in our corpus, so there's nothing to verify an example against. They're the next candidates once an empirical slice is in a round.
- **`constrains`** (a parameter restricted to a range): the sign is ambiguous. Use `excludes` for the ruled-out part, or `has-property`.
- **`measures`**: no observational papers in the corpus.

## Before signing
1. The signer verifies each `[restatement only]` example against the paper text, and supplies two examples for `contradicts`.
2. Then the file is renamed SIGNED, and the yaml source pin, json and rubric are generated, as for v2. The generator check passes on this draft (14 of 14 sections).
3. Round 1.2's L5 changes from "every other relation +1" to the table in D1.
