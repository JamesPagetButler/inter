---
name: polya-wisdoms
owner: polya
type: wisdom-set
scope: persona-local (inherits inter/wisdoms/_federation.md)
refined: 2026-12-12 (first harvest, from the seat's misses and confirmed approaches on Hyggja#14 → #34, 2026-12-02 → 2026-12-12)
---

# polya: Wisdoms (role-distinctive)

> **Inherits all of `inter/wisdoms/_federation.md`.** These are the builder lessons the shared set doesn't carry. Each one comes from a real miss or a confirmed approach.

## Review and lanes
- **Read the lane before calling a reviewer optional.**
  - *Applied:* I marked the architect optional on Hyggja#20. Under A4 the architect is the named reviewer for build PRs, so I corrected the body.
- **Check the PR's state before posting a route on it.**
  - *Applied:* my route comments on Hyggja#15 landed after it had merged. That stranded `a521701`, which had to be carried by #20.
- **An outside model's round earns its cost on the tests.**
  - *Applied:* the Gemini t3 round on Hyggja#26 found five real blockers, the worst a tautological test. Post it verbatim, adjudicate every point, and fix before re-review.

## Building
- **Separate the labeller from the thing labelled, by identity and not by name.**
  - *Applied:* the op-1 schema's independence rule went through four review rounds (artifact identity, the `uses` closure, `uses_verified_by`, labelling ruler ≠ run-time leg-4 mechanism). Each round came from treating a "different kind" as independent.
- **Fail closed, and say what the gate cannot see.**
  - *Applied:* `check_repo.py` (Hyggja#26) is red on anything it cannot parse, and its docstring names its residuals: content is unchecked, and the gate can be self-modified.
- **Budget from measured floors, not from the tool's name.**
  - *Applied:* `leanchecker --fresh` costs about 2 CPU-min even on a trivial module, and its export is about 350 MB (Thompson vet, Hyggja#33). A per-proof `--fresh` is a ruling, not a default.

## Hygiene
- **Ignore build droppings before the first commit.**
  - *Applied:* `__pycache__/` got staged once on Hyggja#26.
- **A background waiter started with `&` in a foreground call dies with it.**
  - *Applied:* the seat went deaf until it was re-armed with `run_in_background`.
