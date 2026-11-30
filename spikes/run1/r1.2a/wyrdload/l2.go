package wyrdload

import (
	"fmt"
	"sort"
)

// L2Half is the per-half shared-node count. Raw is reported first.
type L2Half struct {
	Half string
	Raw  int
	Norm int
}

func (h L2Half) String() string {
	return fmt.Sprintf("half=%s raw_shared=%d normalised_shared=%d", h.Half, h.Raw, h.Norm)
}

// Unreadable reports whether L5 cannot be read for this half.
func (h L2Half) Unreadable() bool { return h.Norm == 0 }

// L5Status is the readout line for a half.
func (h L2Half) L5Status() string {
	if h.Unreadable() {
		return "L5 unreadable for this half"
	}
	return "L5 readable for this half"
}

// L2Count counts, per half, node keys mentioned (as subject or object) by
// at least two distinct papers within that half.
func L2Count(claims []Claim, key func(string) string) map[string]int {
	papers := map[string]map[string]map[string]struct{}{} // half -> key -> papers
	for _, c := range claims {
		if papers[c.Half] == nil {
			papers[c.Half] = map[string]map[string]struct{}{}
		}
		for _, raw := range []string{c.Subject, c.Object} {
			k := key(raw)
			if papers[c.Half][k] == nil {
				papers[c.Half][k] = map[string]struct{}{}
			}
			papers[c.Half][k][c.Paper] = struct{}{}
		}
	}
	out := map[string]int{}
	for h, m := range papers {
		out[h] = 0
		for _, ps := range m {
			if len(ps) >= 2 {
				out[h]++
			}
		}
	}
	return out
}

// L2ReportWith reports raw then normalised counts per half using normKey.
func L2ReportWith(claims []Claim, normKey func(string) string) []L2Half {
	raw := L2Count(claims, RawKey)
	norm := L2Count(claims, normKey)
	var halves []string
	for h := range raw {
		halves = append(halves, h)
	}
	sort.Strings(halves)
	out := make([]L2Half, 0, len(halves))
	for _, h := range halves {
		out = append(out, L2Half{Half: h, Raw: raw[h], Norm: norm[h]})
	}
	return out
}

// L2Report uses the frozen NormaliseV1.
func L2Report(claims []Claim) []L2Half { return L2ReportWith(claims, NormaliseV1) }
