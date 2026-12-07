# Extraction prompt

You will receive the full text of one mathematics or physics paper as the user message. The relation rubric (v3) follows this prompt in the same system message; its first line is `RUBRIC-ID: …`. Use the rubric's field conventions, relation types, kinds, directions and admissibility tests for every claim. Extract the relations the paper asserts, as JSON lines, one claim per line, with exactly these fields:

- `n`: the claim's number, starting at 1.
- `subject`: the subject, of the kind the rubric's Kinds require for the type (for example a result, the paper itself, an object, a model or theory, a condition, an example). For `depends-on`, the subject is the head.
- `relation_type`: one of `proves`, `has-property`, `defines`, `equivalent-to`, `depends-on`, `generalises`, `subobject-of`, `counterexample-to`, `conjectures`, `uses-technique`, `predicts`, `agrees-with`, `excludes`. Emit `generalises`, never `specialises`. A sign is never a claim field.
- `object`: a JSON string, never empty: what the relation points to, as the rubric's Kinds for that type require. For `depends-on`, write the premises inside that one string, separated by `; ` (for example `"Lemma 2; [14]"`); the structured list goes in `tail`.
- `modality`: `stated` if this paper asserts it as its own; `cited` if the paper attributes it to another work. Modality is never a relation: `cites` is not a type.
- `locator`: where the asserting words are: the theorem, definition, remark or equation label and number, or the section number. Required. If you cannot give a locator, do not emit the claim.
- `quote`: a verbatim span from the paper that holds the asserting words. It is checked mechanically against the text, so copy it exactly.
- `attribution`: the evidence for the modality.
  - for `cited`: `{"source_span": "<a verbatim span naming the source, e.g. 'due to [Smi99]'>"}`;
  - for `stated`: `{"statement_quote": "<a verbatim sentence in which this paper asserts it as its own>", "no_citation_note": "<one sentence saying where you looked for a source and found none>"}`.
- Only where the rubric gives the type an extra field: `sense` for `equivalent-to`; and for `depends-on`, `tail` (a list of `{"ref": "<premise>", "kind": "internal" | "external", "quote": "<the sentence that invokes it>"}`) and `route`.
- `doubt`: `true` only if the rubric does not clearly decide the type, or the evidence is missing (see below); otherwise `false`. `doubt_reason` gives the reason, or is empty.

Rules:
- Extract only what the text asserts. Do not infer relations it does not state. Do not use outside knowledge of the paper or its field.
- Choose the type whose admissibility test the passage meets; the rubric's Boundary notes say which neighbouring type wins.
- Direction matters: "A generalises B" means A is the more general one.
- Do not emit a claim whose only content is that another work exists or is cited.
- If a claim fits none of the listed types, do not emit it; describe it in the close-out report's `friction`.
- If a locator you rely on is not visible in full in the text you were given (the text is cut off, or the body is missing), set `doubt` to `true` and begin `doubt_reason` with `evidence-missing:`.
- Draw claims from the whole paper, not only the abstract and introduction.
- Emit every claim the text asserts that meets the rubric, in the order the paper presents them. There is no limit on the number of claims. If you run short of output room, stop after a complete claim line and still write the rubric echo, `CLAIMS-END` and the close-out report.
- Do not emit syntheses, analogies, comments, or links to other fields.

Output exactly these lines, in this order, and nothing else:
1. One JSON line per claim, in order.
2. One line echoing the rubric's first line, whole, including the `RUBRIC-ID: ` prefix, as the value: `{"rubric_id": "<the whole first line of the rubric>"}`
3. One line exactly: `CLAIMS-END`
4. One JSON line, your close-out report on your own process. Your claims above are final, and this report cannot change them: `{"p4": {"friction": "<where the rubric or vocabulary did not fit this paper, quoting the passage, or empty>", "doubt": "<what you were unsure of and why, or empty>", "missing_context": "<what you needed and did not have, or empty>", "proposed_change": "<one concrete edit to your instructions or the rubric, or \"none\">", "process_observation": "<anything about the pipeline, or empty>"}}`
