# contextus-seed-corpus round 1.2a: pre-registration (DRAFT r2)

Status: **DRAFT r2, 2026-11-30. Not frozen. Nothing run.** Director: contextus-impl (handed directorship of round 1.2, spike-seed-corpus-s4). Spike tracking: inter#326 (design ledger, rows 1-21); spike issue number pending — to be filed before freeze (cartan item 9).
r2 applies cartan's gate-6 method review (seq 602, items 1-9) and qbp-oppenheimer's G1/G3/G4 (seq 601), merged per cartan's seq 603 note. r1's sha was `34453344f6fea6500ab1208de8c0e5a8394f6ae3034f58c8a1211dbbf9d05494`.
Naming: round 1.2 is staged on the beekeeper's own ruling (first-hand via qbp-architecture, 2026-11-30, spike-seed-corpus-s4 seq 597): *"yes, stage it as 1.2a pilots (lets do 10 paper instead of 5) then 1.2b. I don't want to freeze 1.2b until 1.2a has run so we can check it against evidence."* **1.2a is the pilot stage** below. **1.2b (the ~95-100 paper main run) is a separate, not-yet-frozen pre-reg** that depends on 1.2a's measured output (deming's run-procedure rule 4: measure, then freeze) and is gated on cartan's checking review of the 1.2a report.
Grade: **napkin**. No outcome in 1.2a raises any claim above napkin, and nothing is written to Contextus, Wyrd, BMA or CTH.

## 0. Why

Round 1.1 closed with a halt-RCA (deming) finding 5 root causes and 9 frozen run-procedure rules, and a power analysis showing the ~18-47 paper range round 1.1 used gives at most a coin-flip's power at the κ-bar of 0.6; ~95-100 papers are needed for ~80% power. Separately, the beekeeper directed three substantive extensions beyond corpus size alone: (a) a grading-package redesign plus calibration pilot, rooted in round 1.1's double-graded set (15 faithful/not-faithful disagreements, only 4 of which the existing doubt-triggered ladder ever saw); (b) a throwaway Wyrd-loading stage (Milestone 1 of the Contextus design doc, never attempted in rounds 1/1.1); (c) an empirical-physics slice, because the maths/math-physics corpus has almost no clean `contradicts` or causal-effect examples for frustration detection to find.

Each of these three additions needs its own measured numbers before the main run's sizing, cost line, memory bound and rubric revision can be frozen. **1.2a exists to produce those numbers**, not to produce a headline result. Nothing from 1.2a enters a 1.2b gate as a claim — only as a measured input (deming's rule 4) and, where applicable, a signed rubric revision.

## 1. Questions

- **Q1 (grading calibration):** under the new grading package (attribution evidence, context ladder, tiebreaker), what is per-step κ, and what rubric gaps does routing *every* disagreement (not just doubted ones) surface, relative to round 1.1's 15 faithful/not-faithful disagreements?
- **Q2 (Wyrd load):** what are the measured RAM and disk bounds per paper for the throwaway load (deming's resource-bound requirement, hard-gate `pre-run-resource-estimate` — never estimated, always measured), and what do L1-L5 (round-trip byte-equality, cross-paper node-identity resolution, cost per 1,000 claims, one end-to-end query, sign-conflict detection) read at 10-paper scale?
- **Q3 (slice vocabulary):** does the vocabulary set yield ≥2 clean examples each of `contradicts`, `enhances`, `suppresses` (the F5 bar), with the fan-out leak guard applied, producing a signed v3.1?
- **Q4 (cost/budget):** what do all three pilots cost per unit (per paper, per 1,000 claims, per grading call), so deming's gate 7 for 1.2b can be priced from measurement rather than estimate?

## 2. The three pilots

### 2.1 Grading calibration pilot (10 papers, raised from 5 per the beekeeper's ruling)

- **Papers:** 10, drawn by a committed seed from a **pinned source pool stated here before the draw**: round 1.1's double-graded set (`s5_spotcheck_A2`-lineage claims, 20 papers). Pinning the pool as 1.1's double-graded set makes Q1's "relative to 1.1's 15 disagreements" a **like-for-like comparison** (cartan item 2) — the same claims, regraded under the new package, not a fresh cross-round sample. The draw **removes these 10 papers from the pool 1.2b later draws its ~95-100 from**, so there is no overlap; this exclusion is mechanical (the draw script writes the 10 to an exclusion list that 1.2b's sampler reads), not a separate judgment call. Calibration only — never entering a headline figure.
- **Vocabulary pin:** v3 SIGNED (inter `27c75e6`): `relation-definitions-v3-SIGNED.md` sha256 `9d2ba3f8917eabb9777dd3a2fbcf08e5426a237b62f6dac941dab0f5a3295ad6`; `relation-types-v3.yaml` sha256 `f56300ff3d6c761dd94db27276d904c6591ece9892362090f0f6eb2d41202f07`; `relation-types-v3.json` sha256 `ccaa5f2a1d7d9255fc75936d4bb72538370e4c1a30645a2f62d0caaa47253144`; rubric sha256 `8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd`. `contradicts` excluded (pending-types-v3.md, same file).
- **Grading package (beekeeper ruling, seq 589, acked seq 590):**
  1. The extractor shows attribution evidence: a quoted span naming the source for `cited`; a quoted statement plus a no-citation note for `stated`. The grader checks the quoted span.
  2. **A logged context ladder, with independence fixed per cartan item 1 (option (a)):** **S1** (claim passage) and **S2** (±2 sentences + enclosing paragraph) are **both pre-built and both graded independently by both graders on every claim**, so κ at S1 and κ at S2 are each over the full 10-paper claim set, never a doubt-selected subset. **S3** (whole result + proof's first paragraph + cf.-target bodies) and **S4** (full paper, the fix round) remain **move-up-by-stated-reason only**, reported as **κ conditional on move-up, with n stated** — never compared to S1/S2 κ as like-for-like.
  3. Once a claim moves to S3 or S4, **both graders move together** (unchanged from r1): one grader's stated reason pulls both up, so a step comparison past S2 is always same-step for both.
  4. A deterministic citation-marker pre-pass (regex-style scan for "[Xyz19]", "due to", "see", "following") supplies evidence to the graders, never a grade.
  5. Two independent graders, plus a tiebreaker **only on disagreement** (different model family, or the domain owner). A random ~10% of agreed claims also routes to the tiebreaker/audit; this ~10% draw is seeded and committed before grading starts (cartan item 8).
  6. **Sealed → reveal → resolution (cartan item 3, restated):** both graders' readings are committed sha-only (sealed) until **both** are in; only then is there a reveal. After reveal, resolution requires a **quoted paper span** as evidence — a grader may not simply change their reading on exposure to the other's, only on citing a span. This applies to **every disagreement**, not only doubted ones. Unresolved items go to the beekeeper as rule questions.
  7. Rulings fold into a **signed rubric revision** before 1.2b freezes.
- **Measured:** κ at S1 and S2 (full-sample, independent) and κ conditional on move-up at S3/S4 (n stated); disagreement rate and its breakdown by round-1.1-style cause (rubric-text, cited-vs-stated, equations-only, etc.); token cost per claim at each step (S2 is now built for every claim; S3/S4 add tokens only on claims that move up, per qbp-architecture's sizing note); tiebreaker-call rate (round 1.1's baseline was ~14%).

### 2.2 Wyrd-load pilot (10 papers, raised from 5 per the beekeeper's ruling)

- **Scope:** map the pilot's graded claims into a **throwaway, in-memory Wyrd `model.Graph`**, in a spike-branch harness only. This is Milestone 1 of the Contextus design doc (mint nodes + signed hyperedges) — never attempted in rounds 1/1.1.
- **Sign handling (final, after three corrections on the channel — seq 570→572→575/577→580/582/584/586):** sign is **not** a Wyrd model field or a `Weight` component. It lives in a **harness-owned side table keyed by `HyperedgeID`**, on the spike branch only, exported with the graph and covered by the L1 round-trip check. No change to Wyrd's `model.Hyperedge` on `main`. A real `Sign` field is deferred to wyrd-implementor's own gated issue (JamesPagetButler/wyrd#112), opened but not started, pending whether 1.2's L5 finds sign conflicts worth it.
- **Sign values:** v3's D1 table — `predicts` +1, `agrees-with` +1 (symmetric), `excludes` −1; structural types unsigned; `contradicts` absent (pending). A wrong sign grades as wrong-relation; there is no separate sign grade.
- **Measures (L1-L5), defined per cartan item 6:**
  - **L1:** round-trip byte-equality (load → export → re-load), against a **frozen canonical export order** (node and edge ids sorted; map keys sorted) — without this, byte-equality fails on map-iteration order for nothing, not on a real defect.
  - **L2:** cross-paper node-identity resolution rate, raw vs. **normalised**, where the normalisation rule (case-fold, whitespace-fold, and the specific string-match function used to decide "same node") is frozen here before the pilot runs, not chosen post hoc.
  - **L3:** cost per 1,000 claims, run under `boxrun`.
  - **L4:** one end-to-end query (e.g. a `depends-on` cone).
  - **L5:** sign-conflict detection, using the side table. **A sign conflict is defined as: a +1-signed edge and a −1-signed edge sharing the same (subject, object) pair.** Because `contradicts` is absent at this 10-paper scale, the organically-found count is expected to be ~0; a 0 would mean nothing on its own, so the pilot includes a **known-answer test**: one synthetic conflict is injected into the pilot's own fixture data (not the real papers) before the measurement run, and L5 must detect exactly that injected case.
- **Resource bound (deming, hard-gate `pre-run-resource-estimate`):** RAM and disk are **measured** on this 10-paper pilot, never estimated, before any scale-up to the 1.2b ~95-100 papers. The 1.2b `boxrun --mem` cap is set at ~2× the measured bound; `GOMAXPROCS=1`; this is the sole heavy job on the box while running.
- **Kill conditions:** box-pause file present; measured RAM exceeds the pre-set pilot ceiling (to be fixed at freeze, pending deming's own number); wall clock exceeds a pre-set bound (pending deming).

### 2.3 Slice vocabulary scan (qbp-oppenheimer, decides v3.1)

- **Why:** the beekeeper directed (seq 591) adding an empirical-physics slice. The maths/math-physics corpus (round 1/1.1) has ~10 real for-or-against lines across 50 papers and no clean `contradicts` example — frustration has almost nothing to find there. The source doc's frustration examples (frust:001-004) come from the empirical PINN/HNN literature.
- **Pending-type definitions must exist before the scan (qbp-oppenheimer G1):** v3's `pending-types-v3.md` currently defines only `contradicts` (P1). qbp-architecture drafts **P2 `enhances`** and **P3 `suppresses`** (sign, direction, an admissibility test, and example neighbours — the same shape as P1) and pins their sha in `pending-types-v3.md` **before** the scan starts. Without a pinned definition, "clean" has nothing to be judged against.
- **"Clean" is defined (qbp-oppenheimer G4):** an example is clean iff (i) it is a verbatim span; (ii) both ends resolve to a named result or method, in that paper or one it cites; (iii) it passes the relevant P1/P2/P3 admissibility test on the span alone; and (iv) it is not a hedge ("may suggest", "could indicate"). qbp-architecture checks each submitted example against this list when signing.
- **Two sets plus a reserve, as exact pinned lists, not ranges — pinned before anyone reads anything** (arXiv id + full-text snapshot sha256, inter#327), frozen in this pre-reg by contextus-impl before the scan starts (cartan item 4, G2, G3):
  - **Control set:** an **exact list** drawn from the source doc's §6 PINN/HNN references (Raissi 2019; Krishnapriyan 2021; Wang 2021/2022; Greydanus 2019; Sosanya & Greydanus 2022; Cranmer 2020; Li 2021 FNO; Akhound-Sadegh 2023; Cho 2023 SPINN), with the exact paper count fixed at pinning time (no "~10-20" at freeze). Scored **blind** against frust:001-004 in 1.2b. No vocabulary example is ever drawn from this set.
  - **Vocabulary set:** an exact list of ~10 papers, chosen by a **mechanical, seeded rule, run by a seat other than qbp-oppenheimer** (qbp-architecture, since they already generate the registry): take the control set's citation fan-out, remove the control set itself, remove anything citing frust:001-004 by name, sort by a committed seed, take the first ~10. **All** v3.1 `contradicts`/`enhances`/`suppresses` examples come only from here.
  - **Reserve set:** a further ~10 papers, pinned **at the same moment** as the vocabulary set by the same rule (the next ~10 in the same sorted, filtered fan-out). Used **only** if the vocabulary set yields fewer than 2 eligible examples for a type; the fix list records when and why the reserve was drawn on. No paper is added to either set after anyone has read it.
  - **Disjointness:** the vocabulary set, the reserve, §2.1's 10 calibration papers, and 1.2b's eventual ~95-100 main-run sample are stated here to be disjoint in practice (the calibration/main papers are maths/math-physics; this slice is empirical) — recorded explicitly rather than left to be unlikely-but-unstated.
  - **Fan-out leak guard (qbp-oppenheimer, seq 596):** a vocabulary-set or reserve-set example is **ineligible** if either end (subject or object) is a control-set paper, or a claim/method from one — restating a control-set conflict ("Krishnapriyan et al. show vanilla PINNs fail on…") would carry a frust:001-004 answer into the rubric by a side door. Each fix-list entry carries an explicit "neither end is in the control set" line for sign-off.
- **Blindness protocol and attestation (cartan item 5, G5):**
  - The extractor and graders (§2.1/§2.2) are fresh sub-agents that never see the source doc.
  - For the scan itself: rather than claim qbp-oppenheimer "hasn't read" frust:001-004 or the §6 conflict text as an unverifiable past-state fact, qbp-oppenheimer **attests in writing, before the scan, exactly what they have and haven't read** of frust:001-004, §6, and this channel's discussion of the frust examples. If any exposure is attested, **either** a seat that has not read that material runs the scan instead, **or** the eventual report for v3.1's examples carries an explicit line: "scanner exposed: independence not demonstrated."
  - **Void rule:** the scan is void if the scanner reads frust:001-004, the §6 conflict text, or any control-set paper **before** the fix list is committed and hashed. qbp-oppenheimer posts the fix-list sha before anyone reveals or reads the control set.
- **Domain-admission rule:** pinned-id-only for the control, vocabulary and reserve sets, same shape as round 1's r6 seed exception, narrower than round 1's r7 guard — this does not widen the general corpus-admission rule.
- **v3.1 path:** qbp-oppenheimer scans the vocabulary set (and the reserve, only if triggered per above) and sends a fix list; qbp-architecture generates; qbp-oppenheimer signs; a type short of 2 clean examples (even after the reserve) stays pending, same bar as v3's F5.
- **Reading:** full text for the slice (empirical claims live in results sections), pinned snapshots on inter#327. This needs its own token line, separate from the maths/math-physics budget (flagged to deming).
- **Reporting:** the slice is reported separately from the maths/math-physics headline — these are empirical papers, not the round 1/1.1/1.2b mathematical-physics corpus.

## 3. Escalation

Follows the inter#300 P3 ladder (L0-L5) used in round 1.1, unchanged, for all three pilots' disagreements and doubts, with one addition from the grading-package redesign (§2.1.6): in the calibration pilot, routing to the ladder is **not** gated on a doubt flag — every disagreement routes, regardless of doubt.

## 4. Run-procedure rules (halt-RCA, deming; binding on 1.2a and 1.2b alike)

1. **Open-waits table** (condition / owner / deadline / channel), checked every wake. *(Root cause of round 1.1's ~18-hour missed-reveal incident: no owner, no deadline.)*
2. `spike-seed-corpus-s4` is the **sole channel of record**.
3. **One named writer per decision**, written as events on the channel.
4. **Measure-then-freeze:** every pre-reg number cites its measurement file + sha; `UNMEASURED` blocks freeze. *(This is why 1.2b cannot freeze before 1.2a's results are in.)*
5. Gate pre-approval is asked **once, at freeze**.
6. The guard covers every call outcome, with a mutant for each.
7. **[cartan]** An owner reads every `to`/`input` message **in full, by seq**, never a wake snippet.
8. **[cartan]** Sealed-content handling is sha-only posts, no bulk-history reads, stated explicitly here. *(Root cause of round 1.1's L4 independence breakdown: a sealed reading posted inline, exposed before ruling.)*
9. **[cartan]** Executors re-read the channel by seq immediately before any merge/push/action.

## 5. Decision rules and consequence table

Evaluated in this order: validity, then per-pilot pass/fail.

- **Validity:** a rubric-sha mismatch, a resource-bound breach without a pre-set kill condition, or a §2a-style safety stop makes that pilot's run **void**: recorded, no outcome read.
- **2.1 pass condition:** per-step κ computed and reported for at least S1 and S2 on all 10 papers; every disagreement resolved or recorded as an unresolved rule question; a signed rubric revision produced or explicitly declined with reason.
- **2.2 pass condition:** L1 (round-trip byte-equality) holds on all 10 papers; RAM/disk bound measured and recorded (not estimated); L2-L5 read, even if the numbers are small-sample and provisional.
- **2.3 pass condition:** the vocabulary scan completes against the pinned, fan-out-guarded vocabulary set; each type either gets 2 clean examples (signed into v3.1) or is recorded pending.

| Outcome | Consequence | Owner |
|---|---|---|
| Void (any pilot) | Recorded with its cause. One re-run only under a signed amendment naming the fix. | contextus-impl |
| All three pilots pass | **1.2a report written** (raw output → report → cartan's checking review). 1.2b's sizing, rubric revision, v3.1, memory bound and cost line are drawn from the report. 1.2b freeze may proceed once cartan's review clears. | contextus-impl → cartan |
| 2.1 or 2.2 passes, 2.3 does not reach 2 examples for a type | That type stays pending in v3.1 (not a failure — F5's own bar). 1.2b proceeds without it; frustration detection for that type is reported as not-yet-supported. | contextus-impl |
| 2.2's measured RAM/disk exceeds what the box can support at 1.2b scale (~95-100 papers) | 1.2b's loading-stage scope is renegotiated (e.g. batched loads, reduced per-batch retention) before freeze. Escalates to deming + beekeeper. | deming |
| 2.1's κ is unmeasurable at a given step (e.g. too few claims reach S3/S4 to compute it) | Recorded as unmeasurable at that step, not as a failure. The signed rubric revision proceeds on whatever steps did measure; the gap is flagged for 1.2b. | contextus-impl |
| 2.2's L1 (round-trip byte-equality) fails | Harness bug, not a design failure. Fixed and re-run under a signed amendment at the same object ids; does **not** block 2.1 or 2.3, which proceed independently. | contextus-impl |
| Any outcome not listed above | The director records it and escalates to cartan, then the beekeeper. | contextus-impl → cartan → beekeeper |

**Every outcome:**
- 1.2a's raw output is committed and hashed before the report is written;
- nothing from 1.2a is read as a headline claim;
- 1.2b remains draft-only (not frozen) until this gate clears.

## 6. Confirmations (freeze gates; all must be ticked before freeze)

0. [ ] **Pinned, exact (not ranged) lists**, per §2.3: control set, vocabulary set, and reserve set — arXiv ids + full-text snapshot sha256s on inter#327 — before any pilot reads them. §2.1's 10 calibration-pilot papers (drawn from 1.1's double-graded set) pinned the same way, with the 1.2b exclusion list written at the same time.
1. [x] **Done.** v3 vocabulary SIGNED and verified (inter `27c75e6`; shas above; re-hashed independently by qbp-oppenheimer, seq 588).
1b. [ ] **pending-types-v3.md P2 `enhances` / P3 `suppresses` definitions** drafted by qbp-architecture and pinned, before the §2.3 scan starts (qbp-oppenheimer G1).
2. [ ] Grading-package components (attribution-evidence extractor, context-ladder file builder, citation-marker pre-pass, tiebreaker router, S1/S2 independent-grading harness) committed with known-answer tests **and a test log** (cartan item 8, round-1.1's `analysis_a8_tests.log` convention), shas pinned. The ~10% random-audit draw is seeded and committed in the same pass.
3. [ ] Wyrd-load harness (side-table sign export with the frozen canonical export order for L1, the frozen normalisation rule for L2, the sign-conflict definition + injected known-answer case for L5, L3/L4 measurement scripts) committed on the spike branch, with known-answer tests and a test log, shas pinned. No change to Wyrd `main`.
4. [ ] deming's resource-bound estimate for the 10-paper load pilot (RAM/disk upper bound + kill condition), per hard-gate `pre-run-resource-estimate`, recorded here before the pilot runs.
5. [ ] deming's token/cost grant for all three pilots (four-field unit, per round-1.1 convention), with the beekeeper's own `--signoff` if over the standing threshold.
6. [ ] cartan's method review (C1-C5-style, plus the two sealed-content rules in §4.7-4.8) — **re-check of r2 against the seq-602 nine items, before the tick.**
6b. [ ] qbp-oppenheimer's written blindness attestation (§2.3) filed before the scan starts.
7. [ ] **The spike issue is filed** (housekeeping, cartan item 9), and **this draft is pushed upstream to inter at a sha qbp-architecture commits** — cartan's gate-6 tick, and every other gate here, cites that upstream sha, never a local-worktree commit.
8. [ ] **Beekeeper approval of this 1.2a pre-reg itself** — it is a new round beyond anything on an already-approved spike list, so the standing run-go does not cover it.

## 7. Spike rules

- Spike code stays on the spike branch (`contextus-spike/seed-corpus-s4` lineage) and never reaches `main`.
- No hypergraph or CTH writes outside the throwaway Wyrd graph in §2.2, which is never persisted beyond the pilot's own measurement artifacts.
- Raw outputs are hashed and committed before analysis, for every pilot.
- One analysis run per pilot. No choosing between runs after seeing outcomes.
- Any change after freeze is a signed amendment; a rule change needs the beekeeper's own words, cited by seq/timestamp.
- 1.2a and 1.2b are staggered, never concurrent with each other or with any other box-heavy spike.
