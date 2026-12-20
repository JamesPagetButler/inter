# GitHub Best Practices — Helpful Engineering / QBP Programme

**Retired (inter#61 AC3, 2026-12-10).** This doc was transcribed into skills and wisdoms (ledger [`wisdoms/transcription-ledger/github-best-practices.md`](../wisdoms/transcription-ledger/github-best-practices.md), notary VERIFIED-WITH-CAVEAT, inter#61 AC2 (issuecomment-7574632294)). The frozen original is at [`wisdoms/transcription-ledger/sources/github-best-practices.md`](../wisdoms/transcription-ledger/sources/github-best-practices.md). Edit the skills, not this file.

Its content now lives in: [skills/github-branch-protection.md](../skills/github-branch-protection.md), [skills/pr-authoring.md](../skills/pr-authoring.md), [skills/repo-qualified-references.md](../skills/repo-qualified-references.md), [skills/closing-keywords.md](../skills/closing-keywords.md), [skills/issue-labels-and-milestones.md](../skills/issue-labels-and-milestones.md), [skills/ci-workflows.md](../skills/ci-workflows.md), [skills/stacked-prs.md](../skills/stacked-prs.md), [skills/branch-cleanup.md](../skills/branch-cleanup.md), [skills/cross-repo-coordination.md](../skills/cross-repo-coordination.md).

## 1. Branch Protection — required rules

→ Now in: [skills/github-branch-protection.md#required-rules-all-repos-including-private](../skills/github-branch-protection.md#required-rules-all-repos-including-private).

### 1.1 Required (all repos, including private)

→ Now in: [skills/github-branch-protection.md#required-rules-all-repos-including-private](../skills/github-branch-protection.md#required-rules-all-repos-including-private); [wisdoms/_federation.md#w-preserve-history](../wisdoms/_federation.md#w-preserve-history).

### 1.2 Required where CI exists

→ Now in: [skills/github-branch-protection.md#required-where-ci-exists](../skills/github-branch-protection.md#required-where-ci-exists).

### 1.4 Linear history + merge-button UI behavior

→ Now in: [skills/github-branch-protection.md#linear-history-and-the-merge-button](../skills/github-branch-protection.md#linear-history-and-the-merge-button).

### 1.5 Optional / case-by-case

→ Now in: [skills/github-branch-protection.md#optional--case-by-case-rules](../skills/github-branch-protection.md#optional--case-by-case-rules).

## 2. Pull Request Conventions

→ Now in: [skills/pr-authoring.md#title](../skills/pr-authoring.md#title).

### 2.1 Title

→ Now in: [skills/pr-authoring.md#title](../skills/pr-authoring.md#title).

### 2.2 Body

→ Now in: [skills/pr-authoring.md#body](../skills/pr-authoring.md#body); `gate:pr-merge-completeness` (CLAUDE.md hard gate); [skills/pr-authoring.md#the-i4-reader-list](../skills/pr-authoring.md#the-i4-reader-list); [wisdoms/_federation.md#w-silence-not-assent](../wisdoms/_federation.md#w-silence-not-assent).

### 2.3 Commit message

→ Now in: [skills/pr-authoring.md#commit-message](../skills/pr-authoring.md#commit-message); RETIRED: model-specific trailer string.

### 2.4 Branch naming

→ Now in: [skills/pr-authoring.md#branch-naming](../skills/pr-authoring.md#branch-naming).

### 2.5 PR size

→ Now in: [skills/pr-authoring.md#pr-size](../skills/pr-authoring.md#pr-size); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose).

### 2.6 Referencing issues & PRs — always repo-qualified

→ Now in: [skills/repo-qualified-references.md#forms-by-context](../skills/repo-qualified-references.md#forms-by-context); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold); [skills/closing-keywords.md#cross-repo-closes](../skills/closing-keywords.md#cross-repo-closes); [skills/closing-keywords.md#closing-keywords-are-lexical-not-semantic](../skills/closing-keywords.md#closing-keywords-are-lexical-not-semantic).

## 3. Issue Templates and Labels

→ Now in: [skills/issue-labels-and-milestones.md#issue-templates-recommended-for-federation-repos](../skills/issue-labels-and-milestones.md#issue-templates-recommended-for-federation-repos).

### 3.1 Templates (recommended for federation repos)

→ Now in: [skills/issue-labels-and-milestones.md#issue-templates-recommended-for-federation-repos](../skills/issue-labels-and-milestones.md#issue-templates-recommended-for-federation-repos).

### 3.2 Labels (federation-wide)

→ Now in: [skills/issue-labels-and-milestones.md#labels-federation-wide](../skills/issue-labels-and-milestones.md#labels-federation-wide).

### 3.3 Milestones

→ Now in: [skills/issue-labels-and-milestones.md#milestones](../skills/issue-labels-and-milestones.md#milestones).

## 4. CI / Status Checks

→ Now in: [skills/ci-workflows.md#per-language-minimum](../skills/ci-workflows.md#per-language-minimum).

### 4.1 Per-language minimum

→ Now in: [skills/ci-workflows.md#per-language-minimum](../skills/ci-workflows.md#per-language-minimum).

### 4.2 Status check naming

→ Now in: [skills/ci-workflows.md#status-check-naming](../skills/ci-workflows.md#status-check-naming); [skills/github-branch-protection.md#required-where-ci-exists](../skills/github-branch-protection.md#required-where-ci-exists).

### 4.2.1 Workflow patterns (every federation repo)

→ Now in: [skills/ci-workflows.md#cancel-superseded-runs](../skills/ci-workflows.md#cancel-superseded-runs); [skills/ci-workflows.md#guard-go-steps-on-go-source-existing](../skills/ci-workflows.md#guard-go-steps-on-go-source-existing); [wisdoms/_federation.md#w-honest-negatives](../wisdoms/_federation.md#w-honest-negatives); [skills/ci-workflows.md#adoption-audit-snapshot-2026-11-02-default-branches](../skills/ci-workflows.md#adoption-audit-snapshot-2026-11-02-default-branches).

### 4.3 Pre-commit hooks

→ Now in: [skills/ci-workflows.md#pre-commit-hooks](../skills/ci-workflows.md#pre-commit-hooks).

## 5. Operational Discipline

→ Now in: [skills/pr-authoring.md#git-hygiene-before-the-pr](../skills/pr-authoring.md#git-hygiene-before-the-pr).

### 5.1 Don't force push to main

→ Now in: [skills/pr-authoring.md#git-hygiene-before-the-pr](../skills/pr-authoring.md#git-hygiene-before-the-pr); [wisdoms/_federation.md#w-preserve-history](../wisdoms/_federation.md#w-preserve-history).

### 5.2 Don't skip hooks

→ Now in: [skills/pr-authoring.md#git-hygiene-before-the-pr](../skills/pr-authoring.md#git-hygiene-before-the-pr); [wisdoms/_federation.md#w-no-silent-suppression](../wisdoms/_federation.md#w-no-silent-suppression).

### 5.3 Design-doc PRs

→ Now in: [skills/pr-authoring.md#design-doc-prs](../skills/pr-authoring.md#design-doc-prs); [wisdoms/_federation.md#w-preserve-history](../wisdoms/_federation.md#w-preserve-history); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold).

### 5.4 Stacked PRs

→ Now in: [skills/stacked-prs.md#opening-a-stack](../skills/stacked-prs.md#opening-a-stack); [skills/stacked-prs.md#the-forging-doc-protocol-step-by-step](../skills/stacked-prs.md#the-forging-doc-protocol-step-by-step); [skills/stacked-prs.md#the-squash-merge-hazard](../skills/stacked-prs.md#the-squash-merge-hazard); [wisdoms/_federation.md#w-verify-before-summarize](../wisdoms/_federation.md#w-verify-before-summarize); [skills/stacked-prs.md#mitigations-in-order-of-preference](../skills/stacked-prs.md#mitigations-in-order-of-preference).

### 5.5 Branch retention and release-time cleanup

→ Now in: [skills/branch-cleanup.md#why-branches-are-kept](../skills/branch-cleanup.md#why-branches-are-kept); [wisdoms/_federation.md#w-preserve-history](../wisdoms/_federation.md#w-preserve-history); [skills/branch-cleanup.md#the-setting](../skills/branch-cleanup.md#the-setting); [skills/branch-cleanup.md#cleanup-procedure-at-each-release](../skills/branch-cleanup.md#cleanup-procedure-at-each-release); [skills/branch-cleanup.md#branches-not-to-delete](../skills/branch-cleanup.md#branches-not-to-delete); [skills/branch-cleanup.md#cadence](../skills/branch-cleanup.md#cadence).

### 5.6 Constitutional-document PR gate

→ Now in: [skills/pr-authoring.md#constitutional-document-prs](../skills/pr-authoring.md#constitutional-document-prs); [wisdoms/_federation.md#w-written-over-verbal](../wisdoms/_federation.md#w-written-over-verbal); [wisdoms/_federation.md#w-provenance](../wisdoms/_federation.md#w-provenance).

### 5.7 Git command chains fail closed (C14)

→ Now in: [skills/pr-authoring.md#git-hygiene-before-the-pr](../skills/pr-authoring.md#git-hygiene-before-the-pr); `gate:worktree-isolation` (CLAUDE.md hard gate).

## 6. gh api command sequence — Branch Protection Rollout

→ Now in: [skills/github-branch-protection.md#rollout-command-sequence](../skills/github-branch-protection.md#rollout-command-sequence); [skills/github-branch-protection.md#verify-protection](../skills/github-branch-protection.md#verify-protection); [skills/github-branch-protection.md#adding-ci-status-checks](../skills/github-branch-protection.md#adding-ci-status-checks); [skills/github-branch-protection.md#auto-delete-merged-branches-stays-off](../skills/github-branch-protection.md#auto-delete-merged-branches-stays-off); [skills/branch-cleanup.md#the-setting](../skills/branch-cleanup.md#the-setting).

## 7. Federation Coordination

→ Now in: [skills/cross-repo-coordination.md#cross-repo-prs](../skills/cross-repo-coordination.md#cross-repo-prs).

### 7.1 Cross-repo PRs

→ Now in: [skills/cross-repo-coordination.md#cross-repo-prs](../skills/cross-repo-coordination.md#cross-repo-prs); [wisdoms/_federation.md#w-dependency-order](../wisdoms/_federation.md#w-dependency-order).

### 7.2 §I4 review surfaces

→ Now in: [skills/cross-repo-coordination.md#i4-review-surfaces](../skills/cross-repo-coordination.md#i4-review-surfaces).

#### 7.2.1 Shared-identity review constraint

→ Now in: [skills/cross-repo-coordination.md#shared-identity-review-constraint-and-signed-verdicts](../skills/cross-repo-coordination.md#shared-identity-review-constraint-and-signed-verdicts); `gate:pr-merge-completeness` (CLAUDE.md hard gate); [skills/github-branch-protection.md#required-rules-all-repos-including-private](../skills/github-branch-protection.md#required-rules-all-repos-including-private).

### 7.3 sessionbridge MCP coordination

→ Now in: [skills/cross-repo-coordination.md#sessionbridge-coordination](../skills/cross-repo-coordination.md#sessionbridge-coordination); RETIRED: historical meeting channel cited as the doc's own provenance; not a practice.

### 7.4 Issue-PR discipline

→ Now in: [skills/closing-keywords.md#rule-1--issue-closes-by-pr](../skills/closing-keywords.md#rule-1--issue-closes-by-pr); [skills/closing-keywords.md#rule-1a--multi-pr-sequences](../skills/closing-keywords.md#rule-1a--multi-pr-sequences); [skills/closing-keywords.md#rule-1b--design-question-issues](../skills/closing-keywords.md#rule-1b--design-question-issues); [skills/closing-keywords.md#rule-2--no-pr-without-an-issue](../skills/closing-keywords.md#rule-2--no-pr-without-an-issue).

### 7.5 Referencing PRs & issues — always `<repo>#N`

→ Now in: [skills/repo-qualified-references.md#always-the-repo-qualified-form-with-the-real-slug](../skills/repo-qualified-references.md#always-the-repo-qualified-form-with-the-real-slug); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold); [wisdoms/_federation.md#w-verify-before-summarize](../wisdoms/_federation.md#w-verify-before-summarize).

## 8. Maintenance

→ Now in: [skills/github-branch-protection.md#adding-a-new-federation-repo](../skills/github-branch-protection.md#adding-a-new-federation-repo); [wisdoms/_federation.md#w-antifragile](../wisdoms/_federation.md#w-antifragile); [skills/ci-workflows.md#per-language-minimum](../skills/ci-workflows.md#per-language-minimum); [skills/cross-repo-coordination.md#i4-review-surfaces](../skills/cross-repo-coordination.md#i4-review-surfaces).
