// Package wyrdload is the gate-3 Wyrd-load harness (r25 section 2.2).
// Sign lives in a harness-owned side table keyed by HyperedgeID, never on
// the vendored Wyrd model.
package wyrdload

import (
	"fmt"
	"strings"

	model "wyrdload/wyrdmodel"
)

// Claim is one graded claim from a paper.
type Claim struct {
	Paper      string
	ID         string
	Half       string // "in" or "out"
	Subject    string
	Object     string
	Relation   string
	Baseline   string // optional
	Conditions string // optional
}

// Channels of the side table.
const (
	ChanNone       = ""
	ChanEvidential = "evidential"
	ChanCausal     = "causal"
)

// EdgeMeta is the side-table row for one hyperedge.
type EdgeMeta struct {
	Paper      string `json:"paper"`
	Claim      string `json:"claim"`
	Half       string `json:"half"`
	Relation   string `json:"relation"`
	Channel    string `json:"channel"`
	Sign       int    `json:"sign"`
	Baseline   string `json:"baseline"`
	Conditions string `json:"conditions"`
}

// RelationSign is the frozen v3 vocabulary: predicts +1, agrees-with +1,
// excludes -1 (evidential); enhances +1, suppresses -1 (causal); all else
// structural and unsigned.
func RelationSign(rel string) (channel string, sign int) {
	switch rel {
	case "predicts", "agrees-with":
		return ChanEvidential, 1
	case "excludes":
		return ChanEvidential, -1
	case "enhances":
		return ChanCausal, 1
	case "suppresses":
		return ChanCausal, -1
	}
	return ChanNone, 0
}

// NormaliseV1 is the frozen L2 normalisation: case-fold, then whitespace-fold.
func NormaliseV1(s string) string {
	return strings.Join(strings.Fields(strings.ToLower(s)), " ")
}

// SameNode is the frozen L2 match function: exact match after NormaliseV1.
func SameNode(a, b string) bool { return NormaliseV1(a) == NormaliseV1(b) }

// RawKey is the identity key (raw resolution).
func RawKey(s string) string { return s }

// Store is a Wyrd graph plus the harness-owned side table.
type Store struct {
	G    *model.Graph
	Side map[model.HyperedgeID]EdgeMeta
}

// NewStore returns an empty Store.
func NewStore() *Store {
	return &Store{G: model.NewGraph(), Side: map[model.HyperedgeID]EdgeMeta{}}
}

func nodeID(key string) model.NodeID { return model.NodeID("ent:" + key) }

func (s *Store) ensureNode(key string) (model.NodeID, error) {
	id := nodeID(key)
	if _, ok := s.G.Node(id); ok {
		return id, nil
	}
	err := s.G.AddNode(model.Node{ID: id, Type: "entity", Tier: model.TierComplex, Payload: []byte(key)})
	return id, err
}

// Load mints nodes (identity decided by key) and hyperedges for claims.
// It fails the whole load if any claim has a Half other than exactly "in" or "out".
func Load(claims []Claim, key func(string) string) (*Store, error) {
	return load(claims, key, true)
}

// load is Load with the Half check switchable (the switch exists only so the
// test suite can inject the "Half validation removed" mutant).
func load(claims []Claim, key func(string) string, checkHalf bool) (*Store, error) {
	s := NewStore()
	for _, c := range claims {
		if c.Paper == "" || c.ID == "" || c.Subject == "" || c.Object == "" || c.Relation == "" {
			return nil, fmt.Errorf("wyrdload: incomplete claim %+v", c)
		}
		if checkHalf && c.Half != "in" && c.Half != "out" {
			return nil, fmt.Errorf("wyrdload: claim %s:%s has invalid Half %q (want \"in\" or \"out\")", c.Paper, c.ID, c.Half)
		}
		sid, err := s.ensureNode(key(c.Subject))
		if err != nil {
			return nil, err
		}
		oid, err := s.ensureNode(key(c.Object))
		if err != nil {
			return nil, err
		}
		ch, sg := RelationSign(c.Relation)
		e := model.Hyperedge{
			ID:     model.HyperedgeID("e:" + c.Paper + ":" + c.ID),
			Nodes:  []model.NodeID{sid, oid},
			Weight: model.NewComplexWeight(1, 0),
		}
		if c.Relation == "agrees-with" {
			e.IsSymmetric = true
		} else {
			e.Heads, e.Tails = []int{0}, []int{1}
		}
		if err := s.G.AddHyperedge(e); err != nil {
			return nil, err
		}
		s.Side[e.ID] = EdgeMeta{Paper: c.Paper, Claim: c.ID, Half: c.Half, Relation: c.Relation,
			Channel: ch, Sign: sg, Baseline: c.Baseline, Conditions: c.Conditions}
	}
	return s, nil
}
