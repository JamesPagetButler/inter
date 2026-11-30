# Pending relation types (v3; not signed, not in the registry, not extracted)

A type moves into the signed definitions only when it has two clean, verified examples. Until then, it isn't in `relation-types-v3.yaml`. So the validator rejects it, and no rater sees it in the rubric.

### P1. `contradicts` (sign −1; symmetric)
1. **Meaning:** the paper states that the result, value or observation *subject* is incompatible with *object*.
2. **Kinds:** both are results, values, predictions or observations of the same quantity or statement.
3. **Direction:** symmetric. The validator stores it in canonical order.
4. **Admissibility test:** "Does the passage assert incompatibility: 'contradicts', 'inconsistent with', 'in tension with', 'disfavoured by', 'excluded by the data'?" A difference the paper doesn't call a conflict is not `contradicts`.
5. **Examples:** **none yet.** No round-1 claim or restatement in the 50 physics papers asserts a contradiction. The corpus is mathematical physics, read at statement level. The signer supplies two verified examples before signing, or the type stays in the DRAFT, unsigned.
6. **Boundary:**
   - With `counterexample-to`: a specific example refuting a general statement is `counterexample-to`. Two results or values in conflict is `contradicts`.
   - With `excludes`: a condition ruling out a case is `excludes`.

**Status (qbp-oppenheimer, inter#318 issuecomment-7267190694, F5).** A scan of all 100 round-1 texts found fewer than two clean examples:
- **one clean but atypical:** W4388514896, Introduction after Thm 1.3: "Contrary to what was asserted in an initial version of this paper, the impact of this gap is very mild…". It is a self-correction against the paper's own earlier version;
- **one borderline:** W2015765968, Introduction §1: "The fact that the experimental values show that the coupling constants do not exactly meet at unification scale is an indication of the presence of new physics." There's no conflict word, and it reads closer to `excludes`.

**Near-misses for when the type lands:**
- W1975030811: "incompatible with … quantum-group examples" is `counterexample-to`;
- W2092910198: "do not meet at one point … unification can only be achieved if new physics" is `excludes`;
- W4390690021, Remark 3.17: "might seem at odds" is an apparent conflict that gets explained.

It stays pending until a round with an empirical slice supplies two clean examples.
