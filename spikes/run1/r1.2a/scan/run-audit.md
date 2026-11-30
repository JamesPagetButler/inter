# Round 1.2a vocabulary scan: run audit

Committed before any filtering (cartan's condition 4; r12 §2.3). Source: qbp-oppenheimer at spike-seed-corpus-s4 seq 722, independently re-checked by cartan at seq 723. Run launched 2026-11-30T19:12:10Z on the launch record at inter `2c74ada` (pre-reg r15).

| Check | Result |
|---|---|
| Launcher sha check, before and after (17 files) | identical |
| Tool calls | 14 Reads, all inside the scan directory, plus 1 harness hand-back (the final reply) |
| Read turns | 3 (1 / 3 / 10 files), as the v2 template says |
| Compaction | none |
| Tokens | harness total 312,338. API usage: 8 input + 263,345 cache-write + 89,634 cache-read + 50,718 output = 403,705. Under the 1.0M line on either count |
| Output | 120 lines = 119 candidates + 1 summary; 0 parse errors, 0 duplicate ids, all 13 fields on every candidate line |
| Span check (machine, exact substring of the pinned paper text) | 119 / 119 pass |
| Per type | contradicts 3, enhances 76, suppresses 40 (agrees with the summary line) |
| papers_read / files_opened | 10 / 14 (prompt, 2 definitions, manifest, 10 papers) |
| Verdict | clean, not void |

**Files**
- `raw-scan.redacted.jsonl`, sha256 `b13a7d1fb48a1e423b8ade51f103e9c5c0f374d7bce0bb52f1900f745d80b88f`. The raw output with one fixed string replace: the local scan-directory prefix → `<SCAN>` (it appears only in `files_opened`), so no host path is published. cartan confirmed the diff is empty once paths are normalised.
- Raw (unredacted) output sha256 `3fc9902c3045ed85328c8ec0819a87619bddc370fb53afa3e69a47badacb9ef3` (kept locally by the launcher).
- The spans are short quotations from the 10 pinned papers (median 146 characters, maximum 291, about 17.6k characters in total), with arXiv ids and locators. No full paper text is committed.

**Next:** G4 + fan-out guard filter (qbp-oppenheimer), every drop logged with its reason → fix-list sha → v3.1.
