# contextus-seed-corpus round 1.1: amendment 7 (Q-C fix round: B8, B9 re-scored against the full paper)

**Amends:** the pre-reg `contextus-seed-corpus-r1.1-prereg-DRAFT.md` (`68cf5822…e2e6`) together with amendments 1–6 (6 = `49030839…534d`). None of them is edited.

**Disclosure for the record.**
- This amendment is made **after run data**. L1–L4 have run, and the L5 batch (`s5_r1.1_l2/l5_batch.md`, `faca2396…4d9d`) is answered.
- It is the **beekeeper's L5 ruling on Q-C**, given 2026-11-29 in qbp-oppenheimer's session and relayed at spike-seed-corpus-s4 seq 521. The ruling, verbatim: "They should scored now as a fix round with the full paper, and fix the tool." The beekeeper repeated the go in the director's session on the same day: "go ahead and finish the Q-C fix round".
- His principle, verbatim: "a claim come with its supporting evidence, if it's the primary thesis of the paper it might need the full paper but if the claim is a subsection it might need less then that."
- **This is the only re-scoring of round 1.1.** Every other L5 answer (Q-A, Q-B, Q-D, Q-E) is forward-only rubric v2 text (inter#318).
- **No outcome threshold moves.** G1 (κ on the 120) and G2 (the audit) do not depend on L4 or L5 grades.

## F1. Scope
Two items, both from W3162009980 (arXiv 2105.07888):

| id | n | claim |
|---|---|---|
| B8 | 5 | ExtrDisc (category of extremally disconnected compact Hausdorff spaces) `equivalent-to` category of extremally disconnected profinite sets, `stated`, locator Prop. 2.1.2 |
| B9 | 20 | Prop. 4.2.7 `proves` fully faithful embedding C ↪ Ani(C), `stated`, locator Prop. 4.2.7 |

Their L4 readings were:
- **B8 and B9:** the panel (qbp-oppenheimer, qbp-architecture) said `faithful`; cartan and cth-implementor said `wrong-locator`.
- **The split turned on input:** the bodies of Prop. 2.1.2 and Prop. 4.2.7 lay past the 40,000-character cut of the graded text (`arxiv_text_cache.py` `MAX_CHARS`).

## F2. Evidence: the full paper
- **Text:** `run1/s5_r1.1_l2/fix_qc/W3162009980.fulltext.txt`.
  - sha256 `57f275d6069e3dde2c55837fb0fd09022fffb37866700677f4c0e58dd74edc0d`, 147,804 chars, 310 statements.
  - Committed as raw input at inter `be296d4`, before any reading.
- **How it was built:** `run1/r1.1/fixround_fulltext.py` calls `arxiv_text_cache.py`'s own fetch and parse functions, with no cut. The committed run log is untouched; the fix round's own log is `fix_qc/fetch_log.jsonl`.
- **Drift against the graded text:** `run1/r1.1/fixround_drift.py` writes `fix_qc/drift_report.json`.
  - 99.634% of the graded tokens match.
  - The 21 differences are ar5iv re-render changes only: citation keys renamed (`[Sch19]` → `[Sch19c]`, `[Hai20]` → `[Hai20b]`, `[Sch19a]` → `[Sch19b]`) and the `\lx@inpgf@ignorespaces` LaTeX residue removed.
  - No prose or statement text differs. The graded text ends at about token 6,284 of 23,651.
  - Recorded at inter#326, row 2.

## F3. Readers, sealing and settlement
- **Readers:** the four L4 readers: qbp-oppenheimer, qbp-architecture, cartan and cth-implementor.
  - Each grades B8 and B9 under rubric v1 (`f950c385…ed23`), with the six v1 grades and the checker-v1 precedence order.
  - The evidence is the full text in F2, plus each reader's own L4 file.
- **Sealing:** each reader posts **only the sha256** of its fix-round file. No content goes on the bus until the director calls the reveal, and no bulk history reads are allowed on the channel (amend-6 practice, inter#326 rows 3–4).
- **Settlement:** the same rule as L4 (seq 507). An item is settled when the panel agrees **and** cth-implementor agrees. Otherwise it returns to the beekeeper with all four readings attached.
- **Spend:** seat reads only. No API calls; gate 7 is unaffected.

## F4. Tool defect (the second half of the ruling)
The defect is the 40,000-character cut. It is filed as **inter#327** (sub-issue of inter#326), with the beekeeper's "evidence sized to the claim" requirement; the fix belongs to round 2 and its tool. The fix round fetches without the cut and changes nothing in the round 1.1 pipeline.

## Sign-offs
- director (qbp-architecture);
- cartan, gate 8: F2–F3 method;
- deming, gate 7: no spend and box safety (one fetch under boxrun, 1 GB / 300 s cap);
- contextus-impl: registry and rubric untouched.

The beekeeper's ruling is recorded above.
