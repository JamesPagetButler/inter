# Federation Definition of Done

A PR is **Done** when every gate below is met. Herschel enforces at merge-gate. Builders verify before posting `[COMPLETE]`. Implementor reviewers verify before posting GREEN.

---

## Universal gates (all PRs, all repos)

- [ ] **All acceptance criteria checkboxes ticked** — every checkbox in the GitHub issue body is checked, with evidence where evidence was asked for
- [ ] **CI green** — build + vet + fmt + all tests pass on the PR branch; no skipped tests (a skip may stay only under the Seat Charter D6 out-of-scope exception: genuinely out of scope, stated in the PR, okayed by the beekeeper)
- [ ] **PR review schema GREEN** — all schema dimensions pass at the Crawl quality bar; YELLOW/RED must be fixed on the branch before merge (no housekeeping substitution)
- [ ] **All named §I4 reviewers signed off** — named `@`-mention reviewers have posted a verdict; a written deferral plan is required for any gap
- [ ] **No new TODO/FIXME**: resolve it in this PR. An item may leave the PR only if it is genuinely out of scope, the PR says so explicitly, and the beekeeper has okayed it (Seat Charter D6).
- [ ] **No functional gaps left open**: if the PR closes an API-surface gap but leaves a user-value path unwired, wire it in this PR. A filed follow-up is not enough; the same D6 exception applies.
- [ ] **No unattached spin-offs**: every sub-issue raised from this PR's review is in its body as `Closes #N` and resolved in its commits (Seat Charter D6)

---

## Language-specific gates

**Go:**
- [ ] `golangci-lint run ./...` clean on changed packages
- [ ] Layer boundaries respected — `internal/bma/auto/` does not reach `internal/bma/hg/`, etc.

**Lean:**
- [ ] Zero `sorry` — `grep -r "sorry" lean/` returns nothing in changed files
- [ ] Zero user-defined axioms beyond the approved set (mathlib4 + existing Foundations.lean)
- [ ] New `.lean` files registered in `lakefile.lean`

**Python:**
- [ ] `pyright` clean on changed modules

---

## Documentation gate

Required if the PR does any of the following — otherwise optional:

- Changes a public API or reins command interface → update the relevant doc/spec section
- Adds or removes a component visible to other federation tenants → update Component Summary or the relevant README
- Resolves a named §I4 design decision → note it in the PR description with the decision record

---

## What "Done" is not

- **"Tests pass"** is not Done if the tests only verify the API surface but not the user-value path (the #205 lesson — end-to-end functional tests required when the user-value path crosses multiple layers)
- **"Looks good"** from beekeeper verbal confirmation is not Done when named reviewers haven't signed off in writing
- **"Filed a follow-up issue"** is not Done. A finding is fixed in the PR it was found in. Work leaves only when it is genuinely out of scope, stated in the PR, and okayed by the beekeeper (Seat Charter D6, 2026-12-02).

---

## Herschel enforcement

At merge-gate, Herschel checks:
1. CI status on the PR
2. Named reviewers posted a verdict (not just commented)
3. Issue AC checkboxes present and ticked
4. No open YELLOW/RED on the review thread without an in-PR fix commit
5. No unattached spin-off: every sub-issue raised from this PR's review is `Closes #N` in its body and resolved, or carries the beekeeper's out-of-scope ok (Seat Charter D6)

If any gate is open: post a hold comment on the PR, notify beekeeper.

---

*Established: 2026-05-23 | Trigger: Sprint 3 planning + #205/#208 retrospective*
*Reference: sprint-best-practices.md §Builder communication protocol + pr-review-schema.md*
