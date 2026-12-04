# contextus-seed-corpus round 1.1: amendment 5a (clarification of E3's call-count condition)

**Amends:** amendment 5 revision 3 (`97a33908…573ff`, inter `4171a64`). Nothing is edited.

**Disclosure.** This clarification is made **after the κ re-probe data**. It is the **beekeeper's ruling** (2026-11-28, in the director's session: "Accept, signed clarification"), chosen over two alternatives offered with it: re-running the re-probe, or scoring κ on the 4 clean runs. It is a rule reading after the data, so it needs deming's and cartan's signatures and is disclosed here.

## F1. What happened
- κ re-probe (E3): 5 v2 runs on W7168273025. Raw outputs at inter `2b2e420` (`s5_r1.1_probe3_kappa/`). **Fleiss' κ = 1.0**, 20/20 unanimous.
- **Run 4 made 3 API calls (140,979 four-field).** The other four made 2 (80,539–81,150). E3 as written says "a 3-call run voids the re-probe".
- **Cause, from the transcript:** run 4 issued all three planned reads together in call 1, exactly per the read plan. Call 2 wrote its answer as text, and call 3 made the hand-back. That is a return-protocol split, not the read cap.

## F2. Clarification
- E3's ≤ 2-call condition was there to show that the read plan removes the read-cap continuation read (E1). **For E3, a run satisfies it if every read is issued in its first call, as planned, and no continuation read follows.** All 5 re-probe runs satisfy that.
- **The re-probe stands: κ = 1.0 on all 5 runs.** By §8b, single runs stand for the verifier under dispatch v2.
- **Run 4's tokens count in full** against the Opus line (the ledger reads actuals).

## F3. What does not change
- **Paper runs keep the 110k per-run stop (E5).** A paper run over 110k, whatever the cause (a read-cap continuation or a return-protocol split), is aborted and reported as **budget-incomplete** by name. This clarification applies to E3 only.
- **The return-protocol split rate, recorded for the projection:** 1 in 16 runs so far that were under the cap or read-planned. At about 141k each, any such run is over 110k and is aborted. The expected loss is about 1 paper in 19; the result will name it.

## Sign-offs required
deming (gate 7) and cartan (gate 8) on F2/F3. The beekeeper's ruling is recorded above.
