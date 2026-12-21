#!/usr/bin/env bash
# Mutation run for contextus#51 (packet #100): num_turns per call in cost.jsonl and calls.jsonl.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label r100 --timeout 900 -- bash spikes/run1/mutate-r100.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly once
# and the copy changed, then run the COPIED test file. The originals are never edited; shas verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_r100.py)
FILES=(r1.2a_run_loop.py r1.2a_pilot_cost.py r1.2a_pilot.py r1.2a_l3_flow.py fake_pilot.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "N1|r1.2a_run_loop.py|\"num_turns\": self.last.get(\"num_turns\") or 1}|calls-row-guesses-one"
  "N2|r1.2a_pilot_cost.py|line[\"num_turns\"] = None|cost-row-drops-count"
  "N3|r1.2a_pilot.py|\"num_turns\": None,|extract-row-drops-count"
  "N4|r1.2a_pilot.py|run.num_turns = None|grade-run-drops-count"
  "N5|r1.2a_l3_flow.py|\"num_turns\": None,|hook-record-drops-count"
  "N6|r1.2a_l3_flow.py|s4call.num_turns = None|s4-drops-count"
)

want=("$@")
killed=0; total=0; fails=()
for m in "${MUTANTS[@]}"; do
  IFS='|' read -r id file repl name <<<"$m"
  if [ ${#want[@]} -gt 0 ] && [[ ! " ${want[*]} " == *" $id "* ]]; then continue; fi
  total=$((total+1))
  W="$TMP/$id/spikes/run1"; mkdir -p "$W" || exit 1
  cp -r "$D/." "$W/" || exit 1
  rm -rf "$W/__pycache__"
  n=$(grep -c "# $id-anchor" "$W/$file")
  if [ "$n" != "1" ]; then echo "$id $name: ANCHOR COUNT $n (not 1) -- ERROR"; fails+=("$id"); continue; fi
  before=$(sha256sum "$W/$file" | cut -d' ' -f1)
  esc=$(printf '%s' "$repl" | sed 's/[&|\\]/\\&/g')
  sed -i -E "s|^([[:space:]]*).*# $id-anchor.*\$|\\1$esc  # mutated $id|" "$W/$file"
  after=$(sha256sum "$W/$file" | cut -d' ' -f1)
  if [ "$before" = "$after" ]; then echo "$id $name: COPY UNCHANGED -- ERROR"; fails+=("$id"); continue; fi
  targets=(); for t in "${TESTS[@]}"; do targets+=("$W/$t"); done
  out=$(env L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -rf --tb=line -p no:cacheprovider \
        --import-mode=importlib "${targets[@]}" 2>&1); rc=$?
  nf=$(printf '%s\n' "$out" | grep -c '^FAILED')
  printf '%s\n' "$out" | grep -E '^FAILED' | sed "s|$TMP/$id/||g"
  printf '%s\n' "$out" | grep -E '^/|^E  |NAMED|Error' | grep -v '^FAILED' | sed "s|$TMP/$id/||g" | head -12
  if [ "$rc" -eq 1 ] && [ "$nf" -gt 0 ]; then
    echo "$id $name: KILLED ($nf failing)"; killed=$((killed+1))
  elif [ "$rc" -eq 0 ]; then
    echo "$id $name: SURVIVED"; fails+=("$id")
  else
    echo "$id $name: ERROR (pytest exit $rc)"; fails+=("$id")
  fi
done
AFTER=$(orig_shas)
if [ "$BEFORE" != "$AFTER" ]; then echo "ORIGINALS CHANGED -- ERROR"; exit 2; fi
echo "originals unchanged:"; printf '%s\n' "$AFTER"
echo "mutants: $killed/$total KILLED${fails:+; not killed: ${fails[*]}}"
[ "$killed" -eq "$total" ]
