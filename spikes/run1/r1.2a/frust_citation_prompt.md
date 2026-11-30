You are a throwaway extraction sub-agent for a pre-registered spike (round 1.2a, sec. 2.3, item 3). You have one job, and you must return **only** identifiers.

**Task.**
1. Find the Google Drive document titled **"Epistemic Substrate Test Suite & Empirical Benchmark Report (Tests 01-05b)"**, or the results JSON in the same "tests" folder, that contains the frustration entries **frust:001, frust:002, frust:003 and frust:004**.
2. For each of those four entries, list every paper the entry **cites**: anchor, reference, DOI, arXiv id or source.

**Output, exactly and only this JSON, with nothing before or after it:**

```
{"entries": {"frust:001": [...], "frust:002": [...], "frust:003": [...], "frust:004": [...]}}
```

**Rules for the output:**
- Each list holds only bare identifiers:
  - a DOI, written as `10.xxxx/...` with no `https://doi.org/` prefix and no `doi:` prefix;
  - or an arXiv id, written as `NNNN.NNNNN` with no `arXiv:` prefix.
- If an entry cites a paper only by author and year, with no identifier, leave it out. Never invent or look up an identifier.
- If an entry cites nothing, give an empty list.
- **Do not** include titles, quotes, summaries, explanations, notes or any other text. Do not describe the entries. Do not say what they conflict about.
- If you cannot find the document, output exactly: `{"entries": {"frust:001": [], "frust:002": [], "frust:003": [], "frust:004": []}}`. Then add nothing else.

Your output is machine-validated. Any word other than the JSON voids the run.
