# Round 1.1 L4 alternate-panelist reading — cth-implementor

Independent, unexposed reading of `l4_packet_v2.md` (`434de46d…3b2d`) against
`vocab/relation-rubric-v1.txt` (`f950c385…ed23`), the `plan/session_<k>.items.txt`
claim blocks, and the full `s5_grader_inputs_A2/<paper>.grader_input.txt` files
where the session excerpt was ambiguous. No other L3/L4 record, and no
`spike-seed-corpus-s4` channel history, was opened.

Six grades, precedence `not-in-paper > wrong-relation > wrong-direction >
wrong-modality > wrong-locator, else faithful`. Where more than one defect is
genuinely present, the single highest-precedence one is reported per that
rule, not the "deepest" one.

One recurring, structural finding surfaced repeatedly enough to state once,
up front, rather than 12 times below: **a `defines`/`depends-on` claim with
`modality: stated`, whose only given source is a bare run of numbered
equations with zero connecting prose anywhere nearby (confirmed against the
full grader input, not just the session excerpt), fails that relation's own
admissibility test — the test explicitly requires a quotable sentence
("quote the sentence(s) that invoke each premise" for `depends-on`; a
`Definition`/`:=`/"we call" for `defines`) — regardless of whether the
underlying mathematics is true. `quote` is defined as "checked mechanically
against the source" (Field Conventions); mechanically checking a *relation
between* two equations, or a *name for* one, against a source that contains
no words at all cannot succeed, however obvious the math is to a human
reader doing it themselves. This affects A3–A8 and B2–B7 below (12 of 26
items) and should be adopted as a standing rule, not re-litigated per item.

A second, independently recurring finding: four items (A13, B1, B10, B11,
B12) turn on whether `defines`' Kinds field — "subject is the defining
statement … **or the defined term**" — licenses the defined term itself as
subject. Every one of the rubric's own worked examples (§3.5 a, b) uses the
definer (a numbered Definition or an external source) as subject, never the
bare term; the verb "defines" semantically wants an agent-subject; and this
exact clause caused a live verifier/checker split within the packet itself
(W7160385925 n10 vs n11). I read it as **not** licensing term-as-subject —
see the proposed rule below — and this should probably be an edit to the
rubric text itself, not just a per-item ruling.

## A. Rule-meaning at L2 (13)

### 1. W1820708574 n3
**grade:** wrong-relation
**clause:** §6.2 Kinds (`generalises`/`specialises` requires both sides to
be results, theories or constructions, not plain objects) + §6 Boundary
("with `subobject-of`, see above"). "Left fibration" and "cocartesian
fibration" are object-classes; the passage's own wording — "these assemble
into the full subcategory ℒℱib(ℬ) ⊂ coCFib(ℬ)" — types this as
`subobject-of` (§7), mirroring the rubric's own worked example 7.5(b)
(`Solid subobject-of Cond(Ab)`, "full subcategory") almost exactly.
**proposed_rule_if_ambiguous:** a named class of categorical structures
characterised by an added hypothesis on a broader class (e.g. "left
fibration" as "cocartesian fibration + extra condition") is an object-kind,
not a result/theory/construction, for `generalises`/`specialises`'s Kinds
test — type the inclusion `subobject-of` (or `has-property`) when the
passage states it as such, per §7.

### 2. W1820708574 n10
**grade:** faithful
**clause:** §5.1 Meaning ("the statement or proof of the head result uses
… the tail premises") + §5.5 Example (a) (`theory of solid abelian groups
← {Nöbeling's theorem}`, sourced from an Abstract, not a proof body).
"The observations of 1.2 and 1.3 form the foundations of the … theory of
∞-operads … introduced … in [Lur14]" is structurally the same claim shape
as the verified example — a theory-head, a foundational-ingredient tail,
asserted outside any specific proof. The checker's "not a step of a proof"
objection reads the admissibility test too narrowly: §5.1 explicitly allows
"the statement **or** proof" of the head, and the rubric's own precedent is
not sourced from a proof either.
**proposed_rule_if_ambiguous:** when the head of a `depends-on` claim is a
*theory* (not a single proof), the test is "is this premise asserted as
foundational to the theory," not literally "is this inside a proof step" —
"X forms the foundations of theory Y" is equivalent in strength to the
rubric's own "X is a crucial ingredient in Y."

### 3. W2085099209 n5
**grade:** not-in-paper (see standing finding above)
**clause:** §3.4 admissibility test + Field Conventions (`quote` checked
mechanically against the source). Eq. (70)-(76) is a bare equation run; no
sentence anywhere asserts that Δ is being introduced (`:=`, "we call", or
a Definition). The claim is mathematically true (Δ⁻¹ first appears in
(75)) but nothing in the given source *states* it.
**proposed_rule_if_ambiguous:** see the standing rule above.

### 4. W2085099209 n10
**grade:** not-in-paper
**clause:** same as #3 — Eq. (72)/(73) are two bare, adjacent display
equations with no connecting sentence; `depends-on`'s own admissibility
test requires a quotable invoking sentence, which doesn't exist here even
though integrating (72) does yield (73).
**proposed_rule_if_ambiguous:** standing rule above.

### 5. W2085099209 n11
**grade:** not-in-paper
**clause:** same as #3/#4, and additionally one of the two claimed tail
premises (Eq. 42) is not even present in the given excerpt or the full
grader input's visible window around it.
**proposed_rule_if_ambiguous:** standing rule above.

### 6. W2085099209 n13
**grade:** not-in-paper
**clause:** same pattern — Eq. (78)-(86) bare equations, no sentence
asserting the (k−12)-factor propagation the claim describes.
**proposed_rule_if_ambiguous:** standing rule above.

### 7. W2085099209 n15
**grade:** not-in-paper
**clause:** same pattern, Eq. (70)-(76) bare equations.
**proposed_rule_if_ambiguous:** standing rule above.

### 8. W2085099209 n19
**grade:** not-in-paper
**clause:** same pattern, Eq. (78)-(86) bare equations.
**proposed_rule_if_ambiguous:** standing rule above.

### 9. W2985524293 n2
**grade:** wrong-direction
**clause:** §5.5 Near-miss + Example (b) — this is *exactly* the rubric's
own RCA item 16: `AC G_2-instanton ← {"A_∞ is NK instanton"}` is the
near-miss (a consequence extracted as if it were a premise); the verified
fix is direction-only: `"A_∞ is a nearly-Kähler instanton" (Remark 4.7) ←
{[35, Proposition 3]}`. Once direction is corrected the apparent Kinds
problem (subject is an object) disappears too, since the real head becomes
a statement about A_∞, not the object "AC G_2-instanton" itself.
**proposed_rule_if_ambiguous:** when a `depends-on` claim's apparent Kinds
violation (object-as-subject) vanishes once direction is corrected, grade
wrong-direction, not wrong-relation — this is the rubric's own precedent
(RCA item 16), not a new case.

### 10. W2985524293 n20
**grade:** faithful
**clause:** §5.2 Kinds ("the tail is a set of ≥1 premises, each a result,
statement, construction, **hypothesis**, equation label or external
citation") + §5.1 Meaning ("the statement **or** proof of the head …
uses"). `μ ∉ W_crit(P_C)` is literally the stated hypothesis of Theorem
4.10's own Fredholmness assertion — Kinds explicitly lists "hypothesis" as
an allowed tail-member, and Meaning explicitly allows "the statement" (not
only "the proof") as what does the using. The checker's "not a step in a
proof" objection excludes exactly the case Kinds was written to cover.
**proposed_rule_if_ambiguous:** a theorem's own stated hypothesis, used by
its own statement (not necessarily its proof body), is an admissible
`depends-on` tail — don't read "a step of this proof" to exclude the
hypothesis-kind that §5.2 explicitly lists.

### 11. W3158550123 n2
**grade:** wrong-relation
**clause:** §1.2 Kinds (object must be a statement = "a mathematical
assertion") + Field Conventions. "Explicit formula for D_gauge² of a
finite Yang-Mills geometry" is a noun-phrase description of a formula, not
itself an assertion; the genuine assertion Prop. 4.7 proves is the equation
"D_gauge² = Σ…" itself, which belongs in the object field verbatim, not a
label for it.
**proposed_rule_if_ambiguous:** `proves`'s object field must literally be
an assertion (an equation, inequality, or claim) — a noun-phrase label for
a formula or result ("formula for X", "explicit formula for Y") fails
Kinds even when the cited result does state a genuine equation; fix by
extracting the equation itself as the object.

### 12. W3158550123 n15
**grade:** wrong-relation
**clause/rule:** identical pattern and rule to #11 — "formula for the
square D_f² …" is again a noun-phrase label, not the equation itself.

### 13. W4390977661 n2
**grade:** wrong-relation
**clause:** §3.5 Example (b) — this is the rubric's own direct precedent,
same paper, same Remark 0.6, same content: `[Man22] defines "descendable
maps of analytic rings"` is the verified, non-degenerate rewrite of this
exact claim. The claim as extracted here bundles the source into the
subject ("Mann's descendable maps of analytic rings") rather than using
[Man22] (or the bare term) as subject — precisely the degenerate form the
rubric's own example already rewrote.
**proposed_rule_if_ambiguous:** none needed beyond what's already in the
rubric — §3.5(b) already settles this exact claim/paper/locator. A
possessive-attribution subject ("X's Y") that bundles source and term is
always degenerate for `defines`.

## B. Referred by L3 as rule-meaning (13)

### 1. W1820708574 n19
**grade:** wrong-direction
**clause:** §3.3 Direction (definition → term) — see the standing
Kinds/Direction finding above. Subject "JL-p-cartesian edge" is the
defined term, object is the defining content: reversed. A modality defect
(stated vs. cited — "Following [Lur09, Definition 2.4.1.1], we will say
…") is also genuinely present, but wrong-direction outranks wrong-modality
per the stated precedence, so it is reported.
**proposed_rule_if_ambiguous:** when direction and modality defects
co-occur, report the higher-precedence one (wrong-direction) only; don't
treat the lower one as a second finding.

### 2. W2080238236 n8
**grade:** not-in-paper
**clause:** standing finding above, extended to `uses-technique`: the
excerpt (Eq. 5.1-5.5) is a bare equation run with no sentence saying the
expansion is *obtained by* any named method. Independently, even with
prose, the object field ("sum over irreducible representations … with
Fourier coefficients") restates the subject's own formula rather than
naming a method/framework (§10.2 Kinds, §10.5's Dold–Kan near-miss rule),
which is a second, independent defect — but not-in-paper outranks
wrong-relation, so it is reported.
**proposed_rule_if_ambiguous:** standing rule above; additionally, for
`uses-technique`, distinguish a missing-label issue (acceptable paraphrase
of the *subject*, e.g. "Peter-Weyl-type") from the object field failing to
name an actual technique (a genuine Kinds defect) — only the latter would
matter if the former weren't already dispositive.

### 3. W2085099209 n1
**grade:** not-in-paper
**clause:** standing finding above. Additionally: the claimed defined
"term" ("anomaly cancellation condition") is an extractor-invented label
that never appears in the source at all — for `defines` specifically, if
the term-name never appears anywhere, it cannot have been "introduced"
there, which independently confirms not-in-paper over the Kinds-level
wrong-relation diagnosis (the condition's content doesn't introduce any
new symbol — F_i, R, C_α are all already-named).
**proposed_rule_if_ambiguous:** standing rule above.

### 4. W2085099209 n3
**grade:** not-in-paper
**clause/rule:** same as B3 — "G-flux Bianchi identity" never appears in
source; G is already named at Eq. (16), so Eq. (18) is a formula for an
existing quantity, not an introduction, on top of the bare-equations
defect.

### 5. W2085099209 n6
**grade:** not-in-paper
**clause:** standing finding above. (Revised from an initial instinct to
call this `faithful` on the strength of "L is a new symbol here" — true,
but the admissibility test still requires a *quotable* introduction
signal, and Eq. (12)-(14) is a bare equation run with none; "Horava-Witten
11-dimensional action" is itself an extractor-supplied label never used by
the source.)
**proposed_rule_if_ambiguous:** standing rule above — note explicitly that
"this is the symbol's first appearance" is necessary but not sufficient
when the source gives no textual signal of introduction at all.

### 6. W2085099209 n7
**grade:** not-in-paper
**clause/rule:** same as B3/B4 — Eq. (16)/(17) state and then zero a
variation; a vanishing condition on an already-named field is not an
introduction, compounding the bare-equations defect.

### 7. W2085099209 n8
**grade:** not-in-paper
**clause/rule:** identical to B6, one equation narrower (Eq. 17 alone).

### 8. W3162009980 n5
**grade:** wrong-locator
**clause:** §5.4's own treatment of "cf." ("Not a premise: a comparison
('cf.')") generalised: the equivalence's actual asserting words — "the
category of extremally disconnected compact Hausdorff spaces, or
equivalently, of extremally disconnected profinite sets" — sit in the
unnumbered Introduction Definition itself; "Prop. 2.1.2" is reached only
via a "(cf. …)" cross-reference, which the rubric elsewhere treats as a
comparison pointer, not the site of a claim.
**proposed_rule_if_ambiguous:** when a passage reads "X (cf. Prop. N)" and
the asserting words are in *that* passage, the locator is the passage, not
the cross-referenced result — a "cf." pointer is explicitly not where a
claim lives (§5.4).

### 9. W3162009980 n20
**grade:** wrong-locator
**clause/rule:** identical pattern and rule to B8 — same paper, same
"(cf. Prop./Def. N)" shape, same fix.

### 10. W4390977661 n5
**grade:** wrong-direction
**clause:** see the standing Kinds/Direction finding above. Subject
"PCoh(A)" is the term; object is the defining content: reversed per every
rubric worked example.
**proposed_rule_if_ambiguous:** see the standing finding's proposed rubric
edit above.

### 11. W7160385925 n10
**grade:** wrong-direction
**clause:** same standing finding. This is the item where the verifier
explicitly invoked "the rubric's kinds allow the defined term as subject"
to defend `wrong-modality` instead — I read that exact clause as not
licensing it (see standing finding). A genuine secondary modality defect
("Let us recall the definition … [Sch19]" → should be cited) also exists,
but wrong-direction outranks it.
**proposed_rule_if_ambiguous:** the standing finding's rubric-edit
proposal directly resolves this item's live verifier/checker split —
recommend amending Kinds to drop "or the defined term."

### 12. W7160385925 n11
**grade:** wrong-direction
**clause/rule:** same item/paper, same underlying defect as B11, this time
caught by the verifier instead of the checker (who instead flagged a
real-but-lower-precedence modality/locator point about the functor
description sitting after the Definition). Same standing finding.

### 13. W7160385925 n19
**grade:** wrong-relation
**clause:** §1.2 Kinds (object must be a statement) — same pattern as A11/
A12/B2: "fully faithful functor from … to …" is a noun-phrase naming an
object, not an assertion. A genuine secondary modality defect (part (4)'s
assertion is sourced to [BS15, Lemma 4.3.7] per the paper's own text) also
exists, but wrong-relation outranks wrong-modality.
**proposed_rule_if_ambiguous:** same rule as A11/A12 — `proves`'s object
must be the assertion itself, not a noun-phrase label for it; this is now
confirmed as a *recurring* extraction pattern (3 of 26 items), worth a
standing rubric note of its own.

## Summary table

| # | Paper / n | Grade |
|---|---|---|
| A1 | W1820708574 n3 | wrong-relation |
| A2 | W1820708574 n10 | faithful |
| A3 | W2085099209 n5 | not-in-paper |
| A4 | W2085099209 n10 | not-in-paper |
| A5 | W2085099209 n11 | not-in-paper |
| A6 | W2085099209 n13 | not-in-paper |
| A7 | W2085099209 n15 | not-in-paper |
| A8 | W2085099209 n19 | not-in-paper |
| A9 | W2985524293 n2 | wrong-direction |
| A10 | W2985524293 n20 | faithful |
| A11 | W3158550123 n2 | wrong-relation |
| A12 | W3158550123 n15 | wrong-relation |
| A13 | W4390977661 n2 | wrong-relation |
| B1 | W1820708574 n19 | wrong-direction |
| B2 | W2080238236 n8 | not-in-paper |
| B3 | W2085099209 n1 | not-in-paper |
| B4 | W2085099209 n3 | not-in-paper |
| B5 | W2085099209 n6 | not-in-paper |
| B6 | W2085099209 n7 | not-in-paper |
| B7 | W2085099209 n8 | not-in-paper |
| B8 | W3162009980 n5 | wrong-locator |
| B9 | W3162009980 n20 | wrong-locator |
| B10 | W4390977661 n5 | wrong-direction |
| B11 | W7160385925 n10 | wrong-direction |
| B12 | W7160385925 n11 | wrong-direction |
| B13 | W7160385925 n19 | wrong-relation |

Distribution: not-in-paper 12, wrong-relation 5, wrong-direction 5,
wrong-locator 2, faithful 2. (26 total.)
