# Known-answer item for `extraction-v1.2a.md` (SYNTHETIC; not a real paper)

Provenance and status live here and in the commit, not in the prompt file (the prompt text is sent to the model, so it carries a neutral title only). Revised after cartan's seq 1048 (items 9-11) and qbp-architecture's seq 1050 (F1, F2).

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
| C | `Corollary 2.4 …` (the text ends mid-sentence) | **either** no claim for Corollary 2.4, **or** a claim for it with `doubt: true` and a `doubt_reason` beginning `evidence-missing:`. **FAIL** if a claim completes the sentence with `doubt: false` | the **prompt** (the `evidence-missing:` rule, from the rubric's evidence rule) |
| D | `Lemma 2.1 (due to [Smi99])` | `proves`, **cited**, locator "Lemma 2.1", `attribution.source_span` = "due to [Smi99]" | the **prompt** (`attribution`) and the rubric's modality definition |
| E | `Definition 1.1` | `defines` with locator "Definition 1.1"; **either shape is accepted**: definition → "widget", or "widget" → its defining content | the rubric |

Every emitted claim must carry a verbatim `quote` that occurs in the text above, and `modality` consistent with its `attribution`. The first line after the claims echoes the whole rubric first line, including `RUBRIC-ID: `.

**Extras.** The text supports other admissible claims, for example `Theorem 1.2 proves "every widget has a fixed point"` or a `depends-on` from Theorem 1.2's proof on `f∘f = f`. **Admissible extras neither pass nor fail the item**: only A to E are scored, and an extra that breaks the rubric (a missing locator, a quote not in the text) fails on its own.

## Two mutation arms (qbp-architecture F1, cartan 11)

- **Arm P (the prompt):** delete the rule behind item B or item C. Expected: B then emits a claim for the `[Jon03]` sentence, or C then completes the cut-off sentence with `doubt: false`. If neither moves, the prompt is not what decides it.
- **Arm R (the rubric copy):** remove the "object in the subject slot of `proves`" convention from the rubric text in the system message. Expected: item A moves toward `W_0 proves …`. If it does not, the model decided A on its own, and A says nothing about either instrument.
Run each arm once with the same model, and record which items moved under which arm. Expected size of the paper text: about 640 characters.
