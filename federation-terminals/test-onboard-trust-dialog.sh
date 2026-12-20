#!/usr/bin/env bash
#
# test-onboard-trust-dialog.sh — inter#339: onboarding must never send keys into
# Claude Code's folder-trust dialog, and must not print "onboarded" for a pane
# that is no longer running claude.
#
# Uses a throwaway tmux session ("fed-test-339-<pid>") with fake panes, in the
# style of test-persona-file-loading.sh. Never targets the real "fed" session.
#
# Cases:
#   T1  onboard wait_ready on a trust-dialog pane          -> rc 2
#   T2  onboard wait_ready on a plain '❯ ' prompt pane     -> rc 0
#   T3  launch  wait_ready on a trust-dialog pane          -> rc 2 (resume re-anchor path)
#   T4  full onboard run, trust-dialog pane                -> exit 1, refuses, pane gets no keys
#   T5  full onboard run, prompt pane, expected cmd = bash -> exit 0, "onboarded"
#   T6  full onboard run, prompt pane, expected cmd = claude (default) but pane runs bash
#                                                          -> exit 1, "NOT onboarded"
#   T7  launch resume re-anchor into a pane that is not running claude -> rc 1, "NOT re-anchored"
# Mutants (each must make at least one case FAIL):
#   M1  onboard: the trust check removed from wait_ready
#   M2  onboard: the post-send pane_current_command check removed
#   M3  launch:  the trust check removed from wait_ready
#   M4  onboard: pane_for_cwd back to the active window only (no -s): T4 finds no pane
#   M5  launch:  the post-send pane_current_command check removed from the re-anchor
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
command -v tmux >/dev/null || { echo "SKIP: tmux not installed"; exit 0; }

TMP="$(mktemp -d)"
S="fed-test-339-$$"
cleanup() { tmux kill-session -t "$S" 2>/dev/null; rm -rf "$TMP"; }
trap cleanup EXIT

mkdir -p "$TMP/trust" "$TMP/ready"
# The trust pane prints the dialog's text and its '❯' option marker, then idles.
cat > "$TMP/trust.sh" <<'EOF'
clear
printf 'Do you trust the files in this folder?\n\n ❯ 1. Yes, I trust this folder\n   2. No, exit\n'
exec sleep 600
EOF

new_panes() {
  tmux kill-session -t "$S" 2>/dev/null
  tmux new-session -d -s "$S" -c "$TMP/trust" "bash --norc --noprofile $TMP/trust.sh"
  # The ready pane gets a new window, so the trust pane is NOT the active window: this also
  # exercises pane_for_cwd's session-wide (-s) lookup. Address panes by id, never by window
  # index (base-index differs between tmux configs).
  local rp_id; rp_id="$(tmux new-window -P -F '#{pane_id}' -t "$S" -c "$TMP/ready" "bash --norc --noprofile")"
  tmux send-keys -t "$rp_id" "PS1='❯ '; clear" C-m
  sleep 1
}
pane_of() { tmux list-panes -a -F '#{session_name} #{pane_id} #{pane_current_path}' | awk -v s="$S" -v d="$1" '$1==s && $3==d {print $2; exit}'; }

printf 'zz-trust | %s | AUTO | |\nzz-ready | %s | AUTO | |\n' "$TMP/trust" "$TMP/ready" > "$TMP/personas.conf"

run_cases() {  # $1 onboard script, $2 launch script; prints one line per case, returns #failures
  local ob="$1" lf="$2" f=0 rc out tp rp
  new_panes; tp="$(pane_of "$TMP/trust")"; rp="$(pane_of "$TMP/ready")"

  rc="$(source "$ob" --dry-run zz-none >/dev/null 2>&1; READY_TIMEOUT=3; wait_ready "$tp"; echo $?)"
  [ "$rc" = 2 ] && echo "  ok   T1 onboard wait_ready: trust dialog -> rc 2" || { echo "  FAIL T1 onboard wait_ready: trust dialog -> rc $rc, want 2"; f=$((f+1)); }

  rc="$(source "$ob" --dry-run zz-none >/dev/null 2>&1; READY_TIMEOUT=3; wait_ready "$rp"; echo $?)"
  [ "$rc" = 0 ] && echo "  ok   T2 onboard wait_ready: chat prompt -> rc 0" || { echo "  FAIL T2 onboard wait_ready: chat prompt -> rc $rc, want 0"; f=$((f+1)); }

  rc="$(sed -n '/^TRUST_RE=/p; /^wait_ready() {/,/^}/p' "$lf" > "$TMP/lf-fn.sh"; source "$TMP/lf-fn.sh"; READY_TIMEOUT=3; wait_ready "$tp"; echo $?)"
  [ "$rc" = 2 ] && echo "  ok   T3 launch wait_ready: trust dialog -> rc 2" || { echo "  FAIL T3 launch wait_ready: trust dialog -> rc $rc, want 2"; f=$((f+1)); }

  out="$(FED_TERMINALS_CONF="$TMP/personas.conf" FED_TMUX_SESSION="$S" READY_TIMEOUT=3 ONBOARD_VERIFY_DELAY=1 bash "$ob" zz-trust 2>&1)"; rc=$?
  sleep 0.5
  if [ "$rc" = 1 ] && [[ "$out" == *"folder-trust dialog — NOT sending"* ]] && ! tmux capture-pane -p -t "$tp" | grep -q 'federation persona'; then
    echo "  ok   T4 full run on the trust dialog: refuses, exit 1, no keys sent"
  else
    echo "  FAIL T4 full run on the trust dialog (exit $rc)"; printf '%s\n' "$out" | sed 's/^/       /' | tail -3; f=$((f+1))
  fi

  out="$(FED_TERMINALS_CONF="$TMP/personas.conf" FED_TMUX_SESSION="$S" READY_TIMEOUT=3 ONBOARD_VERIFY_DELAY=1 ONBOARD_EXPECT_CMD=bash bash "$ob" zz-ready 2>&1)"; rc=$?
  if [ "$rc" = 0 ] && [[ "$out" == *"→ onboarded zz-ready"* ]]; then
    echo "  ok   T5 full run on a live pane: onboarded, exit 0"
  else
    echo "  FAIL T5 full run on a live pane (exit $rc)"; printf '%s\n' "$out" | sed 's/^/       /' | tail -3; f=$((f+1))
  fi

  new_panes; rp="$(pane_of "$TMP/ready")"
  out="$(FED_TERMINALS_CONF="$TMP/personas.conf" FED_TMUX_SESSION="$S" READY_TIMEOUT=3 ONBOARD_VERIFY_DELAY=1 bash "$ob" zz-ready 2>&1)"; rc=$?
  if [ "$rc" = 1 ] && [[ "$out" == *"NOT onboarded"* ]] && [[ "$out" != *"→ onboarded"* ]]; then
    echo "  ok   T6 full run, pane not running claude: NOT onboarded, exit 1"
  else
    echo "  FAIL T6 full run, pane not running claude (exit $rc)"; printf '%s\n' "$out" | sed 's/^/       /' | tail -3; f=$((f+1))
  fi
  new_panes; rp="$(pane_of "$TMP/ready")"
  out="$(source "$lf" >/dev/null 2>&1; resolve_persona_file() { return 0; }; SESSION="$S"; READY_TIMEOUT=3; ONBOARD_VERIFY_DELAY=1
         send_resume_reanchor zz-ready "$TMP/ready" prompt/x.md 2>&1; echo "rc=$?")"
  if [[ "$out" == *"NOT re-anchored"* ]] && [[ "$out" == *"rc=1"* ]]; then
    echo "  ok   T7 launch re-anchor, pane not running claude: NOT re-anchored, rc 1"
  else
    echo "  FAIL T7 launch re-anchor, pane not running claude"; printf '%s\n' "$out" | sed 's/^/       /' | tail -3; f=$((f+1))
  fi
  return "$f"
}

echo "== inter#339: onboarding vs the folder-trust dialog =="
run_cases "$HERE/onboard-federation.sh" "$HERE/launch-federation.sh"; fails=$?

echo "== mutants (each must be KILLED) =="
mutant() {  # $1 id, $2 file to mutate (onboard|launch), $3 python old, $4 python new
  local id="$1" which="$2" mdir="$TMP/m-$1"
  mkdir -p "$mdir"; cp "$HERE"/*.tmpl "$HERE/onboard-federation.sh" "$HERE/launch-federation.sh" "$mdir/"
  python3 - "$mdir/$which-federation.sh" "$3" "$4" <<'EOF' || { echo "  FAIL $id: pattern not found exactly once"; return 1; }
import sys; f, o, n = sys.argv[1:]; t = open(f).read()
assert t.count(o) == 1; open(f, "w").write(t.replace(o, n))
EOF
  if run_cases "$mdir/onboard-federation.sh" "$mdir/launch-federation.sh" >/dev/null; then
    echo "  FAIL $id SURVIVED"; return 1
  fi
  echo "  ok   $id KILLED"; return 0
}
TRUST_LINE='    printf '"'"'%s'"'"' "$out" | grep -qiE "$TRUST_RE" && return 2
'
mutant M1 onboard "$TRUST_LINE" "" || fails=$((fails+1))
mutant M2 onboard '  if [ "$cmd" != "$ONBOARD_EXPECT_CMD" ]; then' '  if false; then' || fails=$((fails+1))
mutant M3 launch "$TRUST_LINE" "" || fails=$((fails+1))
mutant M4 onboard "list-panes -s -t" "list-panes -t" || fails=$((fails+1))
mutant M5 launch '  if [ "$cmd" != "${ONBOARD_EXPECT_CMD:-claude}" ]; then' '  if false; then' || fails=$((fails+1))

if [ "$fails" -eq 0 ]; then echo "RESULT: all passed"; exit 0; fi
echo "RESULT: $fails FAILED"; exit 1
