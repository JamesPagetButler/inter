package wyrdload

import (
	"bytes"
	"reflect"
	"strings"
	"testing"

	model "wyrdload/wyrdmodel"
)

func mustLoad(t *testing.T, cs []Claim) *Store {
	t.Helper()
	s, err := Load(cs, NormaliseV1)
	if err != nil {
		t.Fatal(err)
	}
	return s
}

func cl(paper, id, half, sub, rel, obj, cond string) Claim {
	return Claim{Paper: paper, ID: id, Half: half, Subject: sub, Relation: rel, Object: obj, Conditions: cond}
}

func killed(t *testing.T, name string, survived bool) {
	t.Helper()
	if survived {
		t.Errorf("mutant %s SURVIVED", name)
	} else {
		t.Logf("mutant %s KILLED", name)
	}
}

// ---- Loader / sign side table

func TestLoaderSignSideTable(t *testing.T) {
	s := mustLoad(t, []Claim{
		cl("P1", "a", "in", "A", "predicts", "B", ""),
		cl("P1", "b", "in", "A", "excludes", "B", ""),
		cl("P1", "c", "in", "A", "agrees-with", "B", ""),
		cl("P1", "d", "in", "A", "depends-on", "B", ""),
		cl("P1", "e", "in", "A", "enhances", "B", ""),
		cl("P1", "f", "in", "A", "suppresses", "B", ""),
	})
	want := map[string]int{"a": 1, "b": -1, "c": 1, "d": 0, "e": 1, "f": -1}
	for id, sg := range want {
		if got := s.Side[model.HyperedgeID("e:P1:"+id)].Sign; got != sg {
			t.Errorf("claim %s sign=%d want %d", id, got, sg)
		}
	}
	if s.Side["e:P1:e"].Channel != ChanCausal || s.Side["e:P1:a"].Channel != ChanEvidential || s.Side["e:P1:d"].Channel != ChanNone {
		t.Error("channel assignment wrong")
	}
	if s.G.NodeCount() != 2 || s.G.EdgeCount() != 6 {
		t.Errorf("nodes=%d edges=%d", s.G.NodeCount(), s.G.EdgeCount())
	}
	e, _ := s.G.Hyperedge("e:P1:c")
	if !e.IsSymmetric {
		t.Error("agrees-with must be symmetric")
	}
}

// ---- L1

func l1Fixture(t *testing.T) *Store { return mustLoad(t, GenClaims(80)) }

func TestL1RoundTrip(t *testing.T) {
	s := l1Fixture(t)
	b1, err := Export(s)
	if err != nil {
		t.Fatal(err)
	}
	s2, err := Import(b1)
	if err != nil {
		t.Fatal(err)
	}
	b2, err := Export(s2)
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Equal(b1, b2) {
		t.Fatal("load -> export -> re-load -> export not byte-equal")
	}
	if !reflect.DeepEqual(s.Side, s2.Side) {
		t.Fatal("side table changed in round trip")
	}
	for i := 0; i < 20; i++ {
		b, _ := Export(s)
		if !bytes.Equal(b, b1) {
			t.Fatalf("canonical export non-deterministic on repeat %d", i)
		}
	}
}

func TestMutantL1UnorderedExport(t *testing.T) {
	s := l1Fixture(t)
	canon, _ := Export(s)
	caught := false
	for i := 0; i < 20 && !caught; i++ {
		b, _ := export(s, false)
		if !bytes.Equal(b, canon) {
			caught = true
		}
	}
	killed(t, "L1 export in map-iteration order", !caught)
}

// ---- L2

func l2Fixture() []Claim {
	return []Claim{
		cl("P1", "c1", "in", "X1", "predicts", "Beta-Catenin  Signalling", ""),
		cl("P2", "c2", "in", "X2", "predicts", "beta-catenin signalling", ""),
		cl("P1", "c5", "in", "W", "agrees-with", "w", ""), // same paper twice: not shared
		cl("P3", "c3", "out", "Y1", "predicts", "Z1", ""),
		cl("P4", "c4", "out", "Y2", "predicts", "Z2", ""),
	}
}

func l2OK(norm func(string) string) bool {
	r := L2ReportWith(l2Fixture(), norm)
	return len(r) == 2 && r[0].Half == "in" && r[0].Raw == 0 && r[0].Norm == 1
}

func TestL2PlantedSharedNode(t *testing.T) {
	r := L2Report(l2Fixture())
	for _, h := range r {
		t.Log(h.String())
	}
	if !l2OK(NormaliseV1) {
		t.Fatalf("L2 missed the planted shared node: %+v", r)
	}
	if !strings.HasPrefix(r[0].String(), "half=in raw_shared=0 normalised_shared=1") {
		t.Errorf("raw must be reported first: %s", r[0])
	}
	if !SameNode("  Beta-Catenin   SIGNALLING", "beta-catenin signalling") || SameNode("a", "b") {
		t.Error("SameNode wrong")
	}
}

func TestL2ZeroSharedUnreadable(t *testing.T) {
	r := L2Report(l2Fixture())
	if r[1].Half != "out" || r[1].Raw != 0 || r[1].Norm != 0 {
		t.Fatalf("out half: %+v", r[1])
	}
	if got := r[1].L5Status(); got != "L5 unreadable for this half" {
		t.Errorf("status=%q", got)
	}
	if r[0].L5Status() == "L5 unreadable for this half" {
		t.Error("in half has a shared node and must be readable")
	}
}

func TestMutantL2BrokenMatch(t *testing.T) {
	killed(t, "L2 normalise without whitespace fold", l2OK(func(s string) string { return strings.ToLower(s) }))
	killed(t, "L2 normalise without case fold", l2OK(func(s string) string { return strings.Join(strings.Fields(s), " ") }))
	killed(t, "L2 identity (no normalisation)", l2OK(RawKey))
}

// ---- L5 fixtures

func evPositive() []Claim {
	return []Claim{
		cl("P1", "c1", "in", "A", "predicts", "B", ""),
		cl("P2", "c2", "in", "B", "predicts", "C", ""),
		cl("P3", "c3", "in", "A", "excludes", "C", ""),
	}
}

func evBalanced() []Claim {
	return []Claim{
		cl("P1", "c1", "in", "A", "predicts", "B", ""),
		cl("P2", "c2", "in", "B", "predicts", "C", ""),
		cl("P3", "c3", "in", "A", "agrees-with", "C", ""),
		cl("P4", "c4", "in", "A", "excludes", "D", ""),
	}
}

// M1 fixture: agrees-with (+1) then suppresses (-1), arranged so that
// multiplying the channels would give a negative cycle.
func mixedFixture() []Claim {
	return []Claim{
		cl("P1", "c1", "in", "A", "agrees-with", "B", ""),
		cl("P2", "c2", "in", "B", "suppresses", "C", ""),
		cl("P3", "c3", "in", "C", "agrees-with", "A", ""),
		cl("P4", "c4", "in", "A", "suppresses", "B", ""),
	}
}

func causalPositive() []Claim {
	return []Claim{
		cl("P1", "c1", "in", "X", "enhances", "Y", "tumour"),
		cl("P2", "c2", "in", "X", "suppresses", "Y", "  Tumour "),
	}
}

func causalNegative() []Claim {
	return []Claim{
		cl("P1", "c1", "in", "X", "enhances", "Y", "tumour"),
		cl("P2", "c2", "in", "X", "suppresses", "Y", "healthy"), // not comparable
		cl("P3", "c3", "in", "Q", "enhances", "R", "tumour"),
		cl("P4", "c4", "in", "Q", "enhances", "R", "tumour"), // same relation
		cl("P5", "c5", "in", "S", "enhances", "T", "tumour"),
		cl("P6", "c6", "in", "T", "suppresses", "S", "tumour"), // reversed pair
	}
}

func evDetects(det func(*Store) []model.HyperedgeID, cs []Claim, t *testing.T) int {
	return len(det(mustLoad(t, cs)))
}

func TestL5EvidentialPlantedPositive(t *testing.T) {
	if n := evDetects(DetectEvidential, evPositive(), t); n != 1 {
		t.Fatalf("negative-product cycle: flagged %d edges, want 1", n)
	}
	if n := evDetects(DetectEvidential, evBalanced(), t); n != 0 {
		t.Fatalf("balanced control flagged %d", n)
	}
}

func TestL5CausalPlantedPositive(t *testing.T) {
	got := DetectCausal(mustLoad(t, causalPositive()))
	if len(got) != 1 {
		t.Fatalf("causal conflicts=%v want 1", got)
	}
	if got := DetectCausal(mustLoad(t, causalNegative())); len(got) != 0 {
		t.Fatalf("causal negative fixture flagged %v", got)
	}
}

func TestM1MixedPathNotFlagged(t *testing.T) {
	s := mustLoad(t, mixedFixture())
	if got := DetectEvidential(s); len(got) != 0 {
		t.Errorf("evidential flagged mixed path: %v", got)
	}
	if got := DetectCausal(s); len(got) != 0 {
		t.Errorf("causal flagged mixed path: %v", got)
	}
}

func TestMutantsL5(t *testing.T) {
	signIgnored := func(s *Store) []model.HyperedgeID {
		return detectNegCycles(s, evidentialInclude, func(EdgeMeta) int { return 1 })
	}
	killed(t, "evidential product ignores sign", evDetects(signIgnored, evPositive(), t) == 1)

	merged := func(s *Store) []model.HyperedgeID {
		return detectNegCycles(s, func(m EdgeMeta) bool { return m.Sign != 0 }, realSign)
	}
	// Merged mutant passes the planted positive but must fail M1.
	killed(t, "M1 evidential multiplies both channels", evDetects(merged, mixedFixture(), t) == 0)

	mergedCausal := func(s *Store) []CausalConflict {
		return detectCausal(s, func(m EdgeMeta) bool { return m.Sign != 0 },
			func(a, b EdgeMeta) bool { return a.Sign*b.Sign < 0 }, realComparable)
	}
	killed(t, "M1 causal multiplies both channels", len(mergedCausal(mustLoad(t, mixedFixture()))) == 0)

	ok := func(f func(*Store) []CausalConflict) bool {
		return len(f(mustLoad(t, causalPositive()))) == 1 && len(f(mustLoad(t, causalNegative()))) == 0
	}
	killed(t, "causal ignores conditions", ok(func(s *Store) []CausalConflict {
		return detectCausal(s, causalInclude, realPair, func(a, b EdgeMeta) bool { return true })
	}))
	killed(t, "causal conditions compared un-normalised", ok(func(s *Store) []CausalConflict {
		return detectCausal(s, causalInclude, realPair, func(a, b EdgeMeta) bool { return a.Conditions == b.Conditions && a.Baseline == b.Baseline })
	}))
	killed(t, "causal ignores relation (any pair)", ok(func(s *Store) []CausalConflict {
		return detectCausal(s, causalInclude, func(a, b EdgeMeta) bool { return true }, realComparable)
	}))
	if !ok(DetectCausal) {
		t.Error("real causal detector fails its own fixtures")
	}
}

// ---- Baseline-only causal case (S5 fix round)

func clb(paper, id, half, sub, rel, obj, base, cond string) Claim {
	c := cl(paper, id, half, sub, rel, obj, cond)
	c.Baseline = base
	return c
}

// Pairs that differ (or match) on Baseline alone; Conditions are empty throughout.
func baselineOnlyPositive() []Claim {
	return []Claim{
		clb("P1", "c1", "in", "X", "enhances", "Y", "Vehicle Control", ""),
		clb("P2", "c2", "in", "X", "suppresses", "Y", "  vehicle   control ", ""),
	}
}

func baselineOnlyNegative() []Claim {
	return []Claim{
		clb("P1", "c1", "in", "X", "enhances", "Y", "vehicle", ""),
		clb("P2", "c2", "in", "X", "suppresses", "Y", "saline", ""),
	}
}

func TestL5CausalBaselineOnly(t *testing.T) {
	if got := DetectCausal(mustLoad(t, baselineOnlyPositive())); len(got) != 1 {
		t.Fatalf("baseline-only equal-after-normalise pair: conflicts=%v want 1", got)
	}
	if got := DetectCausal(mustLoad(t, baselineOnlyNegative())); len(got) != 0 {
		t.Fatalf("baseline-only differing pair flagged %v", got)
	}
}

func TestMutantS5BaselineOnly(t *testing.T) {
	ok := func(cmp func(a, b EdgeMeta) bool) bool {
		f := func(cs []Claim) int { return len(detectCausal(mustLoad(t, cs), causalInclude, realPair, cmp)) }
		return f(baselineOnlyPositive()) == 1 && f(baselineOnlyNegative()) == 0
	}
	if !ok(realComparable) {
		t.Fatal("real comparable fails baseline-only fixtures")
	}
	killed(t, "S5 comparable ignores Baseline (conditions only)", ok(func(a, b EdgeMeta) bool {
		return NormaliseV1(a.Conditions) == NormaliseV1(b.Conditions)
	}))
	killed(t, "S5 comparable Baseline un-normalised", ok(func(a, b EdgeMeta) bool {
		return a.Baseline == b.Baseline && NormaliseV1(a.Conditions) == NormaliseV1(b.Conditions)
	}))
	killed(t, "S5 comparable requires non-empty Conditions", ok(func(a, b EdgeMeta) bool {
		return a.Conditions != "" && realComparable(a, b)
	}))
}

// ---- Half validation

func TestLoadHalfValidation(t *testing.T) {
	for _, h := range []string{"", "IN", "Out", "other", " in", "out "} {
		if _, err := Load([]Claim{cl("P1", "a", h, "A", "predicts", "B", "")}, NormaliseV1); err == nil {
			t.Errorf("Half %q accepted, want error", h)
		}
	}
	for _, h := range []string{"in", "out"} {
		if _, err := Load([]Claim{cl("P1", "a", h, "A", "predicts", "B", "")}, NormaliseV1); err != nil {
			t.Errorf("Half %q rejected: %v", h, err)
		}
	}
}

func TestMutantHalfValidationRemoved(t *testing.T) {
	rejectsAll := true
	for _, h := range []string{"", "IN", "other"} {
		if _, err := load([]Claim{cl("P1", "a", h, "A", "predicts", "B", "")}, NormaliseV1, false); err == nil {
			rejectsAll = false
		}
	}
	killed(t, "Half validation removed", rejectsAll)
}

// ---- L3 / L4

func TestL4DependsOnCone(t *testing.T) {
	s := mustLoad(t, []Claim{
		cl("P1", "1", "in", "A", "depends-on", "B", ""),
		cl("P1", "2", "in", "B", "depends-on", "C", ""),
		cl("P1", "3", "in", "A", "depends-on", "D", ""),
		cl("P1", "4", "in", "E", "depends-on", "A", ""),
		cl("P1", "5", "in", "F", "has-property", "A", ""),
		cl("P1", "6", "in", "C", "depends-on", "A", ""), // cycle
		cl("P1", "7", "in", "A", "predicts", "G", ""),
	})
	got := DependsOnCone(s, "ent:a")
	want := []model.NodeID{"ent:b", "ent:c", "ent:d"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("cone=%v want %v", got, want)
	}
}

func TestL3L4Report(t *testing.T) {
	out, err := RunL3L4()
	if err != nil {
		t.Fatal(err)
	}
	t.Log("\n" + out)
	c, err := MeasureCost(1000)
	if err != nil {
		t.Fatal(err)
	}
	t.Log(c.String())
	if c.Edges != 1000 {
		t.Errorf("edges=%d", c.Edges)
	}
}
