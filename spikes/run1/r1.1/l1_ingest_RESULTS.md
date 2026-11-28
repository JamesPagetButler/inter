# l1_ingest.py results (round 1.1, inter#224)

Run: `boxrun --wait --mem-mb 1000 --timeout 600 -- python3 -I test_l1_ingest.py` (2026-11-28). No model or API call.
Code: `l1_ingest.py` d9575b623f2f6c091596af5b363a2f9d8b03ad8063b520c0b2d52dc2e5d2f52d, `test_l1_ingest.py` 400f33850e6509cc69024d5559b27acb230a0d98696782d341ae32705228bb67.
Parser: `parse_grade_lines` from contextus-spike `4448e85:spikes/run1/checker_v1.py`, loaded via git show, sha `5f2997e1…0eb5` checked before exec.

Revision 2 (director ruling on real L1 data, contextus-spike `caf58d2`): an L1 answer the pinned parser
rejects is an **L1 L0 reject**. It is recorded in `l1_l0_reject` (paper, reason, doubted n's), never
repaired and never raised; its doubted items keep `l1 = None` and route as pending at L1. A successful
parse that lacks a doubted n still raises `L1AnswerError`. A doubted paper missing from the L1 dir still
raises `L1SetMismatch`.

## Tests: 15/15 PASS, ALL PASS
- known-answer fixture, 2 papers (one v2, W1820708574 from the b1 path): grades, doubts, L1 grades and router states as expected; with/without-W1820708574 counts
- set-equality holds (graded set == doubt list)
- dropped doubted claim: (a) in the answer text, the pinned parser refuses it, giving an L1 L0 reject and pending at L1; (b) a successful parse lacking a doubted n raises `L1AnswerError` (injected parser)
- doubted paper with no L1 answer raises `L1SetMismatch`, naming the missing claims
- one-ended ```` ```json ```` fence: `l1_l0_reject`, pending at L1, counted overall and without W1820708574, no raise
- a rejected answer whose meta fails rubric parity still raises `L1ParityVoid` (void dominates reject)
- extra L1 claims (non-doubted n's, an answer for a budget-incomplete paper) are not read
- fenced (both ends) L1 answer parses; `defenced` counted (1 vs 0)
- non-JSON L1 answer: L1 L0 reject, pending at L1
- budget-incomplete run excluded (api_calls 3; sum_all 110,001); exactly 110,000 counts
- W1820708574 included from the b1 path; any other b1 file is refused
- verifier L0 void surfaces (stderr, `l0_void_papers`, run_validity void)
- L1 checker meta with a non-pinned prompt_sha raises `L1ParityVoid`
- parser pin: pinned bytes load; tampered bytes or a wrong pin raise `ParserPinError`
- real repo inputs, no L1 dir: 367 items, 78 doubted, all L0 ok, budget-incomplete [W4235693166], router pending at L1 = 78, settled 289; without W1820708574: 347 items, 74 doubted

## Mutants: 6/6 KILLED
- M1 doubt filter removed: KILLED (9 tests fail)
- M2 set-equality check removed: KILLED (t_missing_doubted_paper_raises)
- M3 budget-incomplete exclusion removed: KILLED (14 tests fail)
- M4 parser pin check bypassed: KILLED (t_parser_pin)
- M5 L1 reject turned back into a raise: KILLED (3 tests fail)
- M6 L1 reject treated as settled (verifier grade copied into l1): KILLED (3 tests fail)

## Real inputs with the L1 outputs at contextus-spike `caf58d2` (read via git show into a temp dir)
- 367 items, 78 doubted, 70 L1-graded, 8 defenced answers, budget-incomplete [W4235693166], run validity valid.
- L1 L0 reject: W1778604937 (doubted 1, 8, 11, 14, 18) and W3134337821 (doubted 1, 3, 7), 8 items. Reason for both: `grade line is not JSON: '```json'`.
- Routed, with W1820708574: settled 316, pending at L1 8, pending at L2 43.
- Routed, without W1820708574: settled 299, pending at L1 8, pending at L2 40.
