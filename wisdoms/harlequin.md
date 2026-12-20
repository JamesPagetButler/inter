---
name: harlequin-wisdoms
owner: harlequin
type: wisdom-set
scope: persona-local (inherits inter/wisdoms/_federation.md)
refined: 2026-12-10 (first harvest, from the seat's dated lessons 2026-11-14 → 2026-12-10, Gleipnir tactics (a)–(d))
---

# harlequin: Wisdoms (role-distinctive)

> **Inherits all of `inter/wisdoms/_federation.md`.** These are the builder and owner lessons the shared set doesn't carry. Each one comes from a real miss or a confirmed approach.

## Building
- **Interface first, kill per module.** State the exported theorems (and any `def` a later module unfolds) before the brief, and stop at the kill.
  - *Applied:* c3's split under kill ruling 4 (#408).
  - *Also applied:* a placeholder-label question was raised before the brief rather than found at review (CO-03.2).
- **Check a premise in the code before estimating.**
  - *Applied:* WO-04 assumed (b) r2's toolkit shortened c3, but `git diff` on LoopKit was empty (seq 2018).
- **Cite the dependency at its pin,** never a stale working tree.
  - *Applied:* cslib `:335` vs `:371` (#335).

## Figures and edits
- **Paste figures, never type them.**
  - *Applied:* a typed sha was invented (seq 1820).
  - *Applied:* a carried "7 h" drove a wrong hold.
  - *Applied:* a hand-typed diff `index` line voided a Gemini round (#412, 2026-12-10).
- **Read back after every save.** Fetching, editing and saving in one call is not enough when a reviewer saves in the same second.
  - *Applied:* #406 overwrote Cartan's tick (2026-12-09). A same-second save on #299 was checked and survived.
- **List-extending replacements drop separators.** Run the regex check before sending.
  - *Applied:* three slips in (b) r2.
- **Gated chains need pipefail.**
  - *Applied:* `boxrun … | tail -1` hid a BOX DEGRADED refusal, and `c8de0ec` was pushed untested. It was fixed by a follow-up commit, with no force-push.

## Git and lanes
- **A squash-merged round leaves its tip off `main` by sha.** Prove that nothing is lost by tree equality plus blob reachability, archive the old tip, then re-cut with a lease.
  - *Applied:* (c) r1 `0d5cc0d` and `510805a` (2026-12-10).
- **Check for a duplicate before pushing an archive.** Look for the commit on any remote ref, not just the branch name.
  - *Applied:* `9cde5f4` was already `archive/cl0b-b2-skeleton`.
- **A stacked or rebased pushed branch is confirm-first.** Hold the push or ask.
  - *Applied:* #314.
- **No placeholder bus sends, no guessed channels.**
  - *Applied:* stray `notary-implementor` channel sends (seq 2, 4).

## Rounds
- **Round close = everything committed or issued.** Sweep every worktree for unpushed or dirty work at the close.
  - *Applied:* the beekeeper's 2026-12-06 rule, after (b) r1.
- **Open the running close PR on day one.**
  - *Applied:* (c) r1's #177 was opened late.
- **Check every clause of the completion test** before claiming a close.
