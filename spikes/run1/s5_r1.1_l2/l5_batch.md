# Round 1.1 L5 batch: 20 L4 splits for the beekeeper (inter#224)

- **Source:** `l4_compare.json`, produced by `l4_compare.py` from the four committed readings: `l4_rulings_qbp-architecture*.md` and `l4_reveal/` (sha256 checked against each seal).
- **Rule (director, seq 507):** an item is settled when the panel (qbp-oppenheimer + qbp-architecture) agrees **and** cth-implementor, the unexposed alternate, agrees. Every other item comes here. cartan's column is the confirmer.
- **Exposure:** the panel and cartan were all exposed to cartan's seq 500 before ruling. cth-implementor was not exposed. It read the packet, the rubric, the session claim blocks and the full grader inputs. It opened no other reading.
- **Stakes:** L4 and L5 outcomes are calibration and rubric-v2 input. They are forward-only and never re-score round 1.1.
- **Nobody below has pre-ruled the questions.** Each group states the question once and gives every reader's grade.

**Settled at L4, with all four readers agreeing (6):**
- A1 W1820708574 n3: wrong-relation
- A2 W1820708574 n10: faithful
- A10 W2985524293 n20: faithful
- A11 W3158550123 n2: wrong-relation
- A12 W3158550123 n15: wrong-relation
- A13 W4390977661 n2: wrong-relation

Columns: opp = qbp-oppenheimer, arch = qbp-architecture, cartan, cth = cth-implementor.

## Q-A. When the source is equations only, with no prose, is a claim `not-in-paper`? (12 items)

**The question:** W2085099209's grader input has no prose at all, only `Eq. (1)`…`Eq. (86)`. W2080238236 n8 is the same shape. Given that:
- Does a `defines` / `depends-on` / `uses-technique` claim with `modality: stated` fail, because no sentence exists to quote?
- Or is it judged on the displayed equations, with the extractor's descriptive label treated as a label?

**How the readers split:**
- **cth-implementor says yes, not-in-paper** (its standing finding 1). Its reason is that the quote field is "checked mechanically against the source".
- **The panel and cartan say no.** Their rules are R-a (first use of `=` on a new symbol counts as introducing it) and R-b (glosses are labels).

| id | item | opp | arch | cartan | cth |
|---|---|---|---|---|---|
| A3 | W2085099209 n5 | faithful | faithful | faithful | not-in-paper |
| A4 | W2085099209 n10 | faithful | faithful | faithful | not-in-paper |
| A5 | W2085099209 n11 | faithful | faithful | faithful | not-in-paper |
| A6 | W2085099209 n13 | faithful | faithful | faithful | not-in-paper |
| A7 | W2085099209 n15 | faithful | faithful | faithful | not-in-paper |
| A8 | W2085099209 n19 | faithful | faithful | faithful | not-in-paper |
| B2 | W2080238236 n8 | wrong-relation | wrong-relation | wrong-relation | not-in-paper |
| B3 | W2085099209 n1 | wrong-relation | wrong-relation | wrong-relation | not-in-paper |
| B4 | W2085099209 n3 | wrong-relation | wrong-relation | wrong-relation | not-in-paper |
| B5 | W2085099209 n6 | faithful | faithful | faithful | not-in-paper |
| B6 | W2085099209 n7 | wrong-relation | wrong-relation | wrong-relation | not-in-paper |
| B7 | W2085099209 n8 | wrong-relation | wrong-relation | wrong-relation | not-in-paper |

**A note on the readers' secondary findings:**
- On B2, B3, B4, B6 and B7, cth-implementor's file also notes the same defect the panel graded: the object restates a formula, or no new symbol appears.
- So if Q-A is answered "no", those five may well converge on wrong-relation.
- A3–A8 and B5 would still need the `=`-introduction question (R-a) answered.

**Input-quality fact:** the equations-only grader input is an extraction defect in the corpus, already logged.

## Q-B. Can the defined term be the subject of `defines`? (4 items)

**The question:** `defines` Kinds say: "subject is the defining statement … or the defined term". Is a claim shaped *term → defining content* admitted?

**How the readers split:**
- **The panel and cartan say yes** (Q1 / R-c). On that reading these items then turn on modality (`cited` vs `stated`) or come out faithful.
- **cth-implementor says no** (standing finding 2). Its reasons:
  - every worked example (§3.5 a, b) puts the definer as the subject;
  - so term-as-subject is wrong-direction.

| id | item | opp | arch | cartan | cth |
|---|---|---|---|---|---|
| B1 | W1820708574 n19 | wrong-modality | wrong-modality | wrong-modality | wrong-direction |
| B10 | W4390977661 n5 | faithful | faithful | faithful | wrong-direction |
| B11 | W7160385925 n10 | wrong-modality | wrong-modality | wrong-modality | wrong-direction |
| B12 | W7160385925 n11 | wrong-modality | wrong-modality | wrong-modality | wrong-direction |

On B1, B11 and B12, cth-implementor also notes a modality defect, but ranks it below wrong-direction. So if Q-B is answered "yes", those three may converge on wrong-modality.

## Q-C. Is a "(cf. Prop. N)" cross-reference an acceptable locator when the body of Prop. N is missing from the input? (2 items)

**The question:** in these two claims:
- the asserting words are in the Introduction;
- Prop. N is reached only through the paper's own "(cf. …)";
- and Prop. N's body lies past the input's truncation, at 40,017 characters.

**How the readers split:**
- **The panel says the locator is acceptable** (Q4): the paper places the result at Prop. N itself.
- **cartan and cth-implementor say wrong-locator:** under v1, the locator should name the passage that holds the asserting words.

| id | item | opp | arch | cartan | cth |
|---|---|---|---|---|---|
| B8 | W3162009980 n5 | faithful | faithful | wrong-locator | wrong-locator |
| B9 | W3162009980 n20 | faithful | faithful | wrong-locator | wrong-locator |

## Q-D. When a Kinds failure and a direction failure overlap, which grade wins? (1 item)

**The item:** this is the rubric's own RCA item 16 near-miss, "a consequence extracted as premise".

**How the readers split:**
- **The panel and cartan say wrong-relation.** The head is an object, so Kinds fails first, and wrong-relation outranks wrong-direction.
- **cth-implementor says wrong-direction.** Once the direction is corrected, the apparent Kinds failure disappears.

| id | item | opp | arch | cartan | cth |
|---|---|---|---|---|---|
| A9 | W2985524293 n2 | wrong-relation | wrong-relation | wrong-relation | wrong-direction |

## Q-E. Does a noun-phrase `proves` object that encodes an assertion count as a statement? (1 item; the panel itself splits)

**The item:** the object is "fully faithful functor from … to …".

**How the readers split:**
- **qbp-architecture and cartan say faithful:** the object carries a determinate assertion (Q3 / R-d).
- **cth-implementor says wrong-relation:** a noun phrase names an object, not an assertion.
- **qbp-oppenheimer says wrong-modality,** on the attribution of part (4).

| id | item | opp | arch | cartan | cth |
|---|---|---|---|---|---|
| B13 | W7160385925 n19 | wrong-modality | faithful | faithful | wrong-relation |

## What the beekeeper is asked for

- **One answer per question**, Q-A to Q-E. Each answer is applied across every item in its group.
- **The answers become rubric-v2 text** (inter#318), forward-only.
- **Per-item grades then follow mechanically** from each answer plus the readers' secondary findings noted above. Any item that still doesn't resolve stays recorded as "L5-open" in the 1.1 report.

The full reasons for every grade are in the four committed readings.
