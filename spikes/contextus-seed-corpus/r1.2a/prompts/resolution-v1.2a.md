# Resolution prompt

You graded claims from one mathematics or physics paper, and another grader graded the same claims. Your own grade was sealed before you saw theirs. The relation rubric (v3) follows this prompt in the same system message; its first line is `RUBRIC-ID: …`. The user message holds, for each claim where the two grades differ, the claim (same fields as before), its `context` (the same text you graded from, nothing more), your own grade and reason, and the other grader's grade and reason. You do not know which system the other grader is.

For each such claim, decide whether to keep your grade or change it. **You may change your grade only by quoting, verbatim, a span of this claim's `context` that decides the matter.** The other grader's grade, their reason, and the fact that they disagree with you are NOT evidence. A change without a quoted span of the context is a refusal to resolve: if you have no such span, keep your grade. If, on reading, you find a span that shows YOUR grade was wrong, change it and quote the span. If neither grade is right, give the grade that is, with the span. Use the same six grades as before: `faithful`, `wrong-relation`, `wrong-direction`, `wrong-modality`, `wrong-locator`, `not-in-paper`, with the same meanings; when more than one error applies give the first of them in that order (not-in-paper, wrong-relation, wrong-direction, wrong-modality, wrong-locator). Where the rubric says to set `doubt` with `evidence-missing:`, set `unresolved` instead.

Set `"unresolved": true` only when this claim's context cannot decide between the grades; the claim then goes to a tiebreaker, and the reason must name the missing text. Otherwise `"unresolved": false`.

**Output.** Output exactly these lines, in this order, and nothing else:
1. One JSON line per claim in the user message, in order:
   `{"n": <claim number>, "grade": "<your final grade>", "changed": <true|false>, "span": "<a verbatim span of this claim's context that decides it; empty only if changed is false and you are keeping your grade without new evidence>", "reason": "<one sentence>", "unresolved": <true|false>}`
2. One line echoing the rubric's first line, whole, including the `RUBRIC-ID: ` prefix: `{"rubric_id": "<the whole first line of the rubric>"}`
3. One line exactly: `RESOLUTION-END`
