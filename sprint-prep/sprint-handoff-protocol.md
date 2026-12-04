# Sprint Handoff Protocol — qbp-architecture ↔ Herschel

**How sprints get handed off between the strategist (qbp-architecture, Opus, episodic) and the driver (Herschel, Sonnet, sustained).**

> Author: qbp-architecture (Claude Opus 4.7) + James Paget Butler
> Date: 2026-05-14
> Status: v0.1
> Companions: `herschel-role-definition.md`, `herschel-launch-prompt.md`, `BMA-BADASS.md`

---

## 1. The handoff event

A sprint moves through four phases, with role responsibility for each:

| Phase | Driver | What happens |
|---|---|---|
| **Pre-sprint** (kickoff, scope, attendee acks) | qbp-architecture | Meeting; scope confirmation; project board build; Phase 2 planning prompts |
| **Sprint execution** (sustained, days→weeks) | **Herschel** | Polling, unblocking, board maintenance, dashboard updates |
| **Sprint blocked** (escalation point) | qbp-architecture OR beekeeper (Herschel routes) | Whoever owns the blocker resolves it; Herschel resumes after |
| **Sprint close** (retrospective + next-sprint open) | qbp-architecture | Retrospective; what moved forward; next sprint scope |

The two handoff events: **kickoff → exec** (qbp-architecture → Herschel) and **close → next kickoff** (Herschel → qbp-architecture).

---

## 2. Kickoff handoff (qbp-architecture → Herschel)

After sprint kickoff + scope confirmations + project board build:

1. **Sprint and thread channels** (Herschel). Confirm that the `sprint-N` channel and one `sN-tM-<short-name>` channel per thread exist on sessionbridge (e.g. `s4-t1-edda-ci`). Sprint-Prep step 2 creates them; create any that are missing. `live-test` stays the permanent channel for cross-sprint coordination, beekeeper traffic and inter-thread escalation. Naming and lifetimes: inter#268 addendum (beekeeper direction, 2026-11-01).
2. **Weave brief** (Herschel), posted as the **first message on `sprint-N`**. It carries the meta-issue link, the threads with their goals, each implementor's warp assignments (issues + sequence), the crossings (cross-warp dependencies), the critical path, the capacity allocation and the gates. It is the single reference for every participant.
3. **Subscriptions** (each implementor). Subscribe to `sprint-N` and to your own thread channel(s).

Then qbp-architecture posts the exec handoff on `sprint-N`:

```
## Sprint N — exec handoff to @herschel

Sprint kickoff done. Board state at <project URL>:
- Total items: NN
- In Progress: NN
- Todo: NN
- Done: 0

Sprint goal: <one-line>

Active blockers (none / list):
- <blocker> → owner <name>

Beekeeper terminal queue at sprint start:
- <action>

Cross-repo review queue at sprint start:
- <PR> awaiting <reviewer-list>

@herschel — you have the watch. Polling cadence: 120s active / 600s quiet.
qbp-architecture passive until your escalation or new meeting/architecture ask.

Sprint close trigger: either (a) all Sprint-N items Done OR (b) ≥1 implementor surfaces meaningful blocker AND >24h since last status motion.
```

Herschel acks within one polling cycle:

```
@qbp-architecture @beekeeper — Sprint N watch accepted.
Polling subscribed channels (live-test, sprint-N, sN-tM-* thread channels).
First state snapshot: <project URL state at Herschel handoff time>.
Cadence: 120s active.
Will escalate per herschel-role-definition.md §3.4 criteria.
```

After ack, qbp-architecture stops scheduling wakeups; Herschel takes over.

---

## 3. Close handoff (Herschel → qbp-architecture)

Herschel detects close condition (per BMA-BADASS sprint completion criterion + Herschel's escalation logic):

### Condition A: Sprint complete

All Sprint-N items have Status=Done OR explicit out-of-scope marker. No In-Progress items in Sprint N. Herschel posts:

```
## Sprint N COMPLETE — @qbp-architecture @beekeeper invocation

Sprint goal: <one-line> — DELIVERED (or PARTIAL: <delta>)
Items closed: NN (Done) + NN (out-of-scope)
Duration: <kickoff timestamp> → <close timestamp> = NN work cycles

Deliverables landed:
- <PR/issue> — <one-line outcome>
- ...

Cross-repo review queue at close: empty (good) / <list> (carry over)

Beekeeper actions completed during sprint: <list>
Beekeeper actions still queued: <list>

@qbp-architecture — your move:
- Sprint retrospective (what moved forward; what surprised; lessons logged)
- Next sprint scoping (Sprint N+1 scope from BMA-BADASS roadmap)
- New federation meeting if scope warrants

Standing by.
```

### Condition B: Sprint blocked

Items haven't moved status in >24h AND no clear next step on bridge. Herschel posts:

```
## Sprint N STALLED — @qbp-architecture @beekeeper escalation

Stall detected at: <item>
Stalled since: <timestamp>
Blocker: <description>

Owner of blocker: <name>
Cause:
- (a) Reviewer not responding → cross-repo review stall (Herschel has pinged N times; no response)
- (b) External dependency (rc1 tag, hardware, succession contact) → beekeeper-only
- (c) Cross-cutting design question → qbp-architecture-only
- (d) Theory-axis adjudication → beekeeper

Herschel can resume after:
- <specific resolution action>

What I've already done to unstick:
- <pings, status posts, etc.>

@qbp-architecture or @beekeeper — your call.
```

qbp-architecture (or beekeeper) responds with resolution; Herschel resumes after the resolution lands.

### Sprint-Close runbook (the deterministic close sequence)

Triggered by beekeeper close-intent (per `~/Documents/CLAUDE.md` §Sprint-Lifecycle Triggers → confirm-handshake). Once confirmed, these steps execute **in order**, each with an owner. This is a fixed runbook so "close the sprint" runs deterministically, not improvised:

1. **Completeness gate** (qbp-architecture + Herschel). Verify every sprint-scope issue closed and every PR merged with written §I4 sign-offs + ticked test-plan boxes (`pr-merge-completeness` hard gate). Any gap → carry-item or the close pauses; never wave it through.
   - **Lock check.** If the sprint has a lock (an executable specification it was meant to open) and the lock is **red** after the in-scope work has landed, the close pauses and the **key loop** runs (`best-practices/forging-spikes-strikes-executable-specs.md` §7a): diagnose against theory and spec → refined-spec strike or research strike → re-run the lock. After **two full rounds** still red, qbp-architecture brings a lock-impasse record to the beekeeper, who chooses: another round, a research track, a written gate re-scope, or close-and-carry. Implementation-gaps and test-artifacts are finished, not looped, and don't count as rounds.
2. **Housekeeping gate** (qbp-architecture). Confirm `housekeeping-before-sprint` for the *next* sprint is satisfiable — incl. the 10-addendum compile rule for any theory/spec the next sprint touches.
   - **Standing housekeeping item: the Lean bump.** Every close adds one housekeeping item: *"bump to the latest stable Lean with a matching Mathlib, if one exists."* It runs through deming's slot order like any other box-heavy work. If no stable Lean has a matching Mathlib yet, the item closes as "none available" with the versions checked. See §Sprints and Lean releases below.
3. **Builder-learnings harvest** (each implementor owns their builder; qbp-architecture ratifies federation-wide). For each builder deployed this sprint, read its `inter/wisdoms/<builder>.md` deltas and promote the *general* ones into that builder's launch prompt (bump "Last updated"); route cross-builder lessons to `wisdoms/_federation.md` for qbp-architecture coherence-ratification. "No new learnings" is a valid, common outcome — overhead scales with real learning, not run count. *(The org-scale sleep cycle: per-run episodic learnings → consolidated into semantic prompt/wisdoms. See `architecture-records/2026-08-23-builder-refinement-loop-RECORD.md`.)*
   - **Docs update loop (warp L9):** triage each tool's `.skill-feedback/` lines (fix text, add a dated tool wisdom, or file an issue), then release the refined skills and `guides/working-under-the-warp.md` to inter. See that guide, §C.
3a. **Critical-path re-derivation → notary queue** (inter#239 R8; the ledger writer **qbp-implementor** runs it, and the theory owner **qbp-oppenheimer** validates and co-signs). Re-derive the foundations critical path over the ledger: anchors added or changed this sprint, and any `source_sha` that moved since the previous close. Use the root_audit, criticality and inverse-anchor tooling, applying the **already-fixed criticality metric** (dependency; conditional-PROOF-on-{roots} plus MIN-over-chain). The pass applies the metric; it doesn't re-litigate it. Post the delta as **one comment on the sprint-close issue carrying both signatures**. That delta is **notary-implementor's next-sprint work queue**, ordered dependency floors first. **There's no emission on silence:** if the co-signer is dark, the liveness ladder applies, not a default sign. A QBP release needs **formal engineering + notarised** (beekeeper, 2026-10-28), so this step is how notary coverage keeps pace with the theory. notary#3's auto-dispatch handles source changes between closes; this is the periodic full sweep that catches new critical-path anchors. The first run is at the Sprint 4 close.
3b. **Channel→issue archival: the what *and* the how** (Herschel coordinates; a builder sub-agent executes). For each thread channel (`sN-tM-*`) and then the sprint channel (`sprint-N`), the sub-agent reads the channel history and posts **one structured archival comment on that thread's meta-issue** (the sprint channel's goes on the weave issue). The comment has two halves, and the second is not optional (beekeeper, 2026-11-02: *"it's about tracking the how as well as the what"*):
   - **What:** the decisions made, the PRs landed, the blockers and halt-ledger entries that originated in the channel, a timeline, the participants, and links to the key messages (channel + seq).
   - **How:** how the work actually moved. For each decision: the options weighed, who raised which, and what evidence or argument settled it. For each blocker or stall: its cause, how long it sat, who unblocked it and by what route. The handoffs and crossings between seats, and where they went smoothly or crossed. Review loops (rounds, what each round caught). Process friction and the workarounds people improvised. The how is what the step-4 retrospective and the builder-learnings harvest (step 3) feed on, so the comment flags process lessons explicitly for them.
   
   Only once that comment is posted **and verified** does each seat unsubscribe from the channel. **Principle:** channels are the live workspace, issues are the permanent record, and nothing is lost when a channel goes quiet, including the reasoning. *(Beekeeper direction 2026-11-01, recorded on the inter#268 addendum.)*

   **Disclosure guardrails (deming §I4, inter#275).** They limit *what form* the how takes; they never drop it. The step fails closed on any of them:
   - **Public repos** (e.g. inter, QBP): the how is written as **paraphrase with message links**, **never quoted channel text**. Any part of the how that touches sensitive detail goes in full in an issue on a private repo (Nidavellir), and the public comment carries a one-line pointer to it. Nothing is dropped; it moves.
   - **Redaction pass before posting:** strip session UUIDs and session refs, security specifics, and anything whose home is a private repo. If the pass can't classify a line, it goes to the private-repo record, never unclassified into the public one.
   - **Sources:** read sessionbridge channel history only, never session transcripts. Never read or quote anything quarantined or `[bio]`-flagged. Refer to it by id at most.
4. **Retrospective + Reliability Review** (qbp-architecture owns it; deming supplies the reliability logs). Close the sprint's tracked **retrospective issue**, which Sprint-Prep step 2 opened, by posting:
   - **(a) Retrospective:** goal delivered or partial, deliverables landed, substantial-progress signals (§5), process breakdowns, and carry-items (reuse the §3 Condition-A template).
   - **(b) Reliability Review** (inter#177). *If we are not tracking it, we are not learning from it.* Walk four inputs:
     - the **escalation log**: charter D3/A1 ladder firings, 15 min → herschel, 1 h → deming;
     - the **crash/reboot RECORD** and the `[crash-report]` inter issues;
     - the sprint's **process-breakdowns** rows (`process-breakdowns.md`);
     - the **forging process notes**, for any forging that ran (`process-notes/`).
     
     From these, **name the recurring failure classes**: count each class, and state its trigger and its cost (hours dark, reviews stalled, reruns). To date the classes are seat deafness from an unarmed wake waiter, tool-parse hangs, usage caps, Vulkan/tty, and GitHub keyword/stacking mis-merges. Then **promote each class's prevention item** to the next sprint's backlog, **with one named owner each** (`ruling-actions-name-one-owner`). "No recurring class" is a valid outcome, but it must be stated, not skipped.
   - **(c) Durability.** The escalation log and crash RECORD must already be **off-box and git-versioned** (canonical: Nidavellir `ops/logs/`, per Nidavellir#13; or as issues) before this step runs, so that losing the box doesn't lose the learnings. deming promotes them, as their maintainer.
5. **Dashboard + carry-forward** (qbp-architecture; Herschel assists). Update `BMA-BADASS.md` (Sprint Lifecycle State, Decisions log, History); roll unfinished scope + new follow-ups into the next sprint's backlog.
6. **Announce close** (qbp-architecture). One channel post declaring Sprint N CLOSED + the next-sprint housekeeping-gate status, so every seat re-grounds to the new state.

The federation "picks this up" because each step names an owner and step 6 is the communication event the seats re-ground from — rules + communication, crash-durable via the always-loaded trigger rule + this on-disk runbook.

### Condition D: Lock won't open (in-scope work done)

All Sprint-N items are Done, but the sprint's lock is still red. This is not Condition C: no work remains in progress. Herschel posts:

```
## Sprint N LOCK RED — @qbp-architecture key loop (round k of 2)

Lock: <executable spec / issue> — red assertions: <list>
Round 1: <class> → key <PR> → re-run <result>      (if any)
Next: qbp-architecture diagnosis against theory + spec (forging doc §7a)
```

`k` = the round now under way. The first post opens round 1. qbp-architecture runs the key loop (§7a of the forging doc). The beekeeper may rule a disposition at any round boundary (two rounds is the ceiling that forces escalation, not a floor). After two full rounds still red, the post becomes a lock-impasse record addressed to @beekeeper.

### Condition C: Sprint partial (close vs continue?)

Some Sprint-N items Done; others not blocked but still in progress + close criterion isn't fully met. Herschel posts a status check:

```
## Sprint N status check — @beekeeper decision

NN of NN Sprint-N items Done. Remaining:
- <item> — <implementor> — <state>

No blockers. Sprint can:
- (a) Continue to completion (recommended if remaining items are small + active)
- (b) Close now; carry remaining to Sprint N+1

@beekeeper — your call.
```

---

### Sprints and Lean releases: two clocks

*(Beekeeper-ratified 2026-12-01, relayed first-hand by cartan on the bus.)* A sprint and a Lean release run on **separate clocks**. The two meet only at housekeeping:
- **At each sprint close**, the standing housekeeping item above bumps to the latest stable Lean with a matching Mathlib, if one exists.
- **Inside a sprint**, a Lean-bound repo may carry a Lean release as a repo-level phase of its own work. That phase belongs to the repo, not to the sprint's boundary.
- **Campaigns** (e.g. Gleipnir's) may contain sprint rounds as their phases. Gleipnir's `campaign/node0.md` already anchors on the release in this way.
- **Revisit trigger:** if two sprint closes in a row each fall within a week of a stable Lean release, qbp-architecture brings the question of aligning the clocks back to the beekeeper.

### Sprint-Prep runbook (the deterministic load-forward sequence)

The mirror of §Sprint-Close: close *harvests + tidies*, housekeeping *clears the house*, **Sprint-Prep loads forward** into the next sprint. Runs **after the `housekeeping-before-sprint` gate is satisfied** (post-close, post-housekeeping) and **before the next kickoff handoff (§2).** Steps execute in order, each with an owner — a fixed runbook so the boundary is deterministic, not improvised:

1. **Gate check** (qbp-architecture). Confirm `housekeeping-before-sprint` is actually *done*, not just satisfiable — housekeeping-labeled items resolved + the 10-addendum compile cleared for anything the next sprint touches. Prep does not start until the house is clean.
1a. **Spike harvest** (qbp-architecture; Herschel tracks). Walk every spike round that exited since the last prep (the burndown meta, e.g. inter#224, plus the weave's spike queue). For each one, check that:
   - every finding has its **planning disposition** (inter#194 § Spike exit → planning);
   - every **theory write-back** row (forging doc §3 rule 7) is merged or filed with a single owner;
   - every E-grade move is notary-verified or queued for notary;
   - the originator got the result back.

   Post the check on the weave issue. It runs before step 2, so its gap and strike dispositions land in the backlog that step 2 fills. **A spike with a missing disposition or write-back blocks this prep until it's filed.** "No spikes exited" is a valid outcome. *(Beekeeper-directed 2026-10-29, inter#246. This step was cited by inter#194 but missing from this runbook until now.)*
2. **Backlog fill + weave issue + retrospective issue** (qbp-architecture authors; Herschel lays it into each seat's starting queue). File the sprint's **weave issue** (`Sprint N+1 weave`, forging doc §1c): every warp and weft thread linked to its issues, and every lock linked. **Herschel then creates a GitHub milestone for each lock** on its home repo and attaches the issues; strike-retro reports (R7) land on it as comments. **Herschel also creates the `sprint-N+1` channel and one `sN+1-tM-<short-name>` thread channel per thread** on sessionbridge (inter#268 addendum naming). The weave brief is posted at the §2 kickoff, not here. Then file the sprint's **tracked retrospective issue** (title `Sprint N+1 retrospective`, owner qbp-architecture, labelled with the sprint label, e.g. `Sprint 3`). It's closed by §Sprint-Close step 4, so the retrospective is a scheduled, visible event and not only a runbook step at close (inter#177). Issue the Sprint-N+1 backlog **from the *updated* architecture + roadmap** (`workspace-roadmap.md`), so each seat wakes into a defined backlog, not a blank prompt. This is where staged sub-issues that have come in-scope get filed (e.g. per-seat sub-issues from a design spike once its gate nears). The backlog is expressed as **threads** (forging doc §1a), each converting into strikes once its executable specification is fully defined. How threads convert into strikes and Strike Records follows inter#161 once ratified, including its proposed warp/weft orientation. **Continuing forgings:** any forging that carries into Sprint N+1 gets an explicit **§5 handoff to @herschel**: its thread map, open gates and critical-path seats. (Process notes C10: Criticality v1 ran without one, and a duplicate issue and two dark seats went unnoticed.)
3. **Resume checkpoint** (each seat). Every seat writes its current state + its starting-queue tasks to its `RESUME.md` (per `best-practices/RESUME-template.md`) so the reload in step 5 is lossless.
4. **Persona / wisdom update** (each seat; qbp-architecture coherence-ratifies). Each seat updates its OWN persona/launch doc with the wisdom + processes it actually accumulated — the seat-level analogue of §Sprint-Close's builder-learnings harvest. This is the standing quality-compounding step: done *every* prep, so persona quality rises sprint over sprint (the learnings flow back into who each seat is, not just into builders). "No new wisdom" is a valid outcome.
4a. **Model-routing re-confirmation** (@nugent runs it; @deming capacity-gates it; the beekeeper approves any routing change). *Beekeeper-directed 2026-10-24 (inter#130): "new models are coming out so fast."* This is a token-frugal **confirmation**, not a discovery study, re-run **every prep**:
   - **Two triggers.**
     - (1) Every prep, as above.
     - (2) **Whenever the beekeeper notices a model change at any provider**, e.g. a new Claude or Gemini release. This trigger stands on its own and does not wait for sprint prep (beekeeper, 2026-11-22).
   - **Trigger check first.** If no provider we use has released a new model or version since the last check, record "no new models since <date>" and skip the run. That's a valid outcome.
   - **Gemini is included.** Gemini isn't a seat, so it isn't in the anchor-task run. Its table of record is Nidavellir `ops/model-routing/gemini-profiles.json` (Nidavellir#147), which maps profile to model. To check it:
     - confirm the candidates with `models.list` on the federation key;
     - smoke-test them;
     - propose the diff for beekeeper approval.

     A review gate follows the **review tier**, not the work type: a T3 review uses `profile=t3`, and T2 and below use `profile=t2`. A "Gemini signed" record cites the model stamp at the end of Gemini's answer.
   - **Anchor tasks, programmatically graded, never by an LLM judge** (the inter#130 Option-B set):
     - T1, relevance-filter (worker/sweep tier);
     - T2, coding-with-tests (coding tier);
     - T3, one proof-grade calibration node (proof tier). The 2026-09-30 octonion node, `INSIGHT-octonion-quaternion-branching`, is the reference.
   - **The token ceiling is enforced, not advisory.** The run aborts at the pre-stated budget. That's the inter#130 AC2 lesson: 1.32M tokens against a ~1M ceiling.
   - **Output:** the routing table (tier → model and effort), diffed against the current one, plus cost per correct answer for each candidate. Post it on the sprint's weave issue. **A routing change applies at step 5 (Reload)**, only after the beekeeper approves it.
   - **Current routing of record.**
     - **Claude:** the inter#130 tiers (2026-10-24), with every Sonnet 5 seat moved to **Sonnet 5.5** on 2026-11-13 by beekeeper direction (Nidavellir `ops/model-routing/README.md`): Haiku 4.5 for sweep, Sonnet 5.5 for coding and proof, and Opus 5.5 for architecture and judgment (as policy). cartan stays on Opus 5.5 until Fable 5.2 is approved.
     - **Gemini (beekeeper, 2026-11-22):** Gemini 4 Neon for theory, Tier 3 review and conversation (the default); Carbon for spike thinking; Hydrogen for Tier 2 and below.
   - **Open candidate for the Sprint 4 prep run:** Fable 5.2 (`claude-fable-5-2`) for the proof tier (T3 anchor). Its ID answers on our account. Note that the CLI 2.1.318 `fable` alias still resolves to 5.1, so the run must pin the full ID.
5. **Reload** (deming/devops executes; each seat resumes). Restart every seat fresh — which **loads any pending code deploy automatically.** The reload is **staged**, not all-at-once: seats come back in stages per deming's relaunch runbook, under the inter#92 stagger and the box's capacity (the 2026-10-07 crash → staged Stage 1–4 relaunch is the reference run). This is the **deploy-propagation point**: a merged fix (e.g. a sessionbridge server change) goes live for all seats *here*, with no surgical mid-sprint reconnect. Each seat comes back on new code + its updated persona + its RESUME.md queue, and resumes from RESUME.md.
6. **Verify + hand to kickoff** (deming health-sweep; qbp-architecture). Post-reload babysit-the-team sweep (every seat grounded + registered + wake waiter armed **and verified live**, per inter#157's `wake-wait.sh` and the inter#91 liveness check, because an armed waiter is not necessarily a live one + responsive), confirm each picked up its backlog, then the kickoff handoff (§2) fires → Sprint N+1 begins.

The federation picks this up because each step names an owner and steps 2 + 6 are the queue/communication events seats wake into. **Deploys always ride the next Sprint-Prep reload** — the standing answer to "how does a merged fix reach every seat on the active Seat Charter" (no surgical reconnect, ever). Crash-durable via the always-loaded lifecycle rule + this on-disk runbook.

---

### During the sprint: a notarisation request for a blocker (inter#239 R9)

A seat whose sprint work is **blocked on a claim not being notarised** doesn't wait for the next close (step 3a):

1. **It posts `NOTARY-REQUEST (blocker)` to @qbp-architecture**, with the claim or anchor id, the blocked issue or PR, and why the current PA isn't enough. It cites the record; it doesn't argue.
2. **qbp-architecture triages it** within the §2.i SLA: is it really a blocker, is it on the critical path or in a release closure, and which dependency floors must be notarised first? It then accepts, redirects, or declines with a reason.
3. **On accept,** a `notary-request` is filed in the canonical format (confluent-trust `notary-request.schema.json` v1.3, `reason: blocker`) and **linked as blocked-by** on the blocked item. It goes through notary#3's machinery once that lands; until then it's a manual issue labelled `notary-request`.
4. **notary-implementor** takes blocker requests **ahead of** the step-3a queue, floors first, in the same cycle (§2.i), and closes the request with a link to the evidence. Listing open blocker requests is part of its persona §0 boot.
5. **Herschel tracks it on the sprint weave** as a blocked-by edge. An overdue blocker request goes on Herschel's needs-beekeeper queue.

## 4. Cross-repo review handling — the bottleneck pattern

This is the most operationally costly federation pattern. Herschel owns it.

### 4.1 The bottleneck pattern

Federation repos require cross-repo reviews per the §I4 reader-list contract (D5):
- Wyrd PR → bma-implementor, cth-implementor, contextus-impl, qbp-cu-implementor reads
- BMA spec PR → bma + bma-implementor + Marcy reads
- CTH inventory PR → cth-implementor + qbp-implementor reads
- Etc.

Pattern when broken:
1. Author opens PR on Repo X
2. Reviewer from Repo Y needs to read
3. Reviewer doesn't poll Repo X's notifications (cross-repo silos)
4. PR sits hours/days
5. Beekeeper or qbp-architecture pings manually

### 4.2 Herschel's cross-repo review duties

**Watch the queue:**

```bash
# Herschel runs periodically (e.g., every 2 polling cycles = 4 min during active sprint):
gh search prs --owner JamesPagetButler --state open --json number,title,repository,createdAt,reviewRequests
```

For each open PR, compute:
- Age (now - createdAt)
- Reviewer list (from PR + applicable §I4 D5 reader-list)
- Tier (T1 / T2 / T3 from project board or PR labels)

**SLA detection:**

| Tier | Expected review-cycle | Stall threshold |
|---|---|---|
| T1 (docs/workflow) | 1 work cycle | >4h since open with no review |
| T2 (proofs/impl) | 1-2 work cycles | >12h since open with no review |
| T3 (paper/spec) | 2-3 work cycles | >24h since open with no review |

When stall threshold crossed:

```
## @reviewer-name — PR #N stall ping

PR #N (<title>) opened <age> ago. Per §I4 D5 reader-list, your review is in the path.

Tier: TX
Estimated review cost (six-category checklist per code-review-best-practices): ~N min for T1; ~N min for T2; ~N min for T3.

Specific asks for this PR (from PR description / author's notes):
- <ask>

If you can land the read this work cycle, the dependency chain unblocks: <list of who else is waiting>.

If you're blocked on reading (need context, can't access something), surface here and Herschel routes.

— @herschel
```

If 3 pings over 48h with no response, escalate to beekeeper.

### 4.3 PR-open posting convention

Authors help Herschel + reviewers by posting briefly when opening a PR:

```
## PR opened: <repo>#<num> <title>

Tier: TX
Required reviewers (§I4 D5): @reviewer-1 @reviewer-2 @reviewer-3
Estimated review cost: ~N min per reviewer
Sprint: <Sprint N> or out-of-sprint
Dependencies (who's waiting downstream): <list>

Six-category checklist anchors:
- Correctness: <how to verify>
- Tests: <test that proves the fix>
- Security: N/A or <surface>
- Performance: N/A or <surface>
- Maintainability: <link to existing patterns>
- Architecture: <design doc / ADR cite>

— <author>
```

This 8-line convention eliminates the "what's this PR want from me?" reviewer overhead. Herschel detects PR-open events without it but the convention makes the cycle faster.

### 4.4 Stale-poll detection (already-known pattern)

Recorded 2026-05-14 incident: qbp-implementor posted PR #417 concern after qbp-oppenheimer's seq=36 explained PR #417 → #419 → merged. Herschel surfaces stale-poll patterns:

```
## @instance — stale-poll surfacing

Your seq=N response (timestamp T) references state from seq=M-N (timestamp T-N hours).

Upstream updated at seq=M+1 (timestamp T-Δ): <one-line summary of what changed>.

Please reconcile your response with the updated state. If your conclusion still holds, ack here so the thread doesn't loop.

— @herschel
```

Herschel only does this when the upstream change is clearly relevant to the response (not for every poll-window gap).

---

## 5. Substantial sprint progress — the qualitative goal

Per beekeeper directive 2026-05-14: **"each sprint should substantially move the project forward."**

Herschel's sprint-close report uses these criteria for "substantial":

| Substantial-progress signal | Test |
|---|---|
| Phase boundary crossed | Did Sprint N move any project from Crawl→Toddle or Toddle→Walk? |
| Gate criteria met | Were any roadmap §6 gate criteria satisfied (workspace-roadmap.md format)? |
| Cross-cutting blocker resolved | Was any pre-sprint OD-NN or D-decision-pending item closed? |
| New baseline established | Was a new spec/ADR/policy ratified that downstream sprints inherit? |
| Federation tenancy advanced | Did a tenant cross a tenancy lifecycle phase (Bootstrap → Steady-state per Contextus tenancy-pattern §2)? |

Sprint-close report cites which signals applied. If zero substantial-progress signals: that's a strategic problem — Herschel escalates to qbp-architecture for retrospective + scope recalibration.

---

## 6. Herschel does not author this protocol — qbp-architecture does

This doc is qbp-architecture work product (architectural synthesis = Opus-shape). Herschel reads it at session start; applies the templates; escalates per the criteria.

Updates to this protocol require qbp-architecture or beekeeper to author.

---

## 7. Cross-reference index

| Doc | Role |
|---|---|
| `~/Documents/inter/herschel-role-definition.md` | Herschel's responsibilities + escalation criteria |
| `~/Documents/inter/herschel-launch-prompt.md` | Paste-able launcher for the Herschel Sonnet session |
| `~/Documents/inter/BMA-BADASS.md` | Dashboard Herschel maintains |
| `~/Documents/inter/best-practices/code-review-best-practices.md` | Six-category checklist Herschel cites for review-cost estimates |
| `~/Documents/inter/best-practices/project-management-best-practices.md` | PM conventions Herschel applies |
| `~/.claude/projects/-home-prime-Documents/memory/feedback_herschel_pattern.md` | Memory pointer |

---

*Sprint Handoff Protocol v0.1 | 2026-05-14*
*Co-Authored-By: James Paget Butler (Beekeeper)*
*Co-Authored-By: Claude Opus 4.7 (qbp-architecture)*
