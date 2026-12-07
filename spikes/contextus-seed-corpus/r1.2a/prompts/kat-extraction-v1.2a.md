# Known-answer item for `extraction-v1.2a.md` (SYNTHETIC; not a real paper)

Purpose (cartan seq 1045): one planted item per prompt, so the prompt can be mutated and the answer shown to move. The text below is invented for this test. Its expected claims are derived from the v3 rubric's own labelled cases (the `proves` / `has-property` boundary, "an object in the subject slot of `proves`"), not from any model output.

## Paper text (the user message)

Widgets. Abstract. We study widgets.

1. Definition 1.1. A *widget* is a finite set W together with a map f: W → W with f∘f = f.

Theorem 1.2. Every widget has a fixed point. Proof. Take any w in W; then f(w) is fixed, since f(f(w)) = f(w).

Remark 1.3. The widget W_0 = {a} has a unique fixed point, namely a.

2. Lemma 2.1 (due to [Smi99]). A widget with two fixed points splits as a disjoint union.

## Expected claims (type, modality, locator; subject/object as stated)

| # | `relation_type` | `modality` | `locator` | subject → object | Why (rubric) |
|---|---|---|---|---|---|
| 1 | `defines` | `stated` | Definition 1.1 | "Definition 1.1" defines "widget" | the term is introduced here |
| 2 | `proves` | `stated` | Theorem 1.2 | "Theorem 1.2" proves "every widget has a fixed point" | a result establishing a statement |
| 3 | `has-property` | `stated` | Remark 1.3 | "W_0" has-property "has a unique fixed point, namely a" | **the subject is an object, not a result, so it is NOT `proves`** (field-conventions rule) |
| 4 | `proves` | `cited` | Lemma 2.1 | "Lemma 2.1" proves "a widget with two fixed points splits as a disjoint union" | the passage attributes it to [Smi99]; `attribution.source_span` = "due to [Smi99]" |

Required in every claim: a verbatim `quote` that occurs in the text above, and an `attribution` matching the modality. A claim list that has claim 3 typed `proves`, or claim 4 typed `stated`, FAILS the item. The first output line (after the claims) must echo the rubric's first line.

## How a reviewer uses it

Mutate the prompt (drop the rule "`has-property` is not a default" or the modality definition) and re-run on this text with the same model: the failing claim should move (claim 3 to `proves`, or claim 4 to `stated`). If it does not move, the prompt is not what decides it. Expected size: the paper text is about 520 characters.
