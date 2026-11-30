# Spike: contextus seed corpus

**Question:** can claims extracted from published papers be graded reliably by independent graders, and loaded onto the Wyrd hypergraph with signed relations, so that conflicting findings ("frustration") become visible?

**Tracking:** inter#224 (spike), inter#326 (design ledger). **Channel:** `spike-seed-corpus-s4`. **Relation vocabulary:** `ontology/relation-vocabulary/` (inter#318).

## Roles (round 1.2a onward)

- **Director:** contextus-impl.
- **Runner:** a fresh contextus-spike instance, which accepts before any run go.
- **Architect review:** qbp-architecture checks each implementation and its outputs against the frozen plan, and builds and runs nothing for the pilots.
- **Method review:** cartan.
- **Box safety and token lines:** deming. The beekeeper signs every token line over the 500k standing threshold.

## Rounds

| Round | What it asked | Records | Status |
|---|---|---|---|
| [r1](r1/) | First extraction and grading pass over the seed corpus | [prereg/](r1/prereg/), [report](r1/report.md) | closed |
| [r1.1](r1.1/) | Re-grading with signed v1 relation definitions, verifier, L1–L5 levels | [prereg/](r1.1/prereg/) (frozen per `…-FREEZE-RECORD.md`), [report](r1.1/report.md) | closed |
| r1.2a | Three pilots: grading calibration (10 papers), Wyrd loading (10 papers), physics vocabulary slice | pre-reg on branch `contextus-impl/seed-corpus-r1.2a-prereg` at `r1.2a/prereg/`; spike outputs on the spike branch | in progress; the slice has run (vocabulary v3.1 signed) |
| r1.2b | Full round, sized from 1.2a's measurements | not started | draft-only until 1.2a's report clears |

r1.2a's pre-reg and results move onto main when the round's records are final. Its spike code and data stay on the spike branch.
