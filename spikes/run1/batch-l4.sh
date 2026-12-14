#!/usr/bin/env bash
# The ONE L4 batch (packet #41): the L4 tests once (-rfP: the determinism shas are printed), then
# each mutant of mutate-l4.sh by its own boxrun call (1 core, never parallel); on boxrun exit 88
# wait 300 s and retry that mutant, up to 6 retries. stderr and the exit code of every run are
# logged; a mutant with no result counts NOT killed. Stops before starting if /proc/pressure/io
# "some avg10" is 20 or more.
#   bash spikes/run1/batch-l4.sh [log]     (default log: spikes/run1/testlog-l4-s1.txt, tee)
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
LOG=${1:-$D/testlog-l4-s1.txt}
BR=(boxrun --wait --priority P3 --label l4-s1 --timeout 600 --)
{
  echo "== io pressure: $(head -1 /proc/pressure/io)"
  avg=$(awk '/^some/{split($2,a,"="); print a[2]}' /proc/pressure/io)
  if awk -v a="$avg" 'BEGIN{exit !(a >= 20)}'; then echo "io pressure some avg10=$avg >= 20: NOT STARTED"; exit 3; fi
  echo "== tests"
  "${BR[@]}" env L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -rfP -p no:cacheprovider \
    --import-mode=importlib $D/test_r1.2a_l4_audit.py $D/test_r1.2a_l4_packet.py \
    $D/test_r1.2a_l4_ingest.py 2>&1 | grep -E 'L4 DETERMINISM|passed|failed|error|^FAILED|^E  '
  trc=${PIPESTATUS[0]}
  echo "tests exit $trc"
  ids=$(grep -oE '^  "[A-Z][0-9]+\|' $D/mutate-l4.sh | tr -d ' "|')
  killed=0; total=0; notk=()
  for id in $ids; do
    total=$((total+1)); rc=88; try=0; out=""
    while [ "$rc" -eq 88 ] && [ "$try" -le 6 ]; do
      if [ "$try" -gt 0 ]; then echo "$id: exit 88, retry $try after 300 s"; sleep 300; fi
      out=$("${BR[@]}" bash $D/mutate-l4.sh "$id" 2>&1); rc=$?; try=$((try+1))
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
