# Round 1.2a vocabulary scan: launch record

Committed **before** the run (cartan's condition 2, spike-seed-corpus-s4 seq 681). Assembled by qbp-architecture from qbp-oppenheimer's launch record (seq 698), the v2 template (seq 703), and the token, audit and sha rows (seq 704–714). Every pinned file below is committed beside this record, and each sha was checked on disk before commit.

| Item | Value |
|---|---|
| Pre-reg | r15, inter `994c470`, sha256 `d2d4bb4fee89f4a374db5027a5b231aee865386189c08b54a37e6be2c5a949bb` (records the token sign-off; method unchanged from r14 `4e4aa5e`) |
| Token sign-off | Beekeeper, verbatim: "I approve the 1.0M token line for the scan" (2026-11-30), relayed seq 696; cleared by deming seq 697 |
| Model | `claude-opus-5-5`, one run |
| Sub-agent | `seed-scan-reader`, `tools: Read` only. Definition `seed-scan-reader.md`, sha256 `7a9936d33a4185a51e0066a11e879eb79fced3a13bb7e908d2952ad4f75a6063` |
| Scan prompt | `scan-prompt-v1.md`, sha256 `ac8cb06fa0900c426600124e4dd3b9d75b633a609e5299655458b25c0382e8f5` |
| Definitions | `def-P1-pending-types-v3.md` sha256 `bb632a0388690245c6be99cc17ff8129b70846740c9ebafeffe61cf94af6dd0e`; `def-P2P3-addendum-1.md` sha256 `ce175438792bd0d1495d068ee472dcc79c3f2da35b23936a48322549ce1bc407` (both byte-identical to inter `80b6063`) |
| Scan manifest | `manifest.json`, sha256 `7133fc378ad0a2b4703fb6f3d037abde872418560794fbe4224fe23d11b6814d`. Vocabulary ranks 1–10; paths are relative to the scan directory; paper shas match the snapshot manifest `dfea5b68…b256` (inter `be5f7f8`) |
| Launch message | `launch-template-v2.txt`, sha256 `5bd4c9c34802fd199dc2f29c20913d1b9f439576c6f8af6d9b98ba8065f16974`. The exact message is this template with `<SCAN>` set to one local directory; reads are batched into 3 turns |
| Sha check | The launcher hashes every file just before launch and again after the run, and both lists go in the run record. **This supersedes prompt §1's void-on-mismatch** (a Read-only agent cannot hash). A mismatch in either check voids the run (seq 703, 705, 708) |
| Token bound | 1.0M Opus (beekeeper, seq 696). Expected ≈ 0.5M (seq 703). The actual count is posted with the raw JSONL. **A void for any reason (overrun, sha mismatch, audit, compaction) gets no re-run on this line. It goes to deming and the beekeeper (seq 712).** More than 3 Read turns is reported to deming with the token total (seq 707) |
| Blindness | Enforced, not requested: Read-only tools, a directory holding only these files and the 10 papers, and a post-run audit of the sub-agent's own transcript. Any Read outside the scan directory voids the run (seq 681–683). The audit commits the agent definition with its `tools:` line |
| After the run | Audit the transcript's tool calls → hash and post the raw JSONL → qbp-architecture commits it → machine check that every `span` is an exact substring → G4 + fan-out filter, every drop logged with its reason → fix list sha → v3.1 |
