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
