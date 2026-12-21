#!/usr/bin/env bash
# Mutation run for the chunker fix F2 (packet #101; spec-r1.2a-chunker-F2): r1.2a_chunk.py.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label r101 --timeout 900 -- bash spikes/run1/mutate-r101.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly once
# and the copy changed, then run the COPIED test file. The originals are never edited; shas verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_r101.py test_r1.2a_chunk.py)
FILES=(r1.2a_chunk.py r1.2a_textstruct.py r1.2a_x1_extract.py r1.2a_quote_norm.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "F2a|r1.2a_chunk.py|lines = [f'{x[\"label\"]} {x[\"first\"]}' for x in st[\"stmts\"]]|capped-index-includes-later-statements"
  "F2b|r1.2a_chunk.py|for ln in lines:|keeps-the-oldest"
  "F2c|r1.2a_chunk.py|if total + add > F2_CAP + 1: break|cap-off-by-one"
  "F2d|r1.2a_chunk.py|body = \"\\n\".join(kept)|no-omitted-marker"
  "F2e|r1.2a_chunk.py|pass|f2-not-recorded-in-the-part"
  "F2f|r1.2a_chunk.py|for f2 in (1, 2):|f2-fires-where-the-registered-rule-cuts"
  "F2g|r1.2a_chunk.py|if f2: raise|level-one-failure-raises-no-overlap-fallback"
  "F2h|r1.2a_chunk.py|if False:|call-text-built-without-the-f2-context"
  "F2i|r1.2a_chunk.py|s, ov = s, ov|overlap-not-dropped-at-level-two"
  "F2j|r1.2a_chunk.py|pass|overlap-dropped-not-recorded"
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
