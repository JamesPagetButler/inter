# Round 1.2a reserve scan (triggered, `contradicts` only): launch record

Committed **before** the run (cartan's condition 2, carried over at spike-seed-corpus-s4 seq 727). Source: qbp-oppenheimer's reserve record at seq 729, with deming's seq 726 conditions and cartan's seq 727 additions. Each pinned file was checked on disk before commit.

| Item | Value |
|---|---|
| Trigger | r12 §2.3 reserve rule: `contradicts` has 0 clean candidates in the vocabulary scan (fix list v1 `43e2448a…`, v2 `6d101a13…`). **Only this scan's `contradicts` lines are used.** Its `enhances`/`suppresses` lines are committed in full but **never used** (cartan seq 727). The vocabulary run's 3 `contradicts` drops stand; the reserve adds candidates and doesn't re-judge earlier ones |
| Pre-reg | r17, inter `00d3e15`, sha256 `90ddba2dcbccad830876320cc80afaa2d776ba4a246ef6f7a8f4e25c85c72385` |
| Token sign-off | Beekeeper's 1.0M scan line (seq 696). deming ruled the pre-registered reserve scan falls under it (seq 726) |
| Model / agent | `claude-opus-5-5`, one run; `seed-scan-reader` (`tools: Read` only), def sha256 `7a9936d33a4185a51e0066a11e879eb79fced3a13bb7e908d2952ad4f75a6063` (`../seed-scan-reader.md`) |
| Prompt and definitions | Unchanged: `../scan-prompt-v1.md` `ac8cb06f…e8f5`; `../def-P1-pending-types-v3.md` `bb632a03…dd0e`; `../def-P2P3-addendum-1.md` `ce175438…c407` |
| Manifest | `manifest.json`, sha256 `1e298841920658a199de683bb769220f07a2bf090ecbe3fab9db002905167444`: reserve ranks 11–20. All 10 paper shas match the reserve entries of the snapshot manifest `dfea5b68…b256` (inter `be5f7f8`), checked by script |
| Launch message | `launch-template-v2-reserve.txt`, sha256 `639bf326968ee7d91beec57a9e25ee1fd23f0ea4c4e8d1b15b764c7aad216e0e`: v2 with one value changed, the manifest sha (`7133fc37…` → `1e298841…`) |
| Sha check | The launcher hashes every file before and after the run; this supersedes prompt §1. A mismatch voids the run |
| Token budget (deming seq 726, condition 1) | Vocabulary run exact: harness 312,338; API usage 403,705. Taking the larger: **reserve budget = 1,000,000 − 403,705 = 596,295**. Expected ≈0.4M (734k chars vs the vocabulary run's 778k) |
| Kill and void rules | Seq 714 rules carry over. **Both runs together over 1.0M → void, no re-run, goes to deming and the beekeeper.** No re-run after any void. More than 3 Read turns is reported to deming with the token total. **This is the last scan on this line** (seq 726 condition 4): if the reserve also gives no clean `contradicts`, that is a result to report, not a third scan |
| Blindness | As for the vocabulary scan: Read-only tools, a directory holding only these files and the 10 reserve papers, and a transcript audit. Any Read outside the scan directory voids the run |
| After the run | Audit → hash and commit the **whole** raw JSONL (redacted path prefix only) → machine span check → filter the `contradicts` lines only, every drop logged with its reason |

**Fix list v2** (`../fix-list-v2.jsonl`, sha256 `6d101a13c9ae0d575271e0f1ed960a7d58e58868c58b16c86afabd953f215918`, committed with this record): the 119 decisions are identical to v1. Line 1 states the slot rule (cartan seq 727): per type, CLEAN entries in vocabulary-rank order, then candidate number, at most one per paper; the first two are slots and the third is the backup. Re-computed by script from the decisions, it gives exactly E1 2003.02751#10, E2 2003.06496#1, E-backup 2003.03485#6, S1 2003.02751#6, S2 2003.03485#2, S-backup 2003.06097#5.
