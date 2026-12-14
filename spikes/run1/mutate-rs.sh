#!/usr/bin/env bash
# Mutation run for the round 1.2a report statistics part 1 (packet #44; spec L4 item 6): r1.2a_rs_kappa.py, r1.2a_rs_tables.py.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label rs1-s1 --timeout 600 -- bash spikes/run1/mutate-rs.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly
# once and the copy changed, then run the COPIED rs test files (L3_REPO names the git repo for
# the pinned normalise). Per mutant it prints the failing test NAMES and failure lines
# (pytest -rf --tb=line), so the log shows whether a mutant died on an assertion or only on an
# exception. The originals are never edited; their shas are verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_rs_kappa.py test_r1.2a_rs_tables.py test_r1.2a_rs_main.py)
FILES=(r1.2a_rs_kappa.py r1.2a_rs_tables.py r1.2a_rs_main.py r1.2a_rs_cost.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "RK1|r1.2a_rs_kappa.py|[out[h][cond].append(p) for h in HALVES]|pooled-halves"
  "RK2|r1.2a_rs_kappa.py|pbp = {i: [_bin(x)] for i, x in enumerate(x for _, prs in sorted(pairs_by_paper.items()) for x in prs)}|independent-item-interval"
  "RK3|r1.2a_rs_kappa.py|return lambda n: st.get(n, {}).get(\"stratum\") is not None|stratum-pooled-into-move-up"
  "RK4|r1.2a_rs_kappa.py|out[g] = {**{r[\"n\"]: r[\"grade\"] for r in rows if r.get(\"status\") == \"graded\"}, **{f[\"n\"]: f[\"revised\"][g] for f in result[\"final\"] if f.get(\"step\") == step and f.get(\"revised\")}}|kappa-on-revised"
  "RK5|r1.2a_rs_kappa.py|out[\"n\"] = n; out[\"pass\"] = (out[\"kappa_binary\"] or 0) >= 0.6|verdict-from-kappa"
  "RK6|r1.2a_rs_kappa.py|if False:|pinned-sha-check-removed"
  "RK7|r1.2a_rs_kappa.py|\"kappa_6cat_descriptive\": P[\"kappa\"](a, b),|six-category-equals-binary"
  "RK8|r1.2a_rs_kappa.py|B = P[\"B\"] // 2 if B is None else B|halved-B"
  "RK9|r1.2a_rs_kappa.py|cond = \"unchunked\"|chunked-pooled"
  "RK10|r1.2a_rs_kappa.py|return lambda n: True|s4-direct-in-placed"
  "RK11|r1.2a_rs_kappa.py|drop = None|drop-rule-not-shown"
  "RK12|r1.2a_rs_kappa.py|if not pbp: __import__(\"sys\").exit(0)|exit-code-from-statistic"
  "RT1|r1.2a_rs_tables.py|\"post_resolution_agreement\": c[\"agreed\"] / nv if nv else None,|resolved-not-counted-agreed"
  "RT2|r1.2a_rs_tables.py|if True: d[\"toward_other\"] += 1|direction-always-toward"
  "RT3|r1.2a_rs_tables.py|d[\"change_rate\"] = d[\"n_changed\"] / (2 * d[\"n_disputed\"])|change-rate-denominator"
  "RT4|r1.2a_rs_tables.py|pairs.append((int(rows[ga][n][\"move_up\"] is True), int(rows[ga][n][\"move_up\"] is True)))|move-up-agreement-self"
  "RT5|r1.2a_rs_tables.py|\"without_span_check_fail\": fn(ps, au, set()),|span-fail-not-excluded"
  "RT6|r1.2a_rs_tables.py|return {\"evidence_missing\": counts[\"span_check_none\"],|evidence-missing-wrong-count"
  "RT7|r1.2a_rs_tables.py|if o in (\"unresolved\", \"grade-invalid\"): unresolved += 1|grade-invalid-pooled-into-tiebreak"
  "RT8|r1.2a_rs_tables.py|out[\"error_rate\"] = err / n_claims if n_claims else None|audit-over-all-claims"
  "RT9|r1.2a_rs_tables.py|pass|has-property-without-wrong-relation-rate"
  "RT10|r1.2a_rs_tables.py|m[sg[gb][n]][sg[ga][n]] += 1|matrix-transposed"
  "RT11|r1.2a_rs_tables.py|d[\"weighted_per_claim\"] = d[\"weighted\"] / d[\"calls\"]|cost-per-call"
  "RT12|r1.2a_rs_tables.py|\"n_placed\": s[\"n_claims\"],|n-placed-from-all-claims"
  "RT13|r1.2a_rs_tables.py|ps = list(papers)|halves-pooled-in-tables"
  "RM1|r1.2a_rs_main.py|pass|verdict-hash-refusal-removed"
  "RM2|r1.2a_rs_main.py|pass|preselection-refusal-removed"
  "RM3|r1.2a_rs_main.py|pass|no-half-refusal-removed"
  "RM4|r1.2a_rs_main.py|pass|half-outside-refusal-removed"
  "RM5|r1.2a_rs_main.py|pass|duplicate-id-refusal-removed"
  "RM6|r1.2a_rs_main.py|pass|census-extraction-refusal-removed"
  "RM7|r1.2a_rs_main.py|_kappas(papers, B, seed); vsha = _check_verdicts(d)|kappa-before-verdict-hash"
  "RM8|r1.2a_rs_main.py|out[\"by_rule\"] = {h: K.by_rule_counts(papers) for h in K.HALVES}|figure-once-for-both-halves"
  "RM9|r1.2a_rs_main.py|out.update({k: T.with_without(lambda ps, au, ex, fn=fn: fn(ps, au, set()), papers, audit) for k, fn in TABLES})|without-equals-with"
  "RM10|r1.2a_rs_main.py|out[\"determinism\"] = __import__(\"time\").time()|timestamp-nondeterminism"
  "RC1|r1.2a_rs_cost.py|w = 10 * (ln[\"usage\"][\"input_tokens\"] + ln[\"usage\"][\"output_tokens\"]) + ln[\"usage\"][\"cache_read_input_tokens\"]|weighted-without-cache-creation"
  "RC2|r1.2a_rs_cost.py|return 10 * (ln[\"usage\"][\"input_tokens\"] + ln[\"usage\"][\"cache_creation_input_tokens\"]) + ln[\"usage\"][\"cache_read_input_tokens\"]|weighted-without-output"
  "RC3|r1.2a_rs_cost.py|lines = [ln for ln in lines if ln[\"rc\"] == 0]|rc-nonzero-dropped"
  "RC5|r1.2a_rs_cost.py|(warm if any((x[\"paper\"], x[\"model\"]) == (ln[\"paper\"], ln[\"model\"]) for x in cold + warm + uncl) else cold).append(ln)|cold-warm-positional"
  "RC6|r1.2a_rs_cost.py|total = _sum(claude) + 10 * gem[\"units\"] / 10|gemini-folded-into-claude"
  "RC7|r1.2a_rs_tables.py|if u is None: ln.update(weighted_x10=0, weighted=0.0, usage={\"input_tokens\": 0, \"cache_creation_input_tokens\": 0, \"cache_read_input_tokens\": 0, \"output_tokens\": 0}); return \"claude\"|usage-null-as-zero"
  "RC4|r1.2a_rs_cost.py|n = len(lines)|per-100-wrong-n"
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
