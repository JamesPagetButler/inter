package wyrdload

import (
	"sort"

	model "wyrdload/wyrdmodel"
)

// SignFn and IncludeFn let the detectors be parametrised (mutants swap them).
type (
	SignFn    func(EdgeMeta) int
	IncludeFn func(EdgeMeta) bool
)

func evidentialInclude(m EdgeMeta) bool { return m.Channel == ChanEvidential }
func causalInclude(m EdgeMeta) bool     { return m.Channel == ChanCausal }
func realSign(m EdgeMeta) int           { return m.Sign }

// DetectEvidential returns the ids of edges that close a negative-sign-product
// cycle over the evidential channel only (structural balance on the
// undirected signed graph). Empty means balanced.
func DetectEvidential(s *Store) []model.HyperedgeID {
	return detectNegCycles(s, evidentialInclude, realSign)
}

type adjE struct {
	to model.NodeID
	id model.HyperedgeID
	sg int
}

func sortedEdgeIDs(s *Store) []model.HyperedgeID {
	ids := make([]model.HyperedgeID, 0, len(s.Side))
	for id := range s.Side {
		ids = append(ids, id)
	}
	sort.Slice(ids, func(i, j int) bool { return ids[i] < ids[j] })
	return ids
}

func detectNegCycles(s *Store, include IncludeFn, sign SignFn) []model.HyperedgeID {
	g := map[model.NodeID][]adjE{}
	for _, id := range sortedEdgeIDs(s) {
		m := s.Side[id]
		if !include(m) {
			continue
		}
		e, _ := s.G.Hyperedge(id)
		a, b := e.Nodes[0], e.Nodes[1]
		sg := sign(m)
		g[a] = append(g[a], adjE{b, id, sg})
		if a != b {
			g[b] = append(g[b], adjE{a, id, sg})
		}
	}
	roots := make([]model.NodeID, 0, len(g))
	for n := range g {
		roots = append(roots, n)
	}
	sort.Slice(roots, func(i, j int) bool { return roots[i] < roots[j] })
	color := map[model.NodeID]int{}
	tree := map[model.HyperedgeID]bool{}
	bad := map[model.HyperedgeID]bool{}
	for _, r := range roots {
		if color[r] != 0 {
			continue
		}
		color[r] = 1
		q := []model.NodeID{r}
		for len(q) > 0 {
			u := q[0]
			q = q[1:]
			for _, a := range g[u] {
				if color[a.to] == 0 {
					color[a.to] = color[u] * a.sg
					tree[a.id] = true
					q = append(q, a.to)
				} else if !tree[a.id] && color[a.to] != color[u]*a.sg {
					bad[a.id] = true
				}
			}
		}
	}
	out := make([]model.HyperedgeID, 0, len(bad))
	for id := range bad {
		out = append(out, id)
	}
	sort.Slice(out, func(i, j int) bool { return out[i] < out[j] })
	return out
}

// CausalConflict is a same-pair enhances/suppresses clash.
type CausalConflict struct{ A, B model.HyperedgeID }

func realPair(a, b EdgeMeta) bool {
	return a.Relation != b.Relation && a.Channel == ChanCausal && b.Channel == ChanCausal
}

// realComparable: baseline and conditions equal after NormaliseV1.
func realComparable(a, b EdgeMeta) bool {
	return NormaliseV1(a.Baseline) == NormaliseV1(b.Baseline) &&
		NormaliseV1(a.Conditions) == NormaliseV1(b.Conditions)
}

// DetectCausal finds same-subject same-object enhances/suppresses pairs under
// comparable conditions, over the causal channel only.
func DetectCausal(s *Store) []CausalConflict {
	return detectCausal(s, causalInclude, realPair, realComparable)
}

func detectCausal(s *Store, include IncludeFn, pair, cmp func(a, b EdgeMeta) bool) []CausalConflict {
	groups := map[string][]model.HyperedgeID{}
	for _, id := range sortedEdgeIDs(s) {
		if !include(s.Side[id]) {
			continue
		}
		e, _ := s.G.Hyperedge(id)
		k := string(e.Nodes[0]) + "\x00" + string(e.Nodes[1])
		groups[k] = append(groups[k], id)
	}
	var out []CausalConflict
	for _, ids := range groups {
		for i := 0; i < len(ids); i++ {
			for j := i + 1; j < len(ids); j++ {
				a, b := s.Side[ids[i]], s.Side[ids[j]]
				if pair(a, b) && cmp(a, b) {
					out = append(out, CausalConflict{ids[i], ids[j]})
				}
			}
		}
	}
	sort.Slice(out, func(i, j int) bool {
		if out[i].A != out[j].A {
			return out[i].A < out[j].A
		}
		return out[i].B < out[j].B
	})
	return out
}
