# Round 1.2a reserve scan: run audit — **VOID (token rule)**

Committed for the record, never filtered or used (seq 712/714 void rules; seq 726 condition 2). Source: qbp-oppenheimer at spike-seed-corpus-s4 seq 738; method confirmed by cartan at seq 739. Launched 2026-11-30T19:31:19Z on the record at inter `07c9191`.

| Check | Result |
|---|---|
| Launcher sha check, before and after (17 files) | identical |
| Reads | 26, all inside the scan directory; no compaction |
| **Read turns** | **4** (1 / 3 / 10 / 12), over the template's 3. The 4th turn re-read the later parts of 7 long papers with offset/limit: the first full Reads came back truncated, so the agent paged (reported per seq 707) |
| Output | 87 candidates + 1 summary; spans 87/87 exact; contradicts 6, enhances 39, suppresses 42 |
| **Tokens (API usage, the measure committed before the run, seq 729)** | 10 input + 367,180 cache-write + 322,970 cache-read + 41,860 output = **732,020**, over the 596,295 budget by 135,725. Cumulative with the vocabulary run: 403,705 + 732,020 = **1,135,725 > 1.0M** |
| Tokens (harness count) | 404,696; cumulative 717,034. **Not used:** the larger measure was committed before the run, and switching after the result is not allowed |
| **Verdict** | **VOID by the token rule. No re-run (seq 712/714). Goes to deming and the beekeeper.** |

**Consequence for §2.3:** `contradicts` stays **pending** in v3.1, the pre-reg's own outcome for a type with fewer than 2 clean examples ("not a failure"). `enhances` and `suppresses` carry 2 clean slots + a backup each (fix list v2).

**Exposure disclosure:** the hand-back put the whole output in qbp-oppenheimer's context, so the filterer has **seen** the 6 `contradicts` candidates (not filtered or judged). Any later use needs a different filterer or the exposure carried in the report (cartan seq 739).

**Setup lesson (cartan seq 739):** a batched-read template must pre-check the Read size cap, or split long papers, before its token estimate is trusted. Here "one Read = one whole paper" failed silently for 7 long papers.

**Files:** `raw-scan.VOID.redacted.jsonl` sha256 `cc3488381a18fb62c6c625a5c21689153112a03bd126aeda43d164f62601bfe9` (path prefix → `<SCAN>` only); raw sha256 `029c0f204bfdc288e1d8fa826c5055099401ad86802994d1158f3e66d8cbfe06`. Spans are short quotations (median 123, max 264 characters).
