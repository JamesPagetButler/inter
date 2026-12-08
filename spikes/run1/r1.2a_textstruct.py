#!/usr/bin/env python3
"""Round 1.2a text-structure module (packet #17, line L2).

`fulltext.txt` has no paragraph structure: every HTML block boundary became one `\\n` and blank
lines were dropped, so the LaTeXML environment classes (`ltx_para`, `ltx_theorem_*`, `ltx_proof`,
`ltx_section`, ...) survive only in `source.html`. This module REPLAYS gate 0's `extract_text`
exactly (the parser below is a copy of `_Text` / `extract_text` from REPLAY_SOURCE, instrumented
only to note raw positions; nothing it emits is changed) and maps each block's and each `ltx_*`
element's start and end into offsets of the output text.

The replay output's sha256 must equal the pinned `fulltext.txt` sha AND the manifest's
`text_sha256` before any offset is used; otherwise the paper is refused (TextStructRefusal).
Offsets: `start` inclusive, `end` exclusive, in characters of the decoded `fulltext.txt`.
The data directory is always an argument; no host path is written here.
"""
import bisect
import hashlib
import html
import json
import os
import sys
from html.parser import HTMLParser

REPLAY_SOURCE = {"commit": "397bb81a8993e517cf0fbc7b48a7f6d54afce49a",  # M24-anchor
                 "branch_at_pin": "contextus-spike/gate0-replay",
                 "path": "spikes/run1/r1.2a/snapshot_fetch.py",
                 "sha256": "5b615ded7ddde33987255674ef3b6405d077061c80e509d956e50a9547a1c26e"}

# Copied verbatim from REPLAY_SOURCE.
SKIP = {"script", "style", "head", "noscript", "svg"}  # M2-anchor
BLOCK = {"p", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr",
         "table", "figure", "figcaption", "blockquote", "br", "hr", "dt", "dd", "pre",
         "header", "footer", "nav", "ul", "ol"}
# HTML void elements never get an end tag, so they are not pushed on the element stack.
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param",
        "source", "track", "wbr"}


class TextStructRefusal(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


class _Replay(HTMLParser):
    """gate 0's _Text, plus: `pos` (length of the raw stream so far), an element stack and
    `elems` (tracked elements: BLOCK tags and any element with an `ltx_*` class, outside skip
    and math). Each position is taken BEFORE the element's own emission."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.math = [], 0, 0
        self.pos, self.stack, self.elems = 0, [], []

    def _emit(self, s):
        self.out.append(s)
        self.pos += len(s)

    def _track(self, tag, attrs):
        if self.skip or self.math:  # M18-anchor
            return None
        a = dict(attrs)
        cls = [c for c in (a.get("class") or "").split() if c.startswith("ltx_")]
        if tag not in BLOCK and not cls:
            return None
        self.elems.append({"tag": tag, "cls": cls, "id": a.get("id"), "raw_start": self.pos,
                           "raw_end": None, "depth": len([s for s in self.stack if s[1] is not None]),
                           "parent": next((s[1] for s in reversed(self.stack) if s[1] is not None),
                                          None)})
        return len(self.elems) - 1

    def _close(self, rec):
        if rec is not None:
            self.elems[rec]["raw_end"] = self.pos

    def handle_starttag(self, tag, attrs):
        rec = self._track(tag, attrs)
        if tag not in VOID:  # M16-anchor
            self.stack.append((tag, rec))
        else:
            self._close(rec)
        if tag in SKIP:
            self.skip += 1
            return
        if tag == "math":
            if not self.skip and not self.math:
                alt = dict(attrs).get("alttext")
                if alt:
                    self._emit(f" ${alt}$ ")
            self.math += 1  # M4-anchor
            return
        if tag in BLOCK and not self.skip and not self.math:
            self._emit("\n")

    def handle_startendtag(self, tag, attrs):
        rec = self._track(tag, attrs)
        self._close(rec)
        if tag in BLOCK and not self.skip and not self.math:
            self._emit("\n")

    def handle_endtag(self, tag):
        if any(t == tag for t, _ in self.stack):
            while self.stack:
                t, rec = self.stack.pop()
                self._close(rec)
                if t == tag:  # M17-anchor
                    break
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "math":
            self.math = max(0, self.math - 1)  # M4b-anchor
            return
        if tag in BLOCK and not self.skip and not self.math:
            self._emit("\n")  # M1-anchor

    def handle_data(self, data):
        if not self.skip and not self.math:
            self._emit(data)

    def finish(self):
        while self.stack:
            self._close(self.stack.pop()[1])


def _collapse_with_cuts(chunks):
    """Whitespace-collapse the concatenated chunks exactly as `" ".join(s.split())` does, and
    return (line, marks): marks[k] = (chars emitted before chunk k+1 starts, pending space)."""
    out, pending, marks = [], False, []
    for ch_text in chunks:
        for ch in ch_text:
            if ch.isspace():
                pending = bool(out)
            else:
                if pending:
                    out.append(" ")
                    pending = False
                out.append(ch)
        marks.append((len(out), pending))
    return "".join(out), marks


def replay(raw_html):
    """Return (text, elems). text is extract_text's output, byte for byte; each elem gets
    `start`/`end` offsets in text (start inclusive, end exclusive)."""
    p = _Replay()
    p.feed(raw_html.decode("utf-8", errors="replace"))
    p.close()
    p.finish()
    raw = "".join(p.out)
    events = {}
    for i, e in enumerate(p.elems):
        events.setdefault(e["raw_start"], []).append((i, "start"))
        events.setdefault(e["raw_end"], []).append((i, "end"))
    keys = sorted(events)
    lines, cum, prev_cum, line_start = [], 0, 0, 0
    for line in raw.split("\n"):
        lo = bisect.bisect_left(keys, line_start)
        hi = bisect.bisect_right(keys, line_start + len(line))
        cols = [c - line_start for c in keys[lo:hi]]
        bounds = [0] + cols + [len(line)]
        chunks = [html.unescape(line[a:b]) for a, b in zip(bounds, bounds[1:])]  # M19-anchor
        if "".join(chunks) != html.unescape(line):  # M15-anchor
            raise TextStructRefusal(f"an entity straddles an element boundary at raw {line_start}")
        L, marks = _collapse_with_cuts(chunks)
        if L != " ".join(html.unescape(line).split()):
            raise TextStructRefusal(f"collapse mismatch at raw {line_start}")
        line_off = cum  # M5-anchor
        for col, (n, _pending) in zip(cols, marks):
            for i, kind in events[line_start + col]:
                e = p.elems[i]
                if kind == "start":
                    # A pending space at the cut is always emitted at L[n], so this one skip
                    # covers it (an `n + pending` term here was dead code: cartan's H, L2b F1).
                    s = n
                    if s < len(L) and L[s] == " ":  # M20-anchor
                        s += 1
                    if L and s < len(L):
                        e["start"] = line_off + s
                    else:
                        e["start"] = cum + (len(L) + 1 if L else 0)
                else:
                    if L and n > 0:
                        e["end"] = line_off + n  # M3-anchor
                    else:
                        e["end"] = cum - 1 if cum else 0  # M21-anchor
        if L:
            lines.append(L)
            prev_cum, cum = cum, cum + len(L) + 1
        line_start += len(line) + 1
    text = "\n".join(lines) + "\n"
    for e in p.elems:  # parents precede their children, so a parent is final when read
        check_inverted(e, p.elems[e["parent"]] if e["parent"] is not None else None, raw)  # M22-anchor
    for e in p.elems:
        del e["raw_start"], e["raw_end"]
    return text, p.elems


def check_inverted(e, parent, raw):
    """An inverted range (end < start) is allowed ONLY for an element that emits no text: its own
    raw stream segment is empty or collapses to nothing (whitespace only after unescape; on the
    10 real papers 9-250 such elements per paper are whitespace-only, not raw-empty), e.g. at a
    line boundary: `end` is then the gap after the previous
    character and `start` the gap before the next, the two sides of one dropped newline. It is
    flagged `inverted` and placed at the side that lies inside its parent (the end side if both
    do). Any other inversion refuses. Never a silent clamp."""
    e["inverted"] = e["end"] < e["start"]
    if not e["inverted"]:
        return
    if html.unescape(raw[e["raw_start"]:e["raw_end"]]).split():  # M23-anchor
        raise TextStructRefusal(f"inverted range on a non-empty element {e['tag']} {e['id']}")
    if parent is not None and not parent["start"] <= e["end"] <= parent["end"]:
        e["end"] = e["start"]
    else:
        e["start"] = e["end"]


def build(raw_html, expected_text_sha):
    """The block map, refused unless the replay text's sha256 equals expected_text_sha."""
    text, elems = replay(raw_html)
    got = sha256(text.encode("utf-8"))
    if got != expected_text_sha:
        raise TextStructRefusal(f"replay text sha256 {got} != pinned {expected_text_sha}")
    return {"text": text, "text_sha256": got, "elems": elems}


# ---------------------------------------------------------------- structure (G2)
SECTION_TITLES = {"ltx_title_section", "ltx_title_subsection", "ltx_title_subsubsection",
                  "ltx_title_paragraph", "ltx_title_appendix", "ltx_title_chapter",
                  "ltx_title_bibliography", "ltx_title_document", "ltx_title_abstract"}
ABBREVIATIONS = ("et al.", "e.g.", "i.e.", "cf.", "Thm.", "Lem.", "Prop.", "Cor.", "Def.",
                 "Fig.", "Eq.", "Sec.", "vs.", "resp.")


def has_cls(e, k):
    return k in e["cls"]


UNIT_CLASSES = ("ltx_para", "ltx_p", "ltx_item")  # M29-anchor


def paragraphs(bm):
    """The paragraph UNITS (L2b F2, B1): the OUTERMOST of an `ltx_para`, an `ltx_p` in no
    `ltx_para`, or an `ltx_item` (so a bare-`ltx_p` abstract has paragraphs; a footnote's own
    ltx_para stays inside its sentence's unit), sorted by start; empty ones dropped."""
    unit = set(UNIT_CLASSES)  # M25-anchor
    ps = sorted((e for e in bm["elems"] if unit.intersection(e["cls"]) and e["end"] > e["start"]),
                key=lambda e: (e["start"], -e["end"]))
    out = []
    for e in ps:
        nested = bool(out) and e["start"] >= out[-1]["start"] and e["end"] <= out[-1]["end"]  # M30-anchor
        if nested:
            continue
        out.append(e)
    return out


def headings(bm):
    """(start, end) of each sectional-unit title, sorted."""
    return sorted({(e["start"], e["end"]) for e in bm["elems"]
                   if SECTION_TITLES.intersection(e["cls"]) and e["end"] > e["start"]})


def _is_abbrev(text, lo, i):
    """True iff text[lo:i+1] ends with a listed abbreviation that starts a word."""
    for a in ABBREVIATIONS:
        k = i + 1 - len(a)
        if k >= lo and text[k:i + 1] == a and (k == lo or not text[k - 1].isalpha()):
            return True  # M8-anchor
    return False


def sentences(text, start, end, log=None, counts=None):
    """Split text[start:end] (one paragraph) into sentence spans [s, e). A split is a `.`, `?`
    or `!` followed by whitespace and an upper-case or digit start, outside `$...$` and outside
    ABBREVIATIONS. An odd `$` count is logged (the paragraph is still split, never dropped).
    N1 (L2b F2): `counts["unsplit-candidates"]` counts each sentence end (outside math and the
    abbreviations, followed by whitespace) whose next character is neither upper-case nor a
    digit, which therefore does not split."""
    out, s, in_math, i = [], start, False, start
    while i < end:
        c = text[i]
        if c == "$":
            in_math = not in_math  # M9-anchor
        elif (c in ".?!" and not in_math and i + 1 < end and text[i + 1].isspace()
              and not _is_abbrev(text, start, i)):
            j = i + 1
            while j < end and text[j].isspace():
                j += 1
            if j < end and (text[j].isupper() or text[j].isdigit()):
                out.append((s, i + 1))
                s = j
                i = j
                continue
            if j < end and counts is not None:
                counts["unsplit-candidates"] = counts.get("unsplit-candidates", 0) + 1  # M28-anchor
        i += 1
    if s < end:
        out.append((s, end))
    if in_math and log is not None:
        log.append({"event": "unbalanced-math", "para": [start, end]})
    return out


def manifest_entries(data_dir):
    """Every (paper_dir, manifest entry) under snapshots-cal/, both halves, manifest order."""
    out = []
    for half in ("cal-in-papers", "cal-out-papers"):
        hdir = os.path.join(data_dir, "snapshots-cal", half)
        with open(os.path.join(hdir, "manifest.json"), "rb") as f:
            man = json.loads(f.read())
        for ent in man["papers"]:
            out.append((os.path.join(hdir, ent["arxiv"]), ent))
    return out


def load_paper(paper_dir, ent):
    """Read one snapshot: check source.html against html_sha256, fulltext.txt against
    text_sha256, then the replay against both. Any mismatch refuses."""
    with open(os.path.join(paper_dir, "source.html"), "rb") as f:
        raw = f.read()
    with open(os.path.join(paper_dir, "fulltext.txt"), "rb") as f:
        ft = f.read()
    if sha256(raw) != ent["html_sha256"]:
        raise TextStructRefusal(f"{ent['arxiv']}: source.html sha256 != manifest html_sha256")
    if sha256(ft) != ent["text_sha256"]:
        raise TextStructRefusal(f"{ent['arxiv']}: fulltext.txt sha256 != manifest text_sha256")
    bm = build(raw, ent["text_sha256"])
    if bm["text"].encode("utf-8") != ft:
        raise TextStructRefusal(f"{ent['arxiv']}: replay text != fulltext.txt bytes")
    return bm


def kat(data_dir):
    """Counts and shas only: one line per paper; exit 0 iff all rebuild byte-exact."""
    bad = 0
    for pdir, ent in manifest_entries(data_dir):
        try:
            bm = load_paper(pdir, ent)
            n_para = sum(1 for e in bm["elems"] if "ltx_para" in e["cls"])
            print(f"{ent['arxiv']} OK chars={len(bm['text'])} sha={bm['text_sha256'][:12]} "
                  f"elems={len(bm['elems'])} paras={n_para}")
        except TextStructRefusal as e:
            bad += 1
            print(f"{ent['arxiv']} REFUSED {str(e)[:120]}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "kat":
        sys.exit("usage: r1.2a_textstruct.py kat DATA_DIR")
    sys.exit(kat(sys.argv[2]))
