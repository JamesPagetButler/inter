#!/usr/bin/env bash
# Mutation run for the round 1.2a probe entry point (packet #52): r1.2a_probe_run.py.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label pe-s2 --timeout 600 -- bash spikes/run1/mutate-probe.sh ID
# Same mechanics as mutate-rs.sh: copy the WHOLE spikes/run1 tree to a temp dir, replace the single
# line marked `# <ID>-anchor` (indentation kept), check it matched once and changed the copy, run the
# COPIED test file; print failing test NAMES and failure lines; verify the originals' shas at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_probe_run.py)
FILES=(r1.2a_probe_run.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "PR0|r1.2a_probe_run.py|p.add_argument(f\"--{name}\", type=t, required=False)|required-arg-defaulted"
  "PR1|r1.2a_probe_run.py|if False: raise ProbeRefusal(\"x\")|purpose-unchecked"
  "PR2|r1.2a_probe_run.py|if False: raise ProbeRefusal(\"x\")|max-step-unchecked"
  "PR3|r1.2a_probe_run.py|if False: raise ProbeRefusal(\"x\")|window-unknown-accepted"
  "PR4|r1.2a_probe_run.py|pass|pin-check-skipped"
  "PR5|r1.2a_probe_run.py|if False: raise ProbeRefusal(\"x\")|assembled-sha-unchecked"
  "PR6|r1.2a_probe_run.py|if False: raise ProbeRefusal(\"x\")|dry-run-sha-unchecked"
  "PR7|r1.2a_probe_run.py|return (Fraction(price_in) * (prompt + thoughts) + Fraction(price_out) * candidates) / 10 ** 6|thoughts-priced-as-input"
  "PR10|r1.2a_probe_run.py|return (Fraction(price_in) * prompt + Fraction(price_out) * candidates) / 10 ** 6|thoughts-dropped"
  "PR8|r1.2a_probe_run.py|pass|dry-run-falls-through"
  "PR9|r1.2a_probe_run.py|stop=a.stop + 1,|stop-not-the-argument"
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
  out=$(L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 \
        python3 -m pytest -q -rf --tb=line -p no:cacheprovider --import-mode=importlib "${targets[@]}" 2>&1)
  rm -rf "$TMP/$id"
  nfail=$(printf '%s\n' "$out" | grep -Eo '[0-9]+ failed' | tail -1 | cut -d' ' -f1)
  nerr=$(printf '%s\n' "$out" | grep -Eo '[0-9]+ error' | tail -1 | cut -d' ' -f1)
  nfail=${nfail:-0}; nerr=${nerr:-0}
  { printf '%s\n' "$out" | grep -E '^(FAILED|ERROR) ' | head -8
    printf '%s\n' "$out" | grep -E '^E  |^[^ ]+\.py:[0-9]+: ' | head -6; } | sed "s|$TMP/$id/||g"
  if [ "$nfail" -gt 0 ] || [ "$nerr" -gt 0 ]; then
    killed=$((killed+1)); echo "$id $name: KILLED ($nfail failed, $nerr errors)"
  else
    echo "$id $name: SURVIVED"; fails+=("$id")
  fi
done
AFTER=$(orig_shas)
if [ "$BEFORE" != "$AFTER" ]; then echo "ORIGINAL MODULE SHAS CHANGED -- ERROR"; exit 2; fi
echo "originals unchanged:"; printf '%s\n' "$AFTER" | sed 's|  .*/|  |'
echo "mutants: $killed/$total KILLED"
[ ${#fails[@]} -eq 0 ]
