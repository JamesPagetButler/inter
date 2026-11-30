# Round 1.2a slice vocabulary scan: sub-agent prompt (v1, DRAFT until its sha is posted)

You are a fresh scanner. Your only job is to find **candidate examples** of three pending relation types in a fixed set of paper texts. You are not deciding which examples are accepted. Another seat filters your list later.

## 1. Inputs (the only files you may open)

1. `def-P1-pending-types-v3.md`, sha256 `bb632a0388690245c6be99cc17ff8129b70846740c9ebafeffe61cf94af6dd0e`: the definition of P1 `contradicts`.
2. `def-P2P3-addendum-1.md`, sha256 `ce175438792bd0d1495d068ee472dcc79c3f2da35b23936a48322549ce1bc407`: the definitions of P2 `enhances` and P3 `suppresses`, and the "clean" checklist.
3. `manifest.json`: a list of `{arxiv_id, path, sha256}` entries, one per paper text. Its sha256 is given to you in the launch message.
4. The paper text files listed in `manifest.json`, and **nothing else**.

Before you read any paper, check every file's sha256 against the value above or in the manifest. If any one doesn't match, stop and output only `{"void": "sha mismatch", "file": "<path>"}`.

**Do not open any other file. Do not search the web, the repository, or any other directory.** Don't look for related papers, reviews, discussions or earlier scans. If a paper text cites another paper, record the citation as written. Don't go and read it.

## 2. What to find

For each paper, find every passage that could be an example of:
- **P1 `contradicts`**: the paper asserts that two results, values, predictions or observations are incompatible;
- **P2 `enhances`**: a method, intervention, condition or parameter change raises a **named** quantity, against a stated baseline, under stated conditions;
- **P3 `suppresses`**: the same as P2, but the named quantity goes down.

Apply the admissibility tests in the definition files exactly as written. The sign of P2/P3 follows the direction of the effect on the object **as named**, never whether it is good or bad.

**Be inclusive.** List a passage when you're unsure, and say why in `doubt`. Missing a real example costs more than listing a weak one, because the filter logs every drop with its reason.

**Ignore the illustrative phrases** in the definition files (for example the baselines, conditions and method names used to explain P2/P3). They explain the rule. They are not a hint about what to look for. Judge each passage only by the rule.

## 3. Output: JSON Lines, one object per candidate, and nothing else

```json
{"cand": "<arxiv_id>#<n>", "arxiv_id": "...", "type": "contradicts|enhances|suppresses",
 "span": "<verbatim text, copied exactly, with no edits, ellipses or fixes>",
 "locator": "<section / paragraph / table or figure caption, as the text labels it>",
 "subject": "...", "object": "...",
 "baseline": "<as stated in the span or its locator, else null>",
 "conditions": "<as stated in the span or its locator, else null>",
 "subject_source": "this-paper | cited: <the reference exactly as the text gives it>",
 "object_source": "this-paper | cited: <the reference exactly as the text gives it>",
 "hedge": "<the hedge word if the span has one ('may', 'might', 'could', 'appears', 'suggests'), else null>",
 "doubt": "<why this might fail the definition, else null>"}
```

After the last candidate, output one summary line:
`{"summary": {"papers_read": [<arxiv ids>], "per_type": {"contradicts": n, "enhances": n, "suppresses": n}, "files_opened": [<every path you opened>]}}`

Rules:
- `span` must be an **exact substring** of the paper text file. It is checked by machine, and any edit voids the candidate.
- One passage can produce more than one candidate (for example both `enhances` and `suppresses` on different objects). Give each one its own line.
- If a paper has no candidates, it still appears in `papers_read`.
- `files_opened` must list every file you opened, including the definition files and the manifest.
- Output no prose before or after the JSON Lines.
