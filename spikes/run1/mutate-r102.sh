#!/usr/bin/env bash
# Mutation run for PH1 seal-and-continue and B11 record-only for grading (packet #102).
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label r102 --timeout 900 -- bash spikes/run1/mutate-r102.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file by sed (indentation kept), check the anchor matched exactly once
# and the copy changed, then run the COPIED test file. The originals are never edited; shas verified at the end.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_r102.py test_r1.2a_r84.py test_r1.2a_r85.py test_r1.2a_r75.py test_r1.2a_r77.py test_r1.2a_r87.py)
FILES=(r1.2a_pilot_cost.py r1.2a_run_loop.py r1.2a_runners.py r1.2a_sysfile.py r1.2a_probe_run.py r1.2a_pilot_run.py r1.2a_run_logs.py fake_pilot.py)
orig_shas() { for f in "${FILES[@]}"; do [ -f "$D/$f" ] && sha256sum "$D/$f"; done; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line (the anchor line becomes this, indentation kept) | name
MUTANTS=(
  "TH1|r1.2a_runners.py|return claude_argv_runner(X.build_argv(claude_bin, system_prompt, model), model, timeout)|string-route-turns-halt-not-passed"
  "TH2|r1.2a_sysfile.py|inner = R.claude_argv_runner(build_argv_file(claude_bin, path, model), model, timeout)|s4-file-route-turns-halt-not-passed"
  "TH3|r1.2a_probe_run.py|\"opus\": R.opus_runner(a.claude_bin, s[\"opus\"], a.grader_opus_model, a.timeout),|grader-runner-turns-halt-not-passed"
  "TH4|r1.2a_pilot_run.py|rs = PR.make_runners(a, inp)|grading-runners-halt-on-turns"
  "TH5|r1.2a_pilot_run.py|inner = SF.opus_file_runner(a.claude_bin, sysdir, system, system_sha, a.grader_opus_model, a.timeout, log)|s4-runner-halts-on-turns"
  "PH1|r1.2a_run_loop.py|if man.get(\"halted\") and not ctx.halt: ctx.halt = \"paper halted\"|paper-halt-stops-the-run"
  "PH2|r1.2a_run_loop.py|if run_wide or True: self.halt = self.halt or reason|every-halt-is-run-wide"
  "PH3|r1.2a_run_loop.py|pass|paper-halted-paper-keeps-calling"
  "PH4|r1.2a_run_loop.py|if usd > Fraction(c.gemini_cap): c.stop(self.stage, f\"gemini dollar cap: {float(usd):.4f} > {c.gemini_cap} before {key}\", key)|gemini-dollar-cap-not-run-wide"
  "PH5|r1.2a_run_loop.py|ctx.paper = pid|paper-halt-carries-into-next-paper"
  "PH6|r1.2a_run_loop.py|if False:|gemini-token-ceiling-not-run-wide"
  "PH8|r1.2a_run_loop.py|if False:|last-call-halt-not-a-seal"
  "PH9|r1.2a_pilot_cost.py|pass|gemini-ceiling-not-flagged-run-wide"
  "PH10|r1.2a_run_logs.py|halted = None|report-ignores-the-seal"
  "PH7|r1.2a_run_loop.py|pass|paper-halt-reason-not-on-the-row"
  "NT1|r1.2a_run_logs.py|if False:|multi-turn-grading-calls-not-listed"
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
