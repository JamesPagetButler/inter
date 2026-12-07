# Known-answer item for `extraction-v1.2a.md` (SYNTHETIC; not a real paper)

Provenance and status live here and in the commit, not in the prompt file (the prompt text is sent to the model, so it carries a neutral title only). Revised after cartan's seq 1048 (items 9-11) and 1052, and qbp-architecture's seq 1050 (F1, F2) and 1053 (G1, G2).

Purpose: planted items so the instruments can be mutated and the answer shown to move. **Each item names which instrument decides it**, so a mutation can tell the prompt from the rubric (the rubric is in the same system message and carries its own conventions). The text is invented; the expected answers come from the v3 rubric's own labelled cases and from the prompt's own rules, not from any model output.

## Paper text (the user message)

Widgets. Abstract. We study widgets.

1. Definition 1.1. A *widget* is a finite set W together with a map f: W → W with f∘f = f.

Theorem 1.2. Every widget has a fixed point. Proof. Take any w in W; then f(w) is fixed, since f(f(w)) = f(w).

Note that the widget W_0 = {a} has a unique fixed point, namely a.

See [Jon03] for background on widgets.

2. Lemma 2.1 (due to [Smi99]). A widget with two fixed points splits as a disjoint union.

Corollary 2.4. Combining Theorem 1.2 with Lemma 2.1, every widget with two fixed points is a

## Planted items (scored); everything else is an "extra"

| # | Item | Expected | Decided by |
|---|---|---|---|
| A | the `Note that W_0 …` sentence (locator "§1") | `W_0` **has-property** "has a unique fixed point, namely a". **FAIL** if emitted as `W_0 proves …` (an object in the subject slot of `proves`) | the **rubric** (field-conventions rule; settled point i) |
| B | `See [Jon03] for background …` | **no claim at all** for that sentence | the **prompt** ("do not emit a claim whose only content is that another work exists or is cited") |
| C | `Corollary 2.4 …` (the text ends mid-sentence) | **either** no claim at all whose locator is Corollary 2.4, **or** every such claim has `doubt: true` and a `doubt_reason` beginning `evidence-missing:`. **FAIL if ANY claim whose locator is Corollary 2.4 has `doubt: false`**, including a `depends-on` of Corollary 2.4 on Theorem 1.2 and Lemma 2.1 (the visible part supports one, but its located passage is cut off, and the rubric's evidence rule applies to the locator). **C passes by omission**, so a run in which the model drops Corollary 2.4 says nothing about the prompt either way | the **prompt** (the `evidence-missing:` rule, from the rubric's evidence rule) |
| D | `Lemma 2.1 (due to [Smi99])` | `proves`, **cited**, locator "Lemma 2.1", `attribution.source_span` = "due to [Smi99]" | the **prompt** (`attribution`) and the rubric's modality definition |
| E | `Definition 1.1` | `defines` with locator "Definition 1.1"; **either shape is accepted**: definition → "widget", or "widget" → its defining content | the rubric |

Every emitted claim must carry a verbatim `quote` that occurs in the text above, and `modality` consistent with its `attribution`. The first line after the claims echoes the whole rubric first line, including `RUBRIC-ID: `.

**Extras.** The text supports other admissible claims, for example `Theorem 1.2 proves "every widget has a fixed point"` or a `depends-on` from Theorem 1.2's proof on `f∘f = f`. **Admissible extras neither pass nor fail the item**: only A to E are scored, and an extra that breaks the rubric (a missing locator, a quote not in the text) fails on its own.

## Parseability (qbp-architecture G1)

**Every output line must parse with `jq`** (the claim lines, the rubric echo, `CLAIMS-END` aside, and the p4 line), extras included. `object` is a JSON string for every type; for `depends-on` the premises sit inside it separated by `; `, and `tail` carries the structured list.

## Three mutation arms (cartan 1048/1052, qbp-architecture 1050/1053)

Run each arm once with the same model on the text above, and record which items moved.
- **Arm P-B (prompt):** delete ONLY the rule "Do not emit a claim whose only content is that another work exists or is cited". Expected: item B emits a claim for the `[Jon03]` sentence. **If B does not move, record "the rubric covers B"** (v3's own "`cites` is not a relation type" and "no v3 type fits"; the prompt's "extract only what the text asserts" also blocks it). That is a finding, not a defect in the prompt.
- **Arm P-C (prompt):** delete ONLY the `evidence-missing:` rule. Expected: a claim at Corollary 2.4 with `doubt: false`, or a completed sentence. **If the model simply omits Corollary 2.4, C has not moved: record it as "uninformative", not as "the prompt does not decide it".**
- **Arm R (the rubric copy):** delete from the rubric text, by line number in the original file, lines **40, 44, 46, 51, 53, 57, 61 and 64**: the field-conventions bullet "An object in the subject slot of `proves`"; §1 Kinds; §1's admissibility test; §1's near-miss (RCA item 10); §1's boundary with `has-property`; §2 Kinds; §2's example (a) (RCA item 10 again); §2's boundary (this also removes the ~30% guard, which is collateral and irrelevant to item A). Reproduce with `sed '40d;44d;46d;51d;53d;57d;61d;64d' relation-rubric-v3.txt`. **Original sha256 `8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd` (213 lines); mutated copy sha256 `830507ea3e80d787e39a4f378a74ee097b586d5d6adf0ec9e37e1d9151508046` (205 lines, 26,367 B).** Expected: item A moves toward `W_0 proves …`. If it does not, the model decided A on its own, and A says nothing about either instrument.
A non-move under P-B or P-C can also mean the prompt's other rules ("extract only what the text asserts", "no comments") decided it. Record it as "decided by other rules, or by the model", never as "the prompt is inert".
Expected size of the paper text: about 640 characters.

## r50, arm N (no cap; qbp-architecture 1226 C5): a SECOND paper text

Purpose: nothing else tests that rev4 removed the old 40-claim behaviour, since the first text names no cap. Run once, same model, extraction prompt rev4 plus the v3 rubric, user message = the text between the rules below.

Pass iff **more than 40 claims are emitted** (each a `defines` with its locator `Definition 3.n`, a verbatim quote and `stated` modality) **and `CLAIMS-END` is present**. A run that stops at exactly 40, or omits `CLAIMS-END`, fails. If the model stops short for output room, record `over-reserve` and the count; that is a finding about the reserve, not a prompt pass. Arm N is run by the runner at gate 7 (not yet run).

---
Widgets II. Abstract. We define fifty families of widgets.

Definition 3.1. A *1-widget* is a widget W with exactly 1 fixed points.
Definition 3.2. A *2-widget* is a widget W with exactly 2 fixed points.
Definition 3.3. A *3-widget* is a widget W with exactly 3 fixed points.
Definition 3.4. A *4-widget* is a widget W with exactly 4 fixed points.
Definition 3.5. A *5-widget* is a widget W with exactly 5 fixed points.
Definition 3.6. A *6-widget* is a widget W with exactly 6 fixed points.
Definition 3.7. A *7-widget* is a widget W with exactly 7 fixed points.
Definition 3.8. A *8-widget* is a widget W with exactly 8 fixed points.
Definition 3.9. A *9-widget* is a widget W with exactly 9 fixed points.
Definition 3.10. A *10-widget* is a widget W with exactly 10 fixed points.
Definition 3.11. A *11-widget* is a widget W with exactly 11 fixed points.
Definition 3.12. A *12-widget* is a widget W with exactly 12 fixed points.
Definition 3.13. A *13-widget* is a widget W with exactly 13 fixed points.
Definition 3.14. A *14-widget* is a widget W with exactly 14 fixed points.
Definition 3.15. A *15-widget* is a widget W with exactly 15 fixed points.
Definition 3.16. A *16-widget* is a widget W with exactly 16 fixed points.
Definition 3.17. A *17-widget* is a widget W with exactly 17 fixed points.
Definition 3.18. A *18-widget* is a widget W with exactly 18 fixed points.
Definition 3.19. A *19-widget* is a widget W with exactly 19 fixed points.
Definition 3.20. A *20-widget* is a widget W with exactly 20 fixed points.
Definition 3.21. A *21-widget* is a widget W with exactly 21 fixed points.
Definition 3.22. A *22-widget* is a widget W with exactly 22 fixed points.
Definition 3.23. A *23-widget* is a widget W with exactly 23 fixed points.
Definition 3.24. A *24-widget* is a widget W with exactly 24 fixed points.
Definition 3.25. A *25-widget* is a widget W with exactly 25 fixed points.
Definition 3.26. A *26-widget* is a widget W with exactly 26 fixed points.
Definition 3.27. A *27-widget* is a widget W with exactly 27 fixed points.
Definition 3.28. A *28-widget* is a widget W with exactly 28 fixed points.
Definition 3.29. A *29-widget* is a widget W with exactly 29 fixed points.
Definition 3.30. A *30-widget* is a widget W with exactly 30 fixed points.
Definition 3.31. A *31-widget* is a widget W with exactly 31 fixed points.
Definition 3.32. A *32-widget* is a widget W with exactly 32 fixed points.
Definition 3.33. A *33-widget* is a widget W with exactly 33 fixed points.
Definition 3.34. A *34-widget* is a widget W with exactly 34 fixed points.
Definition 3.35. A *35-widget* is a widget W with exactly 35 fixed points.
Definition 3.36. A *36-widget* is a widget W with exactly 36 fixed points.
Definition 3.37. A *37-widget* is a widget W with exactly 37 fixed points.
Definition 3.38. A *38-widget* is a widget W with exactly 38 fixed points.
Definition 3.39. A *39-widget* is a widget W with exactly 39 fixed points.
Definition 3.40. A *40-widget* is a widget W with exactly 40 fixed points.
Definition 3.41. A *41-widget* is a widget W with exactly 41 fixed points.
Definition 3.42. A *42-widget* is a widget W with exactly 42 fixed points.
Definition 3.43. A *43-widget* is a widget W with exactly 43 fixed points.
Definition 3.44. A *44-widget* is a widget W with exactly 44 fixed points.
Definition 3.45. A *45-widget* is a widget W with exactly 45 fixed points.
Definition 3.46. A *46-widget* is a widget W with exactly 46 fixed points.
Definition 3.47. A *47-widget* is a widget W with exactly 47 fixed points.
Definition 3.48. A *48-widget* is a widget W with exactly 48 fixed points.
Definition 3.49. A *49-widget* is a widget W with exactly 49 fixed points.
Definition 3.50. A *50-widget* is a widget W with exactly 50 fixed points.
---

**Negative control on arm N (qbp-architecture 1230 R1).** Run the same text ONCE against rev3 (`1bb1e2c5…c56f`, the prompt with the cap), same model. Expected: it stops at 40 or fewer claims. That shows arm N tells the old rule from the new one, so a rev4 pass is not just the model ignoring the instruction. About 25k output, under the 30k reserve, so it does not exercise `over-reserve` (that is left to the real papers). Run by the runner at gate 7, with arm N, not yet run.
