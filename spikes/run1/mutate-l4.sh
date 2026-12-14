#!/usr/bin/env bash
# Mutation run for line L4 (packet #41; spec L4 rev3 items 1-5, 7, 8): r1.2a_l4_*.py.
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label l4-s1 --timeout 600 -- bash spikes/run1/mutate-l4.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly
# once and the copy changed, then run the COPIED L4 test files (L3_REPO names the git repo for
# the pinned normalise). Per mutant it prints the failing test NAMES and failure lines
# (pytest -rf --tb=line), so the log shows whether a mutant died on an assertion or only on an
# exception. The originals are never edited; their shas are verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_l4_audit.py test_r1.2a_l4_packet.py test_r1.2a_l4_ingest.py)
FILES=(r1.2a_l4_audit.py r1.2a_l4_packet.py r1.2a_l4_ingest.py fake_l4.py r1.2a_l3_call.py r1.2a_l3_parse.py r1.2a_l3_flow.py r1.2a_quote_norm.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "A1|r1.2a_l4_audit.py|return ids|unsorted-ids"
  "A2|r1.2a_l4_audit.py|TAG = \"item\"|wrong-domain-tag"
  "A3|r1.2a_l4_audit.py|if row[\"outcome\"] in (\"agreed\", \"resolved\", \"unresolved\", \"grade-invalid\"):|disagreed-claim-in-audit-set"
  "A4|r1.2a_l4_audit.py|if False:|preselection-computed-after-grading"
  "A5|r1.2a_l4_audit.py|THRESHOLD = 0.20|threshold-changed"
  "P1|r1.2a_l4_packet.py|(outdir / f\"item-{iid}.json\").write_bytes(b\"\".join(blobs.values()))|two-items-in-one-file"
  "P2|r1.2a_l4_packet.py|if False:|packet-sha-not-asserted"
  "P3|r1.2a_l4_packet.py|return min(stops, key=STEPS.index)|smaller-context"
  "P4|r1.2a_l4_packet.py|line[\"context\"] = paper.text|whole-paper-context"
  "P5|r1.2a_l4_packet.py|flip = False|fixed-grade-order"
  "P6|r1.2a_l4_packet.py|out.append({\"grade\": grade, \"reason\": reason, \"grader\": g})|grader-identity-present"
  "P7|r1.2a_l4_packet.py|pass|seed-not-logged"
  "P8|r1.2a_l4_packet.py|reason = row[\"reason\"]|sealed-reason-when-changed"
  "P9|r1.2a_l4_packet.py|changed = True|resolution-reason-when-unchanged"
  "R1|r1.2a_l4_packet.py|return dict(it, route=it[\"mode\"])|route-field-present"
  "R2|r1.2a_l4_packet.py|iid = \"tb-\" + item_id(seed, cid)|id-encodes-route"
  "R3|r1.2a_l4_packet.py|order = sorted(items, key=lambda i: (items[i][1][\"mode\"], i))|listed-by-route"
  "I1|r1.2a_l4_ingest.py|if False:|missing-reason-accepted"
  "I2|r1.2a_l4_ingest.py|if em: continue|evidence-missing-dropped-not-counted"
  "I3|r1.2a_l4_ingest.py|verdicts.append(v) if v[\"span_check\"] != \"fail\" else None|span-check-fail-dropped"
  "I4|r1.2a_l4_ingest.py|pass|verdict-hash-not-committed"
  "I5|r1.2a_l4_ingest.py|v[\"claim\"] = man[\"items\"][0][\"claim\"]|verdict-applied-to-wrong-item"
  "I6|r1.2a_l4_ingest.py|pass|dispatch-sha-not-recorded"
  "I7|r1.2a_l4_ingest.py|if False:|unknown-id-accepted"
  "I8|r1.2a_l4_ingest.py|if False:|grade-outside-six-accepted"
  "I9|r1.2a_l4_ingest.py|if False:|packet-sha-mismatch-accepted"
  "I10|r1.2a_l4_ingest.py|if False:|missing-dispatch-sha-accepted"
  "I11|r1.2a_l4_ingest.py|if False:|duplicate-id-accepted"
  "I12|r1.2a_l4_ingest.py|return True|verdicts-committed-unchecked"
  "I13|r1.2a_l4_ingest.py|v[\"span_check\"] = \"fail\" if bad else (\"ok\" if sp else \"none\"); v[\"grade\"] = \"not-in-paper\" if bad else v[\"grade\"]|span-check-fail-regraded"
  "I14|r1.2a_l4_ingest.py|pass|span-check-none-not-counted"
  "Q1|r1.2a_l4_ingest.py|v[\"grade\"] = None if rec.get(\"rule_question\") else rec[\"grade\"]|rule-question-blocks-grade"
  "Q2|r1.2a_l4_ingest.py|pass|rule-question-resolved-silently"
  "Q3|r1.2a_l4_ingest.py|pass|proves-predicts-count-missing"
  "K1|r1.2a_l4_ingest.py|KAPPA_MIN = 0.6|threshold-on-a-kappa"
  "D1|r1.2a_l4_audit.py|return (json.dumps(dict(obj, written_at=__import__(\"time\").time_ns()), sort_keys=True, ensure_ascii=False, separators=(\",\", \":\")) + \"\\n\").encode(\"utf-8\")|nondeterministic-output"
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
