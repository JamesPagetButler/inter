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
  rm -rf "$d"; mkdir "$d"; cp -r ./*.go go.mod wyrdmodel "$d"/
  sed -i "$expr" "$d/$f"
  if cmp -s "$f" "$d/$f"; then echo "$name | NOT-APPLIED | -" >> "$LOG"; rm -rf "$d"; return; fi
  (cd "$d" && go test -timeout 30s ./ 2>&1) > .m.out
  local k
  k=$(grep -- '^--- FAIL' .m.out | awk '{print $3}' | tr '\n' ' ')
  if [ -n "$k" ]; then echo "$name | KILLED | $k" >> "$LOG"
  elif grep -q 'build failed' .m.out; then echo "$name | BUILD-FAILED | -" >> "$LOG"
  else echo "$name | SURVIVED | -" >> "$LOG"; fi
  rm -rf "$d"
}
run_src "cartan-A realPair != to ==" l5.go 's/a\.Relation != b\.Relation/a.Relation == b.Relation/'
run_src "cartan-B DependsOnCone follows Nodes[0] (all uses)" bench.go '/^func DependsOnCone/,/^}/ s/Nodes\[1\]/Nodes[0]/g'
rm -f .t.out .m.out
cat "$LOG" | sed -n '/=== MUTANT TABLE/,$p'
exit $rc
