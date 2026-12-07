#!/bin/bash
# Gate-3 fix round: regenerate testlog-gate3.txt and the mutant table.
# Run from the wyrdload directory (inside the builder sandbox).
set -u
export GOFLAGS=-mod=mod GOPROXY=off
LOG=testlog-gate3.txt
{
  echo "NOTE: the real resource bound will use process peak RSS, not sampled HeapAlloc (cartan condition 4); not built in this round."
  echo "gofmt -l (empty = clean): [$(gofmt -l *.go cmd | tr '\n' ' ')]"
} > "$LOG"
go vet ./... >> "$LOG" 2>&1
echo "go vet exit=$?" >> "$LOG"
go test -v ./... > .t.out 2>&1
rc=$?
cat .t.out >> "$LOG"
{
  echo ""
  echo "=== MUTANT TABLE (test-injected) === name | result | killing test (test function in which the mutant was evaluated)"
} >> "$LOG"
awk '/^=== RUN/{cur=$3} /mutant .* (KILLED|SURVIVED)$/{l=$0; sub(/^.*mutant /,"",l); r=(l ~ /SURVIVED$/)?"SURVIVED":"KILLED"; sub(/ (KILLED|SURVIVED)$/,"",l); printf "%s | %s | %s\n", l, r, cur}' .t.out >> "$LOG"
echo "" >> "$LOG"
echo "=== MUTANT TABLE (source mutants, applied to a temp copy of the package) ===" >> "$LOG"

run_src() { # name file sed-expr
  local name=$1 f=$2 expr=$3 d=.mut_$1
  local rc k
  rm -rf "$d"; mkdir "$d"; cp -r ./*.go go.mod wyrdmodel "$d"/
  sed -i "$expr" "$d/$f"
  if cmp -s "$f" "$d/$f"; then echo "$name | NOT-APPLIED | -" >> "$LOG"; rm -rf "$d"; return; fi
  (cd "$d" && go test -timeout 30s ./ 2>&1) > .m.out
  rc=$?
  k=$(grep -- '^--- FAIL' .m.out | awk '{print $3}' | tr '\n' ' ')
  if [ "$rc" -ne 0 ] && grep -q 'panic: test timed out' .m.out; then
    echo "$name | KILLED (timeout) | timeout@30s" >> "$LOG"
  elif [ -n "$k" ]; then echo "$name | KILLED | $k" >> "$LOG"
  elif grep -q 'build failed' .m.out; then echo "$name | BUILD-FAILED | -" >> "$LOG"
  else echo "$name | SURVIVED | -" >> "$LOG"; fi
  rm -rf "$d"
}
run_src "cartan-A realPair != to ==" l5.go 's/a\.Relation != b\.Relation/a.Relation == b.Relation/'
run_src "cartan-B DependsOnCone follows Nodes[0] (all uses)" bench.go '/^func DependsOnCone/,/^}/ s/Nodes\[1\]/Nodes[0]/g'
# --- T-G3REC reconstructed + KAT control mutants (contextus-spike, 2026-12-06) ---
# Dropped follow-step variant (cartan seq 880; builder T-G3FIX "extra variant that
# changed only the follow step"). In DependsOnCone at bench.go @37fc4a4e, reverse ONLY
# the three advance refs to the next node -- L113 seen[e.Nodes[1]]=true, L114 out=append
# e.Nodes[1], L115 q=append e.Nodes[1] -- to Nodes[0], while KEEPING the dedup/start guard
# at L110 (seen[e.Nodes[1]]) at Nodes[1]. The object is then never marked seen, so u
# re-matches its own outgoing edge every pass -> non-terminating -> go test -timeout fires.
# This differs from cartan-B, which flips all four refs (incl. the guard) -> empty cone,
# terminates. Expected: KILLED (timeout). If it terminates, the real result is logged.
run_src "dropped-followstep DependsOnCone advance-Nodes0 keep-guard (reconstructed T-G3FIX)" bench.go '/^func DependsOnCone/,/^}/{s/seen\[e\.Nodes\[1\]\] = true/seen[e.Nodes[0]] = true/;s/out = append(out, e\.Nodes\[1\])/out = append(out, e.Nodes[0])/;s/q = append(q, e\.Nodes\[1\])/q = append(q, e.Nodes[0])/}'
# KAT control (hang): never pop the BFS queue -> len(q)>0 forever. Provable hang; MUST log KILLED (timeout).
run_src "KAT-hang DependsOnCone no-pop q0" bench.go '/^func DependsOnCone/,/^}/ s/q = q\[1:\]/q = q[0:]/'
# KAT control (survive): commutative reorder of pool, provably equivalent. MUST log SURVIVED.
run_src "KAT-survive (classifier control -- not a gate-3 surviving mutant) GenClaims pool reorder equivalent" bench.go '/^func GenClaims/,/^}/ s|pool := n/2 + 5|pool := 5 + n/2|'
rm -f .t.out .m.out
cat "$LOG" | sed -n '/=== MUTANT TABLE/,$p'
# T0 (2026-12-07): assert the classifier KAT controls. A mismatch fails the run.
kat_hang=$(awk -F' [|] ' '/^KAT-hang /{print $2}' "$LOG")
kat_surv=$(awk -F' [|] ' '/^KAT-survive \(classifier control/{print $2}' "$LOG")
if [ "$kat_hang" != "KILLED (timeout)" ]; then
  echo "KAT ASSERT FAIL: KAT-hang expected 'KILLED (timeout)', got '$kat_hang'"; exit 1
fi
if [ "$kat_surv" != "SURVIVED" ]; then
  echo "KAT ASSERT FAIL: KAT-survive (classifier control) expected 'SURVIVED', got '$kat_surv'"; exit 1
fi
echo "KAT ASSERT OK: KAT-hang=KILLED (timeout); KAT-survive (classifier control)=SURVIVED"
exit $rc
