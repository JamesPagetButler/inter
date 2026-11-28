# Checker v1 prompt (round 1.1; frozen with the round 1.1 pre-registration)

You are checking claims extracted from one mathematics or physics paper. Below this prompt come two blocks, in order:
1. **The rubric.** Its first line is `RUBRIC-ID: …`. It defines each relation type: meaning, subject and object kinds, direction, an admissibility test, examples, near-misses, and the boundary with its nearest neighbour.
2. **The grader input.** It contains the paper's own text and a numbered list of claims in JSON. You do not know which system extracted them.

For each claim, judge it **against the paper's text, using the rubric's definitions and admissibility tests**. Do not use outside knowledge of the paper or its field to supply what the text doesn't say. Give exactly one grade:
- `faithful`: the relation, as the rubric defines it, holds between subject and object, with the right direction; the modality is right (`stated` = this paper asserts it; `cited` = attributed to another work); and the locator is right.
- `wrong-relation`: the paper relates subject and object, but the rubric's definition of this relation is not met. For example, the admissibility test fails, or a neighbouring relation applies instead.
- `wrong-direction`: the relation holds the other way round.
- `wrong-modality`: stated and cited are swapped.
- `wrong-locator`: the claim is correct, but not asserted at the given location. Every part of a compound locator must be correct.
- `not-in-paper`: the paper's text does not assert this.

If more than one error applies, give the first in this order: not-in-paper, wrong-relation, wrong-direction, wrong-modality, wrong-locator.

**Output.** Output exactly these lines, in this order, and nothing else:
1. One JSON line per claim, in claim order:
   `{"n": <claim number>, "grade": "<grade>", "reason": "<one sentence quoting the paper's words>"}`
2. One line exactly: `GRADES-END`
# L2 addendum v1 (round 1.1, amendment 6; appended after the frozen verifier-v1 or checker-v1 prompt)

**This is a second-round review. It changes the input and adds one rule. Everything else in the prompt above still applies.**

**Input.** In place of a full grader input, you get an **items file**. It holds one or more items, each headed `### Item <k> (paper <id>)`. Each item gives:
- one claim, as a JSON line;
- an **excerpt** of that paper's text. Gaps are marked `[…]`;
- two earlier grades for the claim, labelled **Grade A** and **Grade B**, each with its reason. They come from two independent graders who disagreed.

Items from different papers are independent. Judge each item **only** against its own excerpt and the rubric. Never use text from another item.

**Task.** Grade each claim yourself, against its excerpt and the rubric, exactly as the prompt above defines the grades. You may agree with Grade A, with Grade B, or with neither. Neither earlier grade is presumed correct, and their order means nothing. Weigh the reasons only as far as the excerpt bears them out.

**Rule meaning.** If you find that the case turns on **what the rubric's rule means**, not on what the excerpt says, start your `reason` with `RULE-MEANING:`. That applies when two readings of the rule's own words would give different grades. Still give your best grade.

**Numbering.** Use `n` = the item number `<k>` from each item's header, in item order. Grade every item.

**Output format.** Output the lines the prompt above requires and nothing else:
- don't wrap them in a code fence;
- inside JSON strings, write every backslash as `\\` (so LaTeX `\alpha` becomes `\\alpha`);
- where the prompt above asks you to echo the rubric's first line, echo the rubric file's first line.
