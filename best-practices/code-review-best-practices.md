# Code Review — Best Practices

**Retired (inter#61 AC3, 2026-12-10).** This doc was transcribed into skills and wisdoms (ledger [`wisdoms/transcription-ledger/code-review-best-practices.md`](../wisdoms/transcription-ledger/code-review-best-practices.md), notary VERIFIED-WITH-CAVEAT, inter#61 AC2 (issuecomment-7574632294)). The frozen original is at [`wisdoms/transcription-ledger/sources/code-review-best-practices.md`](../wisdoms/transcription-ledger/sources/code-review-best-practices.md). Edit the skills, not this file.

Its content now lives in: [skills/code-review.md](../skills/code-review.md), [skills/gograph.md](../skills/gograph.md), [skills/go-testing.md](../skills/go-testing.md), [skills/lean-proof-hygiene.md](../skills/lean-proof-hygiene.md), [skills/issue-authoring.md](../skills/issue-authoring.md).

## 1. What HQ code review must achieve

→ Now in: [skills/code-review.md#what-a-review-must-achieve](../skills/code-review.md#what-a-review-must-achieve); [wisdoms/_federation.md#w-spec-before-code](../wisdoms/_federation.md#w-spec-before-code).

## 2. What HQ code review must NOT be

→ Now in: [skills/code-review.md#what-a-review-must-not-be](../skills/code-review.md#what-a-review-must-not-be); [wisdoms/_federation.md#w-silence-not-assent](../wisdoms/_federation.md#w-silence-not-assent); [wisdoms/_federation.md#w-settled-stays-settled](../wisdoms/_federation.md#w-settled-stays-settled); [wisdoms/_federation.md#w-verify-before-summarize](../wisdoms/_federation.md#w-verify-before-summarize).

## 3. Workflow — pre-review → Gate 1 → Gate 2 → sign-off

→ Now in: [skills/code-review.md#workflow-pre-review--gate-1--gate-2--sign-off](../skills/code-review.md#workflow-pre-review--gate-1--gate-2--sign-off).

### 3.1 Pre-review (before reading any diff)

→ Now in: [skills/code-review.md#pre-review-before-reading-any-diff](../skills/code-review.md#pre-review-before-reading-any-diff); `gate:pr-merge-completeness` (CLAUDE.md hard gate); [skills/gograph.md#commands](../skills/gograph.md#commands).

### 3.2 Gate 1 — Spec-Compliance Review

→ Now in: [skills/code-review.md#gate-1--spec-compliance](../skills/code-review.md#gate-1--spec-compliance); [wisdoms/_federation.md#w-spec-before-code](../wisdoms/_federation.md#w-spec-before-code).

### 3.3 Gate 2 — Code-Quality Review

→ Now in: [skills/code-review.md#gate-2--code-quality](../skills/code-review.md#gate-2--code-quality).

### 3.4 Sign-off conventions

→ Now in: [skills/code-review.md#sign-off-conventions](../skills/code-review.md#sign-off-conventions); [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably).

## 4. Gate 1 checklist — Spec-Compliance

→ Now in: [skills/code-review.md#gate-1-checklist--spec-compliance](../skills/code-review.md#gate-1-checklist--spec-compliance).

## 5. Gate 2 checklist — Code-Quality

→ Now in: [skills/code-review.md#gate-2-checklist--code-quality](../skills/code-review.md#gate-2-checklist--code-quality); [wisdoms/_federation.md#w-test-can-fail](../wisdoms/_federation.md#w-test-can-fail); [wisdoms/_federation.md#w-tests-ship-with-code](../wisdoms/_federation.md#w-tests-ship-with-code); `gate:pr-merge-completeness` (CLAUDE.md hard gate).

## 6. Sub-agent patterns

→ Now in: [skills/code-review.md#dispatch-policy](../skills/code-review.md#dispatch-policy).

### 6.1 Spec-compliance reviewer (Gate 1)

→ Now in: [skills/code-review.md#sub-agent-prompt--gate-1-spec-compliance-reviewer](../skills/code-review.md#sub-agent-prompt--gate-1-spec-compliance-reviewer).

### 6.2 Code-quality reviewer (Gate 2)

→ Now in: [skills/code-review.md#sub-agent-prompt--gate-2-code-quality-reviewer](../skills/code-review.md#sub-agent-prompt--gate-2-code-quality-reviewer).

## 7. Tool stack

→ Now in: [skills/code-review.md#supporting-tools](../skills/code-review.md#supporting-tools).

### 7.1 gograph (Go repository context indexer)

→ Now in: [skills/gograph.md#commands](../skills/gograph.md#commands); [skills/gograph.md#what-it-gives-the-reviewer](../skills/gograph.md#what-it-gives-the-reviewer); [skills/gograph.md#limitations](../skills/gograph.md#limitations); [wisdoms/_federation.md#w-verify-before-summarize](../wisdoms/_federation.md#w-verify-before-summarize).

### 7.2 testo (Ozon Tech testing framework for Go)

→ Now in: [skills/go-testing.md#testo-ozon-tech-testing-framework](../skills/go-testing.md#testo-ozon-tech-testing-framework).

### 7.3 Other tooling (project-specific)

→ Now in: [skills/code-review.md#supporting-tools](../skills/code-review.md#supporting-tools); [skills/go-testing.md#default-stack](../skills/go-testing.md#default-stack); [skills/lean-proof-hygiene.md#verification](../skills/lean-proof-hygiene.md#verification).

## 8. Effective tests in filed issues

→ Now in: [skills/issue-authoring.md#include-the-test-that-would-prove-the-fix](../skills/issue-authoring.md#include-the-test-that-would-prove-the-fix); [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably).

## 9. Anti-patterns to refuse

→ Now in: [skills/code-review.md#anti-patterns-to-refuse](../skills/code-review.md#anti-patterns-to-refuse); [wisdoms/_federation.md#w-silence-not-assent](../wisdoms/_federation.md#w-silence-not-assent); `gate:pr-merge-completeness` (CLAUDE.md hard gate); [wisdoms/_federation.md#w-spec-before-code](../wisdoms/_federation.md#w-spec-before-code); [wisdoms/_federation.md#w-settled-stays-settled](../wisdoms/_federation.md#w-settled-stays-settled); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose).

## 10. Sign-off provenance

→ Now in: [skills/code-review.md#sign-off-provenance](../skills/code-review.md#sign-off-provenance); [wisdoms/_federation.md#w-provenance](../wisdoms/_federation.md#w-provenance).

## 11. Federation-workflow guidance

→ Now in: [skills/code-review.md#per-pr-kind-guidance](../skills/code-review.md#per-pr-kind-guidance); [skills/code-review.md#dispatch-policy](../skills/code-review.md#dispatch-policy); EXCLUDED: memory pointer (E2).

## 12. Cross-reference index

→ Now in: `gate:pr-merge-completeness` (CLAUDE.md hard gate); EXCLUDED: feedback-memory corpus out of scope for this PR (inter is public); [skills/gograph.md#commands](../skills/gograph.md#commands); [skills/go-testing.md#testo-ozon-tech-testing-framework](../skills/go-testing.md#testo-ozon-tech-testing-framework).
