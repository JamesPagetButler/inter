package wyrdload

import (
	"fmt"
	"runtime"
	"sort"
	"time"

	model "wyrdload/wyrdmodel"
)

// GenClaims builds a deterministic synthetic fixture of n claims.
func GenClaims(n int) []Claim {
	rels := []string{"predicts", "agrees-with", "excludes", "depends-on", "has-property", "depends-on", "enhances", "suppresses"}
	x := uint64(12345)
	next := func() int { x = x*6364136223846793005 + 1442695040888963407; return int(x >> 33) }
	pool := n/2 + 5
	out := make([]Claim, 0, n)
	for i := 0; i < n; i++ {
		si, oi := next()%pool, next()%pool
		rel := rels[next()%len(rels)]
		if si == oi {
			oi = (oi + 1) % pool
		}
		if rel == "depends-on" && si > oi {
			si, oi = oi, si
		}
		subj := fmt.Sprintf("Entity %d", si)
		if i%2 == 0 {
			subj = fmt.Sprintf("ENTITY  %d", si)
		}
		out = append(out, Claim{
			Paper: fmt.Sprintf("P%03d", i/10), ID: fmt.Sprintf("c%d", i),
			Half: []string{"in", "out"}[(i/10)%2], Subject: subj,
			Object: fmt.Sprintf("Entity %d", oi), Relation: rel,
		})
	}
	return out
}

// Cost is the L3 measurement.
type Cost struct {
	N            int
	Wall         time.Duration
	PeakHeap     uint64 // max HeapAlloc sampled after each phase, bytes
	HeapSys      uint64
	ExportBytes  int
	Nodes, Edges int
}

// Per1000Ms is wall milliseconds per 1,000 claims.
func (c Cost) Per1000Ms() float64 { return float64(c.Wall.Microseconds()) / 1000 * 1000 / float64(c.N) }

// Per1000HeapMB is peak heap MiB per 1,000 claims.
func (c Cost) Per1000HeapMB() float64 { return float64(c.PeakHeap) / (1 << 20) * 1000 / float64(c.N) }

func (c Cost) String() string {
	return fmt.Sprintf("L3 n=%d wall=%s peak_heap=%.2fMiB heap_sys=%.2fMiB export=%dB nodes=%d edges=%d | per1000: %.2f ms, %.2f MiB",
		c.N, c.Wall, float64(c.PeakHeap)/(1<<20), float64(c.HeapSys)/(1<<20), c.ExportBytes, c.Nodes, c.Edges,
		c.Per1000Ms(), c.Per1000HeapMB())
}

// MeasureCost runs load + export + L5 (both channels) on n generated claims.
func MeasureCost(n int) (Cost, error) {
	claims := GenClaims(n)
	runtime.GC()
	var peak uint64
	sample := func() {
		var m runtime.MemStats
		runtime.ReadMemStats(&m)
		if m.HeapAlloc > peak {
			peak = m.HeapAlloc
		}
	}
	t0 := time.Now()
	s, err := Load(claims, NormaliseV1)
	if err != nil {
		return Cost{}, err
	}
	sample()
	b, err := Export(s)
	if err != nil {
		return Cost{}, err
	}
	sample()
	DetectEvidential(s)
	DetectCausal(s)
	sample()
	wall := time.Since(t0)
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return Cost{N: n, Wall: wall, PeakHeap: peak, HeapSys: m.HeapSys, ExportBytes: len(b),
		Nodes: s.G.NodeCount(), Edges: s.G.EdgeCount()}, nil
}

// DependsOnCone (L4) returns every node reachable from start by following
// depends-on edges from subject to object, excluding start, sorted.
func DependsOnCone(s *Store, start model.NodeID) []model.NodeID {
	seen := map[model.NodeID]bool{start: true}
	q := []model.NodeID{start}
	var out []model.NodeID
	for len(q) > 0 {
		u := q[0]
		q = q[1:]
		for _, id := range s.G.IncidentEdges(u) {
			if s.Side[id].Relation != "depends-on" {
				continue
			}
			e, _ := s.G.Hyperedge(id)
			if e.Nodes[0] != u || seen[e.Nodes[1]] {
				continue
			}
			seen[e.Nodes[1]] = true
			out = append(out, e.Nodes[1])
			q = append(q, e.Nodes[1])
		}
	}
	sort.Slice(out, func(i, j int) bool { return out[i] < out[j] })
	return out
}

// RunL3L4 prints the L3 and L4 numbers on a generated ~200-claim fixture.
func RunL3L4() (string, error) {
	c, err := MeasureCost(200)
	if err != nil {
		return "", err
	}
	s, err := Load(GenClaims(200), NormaliseV1)
	if err != nil {
		return "", err
	}
	t0 := time.Now()
	cone := DependsOnCone(s, nodeID("entity 0"))
	return fmt.Sprintf("%s\nL4 depends-on cone from ent:entity 0: %d nodes in %s", c, len(cone), time.Since(t0)), nil
}
