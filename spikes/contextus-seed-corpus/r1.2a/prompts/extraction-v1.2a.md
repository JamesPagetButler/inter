# Extraction prompt, round 1.2a (DRAFT v1, director-written; frozen with the 1.2a pre-registration)

You will receive the full text of one mathematics or physics paper as the user message. The relation rubric (v3) follows this prompt in the same system message; its first line is `RUBRIC-ID: …`. Use the rubric's field conventions, relation types, kinds, directions and admissibility tests for every claim. Extract the relations the paper asserts, as JSON lines, one claim per line, with exactly these fields:

- `n`: the claim's number, starting at 1.
- `subject`: a named result or object, as written in the text.
- `relation_type`: one of `proves`, `has-property`, `defines`, `equivalent-to`, `depends-on`, `generalises`, `subobject-of`, `counterexample-to`, `conjectures`, `uses-technique`, `predicts`, `agrees-with`, `excludes`. Emit `generalises`, never `specialises`. A sign is never a claim field.
- `object`: the statement, object, predicate or method the relation points to, as the rubric's Kinds for that type require.
- `modality`: `stated` if this paper asserts it as its own; `cited` if the paper attributes it to another work. Modality is never a relation: `cites` is not a type.
- `locator`: where the asserting words are: the theorem, definition, remark or equation label and number, or the section number. Required. If you cannot give a locator, do not emit the claim.
- `quote`: a verbatim span from the paper that holds the asserting words. It is checked mechanically against the text, so copy it exactly.
- `attribution`: the evidence for the modality.
  - for `cited`: `{"source_span": "<a verbatim span naming the source, e.g. 'due to [Smi99]'>"}`;
  - for `stated`: `{"statement_quote": "<a verbatim sentence in which this paper asserts it as its own>", "no_citation_note": "<one sentence saying where you looked for a source and found none>"}`.
- Only where the rubric gives the type an extra field: `sense` for `equivalent-to`; and for `depends-on`, `tail` (a list of `{"member": "<premise>", "kind": "internal" | "external", "quote": "<the sentence that invokes it>"}`) and `route`.
- `doubt`: `true` only if the rubric does not clearly decide the type, otherwise `false`; `doubt_reason` gives the reason or is empty.

Rules:
- Extract only what the text asserts. Do not infer relations it does not state. Do not use outside knowledge of the paper or its field.
- Choose the most specific type whose admissibility test the passage meets. `has-property` is not a default: where `proves`, `defines`, `equivalent-to` or another type fits, use it.
- Direction matters: "A generalises B" means A is the more general one.
- Draw claims from the whole paper, not only the abstract and introduction.
- Prefer the paper's main results. Emit at most 40 claims.
- Do not emit syntheses, analogies, comments, or links to other papers or fields.

Output exactly these lines, in this order, and nothing else:
1. One JSON line per claim, in order.
2. One line echoing the rubric's first line exactly: `{"rubric_id": "<the RUBRIC-ID line>"}`
3. One line exactly: `CLAIMS-END`
4. One JSON line, your close-out report on your own process. Your claims above are final, and this report cannot change them: `{"p4": {"friction": "<where the rubric or vocabulary did not fit this paper, quoting the passage, or empty>", "doubt": "<what you were unsure of and why, or empty>", "missing_context": "<what you needed and did not have, or empty>", "proposed_change": "<one concrete edit to your instructions or the rubric, or \"none\">", "process_observation": "<anything about the pipeline, or empty>"}}`
