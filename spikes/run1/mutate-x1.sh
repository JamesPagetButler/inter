#!/usr/bin/env bash
# Mutation run for r1.2a_x1_extract.py (L1). Run ONLY under boxrun:
#   boxrun --wait --priority P3 --label x1-mutants --timeout 600 -- bash spikes/run1/mutate-x1.sh
# Each mutant: copy the module to its own temp dir, replace the single line marked
# `# Mn-anchor` by sed (indentation kept), check the anchor matched exactly once and the
# copy changed, then run the suite serially (no -n / xdist) with X1_MODULE pointing at
# the copy. The original is never edited; its sha is verified unchanged at the end.
# Mutants: packet #9's seven (M1-M7), #9a item 1 (M8), #9a item 5's three (M9-M11);
# packet #14 G3's four (M20-M23); packet #15 G4's eight (M12-M15, M24-M27) and G6's two (M28-M29); packet #27's four loader survivors (M57-M60;
# an M16 anchor in the G2 code predates packet #14 and has no mutant here). The shared loader r1.2a_quote_norm.py is
# copied beside each mutant; FILE[i] names which copy the anchor is in (x1 = driver, qn = loader).
set -u
cd "$(dirname "$0")/../.." || exit 1
MOD=spikes/run1/r1.2a_x1_extract.py
TEST=spikes/run1/test_r1.2a_x1_extract.py
QN=spikes/run1/r1.2a_quote_norm.py
ORIG_QN=$(sha256sum "$QN" | cut -d' ' -f1)
ORIG=$(sha256sum "$MOD" | cut -d' ' -f1)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

NAMES=(
  "" "text-to-argv" "pin-check-removed" "verbatim-removed" "capped-removed"
  "over-window-removed" "retry-added" "lock-removed" "text-sha-removed"
  "weighted-0.1-to-1.0" "validate_claim-removed" "attribution-check-removed"
  "rubric-echo-forced-true" "stated-note-unchecked" "p4-before-end-accepted" "window-gt-to-ge"
  "" "" "" ""
  "ascii-only-collapse" "latex-false" "strip-skipped" "whole-file-sha-skipped"
  "nonzero-exit-ok" "no-stderr-fallback" "timeout-as-error" "usage-guard-narrowed"
  "over-reserve-max-tokens-dropped" "over-band-low-bound-dropped"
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
  "\"rubric_echo_ok\": True, \"claims_end_present\": claims_end,"
  "if not a.get(\"statement_quote\"):"
  "p4_present = True"
  "over = est * 10 >= 9 * window"
  "" "" "" ""
  "return __import__(\"re\").sub(\"[\" + \"\".join(map(chr, (32, 9, 10, 13, 12, 11))) + \"]+\", \" \", s)"
  "QUOTE_LATEX = False"
  "span_n = norm_quote(span, normalise)"
  "if False:"
  "if False:"
  "text = result_text"
  "return \"error\", stderr_text"
  "except ZeroDivisionError:"
  "hit_max = False"
  "tel[\"over_band\"] = n > args.band_hi * expect"
)
FILE=()
for i in $(seq 0 29); do FILE[$i]=x1; done
FILE[23]=qn
# packet #27 (L1h) loader survivors, cartan seq 1269: G3a, G3d, G3h in the loader, G3g in the driver.
NAMES[57]="qn-extra-check-off";   REPL[57]="if False:";                     FILE[57]=qn
NAMES[58]="qn-missing-check-off"; REPL[58]="if False:";                     FILE[58]=qn
NAMES[59]="qn-builtins-unfiltered"; REPL[59]="return sorted(loaded - bound)"; FILE[59]=qn
NAMES[60]="qn-refusal-unmapped";  REPL[60]="raise";                         FILE[60]=x1
IDS="${X1_IDS:-1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 20 21 22 23 24 25 26 27 28 29 57 58 59 60}"  # X1_IDS: one batch-script call per mutant

fail=0
printf '%-4s %-28s %s\n' "ID" "MUTANT" "RESULT"
for i in $IDS; do
  anchor="# M${i}-anchor"
  if [ "${FILE[$i]}" = qn ]; then SRC=$QN; BASE=r1.2a_quote_norm.py; O=$ORIG_QN
  else SRC=$MOD; BASE=r1.2a_x1_extract.py; O=$ORIG; fi
  n=$(grep -c -- "${anchor}\( (.*)\)\?\$" "$SRC")
  if [ "$n" != "1" ]; then echo "M$i anchor count $n != 1"; fail=1; continue; fi
  d="$TMP/m$i"; mkdir -p "$d"; cp "$MOD" "$QN" "$d/"
  sed -i "s~^\([[:space:]]*\).*${anchor}\( (.*)\)\?\$~\1${REPL[$i]}  ${anchor}~" "$d/$BASE"
  if [ "$(sha256sum "$d/$BASE" | cut -d' ' -f1)" = "$O" ]; then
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
if [ "$(sha256sum "$QN" | cut -d' ' -f1)" != "$ORIG_QN" ]; then echo "ORIGINAL LOADER CHANGED"; fail=1; fi
echo "original sha256 $ORIG verified unchanged"
echo "original loader sha256 $ORIG_QN verified unchanged"
exit $fail
