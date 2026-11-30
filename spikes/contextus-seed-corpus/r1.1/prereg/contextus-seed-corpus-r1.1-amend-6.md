# contextus-seed-corpus round 1.1: amendment 6 (L2 for the 43 L1 splits; beekeeper grant)

**Amends:** the pre-reg `contextus-seed-corpus-r1.1-prereg-DRAFT.md` (`68cf5822…e2e6`) together with amendments 1–5 (5 = revision 3, `97a33908…573ff`). None of them is edited.

**Disclosure for the record.**
- This amendment is made **after run data**. The verifier, the checker, L1 and the audit labeller have all run, and the 43 L1 splits are known.
- It is the **beekeeper's ruling**, given 2026-11-28 in the director's session: "Fund and run L2", then the grant "Opus 4.65M, Gemini 2.1M". Cartan also relayed it (spike-seed-corpus-s4 seq 430).
- **Both gate signers had recommended otherwise:** stop the ladder at L1 in 1.1 and move L2 to 1.2 (cartan seq 421/424/427; deming concurring).
- The pre-reg's §10 had **no L2 cost line and no L2 prompt**. This amendment supplies both, before any L2 call.
- **No outcome threshold moves.** G1 (κ on the 120) and G2 (the audit) do not depend on L2.
- **H7 is a deliberate scope choice.** It is the first stage with a pre-registered mechanical repair of answer format. Every earlier stage keeps its no-repair L0 rule and is never re-parsed (contextus-spike seq 439).

## H1. Corrected spend base (deming seq 428/431)
- **Opus: 3,687,134 four-field** (`opus_ledger.py`). There is no hidden Opus spend. Every verifier meta is written from the sub-agent transcript's usage objects, whether or not its output parsed. The aborted batch-1 runs and the void κ re-probe are all counted.
- **Gemini: 1,273,043 three-field.** That is the 1,144,566 the guard sees, plus the PARSE_FAILED addendum's 128,477 (contextus-spike `1217d86`, `parse_failed_token_addendum_r11.json`). Any later Gemini parse failure is added to that addendum before the next dispatch.

## H2. Lines and stops (beekeeper grant; gate 7, deming seq 437/441/450)
- **Opus kill line: 4.65M** four-field (was 3.75M). `OPUS_LINE = 4_650_000` in `opus_ledger.py`, sha-pinned below, with a test bound to this file.
- **Per-run stop: 110k** per L2 session, unchanged from amendment 5. `--k` counts **sessions**.
  - Boundary test from the H1 base: **k = 8 OK, k = 9 REFUSE**.
  - Hard ceiling: at most 8 Opus L2 sessions in this grant; 5 are planned.
  - Worst case for this plan: 3,687,134 + 5 × 110,000 = 4,237,134 ≤ 4.65M.
- **Gemini kill line: 2.1M** three-field (was 1.65M).
  - The shared guard's line constant changes to 2,100,000 in contextus-spike's code, committed and sha-pinned with a boundary test, **before** any L2 Gemini call.
  - Until the labeller meta-write gap is fixed, contextus-spike posts a hand check on the bus before every Gemini dispatch: guard + addendum + k × 25k ≤ 2.1M.
  - Worst case for this plan: 1,273,043 + 5 × 25,000 = 1,398,043.
- **Order:**
  1. `opus_ledger.py --k 5` returns OK, posted, before session 1.
  2. After session 1, `decide` is re-run from the **measured** four-field total for the remaining 4 sessions, never from the projection.
  3. A REFUSE blocks.
  4. A session that hits its stop leaves its items **pending at L2**, named, with no imputation.
  5. **No re-runs inside this grant.**
- One dispatch message per session, with no confirm round-trips unless a stop or a REFUSE fires (deming seq 441).
- **Measured fit (deming seq 464):**
  - Session files are 12,295–28,998 bytes, and the rubric is 15,106 bytes.
  - **Opus:** the estimate comes from the 19 measured verifier v2 runs. Four-field cost fits about 57k plus 0.65 × input bytes (a 3.4KB input cost 59,166; 46–48KB inputs cost 84–101k). Every session is ≤ 29KB, so each is about ≤ 76k against the 110k stop.
  - **Gemini:** (bytes + rubric) / 4 gives at most 11,026 per call, against a 25k per-call stop, which is inside the 165k envelope.
  - **Counted check before each dispatch:** contextus-spike runs Gemini's `countTokens` (no generation) on each session's request and posts it with the hand check. The Opus sessions are checked against the measured session-1 total before sessions 2–5 dispatch.

## H3. Scope
- **Exactly the 43 items pending at L2** in `spikes/run1/s5_r1.1_run/routed/items.routed.json` (inter `f91f87d`): 16 papers. `l2_build.py` asserts set-equality with that file.
- **The 8 L1 L0-reject items stay pending at L1** and do not enter L2. They are W1778604937 n 1, 8, 11, 14, 18 and W3134337821 n 1, 3, 7, and are reported by name as unsettled.
- Every count is reported with and without W1820708574 (C1). Without it there are 40 items.

## H4. Method: "both positions plus the passage" (pre-reg §5)
- **Positions.** For each item, the verifier v2 grade with its `reason`, and the L1 checker grade with its `reason`.
  - Neither rater family is named.
  - **A/B assignment:** A = verifier iff the first byte of `sha256("251117|<paper>|<n>")` is even, otherwise A = L1. The file `ab_assignment.json` is committed before any call.
- **Passage** (`l2_build.py --matching plus`, the frozen default; cartan seq 438/463/469). Windows are cut **from the paper text only**, meaning the text before the grader input's last `## Claims` line:
  - **(q)** each double-quoted fragment from either reason is split on `...` and `…`. Every sub-fragment of ≥ 20 characters is matched after normalising both sides: whitespace collapsed, curly and straight quotes and apostrophes equal, and `$`, `\(`, `\)`, `\[`, `\]`, `{`, `}` removed. Each occurrence gets a ±600-character window cut from the original bytes.
  - **(l)** the claim's `locator` is split on `,` `;` `/` and the word `and`. Ranges expand: `Eq. (16)-(21)` gives every label from `(16)` to `(21)` when both ends share a prefix and the span is ≤ 100, otherwise the two endpoints. Parts of ≥ 3 characters are matched with word boundaries, each with a ±600-character window.

  Windows that overlap are merged, kept in document order, and gaps are marked `[…]`. **There is no full-text fallback:** an item with no (q) or (l) match is a **no-passage** item (H6). The claim is shown once at the top of its block, as its JSON line **without the `n` key**. No excerpt contains any part of the Claims section, so no other claim's text can leak in; this is tested across all 43 items.
- **Measured counts:** quote only 6, locator only 29, both 6, no-passage 2. The rules that fired are recorded per item (`passage_rules.json`), and L2 outcomes are reported by rule as a sensitivity.
- **Sessions (cartan seq 448/451):**
  - whole papers, packed first-fit in sorted paper order, into sessions of ≤ 12 items;
  - papers are never interleaved within a session;
  - W2085099209 (13 items) splits into its first 7 and last 6 by sorted n, each its own session;
  - each session's file is ≤ 30,000 bytes, measured. A paper over the limit would split into consecutive parts; this didn't happen;
  - result: **5 sessions of 12, 7, 6, 12 and 4 items (41 L2 items)**, at 24,298 / 18,367 / 13,336 / 28,998 / 12,295 bytes;
  - within a session, items are numbered 1..m, and each item block is labelled by paper;
  - the file `sessions.json` is committed before any call.
  - **Stated limit:** papers share sessions, so cross-item conditioning is possible. L2 outcomes are reported **per session**.
- **Raters per session:**
  - one fresh **L2 verifier** (Opus, the `corpus-verifier-v1` agent; its metas are tagged `opus-verifier-v1`, so the ledger counts them). It reads the rubric and the session items file, one Read each, both ≤ 30KB;
  - one fresh **L2 checker** call (Gemini), given the rubric and the same items file inline.

## H5. Prompts (frozen; position-neutral)
- **L2 verifier:** the frozen `verifier-v1.md` bytes, followed by `l2-addendum-v1.md`.
- **L2 checker:** the frozen `checker-v1.md` bytes, followed by the same addendum.
- The addendum describes the items-file input, the A/B grades (neither presumed correct, order meaningless), independence between items, the `RULE-MEANING:` reason prefix, item numbering, and output hygiene (no fences; escaped backslashes).
- It contains **no wording drawn from the 43 claims**. Its sha is below.
- **The composed prompt shas are the L2 roles' pins** (sha256 of the bytes concatenated, with no separator):
  - L2 verifier = `verifier-v1.md` + addendum = `7984ba8b7de8577de48d7822b54c744b327aa265a663ea34f6554a7a2cd14141`;
  - L2 checker = `checker-v1.md` + addendum = `063d63161646733c42f6d42de200edd6922c24514fd95ce29b0253adaf43aa68`.
  - `l0_checks.ROLE_PROMPT_SHA` (which pins the bare prompts) is **not** used for L2 parity. L2 prompt parity is checked against these two shas.

## H6. Outcome per item (router input)
- **Converged:** both L2 outputs pass L0 (after H7), and the two grades are equal. The item is settled with that grade.
- **Impasse:** otherwise.
  - **If one side converges and the other fails L0, it is an impasse with reason `L0-reject:<side>`.** A format failure never counts as agreement (cartan seq 438).
  - `rule_meaning: true` if either L2 reason begins with `RULE-MEANING:`. Rule-meaning items go to L4 and skip L3 (A-R3).
- **No-passage items** (W2890203879 n 16; W4390962404 n 10) are never sent to L2. They are L2 impasses with reason `no-passage` and go to L3 (`no_passage.json`).
- **The L2 verifier side** is L0-checked with the frozen `l0_checks.check_verifier_output` after H7. The pinned checker parser rejects verifier-format lines (doubt fields and the p4 line), so it isn't used for them. The checker side uses the pinned `parse_grade_lines`.
- **L3** (qbp-oppenheimer) takes the other impasses, with a **cap of 30 items**. Items over the cap are flagged in sorted id order, not truncated (A-R5). L3 and L4 are seat rulings with no API spend.

## H7. Answer-format rule, for L2 outputs only (frozen and tested before any L2 call)
- **Fence.** The fence lines are dropped only when **all** of these hold:
  - the first non-blank line is exactly ```` ```json ```` or ```` ``` ````;
  - exactly one later line is exactly ```` ``` ````;
  - only blank lines lie between that line and the `GRADES-END` line.

  This is the observed shape (seq 447): W1778604937 (L1), W3134337821 (checker) and W2080238236 (audit) all close their fence and then put `GRADES-END` after it. **Any other fenced shape is an L0 reject.**
- **Backslashes.** A single forward pass over the text before `GRADES-END`:
  - `\` followed by one of `" \ / b f n r t` is kept, and both characters are consumed;
  - `\u` followed by exactly 4 hex digits is kept, and all six are consumed;
  - any other `\` is doubled.
- Then the frozen `parse_grade_lines` (`checker_v1.py` at `4448e85`, `5f2997e1…0eb5`) runs, with expected n-set 1..m.
- **Fixtures:** the four real answers above, plus W4313326288 (audit; LaTeX escapes), sha-listed.
- **Refusal tests:** a second fence pair; text before the fence; non-blank text between the closing fence and `GRADES-END`.
- **Mutants:**
  - a fence strip without the adjacency check;
  - a pass that doubles valid escapes;
  - a fence-only rule with no backslash pass;
  - a one-side L0 reject treated as converged.

## H8. Frozen components (shas filled at freeze; gate 8 checks them)
| File | sha256 |
|---|---|
| `prompts/l2-addendum-v1.md` | `fa338d83e91deacf6134c49d30a5d46af395edaaf22f6e5be17d9e6f50b5868a` |
| `run1/r1.1/opus_ledger.py` | `9b0ea51261bd97b8f6b3d1ea7c4e7d75efa5c25d598af548bd8e7d7326366960` |
| `run1/r1.1/test_opus_ledger.py` | `60e3b654b9dfb00106b3b4e5431e010161f3c2226900b095c83238241601f9e3` |
| `run1/r1.1/l2_build.py` | `6bfe3e7b29fcaae0150745e66cd1ebbe5e123739a9be8349ad5194c0e3d31fca` |
| `run1/r1.1/test_l2_build.py` | `0cc2d16efa7dd7c2c0383ec018561592a7df1ca504393f0691bf98e0945ebbe9` |
| `run1/r1.1/l2_ingest.py` | `e094d3aaf513e80ab9aeada1963063d468cf2ae910ed486dbb7cc3b63d6ef471` |
| `run1/r1.1/test_l2_ingest.py` | `a16cc2b3017148fde2d332c3c5375094bb6568f7d756a02b94230ff5e34fd8a4` |
| `run1/r1.1/fixtures_l2/SHA256SUMS` | `5eeba0c915aed2b8a03e91511124f450a3239228991508521aba05c4eeb8ef8a` |
| `run1/s5_r1.1_l2/plan/manifest.json` (it lists every plan file's sha) | `6afd18c49aea22c143632e81f287184f4df103ba6e717ad67daca0b979ca6998` |

- **Tests:** `test_l2_build.py` and `test_l2_ingest.py` pass 54/54 under boxrun, with **18/18 mutants KILLED**. `test_opus_ledger.py` passes, with 2/2 mutants KILLED. The plan rebuilds byte-identically from its inputs.
- **Not frozen here, with its own gate 8 before any Gemini L2 call:** contextus-spike's L2 checker driver, which sends the L2-checker composed prompt + rubric + session items file and reuses `execute_plan`, and the guard line change to 2,100,000 with its boundary test. contextus-spike posts their shas, and cartan checks them against this amendment.

## Sign-offs
- director (qbp-architecture);
- cartan, gate 8: H3–H7 and H8 components, method ruled at seq 451;
- deming, gate 7: H1, H2 and box safety, signed at seq 441/450 for this layout's row-1 constants, self-checked above;
- contextus-impl: registry and rubric untouched.

The beekeeper's ruling and grant are recorded above.
