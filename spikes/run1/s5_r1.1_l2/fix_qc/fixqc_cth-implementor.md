# Q-C fix round (B8, B9) — cth-implementor

Evidence: `W3162009980.fulltext.txt` (sha256 `57f275d6069e3dde2c55837fb0fd09022fffb37866700677f4c0e58dd74edc0d`,
committed raw at inter `be296d4`, verified byte-identical before reading), per
amendment 7 (`b47810403ae24ea025b1389366a30928bc83ac0ce1bbeb6eef15f64878ded6ea`,
inter `2b13c03`). Rubric v1 (`f950c385…ed23`), checker-v1 precedence order.
No other reader's fix-round file, no `l4_reveal`/`l5_result` grades, and no
bulk channel history were opened before writing this.

## B8 — W3162009980 n5
**Claim:** ExtrDisc `equivalent-to` extremally disconnected profinite sets,
`stated`, locator Prop. 2.1.2.

**Full text at the (unnumbered) Definition immediately preceding Prop. 2.1.2:**
"Let ExtrDisc be the category of extremally disconnected compact Hausdorff
spaces, or equivalently, of extremally disconnected profinite sets (cf.
Def. 1.1.5)." — this sentence is the claim's actual, textual assertion
("or equivalently, of ... profinite sets" is itself the stated equivalence).

**Full text of Prop. 2.1.2 itself (now visible, not truncated):** "The
category of condensed sets is equivalent to: (i) [sheaves on CHaus] ...
(ii) [functors on ExtrDisc, described as 'of extremally disconnected
profinite sets'] ... The functors inducing the equivalences are given by
restriction and by right Kan extension." Prop. 2.1.2 proves that *condensed
sets* are equivalent to two functor/sheaf categories; it uses the
ExtrDisc-as-profinite-sets identification (already given by the preceding
Definition) as a label inside clause (ii), but it does not itself assert or
re-prove that identification. Confirmed with the full proposition body in
hand, not merely inferred from a truncated excerpt.

**Grade:** wrong-locator. §5.4's "cf." treatment (generalised, as at L4):
the asserting words sit in the Definition passage; "(cf. Prop. 2.1.2)" is a
comparison cross-reference, not the site of the claim — and now directly
confirmed, since Prop. 2.1.2's own body (visible in full) addresses a
different equivalence (condensed sets ≅ two functor/sheaf descriptions),
not the ExtrDisc-cptHausdorff/profinite-set identification itself. Same
grade as my sealed L4 reading, now evidenced rather than inferred.

## B9 — W3162009980 n20
**Claim:** Prop. 4.2.7 `proves` fully faithful embedding C ↪ Ani(C),
`stated`, locator Prop. 4.2.7.

**Full text of Prop. 4.2.7 itself (now visible, not truncated):**
"There is a fully faithful embedding C ↪ Ani(C) that identifies C with the
full subcategory of 0-truncated objects of Ani(C). Its left adjoint is
given by composition of (C^cp)^op → Ani in Ani(C) with the connected
component functor π0: Ani → Set. More generally, composition with the
truncation functor τ≤n ... induces a truncation ... that is an accessible
left adjoint to the embedding of the full subcategory of n-truncated
objects of Ani(C)."

Unlike B8, Proposition 4.2.7's own numbered body **directly restates and
proves** "There is a fully faithful embedding C ↪ Ani(C)" as its opening
sentence — this is not a cross-reference pointer to somewhere else; the
named locator itself contains the asserted statement, verbatim in content.

**Grade:** faithful. **Revising my sealed L4 reading** (wrong-locator,
generalised from B8's "(cf. …)" pattern without having seen Prop. 4.2.7's
actual body under the 40k cut): that generalisation does not hold here.
The preceding "Definition and Proposition (cf. Def. 4.2.2, Prop. 4.2.7)"
passage also states the embedding informally, but Prop. 4.2.7 is where it
is formally stated and proved — so the named locator is correct, and the
claim is faithful.

## Summary

| id | n | grade | changed from sealed L4? |
|---|---|---|---|
| B8 | 5 | wrong-locator | no (confirmed, not merely inferred) |
| B9 | 20 | faithful | yes — wrong-locator → faithful, on direct evidence |
