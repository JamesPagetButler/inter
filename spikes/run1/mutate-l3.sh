#!/usr/bin/env bash
# Mutation run for line L3 seat 1 (packet #29; spec L3 rev2 items 1-5): r1.2a_l3_*.py.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label l3-s1 --timeout 600 -- bash spikes/run1/mutate-l3.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree (everything the code and tests load from) to a
# temp dir, replace the single line marked `# <ID>-anchor` in one copied file by sed
# (indentation kept), check the anchor matched exactly once and the copy changed, then run the
# COPIED L3 test files serially (they load the copied modules; L3_REPO names the git repo for
# the pinned prompt and rubric blobs). The originals are never edited; their shas are verified
# at the end. L3_K (optional, environment) selects tests with pytest -k.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_l3_call.py)
FILES=(r1.2a_l3_call.py fake_grader_l3.py r1.2a_markers.py r1.2a_s3.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "L1|r1.2a_l3_call.py|if False:|input-pin-check-off"
  "L2|r1.2a_l3_call.py|return head + b\"\\n\" + rubric|different-assembly"
  "L3|r1.2a_l3_call.py|if False:|unpinned-assembly"
  "L4|r1.2a_l3_call.py|return est <= g[\"window\"]|bound-W-not-0.9W"
  "L5|r1.2a_l3_call.py|line = dict(claim)|allow-list-bypassed-doubt-p4-in-call"
  "L6|r1.2a_l3_call.py|marks = markers.scan(paper, [(0, len(paper.text))])|markers-from-other-bytes"
  "L7|r1.2a_l3_call.py|pass|group-boundary-unrecorded"
  "L8|r1.2a_l3_call.py|ln = claim_line(paper, c, by_id[order[0][\"n\"]], step)|shared-state-leak"
  "L9|r1.2a_l3_call.py|pass|over-window-claim-dropped"
  "L10|r1.2a_l3_call.py|if True:|group-over-the-bound"
  "L11|r1.2a_l3_call.py|cur = []|claim-dropped-at-split"
  "L12|r1.2a_l3_call.py|p = subprocess.run(argv + [text.decode(\"utf-8\")], stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)|text-as-argument"
  "L13|r1.2a_l3_call.py|return {\"citation_markers\": call_line.get(\"citation_markers\", []), \"span_check\": call_line[\"span_check\"]}|span-check-as-evidence"
  "L14|r1.2a_l3_call.py|grade = \"faithful\" if ev[\"citation_markers\"] else parsed[\"grade\"]|marker-alters-grade"
  "L15|r1.2a_l3_call.py|line = {k: claim[k] for k in CLAIM_FIELDS + (\"doubt\", \"doubt_reason\") if k in claim}|doubt-in-call"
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
        python3 -m pytest -q -p no:cacheprovider --import-mode=importlib ${L3_K:+-k "$L3_K"} "${targets[@]}" 2>&1)
  rm -rf "$TMP/$id"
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
