#!/usr/bin/env python3
"""Round 1.2a context-ladder builder (packet #17, line L2).

Per claim: the quote's offset span in `fulltext.txt` (through the shared r1.2a_quote_norm.py
normaliser, never a plain `in`), then the nested contexts S1 within S2 within S3 within S4, each
stored as ORDERED SEGMENTS of (char_start, char_end) in `fulltext.txt`.
  * A quote that does not locate is never guessed: `unplaced`, kept, no offset use.
  * A quote found more than once takes the one occurrence inside its own part's span when a
    part span is given; otherwise `ambiguous-offset`, no offset use.
  * `span_check` is `ok` iff the quote locates.
  * S1: the sentence(s) overlapping the quote span, extended to hold the whole quote.
  * S2: S1 plus S2_SENTENCES sentences before and after, plus the whole enclosing paragraph(s);
    one contiguous range, clipped so it never crosses a section heading.
The textstruct module and the quote loader are loaded from this file's own directory.
"""
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
S2_SENTENCES = 2  # M6-anchor # M7-anchor
QUOTE_LATEX = True


def _sibling(name, fname):
    if name in sys.modules and getattr(sys.modules[name], "__file__", None) == os.path.join(HERE, fname):
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ts = _sibling("r1_2a_textstruct", "r1.2a_textstruct.py")
quote_norm = _sibling("r1_2a_quote_norm", "r1.2a_quote_norm.py")


def load_normalise(repo):
    """The pinned round 1.1 normalise, via `git show` of the pin and the shared loader."""
    qp = quote_norm.PIN
    src = subprocess.run(["git", "-C", repo, "show", f"{qp['commit']}:{qp['path']}"], check=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout
    return quote_norm.load(src)


class Paper:
    """One paper's block map plus its normalised text, paragraphs, headings and sentences."""

    def __init__(self, bm, normalise):
        self.bm, self.text = bm, bm["text"]
        self.normalise = normalise
        self.nt, self.offs = normalise(self.text, latex=QUOTE_LATEX)
        self.paras = ts.paragraphs(bm)
        self.heads = ts.headings(bm)
        self.log = []
        self.counts = {"unsplit-candidates": 0}
        self.sents = []
        for p in self.paras:
            self.sents.extend(ts.sentences(self.text, p["start"], p["end"], self.log, self.counts))

    def norm(self, s):
        return self.normalise(s, latex=QUOTE_LATEX)[0].strip()


def _find_all(hay, needle):
    hits, j = [], hay.find(needle)
    while j >= 0:
        hits.append(j)
        j = hay.find(needle, j + 1)
    return hits


def locate(paper, quote, part=None):
    """(status, (char_start, char_end) or None); status placed | unplaced | ambiguous-offset."""
    nq = paper.norm(quote)  # M13-anchor
    hits = _find_all(paper.nt, nq) if nq else []
    if not hits:
        return "unplaced", None  # M14-anchor
    spans = [(paper.offs[j], paper.offs[j + len(nq) - 1] + 1) for j in hits]
    if len(spans) > 1:
        if part is None:
            return "ambiguous-offset", None
        inside = [s for s in spans if part[0] <= s[0] and s[1] <= part[1]]
        if len(inside) != 1:
            return "ambiguous-offset", None
        spans = inside
    return "placed", spans[0]


def s1_range(paper, q, log):
    ov = [(s, e) for s, e in paper.sents if s < q[1] and e > q[0]]
    covered = sum(min(e, q[1]) - max(s, q[0]) for s, e in ov)
    if covered < q[1] - q[0]:
        log.append({"event": "quote-outside-para", "quote": list(q)})
    return min([q[0]] + [s for s, _ in ov]), max([q[1]] + [e for _, e in ov])


def section_bounds(paper, q):
    """The text region between the section headings around q: [end of the last heading at or
    before q, start of the first heading at or after q's end)."""
    lo = max([e for s, e in paper.heads if e <= q[0]], default=0)
    hi = min([s for s, e in paper.heads if s >= q[1]], default=len(paper.text))
    while lo < hi and paper.text[lo].isspace():
        lo += 1
    return lo, hi


def s2_range(paper, s1, q, log):
    idx = [k for k, (s, e) in enumerate(paper.sents) if s < s1[1] and e > s1[0]]
    lo, hi = s1
    if idx:
        a = max(0, idx[0] - S2_SENTENCES)
        b = min(len(paper.sents) - 1, idx[-1] + S2_SENTENCES)
        lo, hi = min(lo, paper.sents[a][0]), max(hi, paper.sents[b][1])
    for p in paper.paras:
        if p["start"] < s1[1] and p["end"] > s1[0]:
            lo, hi = min(lo, p["start"]), max(hi, p["end"])  # M10-anchor
    lo_b, hi_b = section_bounds(paper, q)
    if lo_b <= s1[0] and s1[1] <= hi_b:
        lo, hi = max(lo, lo_b), min(hi, hi_b)  # M11-anchor
    else:
        log.append({"event": "s1-crosses-heading", "s1": list(s1)})
    return lo, hi


def ladder_s1_s2(paper, claim):
    """One claim -> record with span_check, quote_status, stratum, quote, s1, s2 (segment lists)
    and log. B2 (L2b F2): an `ambiguous-offset` or `unplaced` quote gets NO S1, S2 or S3 and no
    occurrence is ever guessed: its context is S4, stratum `s4-direct`, counted at S4 with its
    span_check beside it (stratum_counts). A placed quote has stratum `ladder`."""
    log = []
    status, q = locate(paper, claim["quote"], claim.get("part_span"))
    span_check = "ok" if status != "unplaced" else "fail"  # M12-anchor
    rec = {"id": claim["id"], "span_check": span_check, "quote_status": status,
           "stratum": "ladder", "quote": None, "s1": None, "s2": None, "log": log}
    if status == "ambiguous-offset":
        return to_s4(rec, status)  # M26-anchor
    if status == "unplaced":
        return to_s4(rec, status)  # M27-anchor
    # A1 (L2c): a uniquely placed quote overlapping ZERO sentences lies wholly outside every
    # paragraph unit (e.g. a display equation outside any ltx_para): S4 by rule, span_check
    # stays ok, no S1/S2/S3. A partial overlap stays on the ladder (quote-outside-para log).
    if not any(s < q[1] and e > q[0] for s, e in paper.sents):
        rec["quote"] = [list(q)]
        return to_s4(rec, "quote-outside-unit")  # M31-anchor
    s1 = s1_range(paper, q, log)
    s2 = s2_range(paper, s1, q, log)
    rec.update(quote=[list(q)], s1=[list(s1)], s2=[list(s2)])
    return rec


def to_s4(rec, reason):
    """B2: route a claim straight to S4 by rule (no S1/S2/S3, nothing guessed)."""
    rec["log"].append({"event": reason})
    rec["stratum"] = "s4-direct"
    rec["reason"] = reason
    return rec


def stratum_counts(recs, by_reason=False):
    """{(stratum, span_check): n}: an s4-direct claim is counted at S4, span_check beside it.
    by_reason=True keys (stratum, span_check, reason) so e.g. `quote-outside-unit` is carried
    per paper (call it on one paper's records); reason is None for a ladder claim."""
    out = {}
    for r in recs:
        k = (r["stratum"], r["span_check"])
        if by_reason:
            k += (r.get("reason"),)
        out[k] = out.get(k, 0) + 1
    return out


def joined(paper, segments, sep):
    """Display only: the segments' text joined by the fixed separator line."""
    return sep.join(paper.text[s:e] for s, e in segments)
