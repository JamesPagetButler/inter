#!/usr/bin/env bash
#
# test-onboard-state-step.sh — inter#234 AC1: every seat's boot prompt loads its
# seat state file (state/<seat>.md, best-practices/seat-state.md) after the bus
# catch-up, and says so explicitly when the file is absent.
#
# Renders both onboard templates the way onboard-federation.sh does (its own
# render()), so a change to either the template or the renderer is caught.
# Mutants M1 (the step deleted from the generic template) and M2 (from the
# persona-file template) must be KILLED.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fails=0

check_dir() {  # check_dir <dir holding the two templates>; prints results, returns #failures
  local d="$1" f=0 out t
  for t in onboard-prompt.tmpl onboard-prompt-personafile.tmpl; do
    out="$(source "$HERE/onboard-federation.sh" --dry-run zz-none >/dev/null 2>&1
           render zz-seat /ws/zz zz-role "$d/$t" prompt/zz.md)"
    if [[ "$out" == *"/ws/zz/state/zz-seat.md"* ]] && [[ "$out" == *"no state file"* ]] && [[ "$out" == *"answer its open obligations"* ]]; then
      echo "  ok   $t: loads /ws/zz/state/zz-seat.md and names the absent case"
    else
      echo "  FAIL $t: state-file step missing or does not name the absent case"; f=$((f+1))
    fi
    # Order: the state load comes after the bus catch-up (poll_inbox), per AC1.
    local p s
    p="$(printf '%s' "$out" | grep -bo 'poll_inbox' | head -1 | cut -d: -f1)"
    s="$(printf '%s' "$out" | grep -bo 'state/zz-seat.md' | head -1 | cut -d: -f1)"
    if [ -n "$p" ] && [ -n "$s" ] && [ "$s" -gt "$p" ]; then
      echo "  ok   $t: the state load comes after poll_inbox"
    else
      echo "  FAIL $t: the state load is not after poll_inbox (poll_inbox@${p:-none}, state@${s:-none})"; f=$((f+1))
    fi
  done
  return "$f"
}

echo "== inter#234 AC1: boot loads the seat state file =="
check_dir "$HERE"; fails=$?

echo "== mutant (must be KILLED) =="
cp "$HERE"/onboard-prompt*.tmpl "$TMP/"
python3 - "$TMP/onboard-prompt.tmpl" <<'EOF'
import re, sys
f = sys.argv[1]; t = open(f).read()
n = re.sub(r'then \(6\) LOAD your seat state file .*?never skip it silently\. Then', 'then', t, count=1, flags=re.S)
assert n != t, "mutation did not apply"
open(f, "w").write(n)
EOF
if check_dir "$TMP" >/dev/null; then echo "  FAIL M1 (state step deleted) SURVIVED"; fails=$((fails+1)); else echo "  ok   M1 (state step deleted) KILLED"; fi
cp "$HERE"/onboard-prompt*.tmpl "$TMP/"
python3 - "$TMP/onboard-prompt-personafile.tmpl" <<'EOF2'
import re, sys
f = sys.argv[1]; t = open(f).read()
n = re.sub(r'then LOAD your seat state file .*?or say "no state file" if it does not, and ', '', t, count=1, flags=re.S)
assert n != t, "mutation did not apply"
open(f, "w").write(n)
EOF2
if check_dir "$TMP" >/dev/null; then echo "  FAIL M2 (persona-file template state step deleted) SURVIVED"; fails=$((fails+1)); else echo "  ok   M2 (persona-file template state step deleted) KILLED"; fi

if [ "$fails" -eq 0 ]; then echo "RESULT: all passed"; exit 0; fi
echo "RESULT: $fails FAILED"; exit 1
