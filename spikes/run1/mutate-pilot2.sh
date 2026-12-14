#!/usr/bin/env bash
# Mutation run for the round 1.2a L5 pilot driver seat 4 (packet #50): ONLY the money-guarding
# mutants (cost log C1-C7, Gemini gate D1-D4, usage-null-before-halt P10, runners' usage paths R1-R4)
# and the S3-strata mutants L67-L70. Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label pilot-s4 --timeout 600 -- bash spikes/run1/mutate-pilot2.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly once
# and the copy changed, then run the COPIED L3, RS and pilot test files. Per mutant it prints the
# FAILED lines first, then the `E ` / `Failed:` lines (at most 8), so the log shows whether a mutant
# died on a named assertion or only on an exception. The originals are never edited.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_l3_call.py test_r1.2a_l3_parse.py test_r1.2a_l3_flow.py test_r1.2a_l3_log.py
       test_r1.2a_rs_main.py test_r1.2a_rs_kappa.py test_r1.2a_rs_tables.py test_r1.2a_pilot.py
       test_r1.2a_pilot_gate.py test_r1.2a_pilot_cost.py test_r1.2a_pilot_grade.py test_r1.2a_runners.py)
FILES=(r1.2a_pilot_cost.py r1.2a_runners.py r1.2a_pilot.py r1.2a_l3_flow.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "C1|r1.2a_pilot_cost.py|pass|cost-line-not-logged"
  "C2|r1.2a_pilot_cost.py|w10 = 10 * (cu[\"input_tokens\"] + cu[\"output_tokens\"]) + cu[\"cache_read_input_tokens\"]|cache-creation-unweighted"
  "C3|r1.2a_pilot_cost.py|w10 = 10 * (cu[\"input_tokens\"] + cu[\"cache_creation_input_tokens\"] + cu[\"output_tokens\"] + cu[\"cache_read_input_tokens\"])|cache-read-full-weight"
  "C4|r1.2a_pilot_cost.py|line[\"gemini_units\"] = 0|gemini-units-zero"
  "C5|r1.2a_pilot_cost.py|pass|usage-null-not-a-stop"
  "C6|r1.2a_pilot_cost.py|with self.path.open(\"a\", encoding=\"utf-8\") as f: f.write(json.dumps(line, sort_keys=True) + \"\\n\")|logged-not-counted"
  "C7|r1.2a_pilot_cost.py|return int(u.get(\"prompt_token_count\") or 0) + int(u.get(\"candidates_token_count\") or 0)|thoughts-uncounted"
  "D1|r1.2a_pilot_cost.py|if spent > self.ceiling: raise Halt(\"C\", f\"gemini ceiling: spent {spent} > {self.ceiling} before {key}\", key=key)|ceiling-ignores-projection"
  "D2|r1.2a_pilot_cost.py|return n, src|projection-without-max-output"
  "D3|r1.2a_pilot_cost.py|d = Fraction(int(tokens_in)) * Fraction(self.price_out) / 10 ** 6 + Fraction(int(tokens_out)) * Fraction(self.price_in) / 10 ** 6|prices-swapped"
  "D4|r1.2a_pilot_cost.py|pass|ceiling-or-price-not-required"
  "P10|r1.2a_pilot.py|pass|usage-null-not-logged-before-halt"
  "R1|r1.2a_runners.py|proc, dur = X.invoke(argv, text, None)|timeout-dropped"
  "R2|r1.2a_runners.py|return {k: 0 for k in CLAUDE_USAGE}|usage-read-as-zero"
  "R3|r1.2a_runners.py|pass|fallback-interpreter-allowed"
  "R4|r1.2a_runners.py|run.meta = {\"provider\": \"gemini\", \"model\": model}|sampling-not-recorded"
  "L67|r1.2a_l3_flow.py|ladder = [r[\"id\"] for r in views if r.get(\"stratum\") == \"ladder\" and r.get(\"s1\")]|s3-strata-not-graded"
  "L68|r1.2a_l3_flow.py|census = P.census(paper_id, [dict(r, stratum=\"ladder\") if r.get(\"stratum\") in NO_S3 else r for r in recs], cx.parsed, sorted(cx.over))|s3-label-lost"
  "L69|r1.2a_l3_flow.py|return r|s3-oversize-span-kept"
  "L70|r1.2a_l3_flow.py|s4ns = sorted(set(up3).union(direct, {n for n in up if not by_id[n].get(\"s3\") and by_id[n][\"stratum\"] == \"ladder\"}))|s3-mover-not-sent-to-s4"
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
  rm -rf "$TMP/$id"
  nf=$(printf '%s\n' "$out" | grep -c '^FAILED')
  printf '%s\n' "$out" | grep -E '^FAILED' | sed "s|$TMP/$id/||g"
  printf '%s\n' "$out" | grep -E '^E  |Failed:' | sed "s|$TMP/$id/||g" | head -8
  if [ "$rc" -eq 1 ] && [ "$nf" -gt 0 ]; then
    echo "$id $name: KILLED ($nf failing)"; killed=$((killed+1))
  elif [ "$rc" -eq 0 ]; then
    echo "$id $name: SURVIVED"; fails+=("$id")
  else
    echo "$id $name: ERROR (pytest exit $rc)"; printf '%s\n' "$out" | tail -5 | sed "s|$TMP/$id/||g"; fails+=("$id")
  fi
done
AFTER=$(orig_shas)
if [ "$BEFORE" != "$AFTER" ]; then echo "ORIGINALS CHANGED -- ERROR"; exit 2; fi
echo "originals unchanged:"; printf '%s\n' "$AFTER" | sed 's|  .*/|  |'
echo "mutants: $killed/$total KILLED${fails:+; not killed: ${fails[*]}}"
[ "$killed" -eq "$total" ]
