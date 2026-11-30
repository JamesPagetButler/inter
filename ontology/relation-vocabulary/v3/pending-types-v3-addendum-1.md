# Pending relation types, addendum 1: `enhances` and `suppresses` (DRAFT)

**Status:** DRAFT, rev 0, 2026-11-30, from qbp-architecture. These are **pending types**: unsigned, not in the registry, and not extracted.

**Why it exists:** qbp-oppenheimer's gap G1 on the round 1.2a pre-reg (bus seq 601). The slice vocabulary scan needs a pinned definition to judge "clean" against. The 1.2a pre-reg pins this file's sha **before** the scan starts.

**What isn't changed:** `pending-types-v3.md` (P1 `contradicts`) stays as pinned in v3, and is not edited.

**What happens next:** a type moves into a signed vocabulary (v3.1) only with two clean examples. They must come from the pinned vocabulary set, under the fan-out guard (seq 596).

---

### P2. `enhances` (proposed sign +1)
1. **Meaning:** the method, intervention, condition or parameter change *subject* raises, increases or strengthens the named quantity, metric or behaviour *object*, under the stated conditions. The paper must show this by its own experiment or derivation, or attribute it to a cited source.
2. **Kinds:**
   - The subject is a method, intervention, design choice, condition, or a change in a named parameter.
   - The object is a **named** quantity, metric or behaviour, such as "L2 relative error", "training convergence rate" or "energy drift". "Performance" or "results" on their own are not named.
3. **Direction:** cause → affected quantity.
4. **Admissibility test:**
   - "Does the passage report that the subject **increases** the object?"
   - "Against what **baseline**?" State it in the object, or in a `depends-on` edge, for example "relative to vanilla PINN".
   - "Under what **conditions**?" For example "for convection coefficient β ≥ 30".
   - A correlation without a stated effect is not `enhances`, and neither is a hedge such as "may help" or "could suggest".
5. **The sign is the direction of the effect on the object as named. It is never a value judgement.**
   - "X reduces the error" is `suppresses(X, error)`, even though less error is good.
   - "X increases accuracy" is `enhances(X, accuracy)`.

   Name the object so the reader can tell which way is up.
6. **Examples:** none yet. They come from the slice vocabulary scan only.
7. **Boundary:**
   - With `predicts`: `predicts` is a model yielding an outcome. `enhances` is an intervention changing a quantity against a baseline.
   - With `depends-on`: a method that *uses* a technique is `uses-technique`. A method that *improves* a quantity is `enhances`.
   - With `agrees-with`: results matching each other is `agrees-with`.

### P3. `suppresses` (proposed sign −1)
1. **Meaning:** the method, intervention, condition or parameter change *subject* lowers, reduces, weakens or degrades the named quantity, metric or behaviour *object*, under the stated conditions. As with P2, the paper must show this or attribute it.
2. **Kinds:** as P2.
3. **Direction:** cause → affected quantity.
4. **Admissibility test:** as P2, with "decreases" in place of "increases". Stating the baseline and the conditions is required.
5. **The sign is the direction of the effect on the object as named.**
   - "Adaptive weighting reduces gradient pathology" is `suppresses(adaptive weighting, gradient pathology)`.
   - "High convection degrades accuracy" is `suppresses(high convection, accuracy)`.
6. **Examples:** none yet. They come from the slice vocabulary scan only.
7. **Boundary:**
   - With `excludes`: `excludes` rules a case out entirely. `suppresses` lowers a quantity by a degree.
   - With `counterexample-to`: a counterexample refutes a general statement. It does not lower a quantity.

---

**How these two produce frustration:** take paper A, which says `enhances(X, accuracy)` under condition C1, and paper B, which says `suppresses(X, accuracy)` under condition C2. Together they form an opposite-sign pair on the same nodes. The stated conditions are the context differential that the inspiration step splits on. That is why the baseline and the conditions are required fields, not optional.

## What counts as a "clean" example (qbp-oppenheimer, seq 601, G4)

At signing, qbp-architecture checks each proposed example against this list:
1. a verbatim span from the pinned snapshot, with an exact-string match;
2. both ends resolve to a named result, method or quantity, in that paper or a cited one;
3. the P1–P3 admissibility test passes **on the span alone**, with any baseline and conditions taken from the same span or its stated locator;
4. it is not a hedge ("may", "might", "could suggest", "appears to");
5. **the fan-out guard** (seq 596): neither end is a control-set paper, or a claim or method from one. The fix-list entry says so explicitly.
