#!/usr/bin/env bash
# Mutation run for lines L2/L2b (packets #17, #18, #19): r1.2a_textstruct.py, r1.2a_ladder.py,
# r1.2a_markers.py. Run ONLY under boxrun, ONE mutant per boxrun call (thermal pauses count
# against the deadline), with CONTEXTUS_R12A_DATA set in the environment (never in a file):
#   boxrun --wait --priority P3 --label l2b --timeout 600 -- bash spikes/run1/mutate-l2.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree (everything the code and tests load from) to a
# temp dir, replace the single line marked `# <ID>-anchor` in one copied file by sed
# (indentation kept), check the anchor matched exactly once and the copy changed, then run the
# COPIED test file serially (it loads the copied modules; L2_REPO names the git repo for the
# pinned gate-0 source). The originals are never edited; their shas are verified at the end.
# L2_K (optional, environment) selects tests with pytest -k, e.g. L2_K=g4 for one group's new tests.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TEST=$D/test_r1.2a_l2.py
FILES=(r1.2a_textstruct.py r1.2a_ladder.py r1.2a_markers.py r1.2a_quote_norm.py r1.2a_s3.py)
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
  "M15|r1.2a_textstruct.py|if False:|C-entity-straddle-refusal-off"
  "M16|r1.2a_textstruct.py|if True:|D-void-tags-pushed-on-stack"
  "M17|r1.2a_textstruct.py|if True:|E-end-tag-closes-only-top"
  "M18|r1.2a_textstruct.py|if self.skip:|F-elements-tracked-inside-math"
  "M19|r1.2a_textstruct.py|chunks = [line[a:b] for a, b in zip(bounds, bounds[1:])]|G-no-unescape-per-chunk"
  "M20|r1.2a_textstruct.py|if False:|H-leading-space-at-cut-not-skipped"
  "M21|r1.2a_textstruct.py|e[\"end\"] = cum|I-empty-line-end"
  "M22|r1.2a_textstruct.py|e[\"start\"] = min(e[\"start\"], e[\"end\"])|inverted-range-silent-clamp"
  "M23|r1.2a_textstruct.py|if False:|inverted-nonempty-not-refused"
  "M24|r1.2a_textstruct.py|REPLAY_SOURCE = {\"branch\": \"contextus-spike/gate0-replay\",|replay-source-branch-not-commit"
  "M25|r1.2a_textstruct.py|unit = {\"ltx_para\"}|B1-unit-ltx_para-only"
  "M26|r1.2a_ladder.py|status, q = locate(paper, claim[\"quote\"], (0, paper.text.find(claim[\"quote\"]) + len(claim[\"quote\"])))|B2-ambiguous-offset-given-guessed-s1"
  "M27|r1.2a_ladder.py|q = (0, len(claim[\"quote\"]))|B2-unplaced-given-s1"
  "M28|r1.2a_textstruct.py|pass|N1-unsplit-candidates-not-counted"
  "M29|r1.2a_textstruct.py|UNIT_CLASSES = (\"ltx_para\", \"ltx_p\")|B1-ltx_item-dropped"
  "M30|r1.2a_textstruct.py|nested = bool(out) and e[\"start\"] >= out[-1][\"start\"] and e[\"end\"] <= out[-1][\"end\"] and not has_cls(e, \"ltx_p\")|B1-ltx_p-in-ltx_para-own-unit"
  "M31|r1.2a_ladder.py|pass|A1-quote-outside-unit-sent-to-ladder"
  "M32|r1.2a_s3.py|rec[\"s3\"], rec[\"s3_stratum\"] = [list(x) for x in sorted(parts)], \"s3-env\"|G3-union-concatenated-not-merged"
  "M33|r1.2a_s3.py|base = []|G3-s3-from-locator-only-quote-missing"
  "M34|r1.2a_s3.py|elif sec[\"end\"] - sec[\"start\"] >= S3_OVERSIZE * denom:|G3-oversize-gt-to-ge"
  "M35|r1.2a_s3.py|denom = max(e[\"raw_end\"] or 0 for e in paper.bm[\"elems\"])|G3-oversize-denominator-html-bytes"
  "M36|r1.2a_s3.py|fp = None|G3-proof-first-paragraph-skipped"
  "M37|r1.2a_s3.py|pass|G3-cf-targets-skipped"
  "M38|r1.2a_s3.py|w = word|G3-case-sensitive-matching"
  "M39|r1.2a_s3.py|ABBREV = {}|G3-abbreviations-not-expanded"
  "M40|r1.2a_s3.py|pass|G3-locator-unmapped-hidden"
  "M41|r1.2a_s3.py|pass|G3-s3-none-oversize-not-counted-at-s4"
  "M42|r1.2a_s3.py|est = EST_FIXED + (EST_MILLI_PER_CHAR * n + 999) // 1000 + 30000|G4-extractor-estimate-not-grader"
  "M43|r1.2a_s3.py|GRADER_OUT_PER_CLAIM = 0|G4-per-claim-reserve-dropped"
  "M44|r1.2a_s3.py|k = 0|G4-seam-always-first-part"
  "M45|r1.2a_s3.py|k = next(j for j, q in enumerate(parts) if r.get(\"quote\") and q[0] <= r[\"quote\"][0][0] < q[1])|G4-part-by-quote-offset-not-kept-copy"
  "M46|r1.2a_markers.py|seg = SEP.join(text[x:y] for x, y in segs)|G4-markers-scan-joined-string"
  "M47|r1.2a_markers.py|segs = [(max([x for x, y in paper.sents if y <= s0] or [s0]), min([y for x, y in paper.sents if x >= e0] or [e0])) for s0, e0 in segments]|G4-window-widened-one-sentence"
  "M48|r1.2a_markers.py|return \"external\"|G4-internal-listed-as-citation"
  "M49|r1.2a_s3.py|v = w|D1-G3a-plural-not-stripped"
  "M50|r1.2a_s3.py|out.append((\"and\", num))|D1-G3a-continuation-kind-not-inherited"
  "M51|r1.2a_s3.py|out.append((k, num))|D1-G3a-dash-range-as-two-ends"
  "M52|r1.2a_s3.py|if False:|D1-G3b-open-vocabulary"
  "M53|r1.2a_s3.py|if len(ends) == 2 and False:|D1-G3a-range-never-expanded"
  "M54|r1.2a_s3.py|log.append({\"event\": \"locator-unmapped\", \"ref\": [w, num], \"source\": source})|D1-G3b-noise-logged-as-unmapped"
  "M55|r1.2a_s3.py|envs = [t for k, t in map_locator(paper, locator, log) if k == \"env\"]|D1-G3c-s3-section-dropped-silently"
  "M56|r1.2a_s3.py|out += [t for k, t in map_locator(paper, run.group(1), log, \"cf\") if k == \"env\"]|D1-G3c-cf-section-dropped-silently"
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
  out=$(L2_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 \
        python3 -m pytest -q -p no:cacheprovider --import-mode=importlib ${L2_K:+-k "$L2_K"} "$W/$(basename "$TEST")" 2>&1)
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
