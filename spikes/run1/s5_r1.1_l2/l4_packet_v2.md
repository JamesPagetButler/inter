# Round 1.1 L4 packet v2: 26 items (13 rule-meaning L2 impasses + 13 referred by L3)

Contains **only inputs**: the claim pointer, both L2 grades with their reasons, and the item source. It contains **no panel or confirmer readings** and no L3 rulings.

Each claim block (claim line + excerpt + earlier Grade A / Grade B) is in `plan/session_<k>.items.txt` at item <session_n>. No-passage items have no session; use the full grader input `s5_grader_inputs_A2/<paper>.grader_input.txt`. You may consult the full grader input for any item. Rubric: `vocab/relation-rubric-v1.txt` (`f950c385…ed23`).

## A. Rule-meaning at L2 (13)

### W1820708574 n 3 (session 1, item 3)
- **L2 verifier:** `faithful`. RULE-MEANING: Remark 2.3 says "A cocartesian fibration ℰ → ℬ whose fibers f^{-1}(b) are all ∞-groupoids is called a left fibration". That adds a hypothesis to the general notion, so generalises(cocartesian fibration, left fibration) holds. It also says "These assemble into the full subcategory LFib(ℬ) ⊂ coCFib(ℬ)".
- **L2 checker:** `wrong-relation`. Both 'left fibration' and 'cocartesian fibration' are objects, so one cannot specialise the other; 'generalises' requires both to be results, theories, or constructions.

### W1820708574 n 10 (session 1, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: Remark 1.4 says "The observations of 1.2 and 1.3 form the foundations of the extremely versatile theory of ∞-operads introduced and studied in [Lur14, Chapter 2]". This parallels the rubric's depends-on example (a), where a theory rests on a "crucial ingredient", and the theory is attributed to Lur14.
- **L2 checker:** `wrong-relation`. The observations are described as "the foundations of the extremely versatile theory", which provides general context rather than a premise invoked as a step of a proof.

### W2085099209 n 5 (session 2, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: Δ first appears in Eq. (75) "Δ^{-1} = c + 2√2 w = 1 + 2√2 q/R³" and is then used in Eq. (76) "ds² = Δ^{1/3}η_{μν}dx^μdx^ν + …", so this is where the symbol is introduced, though with '=' rather than ':='.
- **L2 checker:** `wrong-relation`. Eq. (75) provides an equation for \Delta^{-1} but does not introduce it with a `:=` or defining text, so this is an equality (`equivalent-to`), not a definition.

### W2085099209 n 10 (session 3, item 1)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (72) "{1\\over 8}\\partial_{A}b=-{\\sqrt{2}\\over 12}{\\partial_{A}w\\over c+2\\sqrt{2}w}" integrates directly to Eq. (73) "b=-{1\\over 3}\\ln(c+2\\sqrt{2}w)", so (72) is used as a step even though no prose sentence names it.
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrase "integrated to" or explicitly assert the dependence.

### W2085099209 n 11 (session 3, item 2)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (46) gives "\\partial_{11}b={\\sqrt{2}\\over 24}\\alpha", and together with Eq. (42) relating \\partial_{11}\\psi to \\alpha this yields Eq. (47) "b=-4\\psi".
- **L2 checker:** `not-in-paper`. The provided text does not contain Eq. (42) or explicitly assert the dependence between these equations.

### W2085099209 n 13 (session 3, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: the factor of Eq. (80) "\\partial z\\over\\partial x^{11}=-6\\pi\\sqrt{2}(\\kappa/4\\pi)^{2/3}(k-12)" reappears in Eq. (81) and, via Eq. (83), gives Eq. (84) "V=(24\\pi^{2}(\\kappa/4\\pi)^{2/3}(k-12))^{4/3}(\\rho_{0}^{4}/V_{0})^{1/3}", all within the locator range (78)-(86).
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases "volume modulus" or "linear profile".

### W2085099209 n 15 (session 3, item 5)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (74) "ds^{2}=(c+2\\sqrt{2}w)^{-1/3}\\eta_{\\mu\\nu}dx^{\\mu}dx^{\\nu}+(c+2\\sqrt{2}w)^{2/3}g_{AB}dx^{A}dx^{B}" builds on Eq. (71) "e^{3f/2}=c+2\\sqrt{2}w" and Eq. (73), and Eq. (76) rewrites it using "\\Delta^{-1}=c+2\\sqrt{2}w".
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases "warped metric" or "warp-factor solution".

### W2085099209 n 19 (session 3, item 6)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (86) "{V\\over\\rho}=32\\pi^{2}(k-12)(\\kappa/4\\pi)^{2/3}" is the ratio of Eqs. (84) and (85), whose (k-12) factor comes from Eq. (80) "-6\\pi\\sqrt{2}(\\kappa/4\\pi)^{2/3}(k-12)" through Eq. (81).
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases "ratio" or "linear profile".

### W2985524293 n 2 (session 1, item 11)
- **L2 verifier:** `wrong-direction`. RULE-MEANING: Remark 4.7 says "It follows from [35, Proposition 3] that an asymptotically conical G_2-instanton A must have connection at infinity A_∞ a nearly-Kähler instanton". The nearly-Kähler property is a consequence of being an AC G_2-instanton, not a premise for it. This is the rubric's RCA item 16 near-miss, whose fix is described as "in the correct direction".
- **L2 checker:** `wrong-relation`. The subject is an object (an instanton), not a result, so 'depends-on' does not apply.

### W2985524293 n 20 (session 1, item 12)
- **L2 verifier:** `faithful`. RULE-MEANING: Theorem 4.10 states "the extension P : L^p_{k+l,μ}(E) → L^p_{k,μ-ν}(F) is Fredholm whenever μ ∈ ℝ∖W_crit(P_C)". The rubric's depends-on covers "the statement or proof of the head" and lists "hypothesis" as an allowed tail kind, so this hypothesis is a premise of the statement.
- **L2 checker:** `wrong-relation`. The condition "\mu \notin W_{\text{crit}}(P_C)" is a hypothesis of Theorem 4.10, not a premise invoked as a step in a proof, so 'depends-on' does not apply.

### W3158550123 n 2 (session 4, item 2)
- **L2 verifier:** `faithful`. RULE-MEANING: "Proposition 4.7: The fluctuated Dirac operator of a finite Yang-Mills geometry satisfies D_gauge^2 = …" establishes the formula. Whether an object phrased as "explicit formula for …" fails the statement kind, or is only a form defect like the conjectures near-miss marked "form only", turns on how the rule is read.
- **L2 checker:** `wrong-relation`. The object "explicit formula for D_gauge^2 of a finite Yang-Mills geometry" is a noun phrase, not a mathematical statement, violating the kinds requirement for the 'proves' relation.

### W3158550123 n 15 (session 4, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: "Lemma 3.3: The square of the Dirac operator of a fuzzy geometry G_f of signature η = diag(e_0,…,e_3) is D_f^2 = … (3.5)" establishes the formula at the given locator. Only the noun-phrase form of the object is at issue, and that turns on how the rule is read.
- **L2 checker:** `wrong-relation`. The object "formula for the square D_f^2..." is a noun phrase rather than a mathematical statement, which is not permitted for the 'proves' relation.

### W4390977661 n 2 (session 5, item 1)
- **L2 verifier:** `faithful`. RULE-MEANING: Remark 0.6 says "Mann defines the notion of descendable maps of analytic rings", attributed to [Man22], and the rubric's Kinds field allows the subject to be "the defined term", although rubric example (b) rewrites this same claim with the subject [Man22] as "non-degenerate".
- **L2 checker:** `wrong-relation`. RULE-MEANING: The rubric explicitly identifies this claim's subject ("Mann's descendable maps of analytic rings") as degenerate for `defines`; the proper subject would be the source or defining statement.

## B. Referred by L3 as rule-meaning (13)

### W1820708574 n 19 (session 1, item 5)
- **L2 verifier:** `wrong-modality`. Definition 3.2 says "Following [Lur09, Definition 2.4.1.1], we will say that an edge Δ^1 → E is JL-p-cartesian ... if the induced map E_{/f} → E_{/f(1)} ×_{B_{/p(f(1))}} B_{/p(f)} lies in (W ∩ F)_Joyal". This attributes the definition to Lurie, so it should be cited, as in the rubric's example "Definition 1.6 defines ..., cited [Sch19]".
- **L2 checker:** `wrong-direction`. The claim lists the defined term as the subject and its meaning as the object, which reverses the required 'defines' direction of definition → term.

### W2080238236 n 8 (session 1, item 9)
- **L2 verifier:** `wrong-relation`. Eq. (5.3) gives the expansion "ψ^a(x) = \\sum_{λ∈\\hat U(τ)} \\sum_I \\sum_ξ ψ^I_{λξ} U^λ(σ^{-1}(x))^{aξ}_I". The claim's object restates this expansion rather than naming a method or framework that produces it, so the uses-technique test fails.
- **L2 checker:** `not-in-paper`. The excerpt does not mention "Peter-Weyl-type" anywhere.

### W2085099209 n 1 (session 2, item 1)
- **L2 verifier:** `wrong-relation`. Eq. (21) "∑_i tr F_i∧F_i − tr R∧R over 8π² + ∑_α [C_α] = 0" imposes a condition on already-named quantities and introduces no new term, so it fails the defines admissibility test.
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrase 'anomaly cancellation condition'.

### W2085099209 n 3 (session 2, item 2)
- **L2 verifier:** `wrong-relation`. Eq. (18) "(dG)_{11 IJKL} = −3√2 δ(x^{11})/2π (κ/4π)^{2/3}(tr F_[IJ F_KL] − ½ tr R_[IJ R_KL])" is an equation for G, which already appears in Eq. (16), not the introduction of a term.
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrase 'G-flux Bianchi identity'.

### W2085099209 n 6 (session 2, item 5)
- **L2 verifier:** `faithful`. Eq. (12) introduces the 11-dimensional action "L = −1/2κ² ∫_{M^{11}} d^{11}x √g R − ∑_i 1/8π(4πκ²)^{2/3} ∫_{M^{10}_i} d^{10}x √g tr F_i²", and L is a new symbol here, inside the range Eq. (12)-(14).
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrase 'Horava-Witten 11-dimensional action'.

### W2085099209 n 7 (session 2, item 6)
- **L2 verifier:** `wrong-relation`. Eq. (16) gives the variation "δψ_I = D_I η + √2/288(Γ_{IJKLM} − 8g_{IJ}Γ_{KLM})G^{JKLM}η" and Eq. (17) sets it to zero; a vanishing condition is not the introduction of a term.
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases 'supersymmetry condition' or 'vanishing gravitino variation'.

### W2085099209 n 8 (session 2, item 7)
- **L2 verifier:** `wrong-relation`. Eq. (17) "D_I η + √2/288(Γ_{IJKLM} − 8g_{IJ}Γ_{KLM})G^{JKLM}η = 0" is a condition imposed on η, not the introduction of a new term.
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrase 'unbroken supersymmetry condition'.

### W3162009980 n 5 (session 4, item 5)
- **L2 verifier:** `faithful`. The Introduction's "Definition. (cf. Prop. 2.1.2)" says "the category of extremally disconnected compact Hausdorff spaces, or equivalently, of extremally disconnected profinite sets". The paper itself points to Prop. 2.1.2 as where this equivalence is established.
- **L2 checker:** `wrong-locator`. The equivalence is asserted in the unnumbered Definition in the Introduction, whereas Prop. 2.1.2 is only mentioned as a cross-reference ("cf. Prop. 2.1.2").

### W3162009980 n 20 (session 4, item 7)
- **L2 verifier:** `faithful`. The Introduction's "Definition and Proposition. (cf. Def. 4.2.2, Prop. 4.2.7)" states "One has a fully faithful embedding C ↪ Ani(C)". The paper ties this assertion to Prop. 4.2.7.
- **L2 checker:** `wrong-locator`. The text asserts the fully faithful embedding in the unnumbered Definition and Proposition in the Introduction, while Prop. 4.2.7 is only given as a cross-reference.

### W4390977661 n 5 (session 5, item 2)
- **L2 verifier:** `faithful`. Theorem 0.1 introduces the symbol with "where PCoh(A) is the category of pseudo-coherent complexes of A-modules", and the excerpt shows no earlier use of PCoh; the subject is the defined term and the object is its defining content, so the direction fits the rubric's Kinds.
- **L2 checker:** `wrong-direction`. The text defines the term PCoh(A) as the category of pseudo-coherent complexes, but the rubric requires the direction to be definition → term, making this backwards.

### W7160385925 n 10 (session 4, item 10)
- **L2 verifier:** `wrong-modality`. "This problem was solved in the course on condensed mathematics last semester, [Sch19] … Let us recall the definition. Definition 0.1.1 … A condensed set is a sheaf on ∗_proét" is a recalled definition from [Sch19], so it is cited. The rubric's kinds allow the defined term as subject, so the direction is not wrong.
- **L2 checker:** `wrong-direction`. The subject is the defined term and the object is the defining content, which reverses the required definition-to-term direction for the 'defines' relation.

### W7160385925 n 11 (session 4, item 11)
- **L2 verifier:** `wrong-modality`. Definition 0.1.1 is introduced with "Let us recall the definition" after citing "[Sch19]", so the modality should be cited, not stated.
- **L2 checker:** `wrong-direction`. Placing the defined term in the subject and the defining content in the object reverses the definition-to-term direction required for 'defines'.

### W7160385925 n 19 (session 4, item 12)
- **L2 verifier:** `faithful`. "(4) The functor induces a fully faithful functor from the category of compactly generated weak Hausdorff spaces … to quasiseparated condensed sets."
- **L2 checker:** `wrong-relation`. The object "fully faithful functor from..." is a noun phrase rather than a full mathematical statement, violating the kinds requirement for the 'proves' relation.
