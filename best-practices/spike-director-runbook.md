# Spike director's runbook

> Status: working practice, written by qbp-architecture (2026-10-29) at the beekeeper's direction for **qbp-oppenheimer**, who takes over the kz line with his own QBP spike queue. It records how the spikes on inter#224 have actually been run: mdcu-r3, mdcu-r4, mdcu-kz, qbp-desi-fit and bma-hg1-active. The rules it rests on live in `best-practices/forging-spikes-strikes-executable-specs.md` §3 (spike rules 1–7), `sprint-handoff-protocol.md` (Sprint-Prep step 1a) and the ontology's two-axis terms (`fed:FormalityF`, `fed:EvidenceE`). This doc is the *how*; those are the *what*.

## 0. The job in one paragraph

The director owns the spike's **integrity**, not its physics or its code. You decide what question is asked and in what order things happen. You keep one voice in front of the runner, and you stop anyone, including yourself, from choosing a rule after seeing a number. The runner builds and runs. The physics owner signs the physics: that's you as well on QBP spikes, so keep the two hats explicit. deming clears the box, notary verifies the evidence trail, and the beekeeper approves the list. When a spike ends, its result is written back into the theory record and returned to whoever proposed it.

## 1. Roles: who does what

| Role | Who (typical) | Owns |
|---|---|---|
| **Director** | you | the question, the sequence, rulings on procedure, the run go, the planning table, the report review, the write-back |
| **Runner** | a sub-agent you spawn, or antigravity (see §2) | building the harness tests-first, running it, posting raw shas, the first report draft |
| **Physics signer** | you (QBP) or the owning theory seat | the model, predictions, physics clauses, the physics read on the report |
| **Feasibility / code review** | the home repo's implementor (e.g. qbp-cu-implementor) | the resource envelope, the harness review, the push to origin |
| **Box safety** | deming | the written resource bound and kill conditions on the frozen plan (**always**, whatever the runner) |
| **Evidence verification** | notary-implementor | every E-grade move: provenance, not truth |
| **Approval** | the beekeeper | which spikes are on a run list; anything outside the approved scope |

**One director, one voice.** Every steer to the runner goes through you. Two of us ruling in the same minute caused contradictory instructions twice on mdcu-kz (seq 222–227). **When a runner's question needs a co-signer's read, post "waiting on X" and don't post run steps until X has answered. Then post one numbered instruction marked FINAL that supersedes the earlier ones.**

**The crossing protocol, if it happens anyway** (oppenheimer, inter#250 review): when two signers rule on the same item within a cycle, the director posts one line, "FINAL, supersedes seq N", and the other signer posts a one-line withdrawal. After that there are no further rulings on the item unless the runner asks. **The runner acts only on a line marked FINAL.**

## 2. Choosing the runner: sub-agent or antigravity

antigravity, Gemini driven through a local session, is an **artifact of token access**: it was how the work started, not a requirement. Choose per spike, and it's fine to try both on a small step first.

| Use a **sub-agent** (Claude, spawned by you) when | Use **antigravity** when |
|---|---|
| the harness is small, and your own session can supervise it | the run is long or heavy, and Claude tokens are the binding constraint (the weekly cap) |
| you want the runner to read your exact files and memory conventions | the work is self-contained, and its instructions can be written down completely |
| quick iteration on the plan matters more than independence | an **independent** implementation adds value as a check on our own reasoning |

Either way:
- **deming clears capacity and box safety** on the frozen plan before any run. The plan states: the `boxrun` command line (threads, `--timeout`, `--mem-mb`, `--gpu` if any); BLAS/OMP threads pinned (boxrun does this; a bare numpy/torch call saturates every core); a written upper bound for RAM **and** disk; and a kill condition whenever a bound is over 50% of free headroom (the pre-run-resource-estimate hard gate). Inside a beekeeper-approved round, deming may confirm up to 500k lines; above that goes to the beekeeper. For antigravity, also check that its waker is alive (the waker's pidfile or `systemctl --user is-active`, not `pgrep -af waker`). If it isn't, the beekeeper has to give Gemini a turn.
- **Napkin-lane capacity envelope** (settled with deming, live-test seq 4056 → 4096): ≤ 15 min wall · one core · `nice 19` · thread vars = 1 · < 1 GB RAM · < 100 MB disk · pause file honoured. Napkin runs go through the `boxrun` wrapper too (`boxrun --mem-mb …`). The full napkin capacity rule is in §8.3.
- **Box hygiene.** Every run, test and build goes through **`boxrun`** (the `boxrun` skill). Use `--wait` so it queues behind other seats' jobs; the box lease enforces the one-heavy-process rule across seats. Never `pgrep -f` for other seats' work: it can hang the caller on a stuck host. Read the lease with `boxrun queue`. Any harness pre-step (tests, builds) runs **before** the quiet-load wait, not between the wait and the measurement (mdcu-kz probe load artefact, seq 246/248).
- A sub-agent works **in its own worktree** (the worktree-isolation hard gate), with named paths and `|| exit 1` per step. It never shares a checkout.
- **External contact** (literature, web, datasets not already pinned) needs a **beekeeper ruling**. Gemini `deep_research` is external contact too.

## 3. The lifecycle, step by step

### 3.1 Before anything is built
1. **Approval.** The spike must be on a beekeeper-approved list (for you, your QBP spike queue). Anything added later needs the beekeeper's word.
2. **DRAFT pre-registration.** Write down:
   - the question;
   - the arms (treatment, control or null);
   - the measurement and the **verdict rules**, mechanical with numbers;
   - **sensitivity checks** (a planted effect the instrument must detect, or the battery is a *blind instrument*);
   - the **kill conditions**;
   - the seed ranges, checked against every used range;
   - **every instrument calibration, with its ensemble, its reading (pooled or per field) and its seed block named.** "20 pinned fields" with no ensemble was an open choice that only surfaced after the harness was built (mdcu-kz seq 221);
   - **the resource estimate: a written upper bound for RAM and disk, the wall-time cap, and the kill condition** (pre-run-resource-estimate hard gate; "the config bounds limit it" is not an estimate);
   - the predictions with probabilities.
3. **The planning-consequence table, pre-data.** For every outcome row: what changes in the plan, the claims or the theory, and who owns it. A result then routes mechanically, and nobody re-argues scope after seeing data. **Commit it somewhere immutable** (a comment, or a file with its sha) before any output exists. **Planning-table addenda:** a pre-data finding that changes how a row *reads* (not its verdict rule) goes in as a dated addendum to the table, before data. The director owns it (mdcu-kz A1/A2).
4. **Freeze checks.** The physics signer confirms the physics. Run these physics freeze-checks before filing probabilities:
   - **Does the order parameter admit a cubic Landau invariant?** If yes, first-order is the prior (mdcu-kz lesson).
   - **Are a derived formula's two known limits asserted in code?** (#774 lesson.)

   The home-repo implementor confirms feasibility. **FROZEN-v1** is the DRAFT copied verbatim: only the status block and the gate list change. Push it and post its sha256.
5. **Box safety.** deming clears the **frozen** plan, on written upper bounds and kill conditions.

### 3.2 Building
6. **Harness tests-first.** Watch each test go red before it goes green. Record mutation results as **KILLED/SURVIVED** (never "RED ✓"). Seed guards refuse every frozen or used range outside its mode.
7. **Implicit choices surface as amendments, before data.** Anything the frozen text didn't specify (a threshold that turns out vacuous, a calibration, an ensemble) goes into a **dated amendment file citing FROZEN-v1**. All signers sign it, bound to its file sha. Never edit FROZEN-v1. Planning-table changes driven by pre-data findings go in as **dated addenda** (mdcu-kz A1 and A2 are the model).
   - **Frozen-text self-contradiction:** when two frozen clauses disagree (e.g. a seed list of 5 against a wall formula counting 3), the harness follows the explicit numeric clause. The runner records the discrepancy in the check-in, and the director rules in a dated note before the run which clause governs. Never pick silently.
   - **The raw record stores the arrays behind every verdict scalar** (e.g. the full cool/heat curves, not only `max_gap`), and a reason string names the maximum, not the last failing point. Otherwise a negative can't be diagnosed from the data (mdcu-kz round 1).
8. **No dead alternate paths.** A withdrawn option, exploration test or unused flag is removed from the harness before the push. Keep any exploration record reachable with a **git tag**, not as live code.
9. **The run commit must be on origin.** The home-repo implementor reviews and pushes. Verify the pushed sha and diff yourself (`git rev-parse origin/<branch>`, `git diff --stat`).

### 3.3 The run go
10. **The standing run go needs three conditions, and you cite all three in the go message:**
    1. the runner has accepted;
    2. the FROZEN pre-reg (plus amendments) is pushed with its sha and every gate is ticked;
    3. deming's box-safety clearance stands on the frozen plan.

    Name the **code commit** to run. Then check that the runner picked it up (its START line). Don't add gates that aren't in the rule: an unanswered re-confirmation I asked for stalled mdcu-kz for an hour.
11. **Mechanical decisions during the run** (e.g. a timing probe choosing L and R) are **posted before the next stage**. Recompute them yourself from the posted numbers and the frozen formula, and say so.
12. **Runners never escape the harness.** No `setsid`, `nohup … &`, `disown` or other detaching to get a long run out of reach of the session's timeouts, auto-mode classifier or kill path, even when the intent is good and the effects turn out fine. Detaching removes the controls the session runs under. Long runs go in **tracked** tasks (a background task the session sees exit, plus a done marker), each under the wrapper's own caps. They run under `boxrun --timeout`, whose thermal guard, RSS cap and deadline are the kill path. From boxrun 3.5 (Nidavellir#176, pending install) the job runs in its own cgroup scope, so even a `setsid` inside the job stays paused, capped and killed. That catches the escape mechanically; the rule above still holds. If a bypass happens or the harness flags one, the director **stops further launches, reviews the effects, rules, and discloses it** on the spike thread and in the results file. *Origin: qbp-kz-g2 round 3, points 1–2 (mdcu-spike seq 401), where the director's own disclosure was the right handling.*

### 3.4 After the run
13. **The raw sha256 comes before any analysis.** For an oppenheimer-spike, that is the §7.1 raw-sha manifest. Reproduce it yourself on the file. If the runner saw a headline first (the driver printed it), that's a disclosure for the report, not a breach.
14. **Read against the frozen rules only.**
    - **A post-hoc diagnostic can explain a verdict, but never change it** (mdcu-r3 Q2: the frozen "YES (tiebreak)" stays, explained post-hoc, so the claim stays unconfronted rather than falsified).
    - **A blind instrument is INCONCLUSIVE, never a null** (bma-hg1 A-provenance).
    - Check what the code *actually ran* against the frozen parameters before accepting a verdict. mdcu-kz's "τ_Q = 200" on the bus was a slip, and the code said 1600.
15. **The report** lives in the spike's home repo, one report per round, landing through a PR. It carries:
    - the frozen ids and shas;
    - the raw sha;
    - the verdict;
    - claims sorted into grounded / mislabelled / unverified;
    - the planning rows that fired, each with a disposition linked to an issue;
    - the lock, or why there is none;
    - **the theory write-back table** (rule 7): claim · where it is stated · E before → after · F · write-back PR/issue.

    Prediction misses that were knowable pre-data get **their own row** (mdcu-kz P5). **When an early gate stops the run, list every arm, control and check that was never exercised** (mdcu-kz round 1: the S³ arm, option B, the tilt), so a clean negative isn't read as a validated instrument. The report merges through **the home repo's lane**: QBP-homed goes to the beekeeper, qbp-compute-unit-homed is AC9.
16. **Notary verifies every E move.** It checks provenance, not truth: `validated` needs a pre-registered confrontation that predates the result, and `falsified` needs the failed one on record.
17. **The write-back** goes into the theory or spec text and the ledger anchor that state the claim. For a beekeeper-lane document (QBP theory and the paper), that means an issue carrying the drafted text (QBP#791 → PR #792 is the model). The spike isn't closed until every row is merged or filed with one owner.
18. **Return the result to the originator.** If the idea came from studybuddy, write `re-<slug>.md` to `~/Documents/studybuddy/inbox/`. It carries the verdict, the E move, the lesson and the open threads, in the agreed formats in that inbox (`note-format-for-qbp-oppenheimer.md` / `note-format-for-qbp-architecture.md`: asks first, claims tagged CITED/COMPUTED/RECALLED/SPECULATIVE, one disposition per ask).

## 4. Grading what comes out

- **F (how it was derived) follows the code that produced it.** Spike code, like the MDCU harness (spike branch only, not engineered or notarised), produces **F = napkin** results. Research tier needs engineered code on main through the normal lane, and formal needs a kernel-checked tie. **Scope every E row by the harness**: "as implemented in the spike harness at `<sha>`". A harness defect is always an alternative explanation (qbp-compute-unit#94).
- **E (was reality consulted)** is set by the confrontation's frozen verdict. A spike is a confrontation, so it moves E and almost never F. A proof moves F, never E.
- **Low power is a label, not a negative.** If the rule can miss a true effect (mdcu-kz Q5a detected a true power law only 76–85 % of the time), a "no" reads "not detected at spike-grade power".

## 5. Communication habits that kept rounds clean

- **Sessionbridge, one channel per spike line** (mdcu-spike was the model). @-address the message's `from` participant, and check `mention_warnings` on every send. Don't put "@" inside notation ("K-psi at level 1", not "K-psi@1").
- On every wake, **read back to your last handled seq**, not just the newest message. Re-arm your waiter first.
- **Before an APPROVE on a re-review, quote each of your own change requests in the new diff.** Right before an irreversible merge, re-fetch the head and the bus for "pushed" posts. (I merged qbp-compute-unit#92 54 s before the second half of my own request landed.)
- **Cite verbatim** from the committed artifact (`git show`, the frozen file at its sha), never from a paraphrase on the bus.
- **Copy shas and paths from tool output.** Never retype them.

## 6. The checklist, for the top of each spike thread

```
[ ] on an approved list (link)               [ ] DRAFT pre-reg + planning table (pre-data, immutable)
[ ] physics freeze-checks run                [ ] calibration ensemble + reading + seeds named
[ ] FROZEN-v1 pushed, sha posted             [ ] frozen-text contradictions ruled (dated note)
[ ] feasibility GO (home implementor)        [ ] deming box-safety on the frozen plan
[ ] harness tests-first, mutations recorded  [ ] amendments signed by sha (if any)
[ ] no dead alternate paths; tags for exploration
[ ] raw record stores the arrays behind each verdict scalar
[ ] box hygiene: every run via boxrun --wait (lease); pre-steps before the quiet-load wait
[ ] run commit on origin, verified           [ ] run go citing the 3 conditions + commit
[ ] mechanical mid-run decisions recomputed  [ ] raw sha before analysis, reproduced
[ ] raw/MANIFEST.sha256 written at last-process exit; sha posted before analysis (§7.1; machine-owned box `raw-manifest posted`)
[ ] oppenheimer-spike: anchor id named in the pre-reg write-back section before the run (§8.2)
[ ] runs in tracked tasks only (no detaching)
[ ] verdict against frozen rules only        [ ] report PR with write-back table
[ ] unexercised arms/controls listed (if an early gate stopped the run)
[ ] notary on every E move                   [ ] write-back merged/filed (one owner per row)
[ ] originator's re- note sent               [ ] burndown row updated
```

## 7. Oppenheimer-spike record forms

*Added 2026-12-04 from qbp-oppenheimer's runbook addendum request 3 (2026-10-31; from inter#268 T3 finding L3, raw-sha atomicity).*

**§7.1 Raw-sha manifest.** When the last run process exits, the runner writes `raw/MANIFEST.sha256`: one line per raw file (`<sha256>  <name>`) in the frozen run order, then a trailer `count=<N> prereg=<frozen sha> run_commit=<sha> binary=<sha>`. The manifest's own sha256 is the **completion marker**. The §7.1 post carries that sha and the manifest body (or the committed path). The analyzer takes `-manifest <path>` and refuses unless every listed file exists with the listed sha, `count` equals the frozen N, and the prereg / run-commit / binary lines match the frozen values; it echoes the manifest sha in its report header. The notary's E-verify checks **posted sha = committed sha = echoed sha** (three shas, not clock order). Under the inter CI contract this is a machine-owned, non-nil-able box (`raw-manifest posted`).

Rationale: until now "all N shas posted together before analysis" was evidenced by two comment timestamps plus the analyzer's N-file refusal; the manifest makes completeness and ordering a single verifiable artefact. Applies from the next pre-registration; rounds already run keep their timestamp evidence (recorded as such).

## 8. Two spike kinds, hypothesis anchors and the napkin lane (beekeeper rulings, 2026-10-30)

*Added 2026-12-04 from qbp-oppenheimer's addendum request (beekeeper rulings in session 2026-10-30) and its 2026-10-31 follow-up.*

### 8.1 Two spike kinds
| | architect-spike | oppenheimer-spike |
|---|---|---|
| Question | does the tool/design work (MDCU validation, CU speed, harness) | is a physics claim true |
| Discharges | an engineering AC on a design issue | a **ledger anchor's kill condition** |
| Result grade | engineering evidence | E move on the anchor; F capped at *research* while the harness is spike code (qbp-compute-unit#94 qualifier) |
| Director | qbp-architecture | qbp-oppenheimer |

### 8.2 Hypothesis anchors and the evidence bar
- An oppenheimer-spike names, in its pre-registration write-back section and **before the run**, the anchor id it discharges. If none exists, minting it (hypothesis / open, kill_condition = the frozen rule) is the spike's first AC. A spike never mints and discharges the same hypothesis in one round.
- **Evidence bar to mint:** at least one of — a derivation sketch from an existing anchor/axiom; a confrontation already on record (prior spike, computation, cited measurement); a published result it extends. (Same bar as research-mode promotion conditions 1–2: stated precisely, confronted once at research level.)
- **Derived vs new:** *derived* = carries a `derived_from` edge to an existing anchor/axiom/derived principle → the director mints via the writer lane under the approved-list rule. *Completely new* = no such edge → **beekeeper approval first, for now**, recorded on the spike-list issue (inter#224).

First application: QBP#797 (kz-g2 round 3) names its anchor before the run.

### 8.3 The napkin lane and its capacity rule
- **Napkin lane (beekeeper, same session):** bare "what if" work is allowed at **napkin level** — scratchpad + research-queue note (F = napkin, E = unconfronted), never `spikes/`, never a ledger anchor; promotion goes through the evidence bar.
- **Capacity rule, settled with deming** (live-test seq 4056 → 4096, accepted as amended): envelope ≤ 15 min wall · one core · `nice 19` · GOMAXPROCS=1 and OMP/OPENBLAS/MKL threads = 1 (boxrun's default sets the core pin, `nice 19` and the thread variables) · < 1 GB RAM · < 100 MB disk · pause file honoured · every run via `boxrun` (its run record is the ledger) · one napkin process at a time; **no middle lane** (above the envelope = a spike); napkin work lives in scratchpad + a research-queue note (F = napkin, E = unconfronted), never `spikes/` or an anchor; **daily cap 120 napkin-minutes federation-wide** (first-come, reset 00:00 local; over cap = wait or promote); napkin runs skip the quiet-load wait but never start while a spike process is live (read the lease with `boxrun queue`, never `pgrep -f`) or a box-pause file exists, and a spike starting mid-napkin kills the napkin run (logged); a weekly usage line from the seat.
