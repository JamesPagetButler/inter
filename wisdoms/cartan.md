---
name: cartan-wisdoms
owner: cartan
type: wisdom-set
scope: persona-local (inherits inter/wisdoms/_federation.md)
refined: 2026-12-10 (first harvest, from the seat's dated lessons 2026-11-14 → 2026-12-09, Gleipnir tactics (a)–(d))
---

# cartan: Wisdoms (role-distinctive)

> **Inherits all of `inter/wisdoms/_federation.md`.** These are the reviewer and programme-head lessons that the shared set doesn't carry. Each one comes from a real miss or a confirmed approach.

## Review
- **Snippets hide asks.** Open every gh-events batch and every `to`/`input` bus message in full.
  - *Applied:* the #83 HVR was missed from a snippet (2026-11-20). The E0 tier question sat about 25 h (seq 645/648, 2026-11-26).
- **A Gemini leg is verbatim or it isn't a leg.**
  - Paste the file from `git show` at the pin, with no placeholders or summaries.
  - Files over 10 KB truncate, so split them.
  - Use a named `review_document` session, so a crash doesn't lose rounds.
  - *Applied:* #253 truncation; #285 lost its pre-push rounds.
- **Cite the dependency at its pin,** never a stale working tree.
  - *Applied:* cslib `:335` vs `:371` (#335).
- **Overstated framing is the commonest real finding.** Take the weakest reading first, and check claims of deduplication against the import graph.
  - *Applied:* three Gemini-caught overstatements (#334/#336/#342).
- **A verdict lives on the PR at the reviewed sha,** with the reviewer's own box ticked and linked. A bus message confirming a verdict doesn't deliver it.

## Figures and edits
- **Paste figures, never type them.**
  - *Applied:* a carried "7 h" drove a wrong hold, and a typed sha was invented (seq 1820). A short sha passed to `gh run list --commit` returned empty run ids (#410).
- **Re-fetch a body before editing it, and read it back after saving.** A stale body file once wiped a tick (#296).
- **List-extending replacements drop separators.** Re-read before sending. *Applied:* three slips in (b) r2.
- **Gated chains need pipefail.** *Applied:* a `| tail` hid a BOX DEGRADED refusal, and an untested commit was pushed (2026-12-09).
- **No placeholder bus sends, no guessed channels.** *Applied:* stray `notary-implementor` channel sends (seq 2, 4).

## Orders and budgets
- **A budget must sum.** Per-module kills plus the lines already built stay at most the overall kill.
  - *Applied:* MO-03 module kills summed to 1,450 against 1,112 left. Gemini caught it on #410, and CO-03.1 fixed it.
- **Check an order's premise against the builder** before issuing it.
  - *Applied:* WO-04 assumed (b) r2's toolkit shortened c3; harlequin refuted it (seq 2018).
- **Line caps exist to keep proofs small.** Propose the module split before asking for lines.
- **Quote the completion test** and tick each clause before claiming a close.
  - *Applied:* (d) r1 missed "annotate a/b/c proposals".
- **The next tactic in the rotation is the default.** Propose a repeat round; don't announce one.

## Lanes and git
- **Know who merges.** The reviewer never merges. Notary merges into `tactic/<x>`; the beekeeper merges to `main`. Correct any message that says otherwise in the same cycle.
- **A tactic PR's closing refs must list every issue it closes.** Check them before the merge ask. *Applied:* #163 was missing from #299.
- **A very large tactic PR can show `rebaseable=false` while clean.** A beekeeper fast-forward push of `main` lands it, and the issues auto-close.
  - *Applied:* #299, 164 commits, merged at `5da69d1`.
- **A promised time needs a timer.** A missed 12:23Z ask on #299 had no wake behind it.
