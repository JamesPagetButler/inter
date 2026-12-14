#!/usr/bin/env bash
# Mutation run for the round 1.2a chunker (packet #42; pre-reg r51 item 3): r1.2a_chunk.py.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label c1-s1 --timeout 600 -- bash spikes/run1/mutate-chunk.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly
# once and the copy changed, then run the COPIED chunk test file (L3_REPO names the git repo for
# the pinned normalise). Per mutant it prints the failing test NAMES and failure lines
# (pytest -rf --tb=line), so the log shows whether a mutant died on an assertion or only on an
# exception. The originals are never edited; their shas are verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_chunk.py)
FILES=(r1.2a_chunk.py r1.2a_textstruct.py r1.2a_x1_extract.py r1.2a_quote_norm.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "C1|r1.2a_chunk.py|if False:|whole-paper-chunked"
  "C2|r1.2a_chunk.py|hs = []|heading-rule-off"
  "C3|r1.2a_chunk.py|return False|cut-inside-environment"
  "C4|r1.2a_chunk.py|s, prev_end = c, c|no-overlap-paragraph"
  "C5|r1.2a_chunk.py|o = cand[-2] if len(cand) > 1 else None|two-paragraph-overlap"
  "C6|r1.2a_chunk.py|if False:|index-never-cut"
  "C7|r1.2a_chunk.py|earlier = list(st[\"stmts\"])|index-from-own-or-later-parts"
  "C8|r1.2a_chunk.py|PREFIX = \"[Part {i} of {k} of the paper's text.]\"|prefix-changed"
  "C9|r1.2a_chunk.py|log[\"cuts\"] = [{\"at\": p[\"end\"]} for p in parts[:-1]]|cut-rule-not-logged"
  "C10|r1.2a_chunk.py|log[\"estimate_rule\"] = EST_RULE; log[\"t\"] = __import__(\"time\").time_ns()|nondeterministic-log"
  "C11|r1.2a_chunk.py|if False:|over-window-not-refused"
  "C12|r1.2a_chunk.py|parts.append(_part(text, s, n - 1, \"end-of-text\", ov))|last-part-truncated"
  "C13|r1.2a_chunk.py|S = 80000|S-not-an-argument"
  "C14|r1.2a_chunk.py|c, rule = limit, \"forced\"|oversize-environment-force-cut"
  "C15|r1.2a_chunk.py|if True:|heading-cut-before-oversize-section"
  "C16|r1.2a_chunk.py|fixed = 0|fixed-context-not-counted"
  "D1|r1.2a_chunk.py|pass|overlap-pair-both-kept"
  "D2|r1.2a_chunk.py|same = x[\"c\"].get(\"relation_type\") == y[\"c\"].get(\"relation_type\") and x[\"c\"].get(\"object\") == y[\"c\"].get(\"object\") and x[\"c\"].get(\"locator\") == y[\"c\"].get(\"locator\")|match-keyed-on-locator"
  "D3|r1.2a_chunk.py|disagreements.append(_pairlog(i, x, y)); y[\"drop\"] = True|seam-disagreement-deduped"
  "D4|r1.2a_chunk.py|pass|unlocated-not-counted"
  "D5|r1.2a_chunk.py|hits = hits[:1]|first-occurrence-not-in-part"
  "D6|r1.2a_chunk.py|pass|ambiguous-not-counted"
  "D7|r1.2a_chunk.py|pass|exact-duplicate-kept"
  "D8|r1.2a_chunk.py|key = (c.get(\"relation_type\"), c.get(\"subject\"), c.get(\"object\"))|near-duplicate-dropped"
  "D9|r1.2a_chunk.py|return r[\"status\"] == \"ok\"|overlap-check-off"
  "D10|r1.2a_chunk.py|if r[\"c\"].get(\"locator\", \"\") in text[parts[r[\"part\"]][\"start\"]:parts[r[\"part\"]][\"end\"]]:|locator-outside-part-dropped"
  "D11|r1.2a_chunk.py|pass|seam-miss-not-counted"
  "D12|r1.2a_chunk.py|c[\"n\"] = c[\"orig_n\"]|not-renumbered"
  "D13|r1.2a_chunk.py|hits.append((j, j + len(q)))|offset-in-normalised-text"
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
