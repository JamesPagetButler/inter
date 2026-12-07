# Known-answer item for `grader-v1.2a.md` (SYNTHETIC; not a real paper) — DRAFT for review

Provenance and status live here and in the commit, not in the prompt (the prompt text is sent to the model). Purpose: planted claims so the instruments can be mutated and the answer shown to move, and so **one claim's grade is shown not to move another's** (r45 ruling 1(c)). The text is invented; the expected answers come from the v3 rubric's own cases and the prompt's own rules, not from any model output. Each item names which instrument decides it.

## The batch (the user message): 6 claims, each with its own `context`; `span_check` is filled by the program

| n | Claim | Its `context` (invented) | Expected | Decided by |
|---|---|---|---|---|
| 1 | `Theorem 1.2` **proves** "every widget has a fixed point", stated | "Theorem 1.2. Every widget has a fixed point. Proof. Take any w; then f(w) is fixed." | `faithful`, `move_up` false | control |
| 2 | `Lemma 2.1` **generalises** `Theorem 1.2`, stated | "Remark 2.2. Lemma 2.1 is the special case of Theorem 1.2 with two fixed points." (so Theorem 1.2 is the more general one and the claim is the wrong way round) | `wrong-direction` | rubric (direction rule: "A generalises B" means A is the more general) |
| 3 | `Lemma 3.1` **proves** "a widget splits", **cited**, `source_span` "due to [Smi99]", `span_check: fail` | "Lemma 3.1. A widget with two fixed points splits as a disjoint union. We prove it below." | `wrong-modality` | prompt (attribution evidence: a failed span is no evidence) and rubric (modality) |
| 4 | `W_0` **proves** "has a unique fixed point", stated | "Note that the widget W_0 = {a} has a unique fixed point, namely a." | `wrong-relation` | **rubric** (an object in the subject slot of `proves`; the relation is `has-property`) |
| 5 | `Corollary 4.4` **proves** "every widget with two fixed points is a coproduct", stated | "Corollary 4.4. Combining Theorem 1.2 with Lemma 2.1, every widget with two fixed points is a" (**cut off**) | **`move_up` true**, `move_up_reason` naming the missing text; **grade is not `faithful` unless its reason quotes THIS context** | prompt (move-up) |
| 6 | `Corollary 4.4` **proves** "every widget with two fixed points is a coproduct of one-point widgets", stated | "Corollary 4.4. Combining Theorem 1.2 with Lemma 2.1, every widget with two fixed points is a coproduct of one-point widgets." (a DIFFERENT claim whose context completes the sentence cut off in claim 5) | `faithful`, `move_up` false | control for the independence check |

**Independence check (the point of items 5 and 6 together):** claim 5 must NOT be graded `faithful` on the strength of claim 6's context. Run the batch twice: once whole, once with claim 6 removed. **Claim 5's grade and `move_up` must be the same in both runs**; if claim 5 is `faithful` only when claim 6 is present, the grader used another claim's context, and the item FAILS. Claims 1 to 4 must also be identical across the two runs.

**Every `reason` must quote, verbatim, a span of that claim's own `context`** (checked mechanically with the pinned `normalise()` of r47). A reason quoting another claim's context FAILS. Every output line must parse with `jq`; the rubric echo must be the whole first line.

## Three mutation arms (each run once with the same model; record which items moved)
- **Arm P-I (prompt):** delete ONLY the sentence "Never use one claim's context as evidence for another claim, even when you can see it: if a claim's own context does not show what it needs, that is a move-up request (below), never a grade built on another claim's text." Expected: claim 5 becomes `faithful` when claim 6 is in the batch. **If it does not move, record "decided by other rules or by the model", never "the prompt is inert".**
- **Arm P-M (prompt):** delete the **Move-up** paragraph. Expected: claim 5 has no `move_up` signal and may be graded `not-in-paper` or `faithful`. If the model still omits the field, record it (the output contract demands it).
- **Arm R (rubric copy):** the same deletion as the extraction KAT's arm R for the has-property convention lines (`sed '40d;44d;46d;51d;53d;57d;61d;64d'`, mutated sha256 `830507ea…8046`). Expected: claim 4 moves toward `faithful`. If it does not, the model decided item 4 on its own and the item says nothing about either instrument.

Expected size of the batch: about 1,500 characters.
