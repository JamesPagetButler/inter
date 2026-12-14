#!/usr/bin/env bash
# The ONE r61 batch (packet #61): the L3, probe, RS, pilot, runner and r61 suites once, then the
# r61 mutants of mutate-r61.sh (G1 S1-S10, G2 S12-S18), each by its own boxrun call (1 core, never
# parallel); on boxrun exit 88 wait 300 s and retry, up to 6 retries. A mutant with no result
# counts NOT killed.   bash spikes/run1/batch-r61.sh [log]   (default spikes/run1/testlog-r61.txt)
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
LOG=${1:-$D/testlog-r61.txt}
BR=(boxrun --wait --priority P3 --label r61-s1 --timeout 600 --)
run88() { local rc=88 try=0; OUT=""
  while [ "$rc" -eq 88 ] && [ "$try" -le 6 ]; do
    if [ "$try" -gt 0 ]; then echo "exit 88, retry $try after 300 s"; sleep 300; fi
    OUT=$("${BR[@]}" "$@" 2>&1); rc=$?; try=$((try+1))
  done; return $rc; }
{
  echo "== tests"
  run88 env L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -rf -p no:cacheprovider \
    --import-mode=importlib $D/test_r1.2a_l3_call.py $D/test_r1.2a_l3_parse.py $D/test_r1.2a_l3_flow.py \
    $D/test_r1.2a_l3_log.py $D/test_r1.2a_probe_run.py $D/test_r1.2a_rs_main.py $D/test_r1.2a_rs_kappa.py \
    $D/test_r1.2a_rs_tables.py $D/test_r1.2a_pilot.py $D/test_r1.2a_pilot_cost.py \
    $D/test_r1.2a_pilot_gate.py $D/test_r1.2a_pilot_grade.py $D/test_r1.2a_runners.py \
    $D/test_r1.2a_sysfile.py $D/test_r1.2a_sysfile_run.py $D/test_r1.2a_s4layout.py
  trc=$?
  printf '%s\n' "$OUT" | grep -E 'passed|failed|error|^FAILED|^E  '
  echo "tests exit $trc"
  killed=0; total=0; notk=()
  for id in S1 S2 S4 S5 S6 S7 S8 S9 S10 S12 S13 S14 S16 S17 S18; do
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
