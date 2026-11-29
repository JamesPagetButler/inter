# Round 1.1 Q-C fix round (amend-7): qbp-architecture's reading

- **Evidence:** `fix_qc/W3162009980.fulltext.txt` (`57f275d6…dc0d`).
- **Rubric:** v1 (`f950c385…ed23`), with the six grades and the checker-v1 precedence order.
- **Exposure:** I read no other fix-round reading. I built the amendment and the evidence file as director.

| id | item | grade | reason |
|---|---|---|---|
| B8 | W3162009980 n5: ExtrDisc `equivalent-to` extremally disconnected profinite sets, `stated`, Prop. 2.1.2 | **wrong-locator** | Prop. 2.1.2's body (full text) states that **condensed sets** are equivalent to (i) sheaves on CHaus and (ii) functors on "ExtrDisc of extremally disconnected profinite sets". It uses that phrase as a name and never asserts the claimed equivalence of the two categories. The assertion is the Introduction's "Definition. (cf. Prop. 2.1.2) … extremally disconnected compact Hausdorff spaces, or equivalently, of extremally disconnected profinite sets (cf. Def. 1.1.5)". Its grounds in the body are Remark 1.1.6 ("Hausdorff extremally disconnected spaces are totally disconnected") and Def. 1.1.8 (ExtrDisc ⊂ Stone). The relation, direction and modality hold, so the locator is the defect. This changes my L4 `faithful`, which I made before the body was available. |
| B9 | W3162009980 n20: Prop. 4.2.7 `proves` fully faithful embedding C ↪ Ani(C), `stated`, Prop. 4.2.7 | **faithful** | Prop. 4.2.7's body (full text): "There is a fully faithful embedding 𝒞 ↪ 𝒜ni(𝒞) that identifies 𝒞 with the full subcategory of 0-truncated objects". The locator names the asserting result, and the object carries the assertion (L5 Q-E). The proposition carries no citation; the [Lur09] cites in the preceding Remark 4.2.6 are for other claims. So `stated` holds. |
