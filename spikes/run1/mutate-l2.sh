#!/usr/bin/env bash
# Mutation run for line L2 (packet #17): r1.2a_textstruct.py, r1.2a_ladder.py, r1.2a_markers.py.
# Run ONLY under boxrun, with CONTEXTUS_R12A_DATA set in the environment (never in a file):
#   boxrun --wait --priority P3 --label l2 --timeout 600 -- bash spikes/run1/mutate-l2.sh [ID...]
# Each mutant: copy the three modules and the shared quote loader to a temp dir, replace the
# single line marked `# <ID>-anchor` in one copy by sed (indentation kept), check the anchor
# matched exactly once and the copy changed, then run the suite serially with L2_* pointing at
# the copies. The originals are never edited; their shas are verified unchanged at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TEST=$D/test_r1.2a_l2.py
FILES=(r1.2a_textstruct.py r1.2a_ladder.py r1.2a_markers.py r1.2a_quote_norm.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "M1|r1.2a_textstruct.py|pass|block-end-newline-dropped"
  "M2|r1.2a_textstruct.py|SKIP = {\"script\", \"style\", \"head\", \"noscript\"}|svg-not-skipped"
  "M3|r1.2a_textstruct.py|e[\"end\"] = line_off + n - 1|end-inclusive-off-by-one"
  "M4|r1.2a_textstruct.py|self.math = 1|math-depth-not-tracked"
  "M5|r1.2a_textstruct.py|line_off = prev_cum|offset-map-shifted-one-line"
  "M6|r1.2a_ladder.py|S2_SENTENCES = 1|s2-plus-minus-1"
  "M7|r1.2a_ladder.py|S2_SENTENCES = 3|s2-plus-minus-3"
  "M8|r1.2a_textstruct.py|pass|split-on-abbreviation"
  "M9|r1.2a_textstruct.py|in_math = False|split-inside-math"
  "M10|r1.2a_ladder.py|pass|s2-without-paragraph"
  "M11|r1.2a_ladder.py|pass|s2-crosses-section-heading"
  "M12|r1.2a_ladder.py|span_check = \"ok\"|span-check-forced-ok"
  "M13|r1.2a_ladder.py|nq = quote|normaliser-bypassed-plain-in"
  "M14|r1.2a_ladder.py|hits = [max(0, paper.nt.find(nq[: len(nq) // 2]))]|unplaceable-quote-guessed"
)

want=("$@")
killed=0; total=0; fails=()
for m in "${MUTANTS[@]}"; do
  IFS='|' read -r id file repl name <<<"$m"
  if [ ${#want[@]} -gt 0 ] && [[ ! " ${want[*]} " == *" $id "* ]]; then continue; fi
  total=$((total+1))
  W="$TMP/$id"; mkdir -p "$W"
  for f in "${FILES[@]}"; do [ -f "$D/$f" ] && cp "$D/$f" "$W/$f"; done
  n=$(grep -c "# $id-anchor" "$W/$file")
  if [ "$n" != "1" ]; then echo "$id $name: ANCHOR COUNT $n (not 1) -- ERROR"; fails+=("$id"); continue; fi
  before=$(sha256sum "$W/$file" | cut -d' ' -f1)
  esc=$(printf '%s' "$repl" | sed 's/[&|\\]/\\&/g')
  sed -i -E "s|^([[:space:]]*).*# $id-anchor.*\$|\\1$esc  # mutated $id|" "$W/$file"
  after=$(sha256sum "$W/$file" | cut -d' ' -f1)
  if [ "$before" = "$after" ]; then echo "$id $name: COPY UNCHANGED -- ERROR"; fails+=("$id"); continue; fi
  out=$(L2_TEXTSTRUCT="$W/r1.2a_textstruct.py" L2_LADDER="$W/r1.2a_ladder.py" \
        L2_MARKERS="$W/r1.2a_markers.py" PYTHONDONTWRITEBYTECODE=1 \
        python3 -m pytest -q -p no:cacheprovider --import-mode=importlib "$TEST" 2>&1)
  nfail=$(printf '%s\n' "$out" | grep -Eo '[0-9]+ failed' | tail -1 | cut -d' ' -f1)
  nerr=$(printf '%s\n' "$out" | grep -Eo '[0-9]+ error' | tail -1 | cut -d' ' -f1)
  nfail=${nfail:-0}; nerr=${nerr:-0}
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
