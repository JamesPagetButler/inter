#!/usr/bin/env bash
# Source mutants for r1.2a_t2_draw.py, each run against test_r1.2a_t2_draw.py on a temp copy.
# Baseline must pass first; exits non-zero if any mutant SURVIVES. Temp paths are never printed.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
TOOL="$HERE/r1.2a_t2_draw.py"; TEST="$HERE/test_r1.2a_t2_draw.py"
T="$(mktemp -d)" || exit 1
trap 'rm -rf "$T"' EXIT
if T2_TOOL="$TOOL" python3 "$TEST" >"$T/base.log" 2>&1; then echo "baseline: PASS"; else echo "baseline: FAIL"; cat "$T/base.log"; exit 1; fi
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
  if T2_TOOL="$T/m.py" python3 "$TEST" >"$T/m.log" 2>&1; then
    echo "SURVIVED $name"; survived=$((survived+1))
  else
    echo "KILLED   $name  ($(grep -c '^FAIL' "$T/m.log") tests failed)"; killed=$((killed+1))
  fi
}
mutant M1-ordering  '[["key=lambda i: _h(tag, i))", "key=lambda i: _h(tag, i), reverse=True)"]]'
mutant M2-direction '[["nb = {b for a, b in edges if a == seed} | {a for a, b in edges if b == seed}", "nb = {b for a, b in edges if a == seed}"]]'
mutant M3-tag-swap  '[["draw_half(cin, TAG_IN, edges)", "draw_half(cin, TAG_OUT, edges)"], ["draw_half(cout, TAG_OUT, edges)", "draw_half(cout, TAG_IN, edges)"]]'
mutant M4-reserve-reversed '[["picked = ranked[:K]", "picked = ranked[:N_PAPER] + ranked[N_PAPER:K][::-1]"]]'
mutant M5-missing-pin '[["if hashlib.sha256(b).hexdigest() != sha:", "if False:"]]'
mutant M6-overlap-removal '[["cout = man_ids - dg - excl", "cout = man_ids - dg"]]'
# M7 = reviewer cartan's C4: seed neighbours ordered by id instead of by hash
mutant M7-neighbour-id-order '[["nb_ranked = [i for i in o[1:] if i in nb]  # M7-anchor", "nb_ranked = sorted(i for i in o[1:] if i in nb)  # M7-anchor"]]'
mutant M8-overwrite-refusal-removed '[["if (Path(a.out) / \"draw_result.json\").exists():  # M8-anchor", "if False:  # M8-anchor"]]'
mutant M9-host-nids-check-removed '[["if ej[\"host\"] != \"https://api.openalex.org/works\" or ej[\"n_ids\"] != 100:  # M9-anchor", "if False:  # M9-anchor"]]'
echo "mutants: killed $killed/9, survived $survived"
[ "$survived" -eq 0 ] && [ "$killed" -eq 9 ]
