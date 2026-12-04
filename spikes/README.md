# `spikes/`: every spike's record, one folder per spike, one subfolder per round

A **spike** is a time-boxed probe that answers one uncertain question. Its code is disposable; its **learning** is kept. This folder is where that learning lives, in one common place (beekeeper direction, 2026-11-30: *"use the spikes folder to collect each spikes information, we would then have sub folders for each round, this way they are in a common location"*).

## Layout

```
spikes/
  README.md              this index
  token-ledger.md        estimate vs actual for every token line, across all spikes
  reviews/               dated one-off spike reviews (see below)
  <spike-slug>/
    README.md            the question, the roles, a table of rounds with links
    <round>/             r1, r1.1, r1.2a, ...
      prereg/            DRAFT, FROZEN, amendments, prompts
      results/           one note per pilot, written as each finishes
      report.md          the round report
```

- **Main holds the records:** READMEs, pre-registrations, results notes, reports and the ledger.
- **The spike branch holds the same paths plus the code and data.** Spike code never reaches main (spike rule 1, `best-practices/forging-spikes-strikes-executable-specs.md` §3).
- A record keeps its original filename inside its round folder, so citations by name and sha still match.
- Files under active review are not moved until the review closes.

## Spikes

| Spike | Question | Rounds | Status | Latest record |
|---|---|---|---|---|
| [`contextus-seed-corpus/`](contextus-seed-corpus/README.md) | Can claims extracted from papers be graded reliably and loaded onto the hypergraph, with signed relations that expose frustration? | r1, r1.1, r1.2a | r1.2a in progress (pre-reg on its branch) | [r1.1 report](contextus-seed-corpus/r1.1/report.md) |

## Spike reviews (`reviews/`)

A **spike review** is a durable write-up of a spike run outside the normal sprint/PR flow, usually by the beekeeper with a model (Gemini, Claude). The spike's own artifacts often live wherever they were made. The review:

- states what the spike was and where its artifacts are;
- assesses the work honestly (coherence, and the epistemic status of each claim under the four-bucket / decision-boundary discipline: `conversation-modus-operandi.md` §10b, `decision-boundary.md`);
- separates what is *grounded* from what is *napkin* or *over-claimed*;
- frames what, if anything, should graduate into federation work (an issue, a proof obligation, a conversation).

A spike review is **not a ratification**. It is a review artifact, so a promising spike can be picked up deliberately, and an over-claimed one caught, rather than either vanishing or leaking unearned status into the record.

**Convention:** one file per review in `reviews/`, dated `YYYY-MM-DD-<slug>-spike-review.md`. Name the reviewer and the source artifacts, sort the claims into buckets, and end with the concrete next step (or "park it").

| Review | Date |
|---|---|
| [Black-hole formation](reviews/2026-09-19-black-hole-formation-spike-review.md) | 2026-09-19 |
