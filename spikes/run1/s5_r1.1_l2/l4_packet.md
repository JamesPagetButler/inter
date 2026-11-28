# Round 1.1 L4 packet: 13 rule-meaning impasses

Amendment 6 H6 / A-R3. Panel: qbp-oppenheimer + qbp-architecture, cartan confirming. Each ruling is a calibration item plus, where the rule is ambiguous, a proposed rubric rule. Forward only; never re-scores 1.1.

Each item: the claim block is in `plan/session_<k>.items.txt` at item <session_n>. L2 reasons below; the earlier positions (verifier v1 and L1 checker) are the session file's Grade A / Grade B, with the A/B mapping in `plan/ab_assignment.json`.

## 1. W1820708574 n 3 (session 1, item 3)
- **L2 verifier:** `faithful`. RULE-MEANING: Remark 2.3 says "A cocartesian fibration ℰ → ℬ whose fibers f^{-1}(b) are all ∞-groupoids is called a left fibration". That adds a hypothesis to the general notion, so generalises(cocartesian fibration, left fibration) holds. It also says "These assemble into the full subcategory LFib(ℬ) ⊂ coCFib(ℬ)".
- **L2 checker:** `wrong-relation`. Both 'left fibration' and 'cocartesian fibration' are objects, so one cannot specialise the other; 'generalises' requires both to be results, theories, or constructions.
- **Panel ruling:** _pending_

## 2. W1820708574 n 10 (session 1, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: Remark 1.4 says "The observations of 1.2 and 1.3 form the foundations of the extremely versatile theory of ∞-operads introduced and studied in [Lur14, Chapter 2]". This parallels the rubric's depends-on example (a), where a theory rests on a "crucial ingredient", and the theory is attributed to Lur14.
- **L2 checker:** `wrong-relation`. The observations are described as "the foundations of the extremely versatile theory", which provides general context rather than a premise invoked as a step of a proof.
- **Panel ruling:** _pending_

## 3. W2085099209 n 5 (session 2, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: Δ first appears in Eq. (75) "Δ^{-1} = c + 2√2 w = 1 + 2√2 q/R³" and is then used in Eq. (76) "ds² = Δ^{1/3}η_{μν}dx^μdx^ν + …", so this is where the symbol is introduced, though with '=' rather than ':='.
- **L2 checker:** `wrong-relation`. Eq. (75) provides an equation for \Delta^{-1} but does not introduce it with a `:=` or defining text, so this is an equality (`equivalent-to`), not a definition.
- **Panel ruling:** _pending_

## 4. W2085099209 n 10 (session 3, item 1)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (72) "{1\\over 8}\\partial_{A}b=-{\\sqrt{2}\\over 12}{\\partial_{A}w\\over c+2\\sqrt{2}w}" integrates directly to Eq. (73) "b=-{1\\over 3}\\ln(c+2\\sqrt{2}w)", so (72) is used as a step even though no prose sentence names it.
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrase "integrated to" or explicitly assert the dependence.
- **Panel ruling:** _pending_

## 5. W2085099209 n 11 (session 3, item 2)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (46) gives "\\partial_{11}b={\\sqrt{2}\\over 24}\\alpha", and together with Eq. (42) relating \\partial_{11}\\psi to \\alpha this yields Eq. (47) "b=-4\\psi".
- **L2 checker:** `not-in-paper`. The provided text does not contain Eq. (42) or explicitly assert the dependence between these equations.
- **Panel ruling:** _pending_

## 6. W2085099209 n 13 (session 3, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: the factor of Eq. (80) "\\partial z\\over\\partial x^{11}=-6\\pi\\sqrt{2}(\\kappa/4\\pi)^{2/3}(k-12)" reappears in Eq. (81) and, via Eq. (83), gives Eq. (84) "V=(24\\pi^{2}(\\kappa/4\\pi)^{2/3}(k-12))^{4/3}(\\rho_{0}^{4}/V_{0})^{1/3}", all within the locator range (78)-(86).
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases "volume modulus" or "linear profile".
- **Panel ruling:** _pending_

## 7. W2085099209 n 15 (session 3, item 5)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (74) "ds^{2}=(c+2\\sqrt{2}w)^{-1/3}\\eta_{\\mu\\nu}dx^{\\mu}dx^{\\nu}+(c+2\\sqrt{2}w)^{2/3}g_{AB}dx^{A}dx^{B}" builds on Eq. (71) "e^{3f/2}=c+2\\sqrt{2}w" and Eq. (73), and Eq. (76) rewrites it using "\\Delta^{-1}=c+2\\sqrt{2}w".
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases "warped metric" or "warp-factor solution".
- **Panel ruling:** _pending_

## 8. W2085099209 n 19 (session 3, item 6)
- **L2 verifier:** `faithful`. RULE-MEANING: Eq. (86) "{V\\over\\rho}=32\\pi^{2}(k-12)(\\kappa/4\\pi)^{2/3}" is the ratio of Eqs. (84) and (85), whose (k-12) factor comes from Eq. (80) "-6\\pi\\sqrt{2}(\\kappa/4\\pi)^{2/3}(k-12)" through Eq. (81).
- **L2 checker:** `not-in-paper`. The provided text contains only equations and does not include the phrases "ratio" or "linear profile".
- **Panel ruling:** _pending_

## 9. W2985524293 n 2 (session 1, item 11)
- **L2 verifier:** `wrong-direction`. RULE-MEANING: Remark 4.7 says "It follows from [35, Proposition 3] that an asymptotically conical G_2-instanton A must have connection at infinity A_∞ a nearly-Kähler instanton". The nearly-Kähler property is a consequence of being an AC G_2-instanton, not a premise for it. This is the rubric's RCA item 16 near-miss, whose fix is described as "in the correct direction".
- **L2 checker:** `wrong-relation`. The subject is an object (an instanton), not a result, so 'depends-on' does not apply.
- **Panel ruling:** _pending_

## 10. W2985524293 n 20 (session 1, item 12)
- **L2 verifier:** `faithful`. RULE-MEANING: Theorem 4.10 states "the extension P : L^p_{k+l,μ}(E) → L^p_{k,μ-ν}(F) is Fredholm whenever μ ∈ ℝ∖W_crit(P_C)". The rubric's depends-on covers "the statement or proof of the head" and lists "hypothesis" as an allowed tail kind, so this hypothesis is a premise of the statement.
- **L2 checker:** `wrong-relation`. The condition "\mu \notin W_{\text{crit}}(P_C)" is a hypothesis of Theorem 4.10, not a premise invoked as a step in a proof, so 'depends-on' does not apply.
- **Panel ruling:** _pending_

## 11. W3158550123 n 2 (session 4, item 2)
- **L2 verifier:** `faithful`. RULE-MEANING: "Proposition 4.7: The fluctuated Dirac operator of a finite Yang-Mills geometry satisfies D_gauge^2 = …" establishes the formula. Whether an object phrased as "explicit formula for …" fails the statement kind, or is only a form defect like the conjectures near-miss marked "form only", turns on how the rule is read.
- **L2 checker:** `wrong-relation`. The object "explicit formula for D_gauge^2 of a finite Yang-Mills geometry" is a noun phrase, not a mathematical statement, violating the kinds requirement for the 'proves' relation.
- **Panel ruling:** _pending_

## 12. W3158550123 n 15 (session 4, item 4)
- **L2 verifier:** `faithful`. RULE-MEANING: "Lemma 3.3: The square of the Dirac operator of a fuzzy geometry G_f of signature η = diag(e_0,…,e_3) is D_f^2 = … (3.5)" establishes the formula at the given locator. Only the noun-phrase form of the object is at issue, and that turns on how the rule is read.
- **L2 checker:** `wrong-relation`. The object "formula for the square D_f^2..." is a noun phrase rather than a mathematical statement, which is not permitted for the 'proves' relation.
- **Panel ruling:** _pending_

## 13. W4390977661 n 2 (session 5, item 1)
- **L2 verifier:** `faithful`. RULE-MEANING: Remark 0.6 says "Mann defines the notion of descendable maps of analytic rings", attributed to [Man22], and the rubric's Kinds field allows the subject to be "the defined term", although rubric example (b) rewrites this same claim with the subject [Man22] as "non-degenerate".
- **L2 checker:** `wrong-relation`. RULE-MEANING: The rubric explicitly identifies this claim's subject ("Mann's descendable maps of analytic rings") as degenerate for `defines`; the proper subject would be the source or defining statement.
- **Panel ruling:** _pending_
