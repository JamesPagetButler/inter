#!/usr/bin/env bash
# Mutation run for r1.2a_x1_extract.py (L1). Run ONLY under boxrun:
#   boxrun --wait --priority P3 --label x1-mutants --timeout 600 -- bash spikes/run1/mutate-x1.sh
# Each mutant: copy the module to its own temp dir, replace the single line marked
# `# Mn-anchor` by sed (indentation kept), check the anchor matched exactly once and the
# copy changed, then run the suite serially (no -n / xdist) with X1_MODULE pointing at
# the copy. The original is never edited; its sha is verified unchanged at the end.
# Mutants: packet #9's seven (M1-M7), #9a item 1 (M8), #9a item 5's three (M9-M11).
set -u
cd "$(dirname "$0")/../.." || exit 1
MOD=spikes/run1/r1.2a_x1_extract.py
TEST=spikes/run1/test_r1.2a_x1_extract.py
ORIG=$(sha256sum "$MOD" | cut -d' ' -f1)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

NAMES=(
  "" "text-to-argv" "pin-check-removed" "verbatim-removed" "capped-removed"
  "over-window-removed" "retry-added" "lock-removed" "text-sha-removed"
  "weighted-0.1-to-1.0" "validate_claim-removed" "attribution-check-removed"
)
REPL=(
  ""
  "stdin_payload, extra_args = None, [text]"
  "if False:"
  "return True"
  "capped = False"
  "if False:"
  "proc, dur = invoke(argv, stdin_payload, args.timeout)"
  "fd = os.open(lock_path, os.O_CREAT | os.O_WRONLY)"
  "if False:"
  "weighted = inp + cc + out + 1.0 * cr"
  "viol = []"
  "attr_bad = None"
)

fail=0
printf '%-4s %-28s %s\n' "ID" "MUTANT" "RESULT"
for i in $(seq 1 11); do
  anchor="# M${i}-anchor"
  n=$(grep -c -- "${anchor}\( (.*)\)\?\$" "$MOD")
  if [ "$n" != "1" ]; then echo "M$i anchor count $n != 1"; fail=1; continue; fi
  d="$TMP/m$i"; mkdir -p "$d"; cp "$MOD" "$d/r1.2a_x1_extract.py"
  sed -i "s~^\([[:space:]]*\).*${anchor}\( (.*)\)\?\$~\1${REPL[$i]}  ${anchor}~" "$d/r1.2a_x1_extract.py"
  if [ "$(sha256sum "$d/r1.2a_x1_extract.py" | cut -d' ' -f1)" = "$ORIG" ]; then
    echo "M$i sed did not change the copy"; fail=1; continue
  fi
  X1_MODULE="$d/r1.2a_x1_extract.py" python3 -m pytest -q -p no:cacheprovider --import-mode=importlib "$TEST" > "$d/log" 2>&1
  rc=$?
  nf=$(grep -oE '[0-9]+ failed' "$d/log" | tail -1 | cut -d' ' -f1)
  if [ "$rc" != "0" ] && [ -n "$nf" ] && [ "$nf" -gt 0 ]; then
    printf '%-4s %-28s KILLED(%s)\n' "M$i" "${NAMES[$i]}" "$nf"
  else
    printf '%-4s %-28s SURVIVED (rc=%s)\n' "M$i" "${NAMES[$i]}" "$rc"; fail=1
  fi
done
if [ "$(sha256sum "$MOD" | cut -d' ' -f1)" != "$ORIG" ]; then echo "ORIGINAL CHANGED"; fail=1; fi
echo "original sha256 $ORIG verified unchanged"
exit $fail
