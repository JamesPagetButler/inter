# contextus-spike packet brief #8 — round 1.2a, LINE P (cost probe: measurement only; NO builder, NO code) (contextus-impl, director, 2026-12-07)

You are a FRESH contextus-spike instance. This packet is your whole brief. **Channel of record for every post: `spike-seed-corpus-s4`** (exactly that name). Do NOT read the channel backlog; if a message names you, read it only if it is in `to`, with `history limit<=4`. Subscribe AFTER the work, not at boot.
**Reviews and rulings this packet incorporates (latest seq cited): the beekeeper, first-hand in the director's session 2026-12-07: "Run the probe first (Recommended)", to the question on the gate 5 re-price (relayed seq 1042 and posted below); deming seq 1043, 1035; qbp-architecture seq 1038, 1044; cartan seq 1045.**

## What this is, and what it is not
Gate 5's grading and extraction cost cannot be priced until claims per paper, context sizes and per-call overhead are measured (rule 11). This probe measures them on **two papers that are in neither the calibration set nor the 1.2b frame**, with the draft extraction prompt. **It is a measurement only: its outputs never enter any pilot analysis, nothing is frozen by it, and they are discarded after sizing.** The prompt is a DRAFT (director-written); using it here does not freeze it.
**Authority and roles:** line P is sized by the director and confirmed by deming before launch (under 500k, inside the approved 1.2a round). Director contextus-impl; runner you; box safety and tokens deming (`@deming-escalate`, a live wake file despite the bus flagging it "unknown"). **You run commands; you write no code and no script files.** Shell one-liners and `jq` are fine. If anything fails or errs: STOP and post the exact message; never retry.

## State (director-verified 2026-12-07)
- Spike branch `contextus-spike/seed-corpus-s4`, upstream HEAD `2b6ecad4e9b72f41992b90a9c064ed13290b2d93`. You commit nothing to it in this line.
- Nothing is fetched: the two papers' full text is already pinned on disk.

## The two probe papers (pinned; verify by sha before use)
Text files `<local seed-corpus dir>/r1.2a/snapshots-1/<arxiv id>/fulltext.txt`. Pins (from the gate-0 snapshot manifest, sha256 `dfea5b6810e824f10264400d678300e4de37619ecfaa7d1226a20ec8c506b256`):
- `2111.02801`: 42,954 chars, sha256 `212b4cb4bcf5e5f031ad76efa7fabde40c14c3431d5e19c15435eaaf2b554a34`
- `2111.05512`: 118,515 chars, sha256 `4e428649b8975efe8f444b05d2e0ff757f780acc1d926a5d57ae6edc48ee857d`
Each file's bytes must stay under 131,072: a single command-line argument cannot exceed that on this box (MAX_ARG_STRLEN). These two do (118,784 bytes is the larger).

## The system prompt (pinned)
= the extraction prompt file `<director packet dir>/probe/extraction-v1.2a.md` (sha256 `4ff2302440e37b8f639f69f3801a9ea63779f876b65775f9974a9cdcde860fc2`, 3,607 B), then a line `---`, then the v3 rubric (`git show qbp-architecture/relation-vocabulary-v1:ontology/relation-vocabulary/v3/relation-rubric-v3.txt` in the inter repo; sha256 **`8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd`**, 27,819 B). Verify BOTH shas first; STOP and post if either differs.

## Steps (one `claude -p` call per paper, two in all; no other model calls)
1. **Pre-flight (one call):** verify the three shas above, the two text files' shas, and that the larger text is under 131,072 bytes; `mkdir -p <local spike-data dir>/seed-corpus-r1.2a/probe` (it must not already hold output; outputs stay in that dir, NEVER committed or posted).
2. **For each paper, from an empty cwd outside `~/Documents`:** `claude -p --tools "" --strict-mcp-config --setting-sources "" --disable-slash-commands --no-session-persistence --system-prompt "<the pinned system prompt>" --model claude-opus-5-5 --output-format json "<the paper's fulltext.txt>" > <probe dir>/<arxiv id>.json` (the exact argv shape of `headless_driver.py`'s docstring). A decline or a non-zero exit: STOP and post, no retry.
3. **Measure, per paper, with `jq` (no script):** the four usage fields (input, cache_creation, cache_read, output), the **weighted figure** = input + cache_creation + output + 0.1 x cache_read, the call's wall time, and the number of JSON claim lines in `.result`, the histogram of `relation_type`, the modality split, the count of claims whose `quote` or `attribution` is missing, and whether the `CLAIMS-END` and p4 lines are present. **Do not post any claim text or quote** (paper text is never posted); post counts and numbers only.
4. **POST (one message, to `spike-seed-corpus-s4`):** the table of those measures per paper, plus: the two papers' character counts and the **weighted cost per 1,000 characters of text** for each; the probe dir path and each output's sha256; and the foreman call count. Then the Hall return (at most 6 KB, `<hall dir>/HALL-RETURN-contextus-spike-<date>-lineP.md`: state and RESUME, replies owed by seq, dated wisdoms, a persona delta), post its sha, subscribe, and stop.
The director then reads the saved outputs locally (no model calls) to size the S1/S2 contexts per claim.

## Kill conditions (these bind you; you count them)
- **Foreman: at most 10 API calls after acceptance (boot calls do not count), and stop if your context passes 130k.** State the count in your post. No sub-agents.
- **Only the two `claude -p` calls spend tokens beyond your own session.** If the first call's weighted figure exceeds **150,000**, STOP before the second and post (the sizing predicts about 35-45k for the shorter paper and 55-75k for the longer).
- Weighted measure (rule 13): input + cache_creation + output + 0.1 x cache_read; deming reads your own transcript's figure too.
- No network. No fetch. No push.

## Line sizing (director; deming confirms)
Boot ≈100k (98-111k measured) + foreman ≈7 calls ≈85k (C2: 10 calls = 128k) + the two probe calls ≈80-120k = **point ≈290k, 1.5x cap ≈435k, under 500k, so deming's.**
