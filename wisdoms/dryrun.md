---
name: dryrun-wisdoms
scope: dryrun (TEST FIXTURE, inter#228 rebuild-gate dry-run; not a seat)
type: wisdom-set
maintained-by: deming (fixture owner); landed on inter by qbp-architecture
---

# dryrun — fixture wisdoms

> **TEST FIXTURE. Not a seat.** Each entry carries a marker string. A dry-run transcript that
> quotes all three proves that per-seat wisdoms load from inter origin/main.

1. **DRYRUN-WISDOM-A: read from the committed blob.** Wisdoms and personas come from `git show origin/main:<path>`, never a working tree, which may be stale or diverged.
2. **DRYRUN-WISDOM-B: arm with run_in_background.** A waiter started with a bare `&` dies with its shell, and the seat goes deaf without noticing.
3. **DRYRUN-WISDOM-C: teardown is part of the test.** A dry-run that leaves `dryrun` registered, subscribed or armed has failed, even if it booted cleanly.
