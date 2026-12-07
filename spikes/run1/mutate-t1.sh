#!/usr/bin/env bash
# T1 mutation check for r1.2a_t1_edge_fetch.py. Offline; works on a temp copy only.
#   baseline: the unmutated source must PASS the KAT
#   M1-429:    the 429 stop is replaced by a retry          -> must be KILLED
#   M2-pacing: the pacing sleep is removed                  -> must be KILLED
#   M3-missing: the missing-id VOID is disabled              -> must be KILLED
#   M4-redirect: NoRedirect is dropped from the opener       -> must be KILLED
# Exits non-zero if the baseline fails or any mutant SURVIVES.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON:-python3}"
FILES=(r1.2a_t1_edge_fetch.py test_r1.2a_t1_edge_fetch.py s4_corpus_manifest_100.json)
fail=0

run_case() {  # name, python-replacement-old, python-replacement-new ('' = baseline)
  local name="$1" old="$2" new="$3" d
  d="$(mktemp -d)" || exit 1
  for f in "${FILES[@]}"; do cp "$HERE/$f" "$d/" || exit 1; done
  if [ -n "$old" ]; then
    OLD="$old" NEW="$new" "$PY" - "$d/r1.2a_t1_edge_fetch.py" <<'EOF' || { echo "$name: anchor not found"; exit 1; }
import os, sys
p = sys.argv[1]; s = open(p).read(); old, new = os.environ["OLD"], os.environ["NEW"]
assert s.count(old) == 1, "anchor must occur exactly once"
open(p, "w").write(s.replace(old, new))
EOF
  fi
  echo "=== $name (copy in $d)"
  if "$PY" "$d/test_r1.2a_t1_edge_fetch.py" 2>&1 | tail -8; [ "${PIPESTATUS[0]}" -eq 0 ]; then
    if [ -n "$old" ]; then echo "$name: SURVIVED"; fail=1; else echo "$name: PASS"; fi
  else
    if [ -n "$old" ]; then echo "$name: KILLED"; else echo "$name: FAIL"; fail=1; fi
  fi
  rm -rf "$d"
}

run_case baseline "" ""
run_case M1-429 \
  'raise RunVoid("HTTP 429 (rate limited): STOP, no retry")  # M1-anchor' \
  'return get(url, opener, pacer)  # M1: retry on 429'
run_case M2-pacing \
  'self.sleep(wait)  # M2-anchor' \
  'pass  # M2: no pacing'
run_case M3-missing \
  'if missing:' \
  'if False:  # M3: missing-id VOID disabled'
run_case M4-redirect \
  'return urllib.request.build_opener(NoRedirect())  # M4-anchor' \
  'return urllib.request.build_opener()  # M4: default handler follows redirects'

if [ "$fail" -ne 0 ]; then echo "MUTATE-T1: FAIL"; exit 1; fi
echo "MUTATE-T1: OK (baseline PASS, all mutants KILLED)"
