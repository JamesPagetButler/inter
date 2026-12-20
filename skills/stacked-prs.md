---
name: stacked-prs
scope: federation
type: skill
maintained-by: qbp-architecture
primary-user: any implementing seat whose PR B depends on its PR A; anyone preparing a merge-readiness summary
applies-to: stacked / dependent PRs and their merge order
provenance: best-practices/github-best-practices.md §5.4 (codified per inter#46; merge order per best-practices/forging-spikes-strikes-executable-specs.md §2, stacked-PR protocol C4/C17/C23). Source authors: qbp-architecture (Claude Opus 4.7) + James Paget Butler (Beekeeper), 2026-05-07
refined: 2026-10-22 (inter#61 transcription)
---

# Skill: Stacked PRs

## Opening a stack
When PR B depends on PR A:
- Open PR B against the branch of PR A (not main), so the diff is review-able as B's specific changes.
- **Merge order is fixed by the forging doc's stacked-PR protocol** (`best-practices/forging-spikes-strikes-executable-specs.md` §2, C4/C17/C23): retarget B to `main` **before** A merges, then merge A, then merge `main` into B with a normal push so CI runs, then merge B. That protocol is canonical. The mitigation list below is consistent with it except where noted.
- **Beekeeper override (per Decision Log #7) does NOT extend transitively** to stacked PRs (per Q6=B in the addendum-18-walk meeting). Each PR in the stack needs its own substance review.

## The squash-merge hazard
Squash-merging the base PR does **not** carry the stacked PR's commits to `main`. If PR B was opened against PR A's branch and PR A is squash-merged, B's base is now a stale branch: merging B lands it in that branch, not `main`, yet GitHub can still show B as "merged". This has happened twice: contextus#21 (2026-05-22, recovered by cherry-pick) and QBP#702 stacked on QBP#701 (2026-10-15, landed in `qbp/692-pa-reconcile-real-ledger` and was re-landed to master by a byte-identical PR; C17 in the forging process notes, draft inter#154).

## Mitigations, in order of preference
1. **Don't stack** when the file-conflict surface allows it: open each PR off `main`.
2. **If you stack, retarget B to `main` *before* the base PR merges** (`gh pr edit <B> --base main`). Retargeting only *after* the base merges is too late if the base is merged with `--delete-branch`: GitHub then auto-closes B and can't reopen it (C23, inter#249 → #253). Then merge `main` into B with a normal push so CI runs, and review and merge B. Never merge a PR whose base is not the default branch.
3. **Merge bottom-up (base first).** Never merge the top of a stack while its base PR is open.
4. **Post-merge verification:** after merging any PR in a stack, confirm the expected change is on `main`, e.g. `git fetch && git log origin/main --oneline -5` and `git diff <expected-sha> origin/main -- <paths>`, not just the PR's "merged" badge.
5. **Merge-readiness lists the base branch.** Any readiness summary handed to the beekeeper shows each PR's base, so a non-default base is visible at the merge point.

## The forging-doc protocol, step by step
Quoted from `best-practices/forging-spikes-strikes-executable-specs.md` §2 (C4, C17, C23), which is canonical; if the two ever differ, the forging doc wins.
1. **Before** the base PR merges, **retarget the stacked PR to `main`/`master`**. GitHub won't retarget it for you, and it can't reopen a PR whose base branch is gone.
2. Merge the base PR. Deleting its branch is safe only once nothing is stacked on it.
3. On the stacked PR, **merge `main` in with a normal push** so CI runs; a base edit alone triggers none of `opened/synchronize/reopened`. Approvals given before the retarget are conditional on that CI.
4. Merge the stacked PR only when its base reads `main`/`master`. herschel's merge-readiness check lists the **base branch** of every PR it hands over.

If a base deletion has already closed a stacked PR, **re-land it**: cherry-pick its commits onto a fresh branch off `main` and open a new PR that cites the old one. Never force-push the old branch to revive it. *(Evidence: CT#110 never ran CI after its retarget (C4); QBP#702 merged into its dead base instead of master (C17); inter#253 auto-closed when #249 merged with `--delete-branch`, then re-landed as inter#255 (C23).)*

## Wisdom anchors
`w-verify-before-summarize` (the "merged" badge is a claim, not the state) · `w-dependency-order` — see `inter/wisdoms/_federation.md`. Gate: `pr-merge-completeness`.
