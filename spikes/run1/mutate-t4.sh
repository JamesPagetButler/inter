#!/usr/bin/env bash
# Source mutants for r1.2a_t4_snapshot_plan.py, each run against test_r1.2a_t4_snapshot_plan.py on a temp copy.
# Each mutant is anchored on a `# Mn-anchor` line. Baseline must pass first; exits non-zero if any mutant
# SURVIVES. Temp paths are never printed.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
TOOL="$HERE/r1.2a_t4_snapshot_plan.py"; TEST="$HERE/test_r1.2a_t4_snapshot_plan.py"
T="$(mktemp -d)" || exit 1
trap 'rm -rf "$T"' EXIT
if T4_TOOL="$TOOL" python3 "$TEST" >"$T/base.log" 2>&1; then echo "baseline: PASS"; else echo "baseline: FAIL"; tail -40 "$T/base.log"; exit 1; fi
survived=0; killed=0
mutant() {  # name, then python replacement pairs (old, new) as a JSON list
  local name="$1" pairs="$2"
  python3 - "$TOOL" "$T/m.py" "$pairs" <<'PY' || { echo "MUTANT-BUILD-ERROR $name"; exit 1; }
import json, sys
src = open(sys.argv[1]).read()
for old, new in json.loads(sys.argv[3]):
    assert src.count(old) == 1, ("mutation site not unique/found", old)
    src = src.replace(old, new)
open(sys.argv[2], "w").write(src)
PY
  if T4_TOOL="$T/m.py" python3 "$TEST" >"$T/m.log" 2>&1; then
    echo "SURVIVED $name"; survived=$((survived+1))
  else
    echo "KILLED   $name  ($(grep -cE '^(FAIL|ERROR):' "$T/m.log") tests failed)"; killed=$((killed+1))
  fi
}
mutant M1-null-arxiv-refusal-dropped '[["if None in vals:  # M1-anchor", "if False:  # M1-anchor"]]'
mutant M2-reads-status '[["m.setdefault(wid, set()).add(aid)  # M2-anchor", "if row.get(\"status\") == \"ok\": m.setdefault(wid, set()).add(aid)  # M2-anchor"]]'
mutant M3-paper-reserve-swap '[["papers = [r for r in by_rank if r[\"role\"] == \"paper\"]  # M3-anchor", "papers = by_rank[:4] + by_rank[5:6]  # M3-anchor"], ["reserves = [r for r in by_rank if r[\"role\"] == \"reserve\"]  # M3b-anchor", "reserves = by_rank[4:5] + by_rank[6:7]  # M3b-anchor"]]'
mutant M4-reserve-crosses-half '[["entry[\"may_replace_paper_of_half\"] = tag  # M4-anchor", "entry[\"may_replace_paper_of_half\"] = HALVES[1 - HALVES.index(tag)]  # M4-anchor"]]'
mutant M5-arxiv-as-string '[["\"arxiv\": [aid],  # M5-anchor", "\"arxiv\": aid,  # M5-anchor"]]'
mutant M6-draw-sha-check-dropped '[["if sha(draw_b) != a.draw_sha256:  # M6-anchor", "if False:  # M6-anchor"]]'
echo "mutants: killed $killed/6, survived $survived"
[ "$survived" -eq 0 ] && [ "$killed" -eq 6 ]
