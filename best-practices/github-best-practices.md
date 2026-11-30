# GitHub Best Practices — Helpful Engineering / QBP Programme

Workspace-level reference for repository governance across the federation. Covers branch protection rules, PR conventions, CI/status-check requirements, and operational discipline.

> Authoring: qbp-architecture (Claude Opus 4.7) + James Paget Butler (Beekeeper)
> Date: 2026-05-07
> Triggered by: addendum-18-walk meeting Q7=A (branch protection on all private repos NOW; CTH PR #40 lint-fail-merge incident demonstrated the failure mode)

This doc applies to all repos under the JamesPagetButler GitHub account that participate in the federation: `bma-systema`, `qbp-compute-unit`, `wyrd`, `Contextus`, `confluent-trust`, `QBP`, plus any future federation members (e.g. SharpButler, MoebiusFusion).

---

## 1. Branch Protection — required rules

These apply to the **default branch** (typically `main`) on every federation repo. Apply via `gh api` per the command sequence in §6.

### 1.1 Required (all repos, including private)

| Rule | Setting | Rationale |
|---|---|---|
| Require a pull request before merging | **enabled** | Direct push to main is the failure mode CTH PR #40 demonstrated (lint failed but merge succeeded because no protection). PR-required closes that vector. |
| Require approvals | **0 — on every federation repo** | All federation seats push and comment under one GitHub identity, so a required approval can never be satisfied (§7.2.1). The review gate is the §I4 comment + channel verdict, not the GitHub approval count. |
| Dismiss stale pull request approvals when new commits are pushed | **enabled** | Force re-review when material changes after approval. |
| Require linear history | **enabled** | Easier `git log` archeology; matches our preference for new commits over amends. |
| Allow force pushes | **disabled** | Force push to main destroys history. Per Git Safety Protocol — never force push to main. |
| Allow deletions | **disabled** | Branch deletion is irreversible without admin recovery. |
| Restrict who can push to matching branches | **enabled, owner-only** for emergency direct push | Required for hotfix-without-PR; almost never used. |

### 1.2 Required where CI exists

| Rule | Setting | Rationale |
|---|---|---|
| Require status checks to pass before merging | **enabled** | If CI exists, gate merges on it. Check PR #40 root cause: lint failed but no status-check rule. |
| Require branches to be up to date before merging | **enabled** | Prevents the "PR was based on stale main" failure. |
| Status checks required | repo-specific (typically: `build`, `test`, `lint`, `vet`, `race`) | Each repo's CI workflow names its checks; require the meaningful ones. |

### 1.4 Linear history + merge-button UI behavior

**Important UX gotcha discovered 2026-05-08 during the addendum-18-walk PR rollout:**

When `required_linear_history: true` is enabled (per §1.1), GitHub's UI **does not hide** the "Create a merge commit" option in the merge-button dropdown — it shows it but greys it out. The default state shows the disabled "Create a merge commit" button, which can read as "PR blocked from merging" when the actual fix is "switch to Squash or Rebase merge in the dropdown."

**Two ways to handle this:**

1. **Document the behavior** (this section) and let mergers learn to switch the dropdown.
2. **Disable merge-commit at the repo level** so the dropdown only offers Squash/Rebase:
   ```bash
   for repo in bma-systema qbp-compute-unit wyrd Contextus confluent-trust QBP; do
     gh api -X PATCH "repos/JamesPagetButler/$repo" -f allow_merge_commit=false
   done
   ```

Tradeoff: option 2 removes a UI footgun but also removes the option for future cases where merge-commits genuinely make sense (multi-commit feature branches where individual commits are meaningful in history). For our federation pattern (mostly single-commit design-surface PRs and squash-merged feature work), option 2 is probably right but explicit owner choice required.

**Federation default (recommended):** option 2 — disable merge-commit so the UI offers only Squash/Rebase.

**Federation default merge type: Squash.** Most federation PRs are single-commit (design-surface PRs, ADRs, omnibus collections); squash and rebase produce identical history for those. For the multi-commit case (a feature branch with intentional commit boundaries), prefer **rebase** to preserve granularity. **Default reach: squash.** Reach for rebase only when commit boundaries are independently meaningful (e.g., bisect-friendly multi-step refactor).

### 1.5 Optional / case-by-case

| Rule | When to enable |
|---|---|
| Require signed commits | When YubiKey GPG keys are set up (see workspace YubiKey memory). Currently deferred until Walk-phase signing. |
| Require conversation resolution before merging | When PR review comments are load-bearing in a multi-instance review (e.g. §I4 review surfaces). Recommended for Wyrd, BMA, QBP-CU. |
| Lock branch | Never (read-only branches break implementor workflow). |
| Do not allow bypassing the above settings | **enabled in production**, **disabled during hotfixes** (toggle at owner discretion). |

---

## 2. Pull Request Conventions

### 2.1 Title

- **Format:** `<type>(<scope>): <imperative summary>`
- **Types:** `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `style`, `build`, `ci`, `revert`
- **Scopes:** repo-package or feature-area names (e.g. `theory`, `compute`, `model/store`, `m0`, `auth`)
- **Length:** under 70 chars
- **Examples:**
  - `feat(compute): n-ary mutual information with cap`
  - `docs(theory): A18 hypergraph access pattern v0.2 design surface`
  - `fix(store): atomic write via .tmp + rename`

### 2.2 Body

Required sections (in order):

```markdown
## Summary
- 1-3 bullet points: what changed, why, what it unblocks.

## Test plan
- [ ] Markdown checklist of TODOs for testing.
- [ ] Each item is verifiable by reviewer (concrete command, fixture, or observation).

🤖 Generated with [Claude Code](https://claude.com/claude-code)  (when AI-authored)
```

For **§I4 design-surface PRs**: add a `## §I4 review` section listing named reviewers (typically: bma + bma-implementor + Gemini + qbp-cu-implementor; plus repo-specific implementors). See ADR-003 §I4 in `qbp-compute-unit/architecture/`.

**Reader-lists MUST be `- [ ]` task-list checkboxes that split sign-off-required from informational** — the merge gate (and the beekeeper, on a fast pass) read them at a glance:
```
## §I4 review
Sign-off required (merge-blocking):
- [ ] @qbp-architecture — coherence
- [ ] @cth-implementor — eval-side
Informational readers (non-blocking):
- [ ] @qbp-oppenheimer — theory shape
```
A bare prose reader-list reads ambiguously as "informational" and gets merged through. The `pr-merge-completeness` gate keys off the **Sign-off required** boxes: all ticked (or a written deferral) before merge. *(Demonstrated failure: qbp-compute-unit#58 — a correct fix merged before its named co-signer signed because the list didn't distinguish the two; see `process-breakdowns.md` 2026-06-04.)*

### 2.3 Commit message

Use heredoc to preserve formatting:

```bash
git commit -m "$(cat <<'EOF'
<type>(<scope>): <subject>

<body — wrap at 72 cols; explain WHY not WHAT>

Co-Authored-By: <author1> <email1>
Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

Always include co-author trailers when AI-authored. Pattern from BMA repo uses `Claude Opus 4.7 (1M context) <noreply@anthropic.com>` for Opus-authored commits.

### 2.4 Branch naming

| Prefix | Use |
|---|---|
| `feat/` | New feature work |
| `fix/` | Bug fix |
| `docs/` | Documentation-only changes |
| `refactor/` | Refactor without behavior change |
| `chore/` | Build/CI/dependency updates |
| `<issue-id>-<short-name>` | Branch tied to a specific issue (e.g. `38-hg-core`, `52-lifecycle-certs`) |

Hyphens, not underscores or camelCase. Lowercase. Issue-prefix preferred when applicable; type-prefix otherwise.

### 2.5 PR size

- **Prefer small PRs.** Easier to review, less risk of regression, faster merge.
- **Acceptable to bundle** when files are tightly coupled (a single feature spread across model + handler + test) or when bundling reduces churn (omnibus M0 corpus PR per addendum-18-walk Q3=A).
- **Avoid** mixing unrelated changes (e.g. don't combine a docs change with a behavior fix).

### 2.6 Referencing issues & PRs — always repo-qualified

The federation spans ~15 repos, so a **bare `#292` is ambiguous** — the reader can't tell which repo it lives in, and the number collides across repos (every repo has its own `#292`). **The one rule: always name the repo when you cite an issue or PR — never a bare `#N`.** The *form* depends on where you're writing, because GitHub auto-links and chat/terminals don't:

- **In GitHub artifacts** (PR bodies, issue text, commit messages, `gh` comments) → **`owner/repo#N`**, e.g. `JamesPagetButler/bma-systema#292`. GitHub **auto-links this across repos**, so it's clickable everywhere. Short form `repo#N` (e.g. `inter#112`) is fine when the owner is unambiguously the org.
- **In chat / sessionbridge / terminal / dashboards** (no auto-linking) → the federation handle **`repo-<name>-<type>-#<num>`**, e.g. `repo-bma-systema-pr-#292`, `repo-qbp-pr-#424` (beekeeper directive 2026-05-14 — the beekeeper reads from terminal context where repo scope isn't visible). Naming the repo in words is equally fine: "PR #292 **on bma-systema**".
- **Never** a bare `#N` in any context that doesn't already name the repo — including a thread already scoped to one repo (the reader may not see that scope).
- **Cross-repo `Closes`:** GitHub only auto-closes **same-repo** references. To close an issue in another repo, use `Closes owner/repo#N` for the link, but it **won't auto-close** — close it by hand on merge. (Example: `JamesPagetButler/bma-systema#292` implements `JamesPagetButler/inter#112`; the issue is closed manually.)
- **Closing keywords are lexical, not semantic (C18).** GitHub treats any `close/closes/closed/fix/fixes/fixed/resolve/resolves/resolved` followed by an issue ref as an instruction, whatever the sentence means. "Does not close #703" **closed** QBP#703 when QBP#708 merged, and a closed PR ignores later pushes, so its re-merge never reached CI. Use a closing keyword **only** for an intended close, written as `Closes owner/repo#N` on its own line, one per issue. Never put a closing verb next to a reference you are *not* closing; write "see #N", "refs #N" or "#N stays open". The R4 readiness check scans PR bodies for closing references before handing a PR to the beekeeper.

Rationale: repo-qualification is the difference between a reference someone follows in one click and one they have to interrogate. Codified 2026-09-17 (unifying the 2026-05-14 chat-handle directive with the GitHub auto-linking form) after a bare `#292` needed a "which repo?" round-trip.

---

## 3. Issue Templates and Labels

### 3.1 Templates (recommended for federation repos)

In `.github/ISSUE_TEMPLATE/`:
- `bug.md` — bug report with reproduction steps, expected vs. actual behavior
- `feature.md` — feature request with motivation, proposed behavior, alternatives
- `design-surface.md` — for §I4 review surfaces; named reviewer field, traceability links

### 3.2 Labels (federation-wide)

| Label | Use |
|---|---|
| `phase:crawl` / `phase:walk` / `phase:run` | BMA-phase scoping |
| `type:bug` / `type:feature` / `type:docs` / `type:refactor` | issue type |
| `priority:p0` / `p1` / `p2` / `p3` | urgency |
| `meta:tracking` | issue is a tracking-only meta-issue |
| `meta:design-surface` | §I4 review surface (per ADR-003) |
| `area:<package>` | scope to a package or subsystem (e.g. `area:compute`, `area:store`) |
| `blocked` | blocked on external dependency; describe in issue body |

### 3.3 Milestones

Use milestones for phase boundaries (e.g. `v0.1.0 — Crawl Complete`) and meeting closeouts (e.g. `addendum-18-walk-2026-05-07`). Tag PRs and issues into milestones at filing time when applicable.

---

## 4. CI / Status Checks

### 4.1 Per-language minimum

| Language | Required CI checks |
|---|---|
| Go | `go vet ./...`, `go test -race ./...`, `golangci-lint run`, `go mod tidy` (no diff) |
| Python | `ruff check`, `pytest`, `mypy` (where typed), `uv lock` (no diff) |
| Lean | `lake build`, no-sorry / no-user-axiom verification |
| Markdown-heavy repos | link-check (e.g. `lychee`), markdown-lint where applicable |

### 4.2 Status check naming

CI workflow names the check; the branch-protection rule references that name. Convention:

```yaml
# .github/workflows/ci.yml
name: ci
jobs:
  build:
    name: build  # → "build" status check
  test:
    name: test
  lint:
    name: lint
```

Then the gh api branch-protection call references `["build", "test", "lint"]`.

### 4.2.1 Workflow patterns (every federation repo)

**Cancel superseded runs.** Every PR-triggered workflow carries:

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

A new push to the same ref cancels the in-flight run, which saves runner minutes and keeps a stale result from a superseded commit off the PR. Do **not** put this on workflows whose runs must each complete (e.g. scheduled ledger writes, release jobs). Give those a fixed `group` with `cancel-in-progress: false`.

**Guard Go steps on Go source existing.** In repos with no Go source yet (substrate-gated phases), `go vet` / `golangci-lint` fail on "no packages" and CodeQL autobuild crashes. Guard the build/vet/test, lint, and CodeQL analyze steps with:

```yaml
if: hashFiles('**/*.go') != ''
```

so CI stays an honest green rather than a structural red. Remove the guard once the repo has Go source, so a missing tree can't skip CI silently.

Origin: qbp-systema#3 review (2026-05-21); codified per inter#35. Adoption audit (2026-11-02, default branches, closing inter#35): `cancel-in-progress` present in every workflow of wyrd, edda, qbp-compute-unit and qbp-systema. confluent-trust `ci.yml` and bma-systema `ci.yml` use the PR-only form (`cancel-in-progress: ${{ github.event_name == 'pull_request' }}`), so every main commit still gets a completed run; prefer that form where main-branch history matters. contextus gains it with its first Go CI (contextus#48).

### 4.3 Pre-commit hooks

Recommended in addition to CI (faster feedback locally):
- end-of-file-fixer
- trailing-whitespace
- check-yaml / check-json
- detect-private-key / detect-secrets
- gofmt / go vet (where applicable)

Pre-commit caught the BMA A18 PR commit's missing newline today; saved a CI round-trip.

---

## 5. Operational Discipline

### 5.1 Don't force push to main

Per Git Safety Protocol. The only acceptable force push is to a feature branch you own, after a clean rebase, when no one else is reviewing. Never to a shared branch.

### 5.2 Don't skip hooks

`--no-verify` is forbidden by default. If a hook fails, fix the underlying issue, re-stage, re-commit. Pre-commit hooks exist for a reason; bypassing them creates the failure mode we're trying to prevent (CTH PR #40).

### 5.3 Design-doc PRs

Per ADR-003 §I4 in qbp-compute-unit, design-doc PRs ARE the §I4 review surface. Two rules:

1. **Merge-then-delete-branch, NEVER delete-branch-first.** GitHub auto-closes a PR when its branch is deleted. Wyrd's PR #19 → PR #28 archival-restore was the demonstrated failure mode (per addendum-18-walk Decision Log #10).
2. **Cross-reference rot is a failure mode.** When a PR cites a doc, that doc must be on main (or in flight via a design-surface PR with a clear timeline).

### 5.4 Stacked PRs

When PR B depends on PR A:
- Open PR B against the branch of PR A (not main), so the diff is review-able as B's specific changes.
- **Merge order is fixed by the forging doc's stacked-PR protocol** (`best-practices/forging-spikes-strikes-executable-specs.md` §2, C4/C17/C23): retarget B to `main` **before** A merges, then merge A, then merge `main` into B with a normal push so CI runs, then merge B. That protocol is canonical. The mitigation list below is consistent with it except where noted.
- **Beekeeper override (per Decision Log #7) does NOT extend transitively** to stacked PRs (per Q6=B in addendum-18-walk meeting). Each PR in the stack needs its own substance review.

**Squash-merge hazard.** Squash-merging the base PR does **not** carry the stacked PR's commits to `main`. If PR B was opened against PR A's branch and PR A is squash-merged, B's base is now a stale branch: merging B lands it in that branch, not `main`, yet GitHub can still show B as "merged". This has happened twice: contextus#21 (2026-05-22, recovered by cherry-pick) and QBP#702 stacked on QBP#701 (2026-10-15, landed in `qbp/692-pa-reconcile-real-ledger` and was re-landed to master by a byte-identical PR; C17 in the forging process notes, draft inter#154). Mitigations, in order of preference:

1. **Don't stack** when the file-conflict surface allows it: open each PR off `main`.
2. **If you stack, retarget B to `main` *before* the base PR merges** (`gh pr edit <B> --base main`). Retargeting only *after* the base merges is too late if the base is merged with `--delete-branch`: GitHub then auto-closes B and can't reopen it (C23, inter#249 → #253). Then merge `main` into B with a normal push so CI runs, and review and merge B. Never merge a PR whose base is not the default branch.
3. **Merge bottom-up (base first).** Never merge the top of a stack while its base PR is open.
4. **Post-merge verification:** after merging any PR in a stack, confirm the expected change is on `main`, e.g. `git fetch && git log origin/main --oneline -5` and `git diff <expected-sha> origin/main -- <paths>`, not just the PR's "merged" badge.

5. **Merge-readiness lists the base branch.** Any readiness summary handed to the beekeeper shows each PR's base, so a non-default base is visible at the merge point.

Codified per inter#46.

### 5.5 Branch retention and release-time cleanup

**Federation policy: do NOT auto-delete merged branches.** Established 2026-05-08 by beekeeper.

Reasons:
- Branches preserve PR-as-archaeological-record of in-progress work
- A release-cycle bug is often easier to reproduce by checking out the original feature branch than by reading the squashed merge commit alone
- Cleanup batched at release boundaries is one decision per release, not one per merge
- Avoids the GitHub default of "branch disappears on merge" which can disorient manual git workflows

**`delete_branch_on_merge` stays `false`** on all federation repos (current state on `bma-systema`, `qbp-compute-unit`, `wyrd`, `Contextus`, `confluent-trust`, `QBP`).

**At each release** (semver tag, milestone close, or other explicit release event):

```bash
# 1. Identify branches whose tip commit is reachable from the release tag
#    (i.e., already in main's history after the squashed/rebased merges).
cd ~/Documents/<repo>
git fetch --all --prune
git branch -r --merged origin/main | \
  grep -v 'origin/main$' | \
  grep -v 'origin/HEAD' | \
  sed 's/origin\///'

# 2. Inspect the list — confirm nothing in-flight or pending re-review.

# 3. Delete remote branches in one batch:
for branch in <list-from-step-1>; do
  git push origin --delete "$branch"
done

# 4. Prune local refs:
git fetch --prune
```

**Branches NOT to delete:**
- Long-lived feature branches still under active iteration
- Branches in the middle of §I4 review even if behind main
- Branches tagged as `keep:archived` (or similar) for historical reference
- The default branch (`main` or `master`)

**Cadence:** trigger at release tag (e.g., when `v0.2.0` is cut), milestone close (e.g., `M1` complete), or quarterly if no release event has fired. Document the cleanup in the release notes.

### 5.6 Constitutional-document PR gate

**Constitutional documents always require a PR gate, regardless of instruction form.**

Constitutional documents are: anything under `governance/`, `BMA-Governance-Document*`, succession files, judge-collective config. These documents define who has authority over what — a direct push that bypasses review is a governance failure, not just a process failure.

**Rule:** No constitutional document reaches `main` except via branch → commit → PR → beekeeper merge. A verbal "commit and push" or "just push it" instruction does NOT authorize direct push for these files. The beekeeper's verbal instruction narrows the scope of what to write; it does not authorize the push path.

**Why verbal isn't enough:** Constitutional documents have provenance chains. A future audit of "when was this rule changed and by whom" reads PR history, not chat logs. Direct pushes are invisible to the provenance chain and cannot be audited.

**Demonstrated failure mode:** bma-systema#219 (2026-06-01) — governance document pushed directly to main on verbal "commit and push" instruction. Remediated by force-push reversal + branch + PR in the same session; classified systemic in process-breakdowns.md.

### 5.7 Git command chains fail closed (C14)

Multi-step git work must **stop at the first failure**. A failed `git worktree add` followed by `; git add -A && git commit` once committed straight into the shared inter checkout (caught before push, 2026-10-08), and it recurred once.
- Chain every step with `&&`, or end each line with `|| exit 1`. **Never `;`** between steps that depend on each other. Don't rely on `set -e` alone; it doesn't stop every chain.
- **Never `git add -A` or `git add .`.** Stage named paths only.
- **Assert where you are before you commit:** check the working directory and that `git rev-parse --abbrev-ref HEAD` is the branch you expect, inside your own worktree (`worktree-isolation` hard gate).

---

## 6. gh api command sequence — Branch Protection Rollout

Run as the repo owner. Each command applies the §1.1 + §1.2 rules to the default branch of one repo.

**Common settings (all repos):**

```bash
# Reusable JSON for the API call body
read -r -d '' PROTECTION_JSON <<'EOF'
{
  "required_status_checks": null,
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": 0,
    "require_last_push_approval": false
  },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "block_creations": false,
  "required_conversation_resolution": false,
  "lock_branch": false,
  "allow_fork_syncing": false,
  "required_linear_history": true
}
EOF
```

**Per-repo commands (run after the variable is set above):**

```bash
# 1. bma-systema
gh api -X PUT repos/JamesPagetButler/bma-systema/branches/main/protection \
  --input - <<<"$PROTECTION_JSON"

# 2. qbp-compute-unit
gh api -X PUT repos/JamesPagetButler/qbp-compute-unit/branches/main/protection \
  --input - <<<"$PROTECTION_JSON"

# 3. wyrd
gh api -X PUT repos/JamesPagetButler/wyrd/branches/main/protection \
  --input - <<<"$PROTECTION_JSON"

# 4. Contextus
gh api -X PUT repos/JamesPagetButler/Contextus/branches/main/protection \
  --input - <<<"$PROTECTION_JSON"

# 5. confluent-trust (CTH)
gh api -X PUT repos/JamesPagetButler/confluent-trust/branches/main/protection \
  --input - <<<"$PROTECTION_JSON"

# 6. QBP
gh api -X PUT repos/JamesPagetButler/QBP/branches/main/protection \
  --input - <<<"$PROTECTION_JSON"
```

**Verify each:**

```bash
for repo in bma-systema qbp-compute-unit wyrd Contextus confluent-trust QBP; do
  echo "=== $repo ==="
  gh api "repos/JamesPagetButler/$repo/branches/main/protection" \
    --jq '{required_pull_request_reviews: .required_pull_request_reviews.required_approving_review_count, allow_force_pushes: .allow_force_pushes.enabled, required_linear_history: .required_linear_history.enabled, allow_deletions: .allow_deletions.enabled}'
done
```

**Per-repo CI status-check additions (deferred — apply when CI workflows are confirmed stable):**

```bash
# Once a repo's CI is green and the check names are confirmed, replace
# "required_status_checks": null with:
# "required_status_checks": {
#   "strict": true,
#   "checks": [{"context": "build"}, {"context": "test"}, {"context": "lint"}]
# }
# Then re-run the gh api -X PUT command for that repo.
```

**Auto-delete merged branches: NOT enabled** (per federation policy §5.5 — release-time cleanup pattern).

`delete_branch_on_merge` stays `false` on all federation repos. Cleanup happens explicitly at release boundaries, not on each PR merge. See §5.5 for the release-time cleanup procedure.

If you ever need to verify the setting:

```bash
for repo in bma-systema qbp-compute-unit wyrd Contextus confluent-trust QBP; do
  echo "=== $repo ==="
  gh api "repos/JamesPagetButler/$repo" --jq '.delete_branch_on_merge'
done
# Expected: all six output "false"
```

---

## 7. Federation Coordination

### 7.1 Cross-repo PRs

When work spans multiple repos (typical for federation features — e.g. ScoutQuery v0.1 spans Wyrd substrate + BMA-side calls + CTH scoring), file each repo's PR separately with cross-references in the PR body:

```markdown
## Cross-repo dependencies

- Substrate: [JamesPagetButler/wyrd#NNN](url)
- BMA-side: [JamesPagetButler/bma-systema#NNN](url)
- Scoring: [JamesPagetButler/confluent-trust#NNN](url)

Merge order: substrate → BMA-side → scoring (gated on substrate merge).
```

### 7.2 §I4 review surfaces

Per ADR-003 §I4 (qbp-compute-unit/architecture/): design docs for substantial substrate or interface changes ARE the review surface. Open as a PR in the relevant repo (typically the repo that owns the substrate). Named reviewers from the federation roster.

#### 7.2.1 Shared-identity review constraint

Every federation persona resolves to **one GitHub identity** (`JamesPagetButler`). Consequences:

1. **Formal GitHub reviews are structurally impossible.** `gh pr review --approve` fails with "cannot approve your own pull request" for every seat. A PR showing **"0 approving reviews" is expected** and is not evidence of a missing review.
2. **The review of record is the §I4 verdict**, posted as a PR comment (`gh pr comment`, signed with the seat name, quoting the head SHA reviewed) and mirrored on the sessionbridge channel. The beekeeper's merge gate reads those comments (`pr-merge-completeness`: every named reviewer signed off in writing).
3. **Branch protection: "Require approvals" stays at 0** (§1.1). A non-zero setting is permanently unsatisfiable and blocks every merge. Required *status checks* (§1.2) remain the mechanical gate.

Surfaced by @cth-implementor on the QBP#485 co-sign (seq 443, 2026-06-01); codified per inter#48. If the federation moves to per-seat GitHub identities (e.g. GitHub Apps), revisit this section and §1.1 together.

### 7.3 sessionbridge MCP coordination

Cross-instance design discussion happens on the sessionbridge MCP channels (Crawl-phase only). Notable channels:
- `live-test` — cross-project bridge
- `addendum-18-walk` — A18 rollout meeting (this commit's provenance)
- per-project channels (`qbp-cu-walk`, `bma-shipping`, `wyrd-shipping`, etc.)

After Walk-phase, sessionbridge is superseded by BMA's NATS-fronted federation.

### 7.4 Issue-PR discipline

Canonical rules live in `inter/best-practices/issue-authoring-best-practices.md` §11. Summary:

- **Rule 1 — Issue closes by PR.** Every issue resolves via a PR carrying `Closes #N`. No manual closes without written rationale posted to the issue.
  - **Sub-rule 1a — Multi-PR sequences.** When a feature or fix lands across more than one PR, designate the *final* PR in the sequence as the tracking-close PR before work begins. That PR carries `Closes #N`. This decision must be recorded in the parent issue at filing time, not discovered at retrospective. Intermediate PRs reference the issue by prose (`see #N`) but do not close it.
  - **Sub-rule 1b — Design-question issues.** A design question that generates a tracking issue must resolve via a doc PR in the *same repo* carrying `Closes #N`. Closing by comment — even a comment cross-referencing a PR in a different repo — is not allowed. Exception: both beekeeper and qbp-architecture post written confirmation in the issue that it is no longer valid.
- **Rule 2 — No PR without an issue.** Every PR links to a parent issue (the *why*). Parentless PRs require an inline rationale block (reserved for typo-fixes; rare).

These rules were codified following the confluent-trust#84 process breakdown (see `inter/process-breakdowns.md`); sub-rules 1a and 1b added following wyrd#68/#71/#74 (same sprint, same root cause — cross-repo recurrence confirmed systemic). Named reviewers may DEFER any PR that violates Rule 1 or Rule 2.

### 7.5 Referencing PRs & issues — always `<repo>#N`

Every reference to a PR or issue — in PR bodies, review comments, sessionbridge posts, status tables, and reports — is **fully qualified with the actual repo name**: `<repo>#N` (e.g. `bma-systema#297`, `qbp-compute-unit#76`, `wyrd#93`, `contextus#37`, `confluent-trust#84`), or the linkable `JamesPagetButler/<repo>#N`.

- **Never abbreviate the repo.** `bma#297` is ambiguous — the repo is `bma-systema`, and `bma` is also an orchestrator persona. Use the real slug.
- **Never a bare `#N`** outside the thread of the PR/issue it names — with 8+ federation repos the reader (or an agent on a merge pass) can't tell which repo it means and may act on the wrong one.
- When unsure of a slug, verify (`gh repo view`) before referencing.

This makes explicit the convention the rest of this doc already follows. Codified 2026-09-27 (beekeeper-directed) after an ambiguous `bma#297` reference during a live merge pass; a recurrence is a `process-breakdowns.md`-class event.

---

## 8. Maintenance

This doc updates when:
- A new federation repo is added (add to §6 command list)
- A failure mode demonstrates a new required rule (PR #40 → §1.1 PR-required; future incidents → equivalent additions)
- CI patterns shift across federation repos
- ADR-003 §I4 evolves

Last updated: 2026-10-17 (§4.2.1 CI workflow patterns, inter#35; §5.4 stacked-PR squash-merge hazard, inter#46; §1.1 approvals = 0 + §7.2.1 shared-identity review constraint, inter#48). Prior: 2026-09-27 (§7.5 PR/issue reference convention `<repo>#N` added, beekeeper-directed). Prior: 2026-06-01 (§7.4 issue-PR discipline, inter#43; §5.6 constitutional-doc PR gate + §7.4 sub-rules 1a/1b, inter#52).

---

*GitHub Best Practices | Helpful Engineering / QBP Programme*
