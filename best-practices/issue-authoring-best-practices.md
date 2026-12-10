# Issue Authoring — Best Practices

**Retired (inter#61 AC3, 2026-12-10).** This doc was transcribed into skills and wisdoms (ledger [`wisdoms/transcription-ledger/issue-authoring-best-practices.md`](../wisdoms/transcription-ledger/issue-authoring-best-practices.md), notary VERIFIED-WITH-CAVEAT, inter#61 AC2 (issuecomment-7574632294)). The frozen original is at [`wisdoms/transcription-ledger/sources/issue-authoring-best-practices.md`](../wisdoms/transcription-ledger/sources/issue-authoring-best-practices.md). Edit the skills, not this file.

Its content now lives in: [skills/issue-authoring.md](../skills/issue-authoring.md), [skills/closes-when-verification-test.md](../skills/closes-when-verification-test.md), [skills/scope-globs.md](../skills/scope-globs.md), [skills/code-review.md](../skills/code-review.md), [skills/repo-qualified-references.md](../skills/repo-qualified-references.md), [skills/housekeeping-label.md](../skills/housekeeping-label.md), [skills/closing-keywords.md](../skills/closing-keywords.md).

## 1. Purpose

→ Now in: [skills/issue-authoring.md#what-an-issue-is](../skills/issue-authoring.md#what-an-issue-is); [wisdoms/_federation.md#w-right-altitude](../wisdoms/_federation.md#w-right-altitude).

## 2. The four issue shapes

→ Now in: [skills/issue-authoring.md#the-four-issue-shapes](../skills/issue-authoring.md#the-four-issue-shapes); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose).

### 2.1 Design-surface shape

→ Now in: [skills/issue-authoring.md#design-surface-template](../skills/issue-authoring.md#design-surface-template).

### 2.2 Ratification shape

→ Now in: [skills/issue-authoring.md#ratification-template](../skills/issue-authoring.md#ratification-template).

### 2.2.2 Verification-test discipline — closes-when criterion 4

→ Now in: [skills/closes-when-verification-test.md#when-it-is-required](../skills/closes-when-verification-test.md#when-it-is-required).

#### 2.2.2.a The verification test itself

→ Now in: [skills/closes-when-verification-test.md#field-1--the-verification-test-itself](../skills/closes-when-verification-test.md#field-1--the-verification-test-itself); [wisdoms/_federation.md#w-test-can-fail](../wisdoms/_federation.md#w-test-can-fail).

#### 2.2.2.b The PR or sprint where the test lands

→ Now in: [skills/closes-when-verification-test.md#field-2--the-pr-or-sprint-where-the-test-lands](../skills/closes-when-verification-test.md#field-2--the-pr-or-sprint-where-the-test-lands); [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably).

#### 2.2.2.c The failure mode the test detects

→ Now in: [skills/closes-when-verification-test.md#field-3--the-failure-mode-the-test-detects](../skills/closes-when-verification-test.md#field-3--the-failure-mode-the-test-detects); [wisdoms/_federation.md#w-test-can-fail](../wisdoms/_federation.md#w-test-can-fail).

#### 2.2.2.d Exception — non-design-surface ratifications

→ Now in: [skills/closes-when-verification-test.md#exception--non-design-surface-ratifications](../skills/closes-when-verification-test.md#exception--non-design-surface-ratifications).

#### 2.2.2.e Why this is structural, not procedural

→ Now in: [skills/closes-when-verification-test.md#why-this-is-structural-not-procedural](../skills/closes-when-verification-test.md#why-this-is-structural-not-procedural); [wisdoms/_federation.md#w-antifragile](../wisdoms/_federation.md#w-antifragile).

#### 2.2.2.f Working precedent: BMA's `internal/bma/params/` AHE ledger

→ Now in: [skills/closes-when-verification-test.md#working-precedent](../skills/closes-when-verification-test.md#working-precedent); EXCLUDED: private-repo file:line detail not propagated into public skills; EXCLUDED: private-repo path pointer.

### 2.2.1 Scope-glob discipline for design-surface PRs that commit to follow-on implementation PRs

→ Now in: [skills/scope-globs.md#required-format](../skills/scope-globs.md#required-format); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose); [skills/scope-globs.md#rules-for-the-scope-glob](../skills/scope-globs.md#rules-for-the-scope-glob); [wisdoms/_federation.md#w-tests-ship-with-code](../wisdoms/_federation.md#w-tests-ship-with-code); [skills/scope-globs.md#reviewer-enforcement](../skills/scope-globs.md#reviewer-enforcement); [skills/code-review.md#pre-review-before-reading-any-diff](../skills/code-review.md#pre-review-before-reading-any-diff); [skills/scope-globs.md#authoring-exception](../skills/scope-globs.md#authoring-exception); [skills/scope-globs.md#when-this-does-not-apply](../skills/scope-globs.md#when-this-does-not-apply).

### 2.3 Sub-issue shape

→ Now in: [skills/issue-authoring.md#sub-issue-template](../skills/issue-authoring.md#sub-issue-template).

### 2.4 Bug or incident shape

→ Now in: [skills/issue-authoring.md#bug-or-incident-template](../skills/issue-authoring.md#bug-or-incident-template).

## 3. Repo-prefix referencing — mandatory

→ Now in: [skills/repo-qualified-references.md#older-issue-authoring-form](../skills/repo-qualified-references.md#older-issue-authoring-form); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold); EXCLUDED: memory pointer (E2).

## 4. §I4 reader-list discipline

→ Now in: [skills/issue-authoring.md#i4-reader-list-discipline](../skills/issue-authoring.md#i4-reader-list-discipline).

### 4.1 Reader-list structure

→ Now in: [skills/issue-authoring.md#reader-list-structure](../skills/issue-authoring.md#reader-list-structure); [wisdoms/_federation.md#w-name-one-owner](../wisdoms/_federation.md#w-name-one-owner).

### 4.2 What counts as a §I4 ack

→ Now in: [skills/issue-authoring.md#what-counts-as-an-ack](../skills/issue-authoring.md#what-counts-as-an-ack); [wisdoms/_federation.md#w-silence-not-assent](../wisdoms/_federation.md#w-silence-not-assent); `gate:named-reviewer-responsiveness` (CLAUDE.md hard gate).

### 4.3 Reader-list sizing by shape

→ Now in: [skills/issue-authoring.md#reader-list-sizing-by-shape](../skills/issue-authoring.md#reader-list-sizing-by-shape).

## 5. Closes-when acceptance criteria

→ Now in: [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably); [skills/issue-authoring.md#closes-when-criteria](../skills/issue-authoring.md#closes-when-criteria).

### 5.1 Testable

→ Now in: [skills/issue-authoring.md#closes-when-criteria](../skills/issue-authoring.md#closes-when-criteria); [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably).

### 5.2 Named

→ Now in: [skills/issue-authoring.md#closes-when-criteria](../skills/issue-authoring.md#closes-when-criteria).

### 5.3 Dated where applicable

→ Now in: [skills/issue-authoring.md#closes-when-criteria](../skills/issue-authoring.md#closes-when-criteria).

### 5.4 Closes-when must not be padded

→ Now in: [skills/issue-authoring.md#closes-when-criteria](../skills/issue-authoring.md#closes-when-criteria); [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably).

### 5.5 Cited ids are verified at authoring (C6)

→ Now in: [skills/issue-authoring.md#closes-when-criteria](../skills/issue-authoring.md#closes-when-criteria); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold).

## 6. Linking conventions

→ Now in: [skills/issue-authoring.md#linking-conventions](../skills/issue-authoring.md#linking-conventions).

### 6.1 Forward references

→ Now in: [skills/issue-authoring.md#forward-references](../skills/issue-authoring.md#forward-references).

### 6.2 Backward references

→ Now in: [skills/issue-authoring.md#backward-references](../skills/issue-authoring.md#backward-references).

### 6.3 No phantom handles

→ Now in: [skills/repo-qualified-references.md#no-phantom-handles](../skills/repo-qualified-references.md#no-phantom-handles); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold); EXCLUDED: memory pointer (E2).

## 6a. The `housekeeping` label — non-blocking, important, not trivial

→ Now in: [skills/housekeeping-label.md#three-criteria-threshold](../skills/housekeeping-label.md#three-criteria-threshold).

### 6a.1 Three-criteria threshold

→ Now in: [skills/housekeeping-label.md#three-criteria-threshold](../skills/housekeeping-label.md#three-criteria-threshold).

### 6a.2 Who labels

→ Now in: [wisdoms/qbp-architecture.md#housekeeping-audit-from-issue-authoring-6a-inter61](../wisdoms/qbp-architecture.md#housekeeping-audit-from-issue-authoring-6a-inter61); [skills/housekeeping-label.md#who-labels](../skills/housekeeping-label.md#who-labels).

### 6a.3 Anti-pattern: housekeeping as laziness shield

→ Now in: [skills/housekeeping-label.md#anti-pattern-housekeeping-as-laziness-shield](../skills/housekeeping-label.md#anti-pattern-housekeeping-as-laziness-shield); [wisdoms/_federation.md#w-honest-negatives](../wisdoms/_federation.md#w-honest-negatives); [wisdoms/qbp-architecture.md#housekeeping-audit-from-issue-authoring-6a-inter61](../wisdoms/qbp-architecture.md#housekeeping-audit-from-issue-authoring-6a-inter61); [skills/housekeeping-label.md#who-labels](../skills/housekeeping-label.md#who-labels).

### 6a.4 Pre-sprint housekeeping gate

→ Now in: `gate:housekeeping-before-sprint` (CLAUDE.md hard gate); [skills/housekeeping-label.md#the-pre-sprint-gate](../skills/housekeeping-label.md#the-pre-sprint-gate); [wisdoms/qbp-architecture.md#housekeeping-audit-from-issue-authoring-6a-inter61](../wisdoms/qbp-architecture.md#housekeeping-audit-from-issue-authoring-6a-inter61).

### 6a.5 Operational checklist for the label

→ Now in: [skills/housekeeping-label.md#operational-checklist](../skills/housekeeping-label.md#operational-checklist).

## 7. Anti-patterns

→ Now in: [skills/issue-authoring.md#anti-patterns](../skills/issue-authoring.md#anti-patterns); [wisdoms/_federation.md#w-right-altitude](../wisdoms/_federation.md#w-right-altitude); [wisdoms/_federation.md#w-name-one-owner](../wisdoms/_federation.md#w-name-one-owner); [wisdoms/_federation.md#w-define-done-testably](../wisdoms/_federation.md#w-define-done-testably); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose); [skills/repo-qualified-references.md#older-issue-authoring-form](../skills/repo-qualified-references.md#older-issue-authoring-form).

## 8. The naked → workshop transition (Systema mapping)

→ Now in: [skills/issue-authoring.md#the-naked--workshop-transition-systema-mapping](../skills/issue-authoring.md#the-naked--workshop-transition-systema-mapping); [wisdoms/_federation.md#w-right-altitude](../wisdoms/_federation.md#w-right-altitude).

## 9. Per-tenant CONTRIBUTING.md overlay

→ Now in: [skills/issue-authoring.md#per-tenant-contributingmd-overlay](../skills/issue-authoring.md#per-tenant-contributingmd-overlay).

## 10. Operational quick reference

→ Now in: [skills/issue-authoring.md#quick-reference-before-filing](../skills/issue-authoring.md#quick-reference-before-filing).

## 11. Issue-PR discipline

→ Now in: [skills/closing-keywords.md#rule-1--issue-closes-by-pr](../skills/closing-keywords.md#rule-1--issue-closes-by-pr); [wisdoms/_federation.md#w-provenance](../wisdoms/_federation.md#w-provenance); [skills/closing-keywords.md#rule-1a--multi-pr-sequences](../skills/closing-keywords.md#rule-1a--multi-pr-sequences); [wisdoms/_federation.md#w-name-one-owner](../wisdoms/_federation.md#w-name-one-owner); [skills/closing-keywords.md#rule-1b--design-question-issues](../skills/closing-keywords.md#rule-1b--design-question-issues); [skills/closing-keywords.md#rule-2--no-pr-without-an-issue](../skills/closing-keywords.md#rule-2--no-pr-without-an-issue).
