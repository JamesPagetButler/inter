# Architecture Diagrams — Best Practices

**Retired (inter#61 AC3, 2026-12-10).** This doc was transcribed into skills and wisdoms (ledger [`wisdoms/transcription-ledger/architecture-diagrams-best-practices.md`](../wisdoms/transcription-ledger/architecture-diagrams-best-practices.md), notary VERIFIED-WITH-CAVEAT, inter#61 AC2 (issuecomment-7574632294)). The frozen original is at [`wisdoms/transcription-ledger/sources/architecture-diagrams-best-practices.md`](../wisdoms/transcription-ledger/sources/architecture-diagrams-best-practices.md). Edit the skills, not this file.

Its content now lives in: [skills/architecture-diagrams.md](../skills/architecture-diagrams.md).

## 1. Purpose

→ Now in: [skills/architecture-diagrams.md#the-visualization-tier-model](../skills/architecture-diagrams.md#the-visualization-tier-model); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose); [skills/architecture-diagrams.md#no-god-diagrams](../skills/architecture-diagrams.md#no-god-diagrams).

## 2. The Visualization Tier Model

→ Now in: [skills/architecture-diagrams.md#the-visualization-tier-model](../skills/architecture-diagrams.md#the-visualization-tier-model).

### 2.1 Tier 0 — Unicode ASCII in markdown

→ Now in: [skills/architecture-diagrams.md#tier-0--unicode-ascii-in-markdown](../skills/architecture-diagrams.md#tier-0--unicode-ascii-in-markdown).

### 2.2 Tier 1 — Mermaid in markdown (DEFAULT)

→ Now in: [skills/architecture-diagrams.md#tier-1--mermaid-in-markdown-default](../skills/architecture-diagrams.md#tier-1--mermaid-in-markdown-default).

### 2.3 Tier 2 — goadesign/model (Structurizr DSL in Go)

→ Now in: [skills/architecture-diagrams.md#tier-2--goadesignmodel-structurizr-dsl-in-go](../skills/architecture-diagrams.md#tier-2--goadesignmodel-structurizr-dsl-in-go).

### 2.4 Tier 3 — Claude Design / Figma / external tooling

→ Now in: [skills/architecture-diagrams.md#tier-3--claude-design--figma--external-tooling](../skills/architecture-diagrams.md#tier-3--claude-design--figma--external-tooling).

## 3. The C4 Model — Adopted

→ Now in: [skills/architecture-diagrams.md#the-c4-model-adopted](../skills/architecture-diagrams.md#the-c4-model-adopted).

### 3.1 The four C4 levels

→ Now in: [skills/architecture-diagrams.md#the-c4-model-adopted](../skills/architecture-diagrams.md#the-c4-model-adopted).

### 3.2 Example — L1 System Context for the federation

→ Now in: [skills/architecture-diagrams.md#l1-system-context--federation-at-crawl](../skills/architecture-diagrams.md#l1-system-context--federation-at-crawl).

### 3.3 Example — L2 Container for BMA process at Walk

→ Now in: [skills/architecture-diagrams.md#l2-container--bma-process-at-walk](../skills/architecture-diagrams.md#l2-container--bma-process-at-walk).

## 4. Diagrams-as-Code Discipline

→ Now in: [skills/architecture-diagrams.md#diagrams-as-code](../skills/architecture-diagrams.md#diagrams-as-code).

### 4.1 Why DaC

→ Now in: [skills/architecture-diagrams.md#diagrams-as-code](../skills/architecture-diagrams.md#diagrams-as-code).

### 4.2 The rule

→ Now in: [skills/architecture-diagrams.md#diagrams-as-code](../skills/architecture-diagrams.md#diagrams-as-code).

### 4.3 PR-review conventions

→ Now in: [skills/architecture-diagrams.md#diagrams-in-pr-review](../skills/architecture-diagrams.md#diagrams-in-pr-review).

## 5. Notation Conventions

→ Now in: [skills/architecture-diagrams.md#notation-conventions-all-tiers](../skills/architecture-diagrams.md#notation-conventions-all-tiers).

### 5.1 Arrows

→ Now in: [skills/architecture-diagrams.md#arrows](../skills/architecture-diagrams.md#arrows).

### 5.2 Legends

→ Now in: [skills/architecture-diagrams.md#legends](../skills/architecture-diagrams.md#legends).

### 5.3 System boundaries

→ Now in: [skills/architecture-diagrams.md#system-boundaries](../skills/architecture-diagrams.md#system-boundaries); [wisdoms/_federation.md#w-separation-of-concerns](../wisdoms/_federation.md#w-separation-of-concerns).

### 5.4 Phase markers

→ Now in: [skills/architecture-diagrams.md#phase-markers](../skills/architecture-diagrams.md#phase-markers).

## 6. Clarity Principles

→ Now in: [skills/architecture-diagrams.md#clarity-principles](../skills/architecture-diagrams.md#clarity-principles).

### 6.1 One purpose per diagram

→ Now in: [skills/architecture-diagrams.md#one-purpose-per-diagram](../skills/architecture-diagrams.md#one-purpose-per-diagram); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose).

### 6.2 Audience-appropriate altitude

→ Now in: [skills/architecture-diagrams.md#audience-appropriate-altitude](../skills/architecture-diagrams.md#audience-appropriate-altitude); [wisdoms/_federation.md#w-right-altitude](../wisdoms/_federation.md#w-right-altitude).

### 6.3 Element budget

→ Now in: [skills/architecture-diagrams.md#element-budget](../skills/architecture-diagrams.md#element-budget).

### 6.4 No God Diagrams

→ Now in: [skills/architecture-diagrams.md#no-god-diagrams](../skills/architecture-diagrams.md#no-god-diagrams); [wisdoms/_federation.md#w-one-purpose](../wisdoms/_federation.md#w-one-purpose).

## 7. Diagram Type Selection

→ Now in: [skills/architecture-diagrams.md#diagram-type-selection](../skills/architecture-diagrams.md#diagram-type-selection).

## 8. Worked Examples

→ Now in: [skills/architecture-diagrams.md#worked-examples](../skills/architecture-diagrams.md#worked-examples).

### 8.1 L1 System Context — federation at Crawl

→ Now in: [skills/architecture-diagrams.md#l1-system-context--federation-at-crawl](../skills/architecture-diagrams.md#l1-system-context--federation-at-crawl).

### 8.2 L3 Component — BMA cognitive cycle (sequence)

→ Now in: [skills/architecture-diagrams.md#l3-component--bma-cognitive-cycle-sequence](../skills/architecture-diagrams.md#l3-component--bma-cognitive-cycle-sequence).

### 8.3 State diagram — BMA Autonomic state machine

→ Now in: [skills/architecture-diagrams.md#state-diagram--bma-autonomic-state-machine](../skills/architecture-diagrams.md#state-diagram--bma-autonomic-state-machine).

### 8.4 Dependency graph — Walk-phase cross-project gates

→ Now in: [skills/architecture-diagrams.md#dependency-graph--walk-phase-cross-project-gates](../skills/architecture-diagrams.md#dependency-graph--walk-phase-cross-project-gates).

## 9. Anti-Patterns

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns).

### 9.1 The God Diagram

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns).

### 9.2 The bidirectional-arrow handwave

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns).

### 9.3 The unlabeled-edge mystery

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns).

### 9.4 The orphan diagram

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns); [wisdoms/_federation.md#w-references-resolve-cold](../wisdoms/_federation.md#w-references-resolve-cold).

### 9.5 The drift diagram

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns); [wisdoms/_federation.md#w-misleading-worse-than-missing](../wisdoms/_federation.md#w-misleading-worse-than-missing).

### 9.6 The screenshot

→ Now in: [skills/architecture-diagrams.md#anti-patterns](../skills/architecture-diagrams.md#anti-patterns).

## 10. Implementation Influence

→ Now in: [skills/architecture-diagrams.md#implementation-influence](../skills/architecture-diagrams.md#implementation-influence); [wisdoms/_federation.md#w-separation-of-concerns](../wisdoms/_federation.md#w-separation-of-concerns).

## 11. Workspace Diagram Inventory

→ Now in: [skills/architecture-diagrams.md#legacy-diagrams-re-render-on-next-touch](../skills/architecture-diagrams.md#legacy-diagrams-re-render-on-next-touch); RETIRED: point-in-time inventory; re-render on next touch per the skill's rule.

## 12. Tooling Setup

→ Now in: [skills/architecture-diagrams.md#tooling-setup](../skills/architecture-diagrams.md#tooling-setup).

### 12.1 Local rendering

→ Now in: [skills/architecture-diagrams.md#local-rendering-tier-1](../skills/architecture-diagrams.md#local-rendering-tier-1).

### 12.2 Tier 2 (goadesign/model)

→ Now in: [skills/architecture-diagrams.md#tier-2-goadesignmodel](../skills/architecture-diagrams.md#tier-2-goadesignmodel).

### 12.3 Tier 3 (Claude Design)

→ Now in: [skills/architecture-diagrams.md#tier-3-claude-design](../skills/architecture-diagrams.md#tier-3-claude-design).

## 13. Cross-Reference Index

→ Now in: [skills/architecture-diagrams.md#related-documents](../skills/architecture-diagrams.md#related-documents).
