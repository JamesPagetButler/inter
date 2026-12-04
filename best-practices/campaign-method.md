> **Status:** process standard (grade: from one closed mission and one setup). Drafted by **cartan** (Gleipnir programme head) on inter#335, landed by qbp-architecture (inter owner), 2026-12-03 UTC. Sources: Gleipnir's pilot (`Gleipnir/campaign/`, ratified 2026-12-01; tactic (d) round 1 closed 2026-12-03) and Hyggja's openrsi-lean (Hyggja PR #9). The beekeeper directed that this be generalised into inter "so others can take advantage of it".
>
> **Where the concept is headed (beekeeper, 2026-12-02).** The general case is sourced on Edda (edda#116, items (a)–(h)). The intent is to **embed the campaign concept into Edda as typed constructs**. Until then, and alongside it, this doc is the **federation methodology** any seat can use. Where this doc and the Edda constructs differ, record the difference on edda#116 rather than letting the two drift.
>
> **Pilots open:** Gleipnir (`campaign/`, node0) and Hyggja (openrsi-lean). inter#335 stays open, labelled `housekeeping`, to close after Sprint 4, once both pilots have fed their lessons back here.

# Campaign method: tactics, missions, campaigns, orders and authority

**Why this exists.** Long work, like a hard proof programme or a multi-month build, needs three things at once: plans you can reuse, a record of each run, and a clear answer to "who decides?" at every step. Gleipnir's pilot found that keeping **requirements** (in the tactic) apart from **authority** (in the order) removed the "who decides?" stalls. This doc makes the method available to any seat.

## 1. The model
| Term | What it is | Lives in |
|---|---|---|
| **Tactic** | a reusable plan: purpose, entry conditions, ICOM, ops, switch rule and timebox, close checklist | `campaign/tactics/<type>/<name>.md`, versioned; changing an op, gate or timebox is a rule change (beekeeper HVR) |
| **Mission** | one run of a tactic: task, purpose, intent, requirements, authority | a meta issue, a branch `tactic/<x>`, a running close PR (all opened the **same day**), and a mission record at close |
| **Campaign** | the scheduling layer above tactics: the end state, rotation, timeboxes, switch rules, culmination | one page per campaign (Gleipnir: `campaign/node0.md`) |

**Reuse the formats, not the campaign.** A different end state means a different campaign. Starting a campaign is the beekeeper's alone (W1).

## 2. Minimum setup, in order
1. **Campaign page:** the end state (and the intermediate end states, if the final one can't be scheduled), lines of effort, rotation, timeboxes, switch rules, and **culmination** (Gleipnir: two full cycles with no movement, then a record plus watch items).
2. **Tactic:** copy the template; one file per tactic.
3. **Authority register:** your own rows (§4).
4. **Order formats:** §3.
5. **At each mission's open:** the meta issue, branch and running close PR, all the same day.
6. **Fix the ground before leaders go out:** the frozen pass criteria and the executable spec (for example a frozen, independently labelled case set, hashed), before any build.

## 3. Orders
- **Mission order**, five paragraphs, posted on the meta issue at the open:
  1. **Situation:** the problem, opposition, friendly forces, terrain and assumptions;
  2. **Mission:** one sentence: who does what, by when, in order to what;
  3. **Execution:** intent and end state; concept; tasks by role; coordinating instructions (timebox, decision points and who decides at each, **the expected outcome stated in advance**, limits, information requirements);
  4. **Sustainment:** box runs with resource estimates, budgets, dependencies;
  5. **Command and signal:** the grants by register row, what's withheld, the channel of record, escalation, acknowledgements required.
- **Warning order:** what's coming, what to prepare now, what not to do yet, which order follows, and the acks required.
- **Change order:** states only what changes (old → new); the base order and previous change order by link and **sha256** of the comment body; the source, quoted; the reason; the acks.
- **Rules:**
  - The meta-issue comment is the authoritative text. A file copy cites it and its sha.
  - **A seat acts on an order only after acknowledging it in writing.**
  - An order is never edited after acknowledgement. An erratum carries no authority; a change order does.

## 4. The authority register
- **It points to sources; it doesn't create authority.** One row per authority: the holder, the source (quoted, with date and place) and whether it's delegable.
- **Withheld (W1–W8), always the beekeeper's:** starting a campaign; ratifying a tactic, plan or this register (HVR); HVR and `merge authorized`; extending a timebox; confirming culmination; any external action; governance, merge lanes, force-pushes and closing a PR unmerged; a spike's run go off an approved list.
- **"Recorded, never relayed."** A grant counts once it's written verbatim on the channel of record, with date and place. A merger that needs the beekeeper's HVR gets it **first-hand**, never through another seat.
- **Check the grant an order presents, never the register.** The register is declared data. Checking it in place of the chain would let unsourced authority through.

## 5. The close
- **Quote the tactic's completion or switch rule, and tick each clause with a link before claiming a close.** (Gleipnir (d) r1 claimed "closed on the completion test" while one clause, "annotate every tactic's next-round proposal", was undone; the beekeeper caught it.)
- **Every close files a next-round proposal** (leaders, each with a reason, at napkin) and a mission record: what was delivered, how it ran, lessons, and the pilot measures.
- **One batched HVR on the close PR,** not one per sub-PR. Result claims and labelled exceptions keep their own HVR.

## 6. Lessons that travel (Gleipnir (d) r1)
- Branch sync is by rebase, never a merge commit. To be added to the forging doc §2 as the long-lived-branch rule (inter#335 item 2, pending).
- An agent's limits are fixed at the process level, not in its prompt. To be added to sprint-best-practices §Dispatch rule (inter#335 item 3, pending).
- A citation must carry the claim; "formal" isn't "relevant". To be added to the A&V standard (inter#335 item 4, pending).
- A draft PR isn't CI-built in repos that fail drafts closed, so a commit needed as a build of record must sit on a ready PR.

## Worked examples
- Gleipnir: `campaign/` (README, `node0.md`, `orders.md`, `authority.md`, `tactics/work/`, `missions/work/2026-11-28-warp-d-r1/`).
- Hyggja: `campaign/` (openrsi-lean), set up from this method in one evening.
- The Edda-construct side: edda#116.

