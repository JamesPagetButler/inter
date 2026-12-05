#!/usr/bin/env bash
#
# test-pane-for-cwd.sh — regression test for the session-wide pane lookup.
#
# Bug (2026-12-05): pane_for_cwd() in onboard-federation.sh and launch-federation.sh, and the
# banner scan in token-watchdog.sh, used `tmux list-panes -t "$SESSION"`. Without -s that lists
# only the panes of the session's ACTIVE window. The default LAYOUT=windows puts one seat per
# window, so a seat in any other window was invisible: `onboard-federation.sh polya` reported
# "no pane with cwd …" for a pane whose cwd matched, and token-watchdog scanned one seat only.
# Fix: `tmux list-panes -s -t "$SESSION"` (every pane in every window of the session).
#
# Runs on a PRIVATE tmux server (-L <socket>), never the real "fed" session.
# Mutation check (always runs): mutant no-s strips the -s from temp copies; the suite must FAIL on it.
#
# Usage: ./test-pane-for-cwd.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMPDIR="$(mktemp -d)"
SOCK=""
trap 'for s in pfc-$$-real pfc-$$-mut; do command tmux -L "$s" kill-server 2>/dev/null; done; rm -rf "$TMPDIR"' EXIT

command -v tmux >/dev/null || { echo "SKIP: tmux not installed"; exit 0; }

# Extract pane_for_cwd() from a script, without running the script.
extract_fn() { sed -n '/^pane_for_cwd() {/,/^}/p' "$1"; }

run_suite() {  # $1 = dir holding the scripts under test, $2 = socket name; returns #failures
  local dir="$1" fails=0 f got
  SOCK="$2"   # one private tmux server per run (no kill/restart race)
  local A="$TMPDIR/seat-a" B="$TMPDIR/seat-b" C="$TMPDIR/seat-c"
  mkdir -p "$A" "$B" "$C"
  command tmux -L "$SOCK" new-session -d -s fedtest -n a -c "$A"
  command tmux -L "$SOCK" new-window -d -t fedtest -n b -c "$B"
  command tmux -L "$SOCK" new-window -d -t fedtest -n c -c "$C"
  command tmux -L "$SOCK" select-window -t fedtest:a   # active window = a

  for f in onboard-federation.sh launch-federation.sh; do
    got="$(
      tmux() { command tmux -L "$SOCK" "$@"; }
      SESSION=fedtest
      eval "$(extract_fn "$dir/$f")"
      pane_for_cwd "$B"
    )"
    if [ -n "$got" ]; then echo "PASS $f: finds a seat in a non-active window"
    else echo "FAIL $f: seat in non-active window not found"; fails=$((fails+1)); fi

    got="$(
      tmux() { command tmux -L "$SOCK" "$@"; }
      SESSION=fedtest
      eval "$(extract_fn "$dir/$f")"
      pane_for_cwd "$TMPDIR/nowhere"
    )"
    if [ -z "$got" ]; then echo "PASS $f: unknown cwd returns empty"
    else echo "FAIL $f: unknown cwd returned '$got'"; fails=$((fails+1)); fi
  done

  # token-watchdog: its pane scan must cover all three windows.
  local n
  n="$(grep -oE 'tmux list-panes[^)]*' "$dir/token-watchdog.sh" | head -1)"
  n="$(tmux() { command tmux -L "$SOCK" "$@"; }; SESSION=fedtest; eval "$n" | wc -l)"
  if [ "$n" -eq 3 ]; then echo "PASS token-watchdog.sh: scans all 3 windows"
  else echo "FAIL token-watchdog.sh: scans $n of 3 windows"; fails=$((fails+1)); fi

  return "$fails"
}

echo "== suite on the real scripts"
run_suite "$HERE" "pfc-$$-real"; real=$?

echo "== mutant no-s (drop -s): must FAIL"
M="$TMPDIR/mut"; mkdir -p "$M"
for f in onboard-federation.sh launch-federation.sh token-watchdog.sh; do
  sed 's/tmux list-panes -s -t "\$SESSION"/tmux list-panes -t "$SESSION"/' "$HERE/$f" > "$M/$f"
done
run_suite "$M" "pfc-$$-mut"; mut=$?
if [ "$mut" -gt 0 ]; then echo "KILLED no-s ($mut failures)"; else echo "SURVIVED no-s"; fi

[ "$real" -eq 0 ] && [ "$mut" -gt 0 ] && { echo "OK"; exit 0; }
echo "NOT OK"; exit 1
