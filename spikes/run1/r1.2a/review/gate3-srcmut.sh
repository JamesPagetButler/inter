#!/bin/bash
# Source-level mutants for gate 3: each one-line edit must make `go test` FAIL.
cd "$(dirname "$0")/wyrdload" || exit 1
export GOMAXPROCS=1 GOFLAGS=-mod=mod GOTOOLCHAIN=local GOPROXY=off OPENBLAS_NUM_THREADS=1
run() { timeout --foreground -k 10 300 go test -timeout 60s -count=1 ./... 2>&1; }
echo "== baseline"; out=$(run); rc=$?; echo "$out" | tail -2; [ $rc -eq 0 ] || { echo "BASELINE FAILS"; exit 1; }
mut() {  # name file old new
  local name="$1" f="$2" old="$3" new="$4"
  cp "$f" "$f.orig" || exit 1
  python3 -I -c 'import sys;p,o,n=sys.argv[1:];s=open(p).read();assert s.count(o)==1,(o,s.count(o));open(p,"w").write(s.replace(o,n))' "$f" "$old" "$new" || { mv "$f.orig" "$f"; echo "$name: PATCH-FAILED"; return; }
  out=$(run); rc=$?
  mv "$f.orig" "$f"
  if [ $rc -ne 0 ]; then echo "$name: KILLED by: $(echo "$out" | grep -E '^\s*--- FAIL' | sed 's/^ *--- FAIL: //;s/ (.*//' | tr '\n' ' ')"; else echo "$name: SURVIVED"; fi
}
mut "S1 excludes signed +1"            claim.go 'case "excludes":
		return ChanEvidential, -1' 'case "excludes":
		return ChanEvidential, 1'
mut "S2 evidential constant sign"      l5.go 'return detectNegCycles(s, evidentialInclude, realSign)' 'return detectNegCycles(s, evidentialInclude, func(EdgeMeta) int { return 1 })'
mut "S3 conditions not normalised"     l5.go 'NormaliseV1(a.Conditions) == NormaliseV1(b.Conditions)' 'a.Conditions == b.Conditions'
mut "S4 conditions ignored"            l5.go 'NormaliseV1(a.Conditions) == NormaliseV1(b.Conditions)' 'true'
mut "S5 baseline ignored"              l5.go 'NormaliseV1(a.Baseline) == NormaliseV1(b.Baseline) &&' 'true &&'
mut "S6 evidential includes causal"    l5.go 'func evidentialInclude(m EdgeMeta) bool { return m.Channel == ChanEvidential }' 'func evidentialInclude(m EdgeMeta) bool { return m.Channel != ChanNone }'
mut "S7 unreadable reads Raw"          l2.go 'func (h L2Half) Unreadable() bool { return h.Norm == 0 }' 'func (h L2Half) Unreadable() bool { return h.Raw == 0 }'
mut "S8 L2 counts a single paper"      l2.go 'if len(ps) >= 2 {' 'if len(ps) >= 1 {'
mut "S9 NormaliseV1 no case-fold"      claim.go 'strings.Fields(strings.ToLower(s))' 'strings.Fields(s)'
mut "S10 Load skips the Half check"     claim.go 'return load(claims, key, true)' 'return load(claims, key, false)'
mut "S11 Half check only rejects empty" claim.go 'checkHalf && c.Half != "in" && c.Half != "out"' 'checkHalf && c.Half == ""'
