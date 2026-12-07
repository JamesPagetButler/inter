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
