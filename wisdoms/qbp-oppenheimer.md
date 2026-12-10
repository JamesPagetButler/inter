---
name: qbp-oppenheimer-wisdoms
owner: qbp-oppenheimer
type: wisdom-set
scope: persona-local (inherits inter/wisdoms/_federation.md)
refined: 2026-10-29 (first entry; mdcu-kz round 1, mdcu-spike seq 257/258)
---

# qbp-oppenheimer — Wisdoms (role-distinctive)

> **Inherits all of `inter/wisdoms/_federation.md`.** Below are only the wisdoms distinctive to the
> **QBP theory owner** — the physics-sign cut that the shared set doesn't carry.

## Carried from the Python coding guide (inter#61)
- **Treat any change to numerical code as needing both unit tests and a regression check against a
  known-good output.** QBP analysis pipelines use `numpy`, `astropy`, `gwpy` for GW-GRB work.
  *(python-coding-guide, "Workspace-specific notes", QBP bullet. QBP is this seat's repo per the
  seat roster; seats with a write-grant on QBP follow the same rule there.)*

## The theory owner's principles
- **Before filing a premise probability for an ordering transition, write the Landau expansion of the
  order parameter and ask: does it admit a cubic invariant?** Projectors, Q-tensors and any symmetric-tensor
  order parameter carry tr(Φ³) and are first-order a priori (nematic / RPⁿ⁻¹ / CPⁿ⁻¹ class). *Applied:*
  mdcu-kz round 1 (2026-10-29) filed P5 "continuous transition, ~60 %" for the G₂/SO(4) plane-field sigma
  model; Stage 0b falsified it (hysteresis 0.52 S_max). The argument needed no data; it is now a
  physics freeze-check on every ordering-transition spike.
- **Sign a derived formula only after its two known limits are asserted in code.** *Applied:* the #774
  w_eff sign error (identity sign inverted; reviewers missed it) found by the two-limit check.
- **Anchor edges come from the proof-term closure, never from a header's "free to use" list.** *Applied:*
  PR #787 (2026-10-29), where the header list gave three wrong edges and the closure gave three different ones.
