package wyrdload

import (
	"encoding/json"
	"fmt"
	"sort"

	model "wyrdload/wyrdmodel"
)

type expSide struct {
	Edge model.HyperedgeID `json:"edge"`
	Meta EdgeMeta          `json:"meta"`
}

type expDoc struct {
	Nodes []model.Node      `json:"nodes"`
	Edges []model.Hyperedge `json:"edges"`
	Side  []expSide         `json:"side"`
}

// Export is the frozen canonical export (L1): node ids sorted, edge ids
// sorted, side-table rows sorted by edge id (slice form, so no map-key
// order is involved).
func Export(s *Store) ([]byte, error) { return export(s, true) }

func export(s *Store, canonical bool) ([]byte, error) {
	d := expDoc{Nodes: s.G.Nodes(), Edges: s.G.Hyperedges()}
	for id, m := range s.Side {
		d.Side = append(d.Side, expSide{id, m})
	}
	if canonical {
		sort.Slice(d.Nodes, func(i, j int) bool { return d.Nodes[i].ID < d.Nodes[j].ID })
		sort.Slice(d.Edges, func(i, j int) bool { return d.Edges[i].ID < d.Edges[j].ID })
		sort.Slice(d.Side, func(i, j int) bool { return d.Side[i].Edge < d.Side[j].Edge })
	}
	b, err := json.Marshal(d)
	if err != nil {
		return nil, err
	}
	return append(b, '\n'), nil
}

// Import rebuilds a Store from a canonical export.
func Import(b []byte) (*Store, error) {
	var d expDoc
	if err := json.Unmarshal(b, &d); err != nil {
		return nil, err
	}
	s := NewStore()
	for _, n := range d.Nodes {
		if err := s.G.AddNode(n); err != nil {
			return nil, err
		}
	}
	for _, e := range d.Edges {
		if err := s.G.AddHyperedge(e); err != nil {
			return nil, err
		}
	}
	for _, r := range d.Side {
		if _, ok := s.G.Hyperedge(r.Edge); !ok {
			return nil, fmt.Errorf("wyrdload: side row for unknown edge %s", r.Edge)
		}
		s.Side[r.Edge] = r.Meta
	}
	return s, nil
}
