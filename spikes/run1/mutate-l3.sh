#!/usr/bin/env bash
# Mutation run for line L3 seats 1-3b (packets #29, #31, #33; spec L3 rev2 items 1-10): r1.2a_l3_*.py.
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
TESTS=(test_r1.2a_l3_call.py test_r1.2a_l3_parse.py test_r1.2a_l3_flow.py test_r1.2a_l3_log.py)
FILES=(r1.2a_l3_call.py r1.2a_l3_parse.py r1.2a_l3_flow.py r1.2a_l3_log.py fake_grader_l3.py r1.2a_markers.py r1.2a_s3.py r1.2a_quote_norm.py)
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
  "L16|r1.2a_l3_parse.py|if False:|extra-key-accepted"
  "L17|r1.2a_l3_parse.py|if False:|invalid-grade-accepted"
  "L18|r1.2a_l3_parse.py|if False:|grades-end-count-unchecked"
  "L19|r1.2a_l3_parse.py|if False:|unparseable-line-accepted"
  "L20|r1.2a_l3_parse.py|if len(p4s) == 0:|p4-count-other-than-1-accepted"
  "L21|r1.2a_l3_parse.py|if False:|rubric-id-mismatch-accepted"
  "L22|r1.2a_l3_parse.py|if isinstance(n, bool):|n-not-in-call-ignored"
  "L23|r1.2a_l3_parse.py|rows.append({\"n\": n, \"status\": \"graded\", \"grade\": \"faithful\", \"reason\": \"\", \"move_up\": False, \"move_up_reason\": \"\"})|missing-claim-defaulted"
  "L24|r1.2a_l3_parse.py|rows.append(dict(got[-1], status=\"graded\"))|duplicate-n-merged"
  "L25|r1.2a_l3_parse.py|row = {k: o[k] for k in (\"n\", \"grade\", \"reason\", \"move_up\", \"move_up_reason\")}; row[\"p4\"] = p4|p4-reaches-grade-row"
  "L26|r1.2a_l3_parse.py|return [dict(n=r[\"n\"], grade=r.get(\"grade\"), p4=parsed[\"p4\"]) for r in parsed[\"rows\"]]|p4-reaches-other-grader"
  "L27|r1.2a_l3_parse.py|if False:|uncovered-claim-not-incomplete"
  "L28|r1.2a_l3_parse.py|if False:|invalid-counted-graded"
  "L29|r1.2a_l3_parse.py|row = {\"paper\": paper_id, \"n\": r[\"id\"], \"stratum\": \"ladder\"}|stratum-dropped"
  "L30|r1.2a_l3_parse.py|rows.append(row) if row[\"status\"] != \"incomplete\" else None|claim-silently-skipped"
  "L31|r1.2a_l3_parse.py|key = \"all\"|strata-pooled"
  "L32|r1.2a_l3_flow.py|text = call[\"text\"] + b\"\".join(cx.state._vault.values())|g2-sees-g1-output"
  "L33|r1.2a_l3_flow.py|LADDER = (\"s1\",)|s2-skipped"
  "L34|r1.2a_l3_flow.py|return [n for n in ns if any(moves(rows[g].get(n, {})) for g in names[:1])]|only-one-grader-moves"
  "L35|r1.2a_l3_flow.py|return row.get(\"status\") == \"graded\" and row[\"move_up\"] is True|move-without-stated-reason"
  "L36|r1.2a_l3_flow.py|if False:|nesting-unchecked"
  "L37|r1.2a_l3_flow.py|if False:|reveal-before-both-in"
  "L38|r1.2a_l3_flow.py|if False:|revealed-sha-unchecked"
  "L39|r1.2a_l3_flow.py|ROUNDS = 2|second-resolution-round"
  "L40|r1.2a_l3_flow.py|view = parse_resolution(cx.state._vault[f\"res{rnd}/{step}/{other}\"], ns, cx.rid, sealed[other], ctx, cx.normalise, [], other, step)[\"rows\"] if cx.state.sealed(f\"res{rnd}/{step}/{other}\") else sealed[other]|grader-shown-revised-grade"
  "L41|r1.2a_l3_flow.py|if False:|change-without-span-accepted"
  "L42|r1.2a_l3_flow.py|elif False:|span-not-in-context-accepted"
  "L43|r1.2a_l3_flow.py|if bad or ua or ub or (ga != gb and not (ga == sealed[b][n][\"grade\"] and gb == sealed[a][n][\"grade\"])):|swap-counted-resolved"
  "L44|r1.2a_l3_flow.py|pass|span-check-fail-not-logged"
  "L45|r1.2a_l3_flow.py|if False:|changed-true-same-grade-accepted"
  "L46|r1.2a_l3_flow.py|if False:|changed-false-other-grade-accepted"
  "L47|r1.2a_l3_flow.py|if False:|unresolved-without-reason-accepted"
  "L48|r1.2a_l3_flow.py|pass|provisional-dropped"
  "L49|r1.2a_l3_flow.py|if False:|resolution-extra-key-accepted"
  "L50|r1.2a_l3_flow.py|if False:|resolution-rubric-mismatch-accepted"
  "L51|r1.2a_l3_log.py|w10 = 10 * (u[\"input_tokens\"] + u[\"output_tokens\"]) + u[\"cache_read_input_tokens\"]|weighted-drops-cache-creation"
  "L52|r1.2a_l3_log.py|pass|rc-not-logged"
  "L53|r1.2a_l3_log.py|if False:|stop-gate-off"
  "L54|r1.2a_l3_flow.py|pass|halt-leaves-claims-graded"
  "L55|r1.2a_l3_flow.py|kept = [r for r in census if r[\"status\"] != \"incomplete\"]|halted-claim-skipped"
  "L56|r1.2a_l3_flow.py|if False:|seal-overwritten"
  "L57|r1.2a_l3_flow.py|if False:|sealed-step-regraded-on-resume"
  "L58|r1.2a_l3_log.py|body = dict(result, emitted_at=time.time())|nondeterministic-output"
  "L59|r1.2a_l3_log.py|self.stop += self.stop; return|halt-tops-up"
  "L60|r1.2a_l3_flow.py|rr = {}|resolution-reasons-dropped"
  "L61|r1.2a_l3_flow.py|rc = {a: bool(ra.get(\"changed\") or ra.get(\"span_check_fail\")), b: bool(rb.get(\"changed\") or rb.get(\"span_check_fail\"))}|span-check-fail-counted-as-changed"
  "L62|r1.2a_l3_flow.py|if False:|s2-runs-s3"
  "L63|r1.2a_l3_flow.py|r[\"status\"] = \"graded\"|stage-not-run-counted-graded"
  "L64|r1.2a_l3_flow.py|ns = sorted(r[\"id\"] for r in cx.recs if r.get(step))[:2]|check-runs-second-claim"
  "L65|r1.2a_l3_flow.py|out = cx.call(g, key, step, call[\"text\"], stage=\"grade\")|check-logged-as-grade"
  "L66|r1.2a_l3_flow.py|pass|check-without-own-stop"
  "L67|r1.2a_l3_flow.py|ladder = [r[\"id\"] for r in views if r.get(\"stratum\") == \"ladder\" and r.get(\"s1\")]|s3-strata-not-graded"
  "L68|r1.2a_l3_flow.py|census = P.census(paper_id, [dict(r, stratum=\"ladder\") if r.get(\"stratum\") in NO_S3 else r for r in recs], cx.parsed, sorted(cx.over))|s3-label-lost"
  "L69|r1.2a_l3_flow.py|return r|s3-oversize-span-kept"
  "L70|r1.2a_l3_flow.py|s4ns = sorted(set(up3).union(direct, {n for n in up if not by_id[n].get(\"s3\") and by_id[n][\"stratum\"] == \"ladder\"}))|s3-mover-not-sent-to-s4"
  "L71|r1.2a_l3_parse.py|if _obj(head[-1])[\"rubric_id\"].removeprefix(\"RUBRIC-ID: \") != rubric_id.removeprefix(\"RUBRIC-ID: \"):|label-less-echo-accepted"
  "L72|test_r1.2a_l3_call.py|blobs = OLD_PROMPT_BLOBS|echo-example-reverted"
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
        python3 -m pytest -q -rf --tb=line -p no:cacheprovider --import-mode=importlib ${L3_K:+-k "$L3_K"} "${targets[@]}" 2>&1)
  rm -rf "$TMP/$id"
  nfail=$(printf '%s\n' "$out" | grep -Eo '[0-9]+ failed' | tail -1 | cut -d' ' -f1)
  nerr=$(printf '%s\n' "$out" | grep -Eo '[0-9]+ error' | tail -1 | cut -d' ' -f1)
  nfail=${nfail:-0}; nerr=${nerr:-0}
  printf '%s\n' "$out" | grep -E '^(FAILED|ERROR) |^E  ' | sed "s|$TMP/$id/||g" | head -8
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
