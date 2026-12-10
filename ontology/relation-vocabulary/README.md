# Relation vocabulary for extracted claims

**Status: v1, design-proposal (napkin).** The design surface is inter#300. This is the shared vocabulary that the extractor, every grader and the hypergraph use for claims extracted from papers (`subject` / `relation_type` / `object` / `modality` / `locator`). It exists because round 1 of the seed-corpus spike left every relation undefined, and that was the main cause of grader disagreement (inter#300, RCA H1).

## Versions

| Version | Role | Status |
|---|---|---|
| **v1** (`v1/`) | baseline for round 1.1 of the seed-corpus spike | 10 definitions signed by qbp-oppenheimer (rev 3, 2026-11-17) |
| **v2** (`v2/`) | baseline for round 2: v1 refined from the round 1.1 report | **SIGNED rev 1** by qbp-oppenheimer, 2026-11-30 (inter#318 issuecomment-7266696737); changes and evidence in `v2/CHANGES-v2.md` |
| **v3** (`v3/`) | **Round 1.2's baseline.** v2 plus signs and three signed physics relations (`predicts`, `agrees-with`, `excludes`). `contradicts` is pending (`v3/pending-types-v3.md`) | **SIGNED rev 1** by qbp-oppenheimer, 2026-11-30 (inter#318 issuecomment-7267230521); `v3/CHANGES-v3.md` |
| **v3.1** (`v3.1/`) | v3 plus two **causal** relations from round 1.2a's vocabulary scan: `enhances` (+1) and `suppresses` (−1), on a separate causal sign channel. `contradicts` stays pending (`v3/pending-types-v3.md`) | **SIGNED rev 0** by qbp-oppenheimer, 2026-11-30 (spike-seed-corpus-s4 seq 749); `v3.1/CHANGES-v3.1.md` |

**How versions are made** (beekeeper direction, 2026-11-23). Each version is fixed before the round that uses it, and that round runs against its pinned shas. The next version is refined from that round's final report, through fix rounds on this PR, and becomes the baseline for the next round. A version is never edited in place once a round has pinned it. A refinement is a new `vN/` directory, and the change log below says what changed and which round's evidence drove it.

## v1 files (copied byte for byte from inter `abce440`, branch `contextus-impl/seed-corpus-r11-gate2`)

| File | What it is | sha256 |
|---|---|---|
| `relation-definitions-v1-SIGNED.md` | **The source of truth.** Six-part definitions (meaning, kinds, direction, admissibility test, examples plus a near-miss, boundary) for the 10 relation types | `ea3f245e3794afbf11c2759459a44aab3a52ab90b49716f80f3ddd9420e0f2d4` |
| `relation-types-v1.yaml` | Mechanical facts only: arity, symmetry, sense values, tail kinds, canonical rewrites, the has-property guard. It holds no prose copy of the definitions | `edc8fd5fcd35d254c716c1f094503727ca4306b50d974884d3bc67eb578e8d13` |
| `relation-types-v1.json` | Generated canonical projection of the registry | `f0e2ca9d71b13516bc8ca3ab8f68a41ac8831accc06a5b215ad6b55573f4ad89` |
| `relation-rubric-v1.txt` | Generated rubric given to every rater. Each signed section is sliced byte-exact from the signed doc | `f950c385c016e8c0b23b6e8e8941d0448fcb049a31eb7fa404f3ed7f1b4eed23` |

The YAML's `source_file` names the spike-branch path, because that is where the generator ran. The shas above are what a round pins.

**The 10 types:** `proves`, `has-property`, `defines`, `depends-on` (n-ary), `generalises` (`specialises` is rewritten to it), `equivalent-to`, `subobject-of`, `counterexample-to`, `conjectures`, `uses-technique`. **Modality is never a relation:** `cites` is rejected.

**What stays on the spike branch** (spike rule 1): the generator, the validator and their tests. They are spike code. These files are their output, plus the signed source. The §I4 on gate 2 is inter#300 issuecomment-7108287804.

## v2 files

| File | What it is | sha256 |
|---|---|---|
| `relation-definitions-v2-SIGNED.md` | **The source of truth for round 2.** Signed rev 1 | `b8d57caf3ae219714f1eb285c03a17542414ea5180e65322646ff6558add4998` |
| `relation-types-v2.yaml` | The v1 mechanical facts, unchanged; only the source pin moves | `a78cfc45b6908587d864c8daff40f741a84e659b3c145ab7f33599685f1f1ad0` |
| `relation-types-v2.json` | Generated | `6ee50fcd4adb6b93b6b2a486b8cd0e83fb1dbef98ea48be4716c6e54a91c8b30` |
| `relation-rubric-v2.txt` | Generated rubric for every rater (`RUBRIC-ID: relation-types-v2`) | `ec4e40b2bd86015eca66f685916308092e013349b1ff9c03def073e99eb1ce0f` |
| `CHANGES-v2.md` | The 12 changes, each with its evidence, plus the rev 1 fixes | `15d45553d6247ea4ff101494a35937dc4321e50a8a5c313a9f746511e90c5fe5` |

**How the v2 files were generated.** The spike-branch generator was run unchanged, through a wrapper, `r1.1/relation_registry_gen_v2.py`, on the spike branch. The wrapper points the generator's paths at `v2/`, and relabels its fixed `relation-types-v1` rubric ID as `-v2`. The generator's own `check` passes: the source sha matches, all 10 sections are present and the projections are current.

## v3 files (round 1.2 pins)

| File | sha256 |
|---|---|
| `relation-definitions-v3-SIGNED.md` | `9d2ba3f8917eabb9777dd3a2fbcf08e5426a237b62f6dac941dab0f5a3295ad6` |
| `relation-types-v3.yaml` | `f56300ff3d6c761dd94db27276d904c6591ece9892362090f0f6eb2d41202f07` |
| `relation-types-v3.json` | `ccaa5f2a1d7d9255fc75936d4bb72538370e4c1a30645a2f62d0caaa47253144` |
| `relation-rubric-v3.txt` | `8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd` |
| `pending-types-v3.md` | `bb632a0388690245c6be99cc17ff8129b70846740c9ebafeffe61cf94af6dd0e` |
| `CHANGES-v3.md` | `ca1273b2a1e307f2c5256aa0c728da277a3c6042b2c487b6d239b5a6f4c9df0a` |

Generated the same way as v2. The wrapper is `r1.1/relation_registry_gen_v3.py` on the spike branch.

## v3.1 files

| File | sha256 |
|---|---|
| `relation-definitions-v3.1-SIGNED.md` | `8afaec6668d9616c959f720a2863e2ad51869ac1cf196c395d416fca0e57b28d` |
| `relation-types-v3.1.yaml` | `f9b6912b793bcef18ef57f923801b455d126127e4d459405e59e3342d5a48aad` |
| `relation-types-v3.1.json` | `c27ccbe9bd6068ce1a655a00709593b395e15db122e9e2aef70d017f8d61f0a4` |
| `relation-rubric-v3.1.txt` | `fd9571d4ad4ef19d3236f31b9af62b8de84aa411b8c31c6f1e2fc83f8e8a3829` |
| `CHANGES-v3.1.md` | `17fa67638d0788ccb4a455f0b2252e788e1e66afe39ec36091bb0dd48fe7a9aa` |

`contradicts` stays in `v3/pending-types-v3.md` (unchanged, `bb632a03…dd0e`). Generated the same way as v3. The wrapper is `r1.1/relation_registry_gen_v3_1.py` on the spike branch (`04f7189`).

## Known open items (to be decided by round 1.1 data, not guessed)
- The has-property "dumping ground" threshold (~30%) is a review flag only, never a gate (settled-at-signing ii).
- `quote` becomes a required field in the round 1.2 extraction schema, not in 1.1.
- An external-declaration object kind (a Mathlib name plus a commit pin) for `equivalent-to` / `specialises`, raised on inter#300 for inter#317. This is a D1 question for edda-implementor.
- Physics relations (`predicts`, `constrains`, `measures`) are inter#300 Q2 and not yet in the vocabulary.

## Change log
- **v2** (DRAFT rev 0, 2026-11-29; not yet signed). Adds conventions for noun-phrase statements, labels, equations-only passages, locators (including cross-references), evidence sized to the claim, the precedence order, and the flip rule. Admits both `defines` shapes. Adds hypothesis premises to `depends-on`, and treats defined notions as objects for `generalises`. Evidence: the round 1.1 report (inter `1ef3fb7`), the L5 answers and the L2–L5 record (`spikes/run1/s5_r1.1_l2/`). Twelve changes, each with its evidence, in `v2/CHANGES-v2.md`.
- **v1** (2026-11-17, signed). Starts from round 1's nine relations. It adds `has-property` and `subobject-of`, removes `cites` (a modality), and turns the six RCA rules (R-defines, R-proves, R-depends-on, R-vocab, R-locator, R-specialises) into admissibility tests. Evidence: the round-1 RCA, `spikes/run1/rca/RCA-SUMMARY.md` at inter `d13cd9c`.
