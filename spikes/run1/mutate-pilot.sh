#!/usr/bin/env bash
# Mutation run for the round 1.2a L5 pilot driver seat 1 (packet #46): r1.2a_pilot.py,
# r1.2a_pilot_gate.py and the one r1.2a_rs_main.py refusal (RM11).
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label pilot-s1 --timeout 600 -- bash spikes/run1/mutate-pilot.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly once
# and the copy changed, then run the COPIED test files (L3_REPO names the git repo for the pinned
# normalise). Per mutant it prints the failing test NAMES (FAILED lines first) and the failure lines,
# so the log shows whether a mutant died on a named assertion or only on an exception. The originals
# are never edited; their shas are verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_pilot.py test_r1.2a_pilot_gate.py test_r1.2a_rs_main.py)
FILES=(r1.2a_pilot.py r1.2a_pilot_gate.py r1.2a_rs_main.py fake_pilot.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "G1|r1.2a_pilot_gate.py|if spent10 > 10 * self.stop: raise StageHalt(stage, \"stop gate\", key=key)|gate-ignores-projection"
  "G2|r1.2a_pilot_gate.py|proj = self.prev if self.prev is not None else projected(chars, self.rate, self.reserve)|gate-previous-projection"
  "G3|r1.2a_pilot_gate.py|purpose = purpose if purpose in PURPOSES else \"pilot\"|purpose-defaulted"
  "G4|r1.2a_pilot_gate.py|pass|grading-without-file-guard"
  "P1|r1.2a_pilot.py|pass|usage-null-not-halted"
  "P2|r1.2a_pilot.py|if rc != 0: rc, out, usage, wall = _call(runner, call, clock)|retry-after-failure"
  "P3|r1.2a_pilot.py|checks, lines = None, [s for s in out.decode(\"utf-8\").splitlines() if s.strip()]|unchecked-output"
  "P9|r1.2a_pilot.py|checks, lines = check(out.decode(\"utf-8\"), text)|checked-against-whole"
  "P4|r1.2a_pilot.py|for i, (p, call) in list(enumerate(zip(parts, calls), 1))[1:]:|part-skipped"
  "P5|r1.2a_pilot.py|for c in claims[:-1]:|claim-dropped"
  "P7|r1.2a_pilot.py|st = {\"id\": r[\"id\"], \"span_check\": r[\"span_check\"], \"reason\": r.get(\"reason\"), \"s3_stratum\": r.get(\"s3_stratum\")}|stratum-lost"
  "P8|r1.2a_pilot.py|pass|grading-without-file-written"
  "RM11|r1.2a_rs_main.py|pass|probe-result-assembled"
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
