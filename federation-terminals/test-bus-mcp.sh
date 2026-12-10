#!/usr/bin/env bash
#
# test-bus-mcp.sh — inter#228 dry-run finding 1: a seat workdir with no sessionbridge MCP
# (local scope in ~/.claude.json) gets it added by the launcher before the seat's first boot.
#
# Sources launch-federation.sh (its dispatch is guarded). A fake `claude` records its argv and
# cwd and writes the entry into a fake ~/.claude.json, the way `claude mcp add-json -s local`
# does. Never touches the real ~/.claude.json, tmux or the bus.
# Mutants (each must be KILLED): M1 ensure_bus_mcp never adds; M2 a no-onboard seat gets it too;
# M3 the add is run outside the seat's workdir (wrong project).
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
command -v jq >/dev/null || { echo "SKIP: jq not installed"; exit 0; }

run_suite() {  # $1 = launcher; prints results; returns #failures
  local launcher="$1"
  (
    export HOME="$TMP/home"; mkdir -p "$HOME/.federation-watcher"
    # shellcheck disable=SC1090
    source "$launcher" >/dev/null 2>&1
    fails=0
    ok()  { echo "  ok   $1"; }
    bad() { echo "  FAIL $1"; fails=$((fails+1)); }
    CLAUDE_JSON="$TMP/claude.json"
    SB_SERVER="$TMP/sb/server.py"; SB_PYTHON="$TMP/sb/python"
    mkdir -p "$TMP/sb"; : > "$SB_SERVER"; printf '#!/bin/sh\n' > "$SB_PYTHON"; chmod +x "$SB_PYTHON"
    # fake claude: log argv+cwd; on `mcp add-json -s local <name> <json>`, write the entry for $PWD
    CLAUDE_BIN="$TMP/fake-claude"
    cat > "$CLAUDE_BIN" <<'FAKE'
#!/usr/bin/env bash
echo "cwd=$PWD argv=$*" >> "$FAKE_LOG"
if [ "$1 $2 $3 $4" = "mcp add-json -s local" ]; then
  t="$(mktemp)"; jq --arg wd "$PWD" --arg n "$5" --argjson j "$6" '.projects[$wd].mcpServers[$n]=$j' "$CLAUDE_JSON" > "$t" && mv "$t" "$CLAUDE_JSON"
fi
FAKE
    chmod +x "$CLAUDE_BIN"; export FAKE_LOG="$TMP/fake.log" CLAUDE_JSON
    W1="$TMP/wd-new"; W2="$TMP/wd-has"; W3="$TMP/wd-offbus"; mkdir -p "$W1" "$W2" "$W3"
    jq -n --arg w2 "$W2" '{projects:{($w2):{mcpServers:{sessionbridge:{type:"stdio",command:"x",args:[]}}}}}' > "$CLAUDE_JSON"
    : > "$FAKE_LOG"

    [ "$(bus_mcp_state "$W1")" = missing ] && ok "T1 state: a fresh workdir reads missing" || bad "T1 state of a fresh workdir: $(bus_mcp_state "$W1")"
    [ "$(bus_mcp_state "$W2")" = ok ] && ok "T2 state: a configured workdir reads ok" || bad "T2 state of a configured workdir"

    out="$(ensure_bus_mcp seat-new "$W1" "")"
    if [ "$(bus_mcp_state "$W1")" = ok ] && grep -q "cwd=$W1 argv=mcp add-json -s local sessionbridge" "$FAKE_LOG" && [[ "$out" == *"added the sessionbridge MCP"* ]]; then
      ok "T3 missing -> added, run in the seat's own workdir, reported"
    else bad "T3 missing workdir not fixed (log: $(cat "$FAKE_LOG")) out: $out"; fi
    n_before="$(wc -l < "$FAKE_LOG")"
    ensure_bus_mcp seat-new "$W1" "" >/dev/null; ensure_bus_mcp seat-has "$W2" "" >/dev/null
    [ "$(wc -l < "$FAKE_LOG")" = "$n_before" ] && ok "T4 idempotent: an ok workdir is never re-added" || bad "T4 re-added an ok workdir"
    ensure_bus_mcp seat-off "$W3" "no-onboard" >/dev/null
    [ "$(bus_mcp_state "$W3")" = missing ] && ok "T5 a no-onboard (off-bus) seat is left alone" || bad "T5 off-bus seat got the bus MCP"
    W4="$TMP/wd-noserver"; mkdir -p "$W4"
    out="$(SB_SERVER="$TMP/none.py" ensure_bus_mcp seat-ns "$W4" "")"; rc=$?
    [ "$rc" -ne 0 ] && [[ "$out" == *"not installed"* ]] && [ "$(bus_mcp_state "$W4")" = missing ] \
      && ok "T6 no sessionbridge server installed -> loud warning, nothing written" || bad "T6 rc=$rc out=$out"
    out="$(BUS_MCP=0 ensure_bus_mcp seat-x "$W4" "")"
    [ "$(bus_mcp_state "$W4")" = missing ] && ok "T7 BUS_MCP=0 skips" || bad "T7 BUS_MCP=0 did not skip"
    exit "$fails"
  )
}

echo "== inter#228 finding 1: the launcher adds a missing sessionbridge MCP before boot =="
run_suite "$HERE/launch-federation.sh"; fails=$?

echo "== mutants (each must be KILLED) =="
mutant() {  # $1 id, $2 python old, $3 python new
  local m="$TMP/m-$1.sh"
  python3 - "$HERE/launch-federation.sh" "$m" "$2" "$3" <<'PY' || { echo "  FAIL $1: pattern not found exactly once"; return 1; }
import sys; src, dst, o, n = sys.argv[1:]; t = open(src).read()
assert t.count(o) == 1; open(dst, "w").write(t.replace(o, n))
PY
  if run_suite "$m" >/dev/null; then echo "  FAIL $1 SURVIVED"; return 1; fi
  echo "  ok   $1 KILLED"
}
mutant M1 '  [ "$st" = "missing" ] || return 0' '  return 0' || fails=$((fails+1))
mutant M2 '  has_flag "$flags" no-onboard && return 0' '  :' || fails=$((fails+1))
mutant M3 '(cd "$wd" && "$CLAUDE_BIN" mcp add-json' '(cd "$HOME" && "$CLAUDE_BIN" mcp add-json' || fails=$((fails+1))

if [ "$fails" -eq 0 ]; then echo "RESULT: all passed"; exit 0; fi
echo "RESULT: $fails FAILED"; exit 1
