# Relation types v3.1: six-part definitions (DRAFT for inter#318)

Drafted by qbp-architecture, 2026-11-30, from round 1.2a's slice vocabulary scan (pre-reg r20, inter `7d87ac6`). qbp-oppenheimer signs the meaning. Status: **SIGNED v3.1 rev 0 by qbp-oppenheimer, 2026-11-30** (meaning of §14–§15, on DRAFT rev 0 `5d4b9ac4…7826`; spike-seed-corpus-s4 seq 749). The status pass changed only this line and the three caveat labels, as the signer allowed.

v3.1 is signed v3 rev 1 (`9d2ba3f8…5ad6`) **unchanged**, with:
- two **causal** relations promoted from pending addendum 1 (`ce175438…c407`): §14 `enhances` (+1) and §15 `suppresses` (−1), each with two clean examples from the 1.2a vocabulary scan, selected by fix list v2's stated rule (`6d101a13…5918`), plus a backup and a near-miss;
- a **causal sign channel** in the sign convention, separate from v3's evidential sign;
- Settled (vi) and (vii).

`contradicts` stays pending (`../v3/pending-types-v3.md`, unchanged): the vocabulary scan found 0 clean examples, and the triggered reserve scan was VOID by the token rule (1.2a §2.3). Changes and evidence are in `CHANGES-v3.1.md`. Grade: napkin.

**How to read the examples:**
- v1's examples are kept unchanged: two real examples and one near-miss per type, from round-1 claims (`spikes/run1/s4_output/` at inter dddb43f, and the RCA v2 items at d13cd9c).
- v2 adds examples only from round 1.1 items with a **final** grade at L4, L5 or the Q-C fix round. Every one of them was read against the paper by four readers (`spikes/run1/s5_r1.1_l2/l5_result.json`, `05eb1302…313e`). Nothing is invented.
- **[verified]** means checked against the paper text. **[r1.1 final, id]** means the round 1.1 L4/L5 record, under item `id`. At signing, the signer re-checks each new example against the paper text.

**Field conventions (all types):**
- A claim has `subject`, `relation_type`, `object`, `modality ∈ {stated, cited}`, `locator` and **`quote`** (a verbatim span, checked mechanically against the source).
- **Modality is never a relation.** `cites` is rejected by the validator.
- "Result" means a theorem, proposition, lemma, corollary, remark or claim, or the paper itself.
- "Statement" means a mathematical assertion. "Object" means a mathematical object, structure, space, category or quantity. "Predicate" means a property phrase that can be asserted of an object.
- **A noun phrase can be a statement.** It is one when it carries the whole assertion: the property and the objects it holds of. Example: "fully faithful embedding C ↪ Ani(C)" [r1.1 final, B9]. A phrase that only names a *kind* of result is not a statement, whether it says "explicit formula for D²" or "a generalisation of Theorem 8.3". Example: W3158550123 n2, `Proposition 4.7 proves "explicit formula for D_gauge^2"`, graded wrong-relation [r1.1 final, A11].
- **Labels are labels.** An extractor's descriptive label or gloss ("anomaly cancellation condition", "linear profile") is never on its own grounds for `not-in-paper`. Judge the relation on the content the paper shows. `not-in-paper` applies when the paper does not assert the relation or its content. One exception: for `defines`, the term itself must be introduced in the text.
- **Equations-only passages.** When the passage has no prose, the displayed equations are the quote. Consecutive displayed equations inside the locator count as the quoted invocation [r1.1 final, A3–A8, B2–B7].
- **Locator.** The locator names the passage that holds the asserting words.
  - A **cross-reference** ("cf. Prop. N") is the locator only if Prop. N's own body asserts the claim. A "cf." tag on its own is not enough, so check the cited body. Example: W3162009980 n5 [r1.1 final, B8]. The "(cf. Prop. 2.1.2)" tag sits on the Introduction's definition, and Prop. 2.1.2's body states a different equivalence, so the grade is wrong-locator.
  - A **range** locator ("Eq. (a)–(b)") is satisfied by any asserting equation inside the range.
  - A **compound** locator (parts joined by "/" or ",") is correct only if every part is.
- **Evidence sized to the claim.** A rater grades only from evidence that contains the claim's located passage. If that passage is not in the input (cut off, or the body is missing), do not grade the locator or the relation from a pointer. Set `doubt: true` with a `doubt_reason` starting `evidence-missing:`, and the item goes to a full-text fix round. A thesis-level claim may need the whole paper, while a claim about one subsection needs only that subsection.

- **Sign.** Each relation type has a fixed sign, set in the registry and never in the claim:
  - **+1:** the subject supports, establishes or predicts the object;
  - **−1:** the subject refutes, contradicts or rules out the object;
  - **unsigned:** structural relations, which carry no support or opposition.

  The sign of a path is the product of its signed edges. Unsigned edges join nodes, but do not change a path's sign: they are how two papers' claims come to meet at the same node. **Frustration** is two paths between the same nodes with opposite signs, or equally a cycle whose product is negative.

  **A path's sign is used only to detect frustration. It is never read as support or refutation between the path's endpoints.** For example, if A conflicts with B and B conflicts with C, the product is +1, but that does not mean A supports C. All three can be mutually incompatible.

  | Sign | Types |
  |---|---|
  | +1 | `proves`, `depends-on` (support flows from tail to head), `conjectures` (weak), `predicts`, `agrees-with` |
  | −1 | `counterexample-to`, `excludes` |
  | unsigned | `defines`, `equivalent-to`, `subobject-of`, `generalises`, `has-property`, `uses-technique` |

  A negation inside an object's text ("is not compact") is not a sign. Read it as content.

- **Causal sign (v3.1), a separate channel.** `enhances` (+1) and `suppresses` (−1) carry a **causal** sign: +1 means the named quantity goes up, −1 means it goes down. That is not v3's evidential sign (for or against a claim), and **the two channels never multiply together.**
  - **Evidential frustration** (v3): a cycle of evidential edges whose product is negative. Causal edges are not part of it.
  - **Causal frustration:** computed only between causal edges with the **same subject node and the same object node**, one `enhances` and one `suppresses`, under conditions that can be compared. Never along a path, and never along a mixed evidential and causal path. `agrees-with(B, A)` followed by `suppresses(A's method, error)` is not a conflict.
  - The registry records the channel as `sign_channel: causal` on §14–§15. A signed type without the field is evidential.

**Grading conventions (all types):**
- **Precedence:** not-in-paper > wrong-relation > wrong-direction > wrong-modality > wrong-locator. When two defects are present, report the highest-ranked one only.
- **A claim with the wrong sign is wrong-relation.** Each type's sign is fixed, so a sign error means the wrong type was chosen: `agrees-with` where the paper says `excludes`.
- **The flip rule.** Before grading wrong-relation on a Kinds failure, swap subject and object (for `depends-on`, swap head and tail). If the swapped claim then passes Kinds and the admissibility test, the grade is **wrong-direction**, not wrong-relation. Example: W2985524293 n2, `AC G_2-instanton depends-on {"A_∞ is a nearly-Kähler instanton"}`, Remark 4.7 [r1.1 final, A9]. This is RCA item 16. The tail is a consequence of the head. Flipped literally, the new tail is an object, which fails §5 Kinds. The flipped edge passes only when that tail is read as the hypothesis "A is an AC G_2-instanton", a premise of the head's own statement (§5 test).
- **An object in the subject slot of `proves`.** If the subject of `proves` is an object, not a result, the claim is wrong-relation. The correct claim is `has-property`, with the asserting result as the locator. This was the largest single failure in round 1.1: 40 of 41 `proves` wrong-relation grades.

---

### 1. `proves`
1. **Meaning:** the result *subject* establishes the statement *object*.
2. **Kinds:** subject is a result; object is a statement. A noun phrase counts as a statement when it carries the whole assertion (field conventions).
3. **Direction:** result → statement.
4. **Admissibility test:** "Is the subject a result, and does the quoted passage say that this result establishes the object?" If the subject is an object rather than a result, use `has-property`.
5. **Examples:**
   - (a) W2015765968 c12: `Proposition 2.24 proves "moduli space C_3 ≅ (U(3)×U(3))\(GL_3(C)×GL_3(C))/U(3) has real dimension 10"`, Prop. 2.24, Eq. (2.40) [verified, RCA item 1 context].
   - (b) W7160385925 c12 rewritten: `Proposition 0.2.1 proves "Z[S] ≅ ⋃_n lim_i Z[S_i]_{≤n}"` [verified, RCA item 6].
   - (c) W3162009980 n20: `Proposition 4.2.7 proves "fully faithful embedding C ↪ Ani(C)"`, Prop. 4.2.7. Quote: "There is a fully faithful embedding 𝒞 ↪ 𝒜ni(𝒞) that identifies 𝒞 with the full subcategory of 0-truncated objects". A noun-phrase object that carries the assertion [r1.1 final, B9; full text].
   - **Near-miss:** RCA item 10: `Z[S] proves "quasiseparated…"`. The subject is an object, so this is `has-property` [verified].
   - **Near-miss (form only):** W3158550123 n2: `Proposition 4.7 proves "explicit formula for D_gauge^2 of a finite Yang-Mills geometry"`. The object names a kind of result and omits the formula. Fix: put Prop. 4.7's displayed equation itself in the object [r1.1 final, A11].
6. **Boundary:** with `has-property`, check whether the subject is a result or an object. With `conjectures`, check whether the passage claims a proof.

### 2. `has-property`
1. **Meaning:** the paper asserts that the object *subject* has the property *object*.
2. **Kinds:** subject is an object; object is a **predicate phrase**, never a full statement and never another object.
3. **Direction:** object → predicate.
4. **Admissibility test:** "Can the object field be read as 'is/has ___' about the subject, and does the passage assert it at the locator?" The locator names the asserting result or sentence.
5. **Examples:**
   - (a) RCA item 10: `Z[S] has-property "quasiseparated; comes from a compactly generated weak Hausdorff space"`, Remark 0.2.2 [verified].
   - (b) RCA item 9: `condensed abelian groups has-property "form an abelian category"`, §0.1 [verified].
   - **Near-miss:** `Z[S] has-property "Z[S] ≅ ⋃_n …"`. An isomorphism to a named object is `equivalent-to`, not a property.
6. **Boundary:** with `proves`, see above. With `equivalent-to`, if the object is another object, it isn't a property. **Guard:** if `has-property` exceeds ~30% of a paper's claims, flag the paper for review, because this type is the natural dumping ground.

### 3. `defines`
1. **Meaning:** the paper introduces the term *object* at the locator.
2. **Kinds:** subject is the defining statement (e.g. "Definition 1.6") or the defined term; object is the term or its defining content.
3. **Direction:** two shapes, both admitted: (i) definition → term; (ii) term → defining content. Shape (ii) is not wrong-direction. A subject that only repeats the object term ("Mann's X" defines "X") is degenerate, and is wrong-relation.
4. **Admissibility test:** "Is this where the term is *introduced*: a Definition, a `:=` on a symbol not used before, a symbol's first introduction by `=` in a display, or 'we call'/'where X is'?" A formula or identification for a quantity already named is not `defines`.
5. **Examples:**
   - (a) RCA item 4: `Definition 1.6 defines "uncompleted analytic ring (A,M)"`, cited [Sch19] [verified].
   - (b) RCA item 3, rewritten with a non-degenerate subject: `[Man22] defines "descendable maps of analytic rings"`, cited, Remark 0.6 [verified].
   - (c) shape (ii), term → defining content: W4390977661 n5: `PCoh(A) defines "category of pseudo-coherent complexes of A-modules"`, Theorem 0.1. Quote: "where PCoh(A) is the category of pseudo-coherent complexes" [r1.1 final, B10].
   - **Near-misses** [verified]:
     - RCA item 14: `c_l(λ) defines "…Eq. (3.76)"`. c_l(λ) is introduced in Eq. (3.74), and Eq. (3.76) evaluates it, so this is `equivalent-to` (sense: equal-value).
     - RCA item 15: G_N, Newton's constant, has a prior meaning.
6. **Boundary:** with `equivalent-to`, ask whether the symbol is new here. A `:=` on an already-defined symbol (RCA item 18) is `equivalent-to` with sense `equivalent-category` or `isomorphic`.

### 4. `equivalent-to` (+ `sense`)
1. **Meaning:** the paper asserts that subject and object are the same, in the stated sense.
2. **Kinds:** both are objects, or both are statements, of the same kind. `sense ∈ {iff, isomorphic, equal-value, equivalent-category}`. `sense` is required whenever it can be read from the passage, and otherwise left out.
3. **Direction:** symmetric. The validator stores it in canonical order.
4. **Admissibility test:** "Does the passage assert identity, isomorphism, equality or logical equivalence, and does the sense match the symbol or wording (⟺, ≅, =, ≃)?"
5. **Examples:**
   - (a) W1641073798 c17: `Ω̂ for self-dual Ω, represented by A, equivalent-to √det A · A⁻¹` (sense: equal-value), Prop. 12. Quote: "If A ∈ Sym²S* represents a self-dual 3-form Ω then Ω̂ = √det A A⁻¹ ∈ Sym²S" [verified].
   - (b) W1630303706 c2: `restriction of the Pin(h) and Pin(−h) extensions to Spin(h) equivalent-to "the extension given by (5)"` (sense: isomorphic), Prop. 1. Quote: "By restriction to Spin(h) each of these extensions reduces to the one given by (5)." [verified]
   - **Near-miss:** RCA item 2: `C⊕H⊕M_3(C) …` "⊂" C⊕H⊕H⊕M_3(C). That's inclusion, not equivalence, so `subobject-of` [verified].
6. **Boundary:** with `defines`, see above. With `subobject-of`, ⊂ is not ≅.

### 5. `depends-on` (n-ary: head + premise set)
1. **Meaning:** the statement or proof of the *head* result **uses all of the tail premises together**, along one proof route.
2. **Kinds:** the head is a result, statement or construction. The tail is a **set of ≥ 1** premises, each a result, statement, construction, hypothesis, equation label or external citation. Each tail member is typed `internal` (a label in this paper) or `external` (a `\cite` or a named result).
3. **Direction:** head ← tail.
   - **AND** inside one edge: all tail members are needed jointly.
   - **OR** across edges with the same head: alternative proofs. Each edge carries a `route` id.
   - A binary claim is a tail of size 1.
4. **Admissibility test, per tail member:** "Is this member invoked *as a step* of this proof, or stated as a hypothesis of the head's own statement?" Example of a hypothesis premise: W2985524293 n20, `Fredholmness of AC elliptic operator ← {μ ∉ W_crit(P_C)}`, Theorem 4.10 [r1.1 final, A10]. In an equations-only passage, a member is invoked if the head equation follows from it by a substitution or combination visible in the displayed chain inside the locator.
   - Not a premise: a comparison ("cf."), a technique reuse ("as in the proof of …", which is `uses-technique`), or context ("this generalises …", which is `generalises`).
   - A consequence of the head is never a premise.
   - The edge must quote the sentence(s) that invoke each premise.
5. **Examples:**
   - (a) W4412210893 c3: `theory of solid abelian groups ← {Nöbeling's theorem}`, Abstract. Quote: "Nöbeling's theorem … is a crucial ingredient in the theory of solid abelian groups; without it one cannot give any nonzero examples of solid abelian groups." [verified]
   - (b) RCA item 16, in the correct direction: `"A_∞ is a nearly-Kähler instanton" (Remark 4.7) ← {[35, Proposition 3]}` [verified].
   - **Near-miss:** RCA item 16 as extracted: `AC G_2-instanton ← {"A_∞ is NK instanton"}`. That's a consequence, not a premise [verified]. Grade: **wrong-direction (flip rule)** [r1.1 final, A9].
   - Joint/alternative cues:
     - "by Lemmas 2 and 3", "combining", "together with" → **joint**;
     - "alternatively", "another proof", "can also be deduced from" → a **new route**;
     - several refs in one `proof` environment with no cue → joint by default.
6. **Boundary:**
   - With `uses-technique`, the object is a method, not a result.
   - With citation, a reference is a premise only if it's invoked as a step.
   - **Closure:** an extracted premise set is complete only over *cited* premises, because unstated background is never captured. Any traversal must label it `closed-over-cited`, never `closed`.
   - Tail recall is measured against all in-proof refs (D11a seed), which are classified premise / comparison / technique / context.

### 6. `generalises` (stored direction; `specialises` is rewritten)
1. **Meaning:** *subject* is the more general one, and *object* is a special case of it.
2. **Kinds:** both are results, theories or constructions.
3. **Direction:** general → special. The validator rewrites `specialises(A,B)` as `generalises(B,A)`.
4. **Admissibility test:** "Is the object obtained from the subject by fixing parameters or adding hypotheses, and does the passage say so?" Inclusion of a sub-object is not specialisation. **A defined notion is an object**, even when it is a broader notion plus a hypothesis ("left fibration" is a cocartesian fibration with ∞-groupoid fibres), so type the inclusion of their categories as `subobject-of`. Near-miss: W1820708574 n3, `left fibration specialises cocartesian fibration`, Remark 2.3, which is wrong-relation [r1.1 final, A1]. In round 1.1, 5 of the 6 `specialises` wrong-relation grades had this shape.
5. **Examples:**
   - (a) RCA item 5: `Theorem 0.3 generalises Theorem 0.1 (Mathew)`, abstract: "we generalize the result of Mathew" [verified].
   - (b) W1778604937 c3, rewritten: `Theorem 0.1 generalises Corollary 0.2`. Quote: "Taking k=2 and E₀=Ar(C) we obtain the following." [verified]
   - **Near-miss:** RCA item 2: `C⊕H⊕M_3(C) specialises C⊕H⊕H⊕M_3(C)`. That's a subalgebra inclusion, so `subobject-of` [verified].
6. **Boundary:** with `subobject-of`, see above. With `depends-on`, a special case doesn't *use* the general result; it is an instance of it.

### 7. `subobject-of`
1. **Meaning:** *subject* is a sub-object (subalgebra, subgroup, subspace, subcategory, …) of *object*, as the paper states.
2. **Kinds:** both are objects of the same kind.
3. **Direction:** part → whole.
4. **Admissibility test:** "Does the passage assert an inclusion (⊂, 'subalgebra of', 'full subcategory of')?"
5. **Examples:**
   - (a) RCA item 2, re-typed: `C⊕H⊕M_3(C) subobject-of C⊕H⊕H⊕M_3(C)`, Eq. (1.2) [verified].
   - (b) W7160385925, Theorem 0.2.5: `Solid subobject-of Cond(Ab)` (full subcategory, "as a subcategory of the category Cond(Ab)") [verified, packet text].
   - **Near-miss:** an equivalence of categories is `equivalent-to`, not inclusion.
6. **Boundary:** with `generalises` and `equivalent-to`, see above.

### 8. `counterexample-to`
1. **Meaning:** *subject* (an example or object) violates the statement *object*, as the paper shows.
2. **Kinds:** subject is an object or example; object is a statement or claim.
3. **Direction:** example → statement it refutes.
4. **Admissibility test:** "Is the subject the *example*, and does the passage show the object fails for it?"
5. **Examples:**
   - (a) W2074702261, re-typed from c26: `example (43) counterexample-to "commutativity of [D,h] with h and self-adjointness of D suffice for the conclusion of Lemma 5.1"`. Quote: the example shows they "do not suffice to entail the conclusion of Lemma 5.1" [verified]. (The claim as extracted, `Remark 5.5 counterexample-to "regularity of …"`, is garbled. What Remark 5.5 asserts is a property of example (43), "regularity fails", which is `has-property`.)
   - (b) W1936971149 c39: `Ḟ(n) ∖ dⁱF(n−1) (0<i<n) counterexample-to "every subobject weakly equivalent to F(n) is a cover"`, Remark 10.2. Quote: "…is weakly equivalent to F(n) in the Segal space model category structure, but is not a cover." [verified]
   - **Near-miss:** W1501965422 c25 as extracted: `naive descent for derived categories counterexample-to BG_m`. The direction is reversed. Quote, §0.2: naive descent "does not hold anymore, since otherwise the classifying stack BG_m over an algebraically closed field would have finite cohomological dimension, which is false." So BG_m is the example and naive descent is the statement that fails [verified].
6. **Boundary:** with `proves` of a negation, a general impossibility theorem is `proves`, not `counterexample-to`.

### 9. `conjectures`
1. **Meaning:** the paper (or the named source) asserts *object* without proof, as expected to hold.
2. **Kinds:** subject is the paper, a remark, or a named conjecture; object is a statement.
3. **Direction:** source → conjectured statement.
4. **Admissibility test:** "Does the passage present the object as expected, conjectured or 'should hold', and **not** prove it?"
5. **Examples:**
   - (a) W1936971149 c33: `Remark 8.13 conjectures "Theorem 8.11 and Corollary 8.12 hold for any reasonable model category M"`. Quote: "It seems that … the statements of (8.11) and (8.12) should hold for any 'reasonable' model category" [verified; the extractor called 8.12 a theorem, but it is a corollary].
   - (b) W2964288547 c15, subject re-typed: `Remark 5.10 conjectures "L(r²t;1,1+rt,1+2rt,1+4rt) and L(r²t;1,1−rt,1−2rt,1−4rt) are Dirac isospectral, r odd, t ≥ 1"`. Quote: "The computations … hint at Theorem 5.6 being generalizable to the pairs …" [verified; the remark doesn't restate Theorem 5.6's r ≥ 7].
   - **Near-miss (form only):** W1936971149 c27 as extracted: `Remark 8.4 conjectures "generalisation of Theorem 8.3 to arbitrary closed model categories"`. The content is right ("This result (8.3) presumably generalizes to an arbitrary closed model category"), but the object names a *kind* of result, not the statement. Fix: "Theorem 8.3 holds for any closed model category, with map_V the Dwyer–Kan function complexes" [verified].
6. **Boundary:** with `proves`, a proof sketch is still `conjectures` unless the paper claims a proof.

### 10. `uses-technique` (low weight)
1. **Meaning:** the result or construction *subject* is obtained by the named method *object*.
2. **Kinds:** subject is a result or construction; object is a **named method or framework**, not a specific result.
3. **Direction:** user → method.
4. **Admissibility test:** "Is the object a method or framework (Dold–Kan, ∞-categorical descent, Schrödinger transform), and does the passage say the subject is obtained with it?"
5. **Examples:**
   - (a) W1501965422 c24: `enhancement of derived categories uses-technique stable ∞-categories (Lurie)`. Quote: "Instead of the usual unbounded derived category, we work with its enhancement, which is a stable ∞-category in the sense of Lurie" [verified].
   - (b) W1501965422 c23: `six operations construction uses-technique ∞-categorical (co)homological descent`. Quote, Abstract: "We enhance derived categories … to the level of ∞-categories and introduce ∞-categorical (co)homological descent." [verified]
   - **Near-miss:** W1663788542 c19 as extracted: `Proposition 2.14 uses-technique Dold–Kan correspondence (Theorem 2.8)`. Prop. 2.14's statement is phrased through the cited Theorem 2.8 ("The tower associated (via the Dold-Kan correspondence) …"), a specific result, so it's `depends-on` [verified]. **Rule:** a named method or framework is `uses-technique`; a specific cited result, even one named after a method, is `depends-on`.
6. **Boundary:** with `depends-on`, see above. **Excluded from §6 proof-candidate ranking.**

---

### 11. `predicts` (sign +1)
1. **Meaning:** the model, theory or result *subject* yields the outcome *object*: a value, a behaviour or a regime. The paper states the outcome as derived, not as measured.
2. **Kinds:** subject is a model, theory or result. Object is a statement of an outcome, with its value or behaviour, and its stated conditions where the passage gives them.
3. **Direction:** model → predicted outcome.
4. **Admissibility test:** "Does the passage say that the subject *yields*, *gives* or *predicts* the object, derived from the subject, and not observed?" Carry the passage's stated assumptions into the object, or into a `depends-on` edge. They are what a later frustration splits on.
5. **Examples:**
   - (a) W2015765968, Abstract: `the spectral standard model (with neutrino mixing) predicts "a Higgs mass around 170 GeV at low energy, from relations at unification scale"`. Quote: "From these relations, one can extract predictions at low energy, giving in particular a Higgs mass around 170 GeV" [verified, grader-input text].
   - (b) W3030730219, Introduction §I, **cited**: `approaches to quantum gravity predicts "almost universally, dimensional reduction to 2 at the smallest scales (the UV limit)"`. Quote: "The almost universal prediction is the dimensional reduction at the smallest scales (the UV limit) to the value of 2". The sentence summarises the approaches cited just before it, so the modality is `cited` [verified, paper text, qbp-oppenheimer].
   - **Near-miss:** W2015765968, Remark 2.10. Quote: "The number of generations is not predicted by our model in its present form and has to be taken as an input datum." A stated non-prediction is not `predicts`, and there's no edge [verified, paper text, qbp-oppenheimer].
6. **Boundary:**
   - With `proves`: a prediction is a derived outcome about the world, held up against observation. A theorem is established within mathematics.
   - With `conjectures`: a prediction comes from a stated derivation; a conjecture is expected without proof.

### 12. `agrees-with` (sign +1; symmetric)
1. **Meaning:** the paper states that the result or value *subject* matches the result, value or observation *object*.
2. **Kinds:** both are results, values or observations of the same quantity or statement.
3. **Direction:** symmetric. The validator stores it in canonical order.
4. **Admissibility test:** "Does the passage assert a match: 'agrees with', 'compatible with', 'consistent with', 'the same as', 'reproduces'?" A match is only to the stated precision. Carry any stated tolerance into the object.
5. **Examples:**
   - (a) W2015765968, Abstract: `top mass from the spectral standard model agrees-with "present experimental value"`. Quote: "a top mass compatible with present experimental value" [verified, grader-input text].
   - (b) W1975030811, §5 Conclusions: `the paper's Dirac eigenvalues agrees-with "the eigenvalues in [1]"`. Quote: "Although its eigenvalues are the same as, e.g., those in [1]" [verified, paper text, qbp-oppenheimer].
   - **Near-miss:** W1836597677, the remark after Definition 2.12. Quote: "Our definition of 'positive' agrees with that of Joyce [42]". The trigger word appears, but this is two definitions coinciding, so it's `equivalent-to`, not a match of results [verified, paper text, qbp-oppenheimer].
6. **Boundary:** with `equivalent-to`, two objects or definitions being the same is `equivalent-to`. Two results or values matching is `agrees-with`.

### 13. `excludes` (sign −1)
1. **Meaning:** the condition, assumption or result *subject* rules out the case, configuration or possibility *object*.
2. **Kinds:** subject is a condition, assumption or result. Object is a case, configuration, parameter range or possibility.
3. **Direction:** condition → excluded case.
4. **Admissibility test:** "Does the passage say that the subject rules out, excludes or forbids the object?"
5. **Examples:**
   - (a) W2018785023, Introduction §1: `homogeneity of M_7 excludes "warp factors, and internal fluxes of the 11D four-form G_4"`. Quote: "homogeneity of M_7 rules out warp factors, trivially, and also internal fluxes of the 11D four-form G_4". The supersymmetric-AdS_4 setting comes from the sentence before, so carry it as context [verified, paper text, qbp-oppenheimer].
   - (b) W2046714423 c4, re-typed from `proves`: `commutation relation Jγ = −γJ excludes "case 1: integer k, ℋ = M_k(ℂ), J(x) = x*"`, Section 1. Quote: "the commutation relation Jγ = −γJ excludes the first case". The object spells out case 1, because "the first case" doesn't stand on its own [verified, paper text, qbp-oppenheimer].
   - **Near-miss:** W2018785023 c28 as extracted: `classification … depends-on "Results of [38], which agree with [36, 37]"`. The agreement between [38] and [36, 37] is a separate `agrees-with` claim folded into a premise, and it is not an exclusion [extraction record].
6. **Boundary:**
   - With `counterexample-to`: an example violating a statement is `counterexample-to`. A condition ruling out a case is `excludes`.
   - With `has-property`: a negated property of one object ("is not simply connected") is `has-property` with the negation in the object.


### 14. `enhances` (causal sign +1)
1. **Meaning:** the method, intervention, condition or parameter change *subject* raises, increases or strengthens the named quantity, metric or behaviour *object*, under the stated conditions. The paper must show this by its own experiment or derivation, or attribute it to a cited source.
2. **Kinds:** the subject is a method, intervention, design choice, condition, or a change in a named parameter. The object is a **named** quantity, metric or behaviour, such as "L2 relative error", "training convergence rate" or "energy drift". "Performance" or "results" on their own are not named.
3. **Direction:** cause → affected quantity.
4. **Admissibility test:** "Does the passage report that the subject **increases** the object? Against what **baseline**? Under what **conditions**?" The baseline and the conditions are **required fields on the edge**, never carried by a `depends-on` edge. A correlation without a stated effect is not `enhances`, and neither is a hedge ("may help", "could suggest"). The sign is the direction of the effect on the object **as named**, never a value judgement: "X increases accuracy" is `enhances(X, accuracy)`.
5. **Examples:**
   - (a) arXiv 2003.02751, 3.3, Fig. 9 [cand `2003.02751#10`]: `fewer data points enhances "number of epoch cycles"`, baseline "larger uniform grids", conditions "force-complete data, network iii". Quote: "The results show that fewer data points require many more epoch cycles, but the overall computational cost is far lower." [1.2a scan, span exact-match; fix list v2 CLEAN; fan-out guard: neither end is a control-set paper].
   - (b) arXiv 2003.06496, Abstract [cand `2003.06496#1`]: `vorticity-velocity (VV) formulation enhances "accuracy (relative L2 error)"`, baseline "velocity-pressure (VP) formulation", conditions "laminar flow solutions". Quote: "For the laminar flow solutions we show that the VV formulation is more accurate than the VP formulation." [1.2a scan, span exact-match; fix list v2 CLEAN; fan-out guard: neither end is a control-set paper]. **Caveat [verified, 2003.06496 §3.1, Table 1 (Kovasznay, α=100 fixed), qbp-oppenheimer]:** the same paper's §3.1 reports the reverse for small networks with fixed weights (VP better). That is a within-paper causal pair on the same subject and object under different conditions — exactly the shape §14–§15 exist to capture, and the conditions field is what separates them.
   - Backup (not one of the two): arXiv 2003.03485, 4.3 Comparison with Different Benchmarks, Table 8 [cand `2003.03485#6`]: `moving to a larger grid enhances "FCN error"`, baseline "s=61 (small grid)", conditions "Darcy, N=1024, 421x421 dataset". Quote: "But fully convolution networks are mesh-dependent and therefore their error grows when moving to a larger grid." [1.2a scan, span exact-match; fix list v2 CLEAN; fan-out guard: neither end is a control-set paper]. The object is attributed to [Zhu and Zabaras, 2018].
   - **Near-miss:** arXiv 1907.04502, 2.4 Approximation theory and error analysis for PINNs [cand `1907.04502#4`]. Quote: "Neural networks of larger size have smaller approximation errors but could lead to higher generalization errors, which is called bias-variance tradeoff." The effect is hedged ("could"), and the span gives no baseline or conditions, so there's no edge (G4 (iv); fix list v2 `D-HEDGE`).
6. **Boundary:**
   - With `predicts`: `predicts` is a model yielding an outcome. `enhances` is an intervention changing a quantity against a baseline.
   - With `uses-technique`: a method that *uses* a technique is `uses-technique`. A method that *improves* a quantity is `enhances`.
   - With `agrees-with`: results matching each other is `agrees-with`.

### 15. `suppresses` (causal sign −1)
1. **Meaning:** the method, intervention, condition or parameter change *subject* lowers, reduces, weakens or degrades the named quantity, metric or behaviour *object*, under the stated conditions. As with §14, the paper must show this or attribute it.
2. **Kinds:** as §14.
3. **Direction:** cause → affected quantity.
4. **Admissibility test:** as §14, with "decreases" in place of "increases". The baseline and the conditions are required fields on the edge. The sign is the direction of the effect on the object as named: "X reduces the error" is `suppresses(X, error)`, even though less error is good.
5. **Examples:**
   - (a) arXiv 2003.02751, 3.3 Identification of model parameters, Fig. 6 [cand `2003.02751#6`]: `deeper networks suppresses "accuracy of identified parameters (lambda, mu)"`, baseline "shallower networks (5 vs 10 layers, Table 1)", conditions "analytical data set". Quote: "Additionally, we observe that deeper networks produce less accurate parameters." [1.2a scan, span exact-match; fix list v2 CLEAN; fan-out guard: neither end is a control-set paper].
   - (b) arXiv 2003.03485, 4.2 Semi-Supervised Setting, Table 4 [cand `2003.03485#2`]: `increasing number of samplings l suppresses "Nyström approximation error"`, baseline "smaller l", conditions "s=241, m=m'=200, r=r'=0.25 (Table 4)". Quote: "Increasing the number of times we sample, $l$ , reduces the error from the Nyström approximation." [1.2a scan, span exact-match; fix list v2 CLEAN; fan-out guard: neither end is a control-set paper]. **Caveat [verified, 2003.03485 Table 4, qbp-oppenheimer]:** the paper's Table 4 is not monotone (N=10, l=8 is worse than l=4; N=100, l=4 is no better than l=2); the edge carries the stated trend under the stated conditions.
   - Backup (not one of the two): arXiv 2003.06097, 3.3.1, Table 1 [cand `2003.06097#5`]: `increasing noise scale suppresses "standard deviation of k (dropout 5%)"`, baseline "noise scale 0.01", conditions "dropout rate 5%". Quote: "(2) the error increases as we increase the dropout rates, (3) for the case with dropout rate $5\%$ , the standard deviation decreases as we increase the noise scale, which is not reasonable." [1.2a scan, span exact-match; fix list v2 CLEAN; fan-out guard: neither end is a control-set paper]. **Caveat [verified, qbp-oppenheimer; the HMC trend is cand `2003.06097#3`]:** the span itself calls this trend "not reasonable", and it runs opposite to its HMC result on the same subject and object under a different method.
   - **Near-miss:** arXiv 1907.04502, 2.2 Automatic differentiation [cand `1907.04502#8`]. Quote: "However, this nested approach may lead to inefficiency and numerical instability". The effect is hedged ("may"), and the span gives no baseline or conditions, so there's no edge (G4 (iv); fix list v2 `D-HEDGE`).
6. **Boundary:**
   - With `excludes`: `excludes` rules a case out entirely. `suppresses` lowers a quantity by a degree.
   - With `counterexample-to`: a counterexample refutes a general statement. It does not lower a quantity.

---

**Settled at signing:**
- (i) A **remark** counts as a result for `proves` when it proves something (papers do prove things in remarks). A remark that only *hints* is `conjectures`, as Remark 5.10 and Remark 8.13 show.
- (ii) The `has-property` dumping-ground threshold stays **open by design**. Round 1.1 could not measure it: it re-graded round 1's extractions, which predate `has-property`, so the type's share was 0% in every paper. It is measured in round 2, whose extractor uses this vocabulary, and set from that data, not guessed. Until then it's a review flag only, never a gate.
- (iii) Every example and near-miss is verified against the paper.
- (iv) **Signs** are a registry property of each type, never a claim field (v3). Signed relations are new in v3. Round 1.2 is their first measurement, and no calibration set exists for them yet.
- (v) **The negation limit.** A negation inside an object's text is content, so "P" and "not P" are different nodes and never meet. A direct conflict between P and not-P is visible only through an extracted −1 edge. Round 1.2's frustration counts are therefore a lower bound, not complete.
- (vi) **Causal relations** (v3.1, §14–§15): the causal sign is a separate channel and never multiplies with the evidential sign. The **baseline** and **conditions** are required edge fields; an `enhances`/`suppresses` edge without them is incomplete. Round 1.2's L5 known-answer test carries the mixed evidential-causal path as a mutant that must not flag.
- (vii) **The antonym limit.** `enhances(X, accuracy)` and `suppresses(X, error)` report the same finding on different nodes, and normalisation never merges antonym quantities. So a conflict stated across antonyms is missed, and causal frustration counts are a **lower bound**, like (v).
