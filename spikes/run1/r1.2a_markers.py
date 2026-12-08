#!/usr/bin/env python3
"""Round 1.2a citation markers and the deterministic step output (packet #23, line L2c G4).

Scanned PER SEGMENT: every context step (S1..S4) is stored as ordered (char_start, char_end)
segments of fulltext.txt; each segment's own text is scanned and every offset is relative to
its segment, never taken over the display string joined by the `[...]` separator line.
  * Bracketed references ([Smi99], [14], [Smi99, Thm. 2]) -> kind `external`. A bracket holding
    no letter or digit (e.g. a literal [...]) is not a marker, nor is a bracket inside $math$.
  * "due to", "see", "following", "cf.", "by" plus a citation: a bracket, or an author name with
    a bracket or a (year) -> `external`; an in-paper reference (Theorem 2.1, Section 3, (2.3))
    -> `internal` (a reference, not a citation), unless followed by "of"/"in" plus a bracket
    -> `external`. A phrase with no citation ("by induction") lists nothing.
  * Window rule: a marker is listed ONLY if it lies wholly inside the step's own segment: the
    full-text match at the same start must end at the same place, so "see Theorem 2" cut from
    "see Theorem 2.1" at a segment edge is dropped.
output_bytes is canonical (sorted keys, fixed separators); its sha256 is the recorded hash.
"""
import hashlib
import json
import re

SEP = "\n[...]\n"  # display only (r1.2a_s3.S3_SEP); never scanned
NUM = r"(?:\d+|[A-Z])(?:\.(?:\d+|[A-Z]))*"
CITE = r"\[[^\[\]\n]*?[A-Za-z0-9][^\[\]\n]*\]"
NAME = r"[A-Z][A-Za-z'\-]+"
AUTH = (NAME + r"(?:(?:,\s*|\s+(?:and|&)\s+)" + NAME + r")*(?:\s+et\s+al\.)?\s*(?:" + CITE
        + r"|\(\d{4}[a-z]?\))")
INT = (r"(?:(?:Theorem|Thm\.|Lemma|Lem\.|Proposition|Prop\.|Corollary|Cor\.|Definition|Def\."
       r"|Remark|Example|Section|Sec\.|Appendix|Equation|Eq\.|Figure|Fig\.|Table)\s*" + NUM
       + r"|§\s*" + NUM + r"|\(\d+(?:\.\d+)*\))")
PHRASE = r"\b(?:[Dd]ue\s+to|[Ss]ee(?:\s+also)?|[Ff]ollowing|[Cc]f\.|[Bb]y)\s+"
MARK = re.compile(PHRASE + r"(?:(?P<ext>" + CITE + "|" + AUTH + r")|(?P<intx>" + INT
                  + r"\s+(?:of|in)\s+" + CITE + r")|(?P<int>" + INT + r"))|(?P<br>" + CITE + r")")
STEPS = ("s1", "s2", "s3", "s4")


def _in_math(text, a):
    """Inside inline $...$ on its line (an odd number of `$` before it)."""
    return text.count("$", text.rfind("\n", 0, a) + 1, a) % 2 == 1


def _kind(m):
    return "external" if (m.group("ext") or m.group("intx") or m.group("br")) else "internal"  # M48-anchor


def scan(paper, segments):
    """One step's markers: [{text, kind, seg, offset}] in segment order; offset is relative to
    segment `seg`. Only markers wholly inside their own segment are listed."""
    text = paper.text
    segs = [tuple(x) for x in segments]  # M47-anchor
    out = []
    for i, (s, e) in enumerate(segs):
        seg = text[s:e]  # M46-anchor
        for m in MARK.finditer(seg):
            a, b = s + m.start(), s + m.end()
            full = MARK.match(text, a)
            if full is None or full.end() != b or _in_math(text, a):
                continue
            out.append({"text": m.group(0), "kind": _kind(m), "seg": i, "offset": m.start()})
    return out


def step_markers(paper, rec):
    """{step: markers} for every step the record has (an s4-direct claim has S4 only)."""
    return {k: scan(paper, rec[k]) for k in STEPS if rec.get(k)}


def output_bytes(paper, recs):
    """The canonical step output of one paper's records, markers included."""
    rows = [dict(r, markers=step_markers(paper, r)) for r in recs]
    return json.dumps(rows, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def output_sha(paper, recs):
    return hashlib.sha256(output_bytes(paper, recs)).hexdigest()
