#!/usr/bin/env bash
# The r61/r63 batch (packet #61, made valid by packet #63 G3): the L3, probe, RS, pilot, runner and
# r61 suites once, then the BASELINE (the unmutated copy through mutate-r61.sh BASE; a failing
# baseline HALTS the batch: no mutant is run), then the mutants of mutate-r61.sh (G1 S1-S10, G2
# S12-S18, and G4's rows from mutants-r63-g4.txt when present), each by its own boxrun call
# (1 core, never parallel); on boxrun exit 88 wait 300 s and retry, up to 6 retries. A mutant
# counts KILLED only when mutate-r61.sh says KILLED (its own test fails, cartan 1794); no result =
# not killed.   bash spikes/run1/batch-r61.sh [log]   (default spikes/run1/testlog-r61.txt)
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
LOG=${1:-$D/testlog-r61.txt}
BR=(boxrun --wait --priority P3 --label "${R_LABEL:-r69-s1}" --timeout 600 --)
run88() { local rc=88 try=0; OUT=""
  while [ "$rc" -eq 88 ] && [ "$try" -le 6 ]; do
    if [ "$try" -gt 0 ]; then echo "exit 88, retry $try after 300 s"; sleep 300; fi
    OUT=$("${BR[@]}" "$@" 2>&1); rc=$?; try=$((try+1))
  done; return $rc; }
SUITES=(l3_call l3_parse l3_flow l3_log probe_run rs_main rs_kappa rs_tables pilot pilot_cost
        pilot_gate pilot_grade runners sysfile sysfile_run s4layout)
[ -f "$D/tests-r63-g4.txt" ] && while read -r t; do SUITES+=("${t#test_r1.2a_}"); done \
  < <(sed 's/\.py$//' "$D/tests-r63-g4.txt")
IDS=(S1 S2 S4 S5 S6 S7 S8 S9 S10 S12 S13 S14 S16 S17 S18)
[ -f "$D/mutants-r63-g4.txt" ] && while IFS='|' read -r i _; do IDS+=("$i"); done < "$D/mutants-r63-g4.txt"
{
  echo "== tests"
  files=(); for s in "${SUITES[@]}"; do files+=("$D/test_r1.2a_$s.py"); done
  run88 env L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -rf -p no:cacheprovider \
    --import-mode=importlib "${files[@]}"
  trc=$?
  printf '%s\n' "$OUT" | grep -E 'passed|failed|error|^FAILED|^E  '
  echo "tests exit $trc"
  echo "== baseline (unmutated copy)"
  run88 bash $D/mutate-r61.sh BASE; brc=$?
  printf '%s\n' "$OUT" | grep -vE '^boxrun: '
  if [ "$brc" -ne 0 ]; then echo "BASELINE exit $brc: batch HALTED, no mutant run"; exit 4; fi
  echo "== mutants"
  killed=0; total=0; notk=()
  for id in "${IDS[@]}"; do
    total=$((total+1))
    run88 bash $D/mutate-r61.sh "$id"; rc=$?
    printf '%s\n' "$OUT" | grep -vE '^boxrun: '
    echo "$id exit $rc"
    if [ "$rc" -eq 0 ] && printf '%s\n' "$OUT" | grep -qE "^$id .*: KILLED"; then killed=$((killed+1)); else notk+=("$id"); fi
  done
  echo "mutants: $killed/$total KILLED${notk:+; not killed: ${notk[*]}}"
  [ "$trc" -eq 0 ] && [ "$killed" -eq "$total" ]
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
