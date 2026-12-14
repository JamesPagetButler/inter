#!/usr/bin/env bash
# The ONE pilot batch (packet #50): the new tests and the RS suites once, then each mutant of
# mutate-pilot2.sh by its own boxrun call (1 core, never parallel); on boxrun exit 88 wait 300 s and
# retry that mutant, up to 6 retries. stderr and the exit code of every run are logged; a mutant with
# no result counts NOT killed. Stops before starting if /proc/pressure/io "some avg10" is 20 or more.
#   bash spikes/run1/batch-pilot2.sh [log]     (default log: spikes/run1/testlog-pilot-s4.txt, tee)
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
LOG=${1:-$D/testlog-pilot-s4.txt}
BR=(boxrun --wait --priority P3 --label pilot-s4 --timeout 600 --)
{
  echo "== io pressure: $(head -1 /proc/pressure/io)"
  avg=$(awk '/^some/{split($2,a,"="); print a[2]}' /proc/pressure/io)
  if awk -v a="$avg" 'BEGIN{exit !(a >= 20)}'; then echo "io pressure some avg10=$avg >= 20: NOT STARTED"; exit 3; fi
  echo "== tests"
  "${BR[@]}" env L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -rf -p no:cacheprovider \
    --import-mode=importlib $D/test_r1.2a_l3_call.py $D/test_r1.2a_l3_parse.py $D/test_r1.2a_l3_flow.py \
    $D/test_r1.2a_l3_log.py $D/test_r1.2a_rs_main.py $D/test_r1.2a_rs_kappa.py $D/test_r1.2a_rs_tables.py \
    $D/test_r1.2a_pilot.py $D/test_r1.2a_pilot_gate.py $D/test_r1.2a_pilot_cost.py $D/test_r1.2a_pilot_grade.py \
    $D/test_r1.2a_runners.py 2>&1 | grep -E 'passed|failed|error|^FAILED|^E  '
  trc=${PIPESTATUS[0]}
  echo "tests exit $trc"
  ids=$(grep -oE '^  "[A-Z]+[0-9]+\|' $D/mutate-pilot2.sh | tr -d ' "|')
  killed=0; total=0; notk=()
  for id in $ids; do
    total=$((total+1)); rc=88; try=0; out=""
    while [ "$rc" -eq 88 ] && [ "$try" -le 6 ]; do
      if [ "$try" -gt 0 ]; then echo "$id: exit 88, retry $try after 300 s"; sleep 300; fi
      out=$("${BR[@]}" bash $D/mutate-pilot2.sh "$id" 2>&1); rc=$?; try=$((try+1))
    done
    printf '%s\n' "$out" | grep -vE '^boxrun: queue|^originals unchanged:|^ *[0-9a-f]{64}  '
    echo "$id exit $rc"
    if [ "$rc" -eq 0 ] && printf '%s\n' "$out" | grep -qE "^$id .*: KILLED"; then
      killed=$((killed+1))
    else
      notk+=("$id")
    fi
  done
  echo "mutants: $killed/$total KILLED${notk:+; not killed: ${notk[*]}}"
  [ "$trc" -eq 0 ] && [ "$killed" -eq "$total" ]
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
