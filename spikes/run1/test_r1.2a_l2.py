"""Tests for round 1.2a line L2 (packet #17): r1.2a_textstruct.py, r1.2a_ladder.py, r1.2a_markers.py.

Run only under boxrun, with --import-mode=importlib. Module paths may be overridden by the
mutation script (L2_TEXTSTRUCT, L2_LADDER, L2_MARKERS). The real-paper KAT reads the snapshot
data directory from the environment variable CONTEXTUS_R12A_DATA (never written into a file)
and prints/asserts counts and shas only. Expected values are hand-derived, never taken from the
module under test; the replay is also checked against gate 0's own extract_text (git show).
"""
import hashlib
import importlib.util
import html
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("L2_REPO", str(HERE.parent.parent)))  # the mutant harness runs a copy


def _load(env, fname, name):
    path = os.environ.get(env, str(HERE / fname))
    sys.path.insert(0, str(Path(path).parent))
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


ts = _load("L2_TEXTSTRUCT", "r1.2a_textstruct.py", "r1_2a_textstruct")


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- G1: block map + KAT
F1 = (b'<html><head><title>T</title></head><body><section class="ltx_section" id="S1">'
      b'<h2 class="ltx_title">1 Intro</h2>'
      b'<div class="ltx_para" id="p1"><p class="ltx_p">First para ends here.</p></div>'
      b'<div class="ltx_para" id="p2"><p class="ltx_p">Second <math alttext="x+1"><mi>x</mi>'
      b'<math><mi>y</mi></math><mo>+</mo></math> after nested.</p></div>'
      b'<svg><text>SVGTEXT</text></svg></section></body></html>')
F1_TEXT = "1 Intro\nFirst para ends here.\nSecond $x+1$ after nested.\n"
F2 = b"<body><p>A</p>B</body>"
F2_TEXT = "A\nB\n"


def _gate0_ns():
    """gate 0's snapshot_fetch.py at the PINNED COMMIT (a branch moves), sha256-checked."""
    commit = ts.REPLAY_SOURCE["commit"]
    assert re.fullmatch(r"[0-9a-f]{40}", commit), "REPLAY_SOURCE must pin a commit sha"
    src = subprocess.run(["git", "-C", str(REPO), "show", f"{commit}:{ts.REPLAY_SOURCE['path']}"],
                         check=True, capture_output=True).stdout
    assert hashlib.sha256(src).hexdigest() == ts.REPLAY_SOURCE["sha256"]
    ns = {"__name__": "gate0_snapshot_fetch"}
    exec(compile(src, "gate0_snapshot_fetch", "exec"), ns)
    return ns


def _gate0_extract_text():
    return _gate0_ns()["extract_text"]


def _by_id(elems, i):
    (e,) = [e for e in elems if e["id"] == i]
    return e


def test_g1_fixture_text_hand_derived():
    text, _ = ts.replay(F1)
    assert text == F1_TEXT
    assert ts.replay(F2)[0] == F2_TEXT


def test_g1_replay_equals_gate0_extract_text_on_fixtures():
    et = _gate0_extract_text()
    for raw in (F1, F2):
        assert ts.replay(raw)[0] == et(raw)


def test_g1_paragraph_offsets_end_exclusive():
    text, elems = ts.replay(F1)
    p1, p2 = _by_id(elems, "p1"), _by_id(elems, "p2")
    assert (p1["start"], p1["end"]) == (8, 29)
    assert text[p1["end"] - 1] == "."
    assert text[p1["start"]:p1["end"]] == "First para ends here."
    assert (p2["start"], p2["end"]) == (30, 56)


def test_g1_offset_after_nested_math():
    text, elems = ts.replay(F1)
    p2 = _by_id(elems, "p2")
    assert text[p2["start"]:p2["end"]] == "Second $x+1$ after nested."


def test_g1_section_and_title_offsets():
    _, elems = ts.replay(F1)
    s1 = _by_id(elems, "S1")
    assert (s1["start"], s1["end"]) == (0, 56)
    (h2,) = [e for e in elems if e["tag"] == "h2"]
    assert (h2["start"], h2["end"]) == (0, 7)


def test_g1_build_refuses_on_sha_mismatch():
    assert ts.build(F1, sha(F1_TEXT))["text"] == F1_TEXT
    with pytest.raises(ts.TextStructRefusal):
        ts.build(F1, sha(F1_TEXT + "x"))


def test_g1_svg_text_never_in_output():
    assert "SVGTEXT" not in ts.replay(F1)[0]


def _data_dir():
    d = os.environ.get("CONTEXTUS_R12A_DATA")
    assert d, "set CONTEXTUS_R12A_DATA to the snapshot data directory (argument, never a file)"
    return d


def test_g1_kat_all_ten_byte_exact_and_offsets_sane():
    ents = ts.manifest_entries(_data_dir())
    assert len(ents) == 10
    for pdir, ent in ents:
        bm = ts.load_paper(pdir, ent)  # refuses on any sha or byte mismatch
        text = bm["text"]
        assert hashlib.sha256(text.encode("utf-8")).hexdigest() == ent["text_sha256"]
        for e in bm["elems"]:
            assert 0 <= e["start"] <= e["end"] <= len(text)
            if e["end"] > e["start"]:
                assert not text[e["start"]].isspace() and not text[e["end"] - 1].isspace()
        assert sum(1 for e in bm["elems"] if "ltx_para" in e["cls"]) > 0


def test_g1_inline_element_leading_space_not_in_span():
    raw = b'<body><p>a<span class="ltx_text" id="t"> b</span>c<span class="ltx_text" id="u">d </span>e</p></body>'
    text, elems = ts.replay(raw)
    assert text == "a bcd e\n"
    t, u = _by_id(elems, "t"), _by_id(elems, "u")
    assert (t["start"], t["end"]) == (2, 3)
    assert (u["start"], u["end"]) == (4, 5)


# ---------------------------------------------------------------- G2: quote location, S1, S2
lad = _load("L2_LADDER", "r1.2a_ladder.py", "r1_2a_ladder")
G2 = ('<body><section class="ltx_section"><h2 class="ltx_title ltx_title_section">1 Alpha</h2>'
      '<div class="ltx_para"><p class="ltx_p">One here. Two here.</p></div>'
      '<div class="ltx_para"><p class="ltx_p">Three here.</p></div>'
      '<div class="ltx_para"><p class="ltx_p">Four here.</p></div>'
      '<div class="ltx_para"><p class="ltx_p">Five here.</p></div>'
      '<div class="ltx_para"><p class="ltx_p">Six here. Seven here.</p></div></section>'
      '<section class="ltx_section"><h2 class="ltx_title ltx_title_section">2 Beta</h2>'
      '<div class="ltx_para"><p class="ltx_p">Before eq. holds as</p>'
      '<table class="ltx_equation"><tr><td>(2.3)</td></tr></table>'
      '<p class="ltx_p">so that we win. As in Thm. 4 we see e.g. Cats. Math <math alttext="a. B">'
      '<mi>a</mi></math> ok. Note<span class="ltx_note"><span class="ltx_note_content">Foot text.'
      '</span></span> ends. Repeat me. Repeat me.</p></div></section></body>').encode()
G2_TEXT = ("1 Alpha\nOne here. Two here.\nThree here.\nFour here.\nFive here.\nSix here. Seven here.\n"
           "2 Beta\nBefore eq. holds as\n(2.3)\nso that we win. As in Thm. 4 we see e.g. Cats. "
           "Math $a. B$ ok. NoteFoot text. ends. Repeat me. Repeat me.\n")
B1 = "Before eq. holds as\n(2.3)\nso that we win."
PB = B1 + " As in Thm. 4 we see e.g. Cats. Math $a. B$ ok. NoteFoot text. ends. Repeat me. Repeat me."
_NORM = {}


def _norm():
    if "f" not in _NORM:
        _NORM["f"] = lad.load_normalise(str(REPO))
    return _NORM["f"]


def _paper(raw=G2, text=None):
    bm = ts.build(raw, sha(text or G2_TEXT))
    return lad.Paper(bm, _norm())


def _rec(quote, raw=G2, text=None, part=None):
    p = _paper(raw, text)
    r = lad.ladder_s1_s2(p, {"id": "c", "quote": quote, "part_span": part})
    seg = lambda k: None if r[k] is None else lad.joined(p, r[k], "[...]")
    return p, r, seg


def test_g2_fixture_text():
    assert ts.replay(G2)[0] == G2_TEXT


def test_g2_s2_two_sentences_each_side():
    _, r, seg = _rec("Four here")
    assert seg("s1") == "Four here."
    assert seg("s2") == "Two here.\nThree here.\nFour here.\nFive here.\nSix here."


def test_g2_quote_crossing_display_equation_one_paragraph():
    _, r, seg = _rec("holds as (2.3) so that")
    assert r["span_check"] == "ok" and r["quote_status"] == "placed"
    assert seg("quote") == "holds as\n(2.3)\nso that"
    assert seg("s1") == B1


def test_g2_s2_holds_whole_paragraph_and_never_crosses_heading():
    _, r, seg = _rec("Cats")
    assert seg("s1") == "As in Thm. 4 we see e.g. Cats."
    assert seg("s2") == PB
    assert "2 Beta" not in seg("s2") and "Seven" not in seg("s2")


def test_g2_period_inside_math_is_not_a_split():
    assert _rec("ok")[2]("s1") == "Math $a. B$ ok."


def test_g2_footnote_stays_inline():
    assert _rec("Foot text. ends")[2]("s1") == "NoteFoot text. ends."


def test_g2_repeated_quote_ambiguous_unless_part_span():
    _, r, _ = _rec("Repeat me")
    assert r["quote_status"] == "ambiguous-offset" and r["span_check"] == "ok" and r["s1"] is None
    last = G2_TEXT.rindex("Repeat me.")
    _, r, seg = _rec("Repeat me", part=(last, len(G2_TEXT)))
    assert r["quote_status"] == "placed" and r["quote"] == [[last, last + 9]]


def test_g2_unplaceable_quote_never_guessed():
    _, r, _ = _rec("Repeat you")
    assert r["quote_status"] == "unplaced" and r["span_check"] == "fail"
    assert r["quote"] is None and r["s1"] is None and r["s2"] is None
    assert {"event": "unplaced"} in r["log"]


NQ = '<body><div class="ltx_para"><p>We say “big” <math alttext="x"></math> wins.</p></div></body>'.encode()
NQ_TEXT = "We say “big” $x$ wins.\n"


def test_g2_shared_normaliser_nbsp_curly_math():
    assert ts.replay(NQ)[0] == NQ_TEXT
    _, r, seg = _rec('say "big" x wins', raw=NQ, text=NQ_TEXT)
    assert r["quote_status"] == "placed"
    assert seg("quote") == "say “big” $x$ wins"


def test_g2_sentence_rule_abbreviations_and_digits():
    t = "See Fig. 2 now. Then 3 more. See Lem. A and et al. B ok. Big? Yes! 4 i.e. Z"
    assert [t[s:e] for s, e in ts.sentences(t, 0, len(t))] == [
        "See Fig. 2 now.", "Then 3 more.", "See Lem. A and et al. B ok.", "Big?", "Yes!", "4 i.e. Z"]


def test_g2_unbalanced_math_logged_not_dropped():
    log = []
    t = "A $x. B y. C"
    spans = ts.sentences(t, 0, len(t), log)
    assert "".join(t[s:e] for s, e in spans).replace(" ", "") == t.replace(" ", "")
    assert log and log[0]["event"] == "unbalanced-math"


# ---------------------------------------------------------------- L2b F1: offset property
# HTML void elements per the HTML standard, written here independently of the module.
_ORACLE_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
                "param", "source", "track", "wbr"}


def _oracle_cls():
    """gate 0's own `_Text` (pinned commit), subclassed HERE to record, at replay time, each
    tracked element's own raw stream segment with an independent element stack: an end tag
    closes the nearest open element of its name and every element opened after it; a void
    element never opens; nothing is tracked inside skip or math. Positions are taken before the
    tag's own emission. Nothing here comes from the module under test."""
    ns = _gate0_ns()
    base, block = ns["_Text"], ns["BLOCK"]

    class Oracle(base):
        def __init__(self):
            super().__init__()
            self.k, self.pos, self.open, self.recs = 0, 0, [], []

        def _sync(self):
            while self.k < len(self.out):
                self.pos += len(self.out[self.k])
                self.k += 1

        def _rec(self, tag, attrs):
            self._sync()
            cls = (dict(attrs).get("class") or "").split()
            if self.skip or self.math or not (tag in block or any(c.startswith("ltx_") for c in cls)):
                return None
            par = next((r for _, r in reversed(self.open) if r is not None), None)
            self.recs.append({"tag": tag, "id": dict(attrs).get("id"), "rs": self.pos,
                              "re": None, "parent": par})
            return len(self.recs) - 1

        def handle_starttag(self, tag, attrs):
            r = self._rec(tag, attrs)
            if tag in _ORACLE_VOID:
                if r is not None:
                    self.recs[r]["re"] = self.pos
            else:
                self.open.append((tag, r))
            super().handle_starttag(tag, attrs)

        def handle_startendtag(self, tag, attrs):
            r = self._rec(tag, attrs)
            if r is not None:
                self.recs[r]["re"] = self.pos
            super().handle_startendtag(tag, attrs)

        def handle_endtag(self, tag):
            self._sync()
            names = [t for t, _ in self.open]
            if tag in names:
                cut = len(names) - 1 - names[::-1].index(tag)
                for _, r in self.open[cut:]:
                    if r is not None:
                        self.recs[r]["re"] = self.pos
                del self.open[cut:]
            super().handle_endtag(tag)

        def done(self):
            self._sync()
            for _, r in self.open:
                if r is not None:
                    self.recs[r]["re"] = self.pos
            return "".join(self.out), self.recs

    return Oracle


def offset_property(raw_html, text, elems, oracle_cls):
    """(a) each tracked element's [start, end) lies inside its parent's; (b) text[start:end]
    equals the element's own replayed raw segment after the same whitespace collapse (a newline
    read as a space); (c) an `inverted` element has an empty raw segment. Returns counts."""
    o = oracle_cls()
    o.feed(raw_html.decode("utf-8", errors="replace"))
    o.close()
    raw, recs = o.done()
    assert len(recs) == len(elems), f"tracked elements {len(elems)} != oracle {len(recs)}"
    n = {"elems": len(elems), "seg_mismatch": 0, "outside_parent": 0, "inverted": 0,
         "inverted_nonempty": 0, "tag_mismatch": 0}
    for e, r in zip(elems, recs):
        if (e["tag"], e["id"]) != (r["tag"], r["id"]):
            n["tag_mismatch"] += 1
            continue
        want = " ".join(html.unescape(raw[r["rs"]:r["re"]]).split())
        if text[e["start"]:e["end"]].replace("\n", " ") != want:
            n["seg_mismatch"] += 1
        if r["parent"] is not None:
            p = elems[r["parent"]]
            if not (p["start"] <= e["start"] <= e["end"] <= p["end"]):
                n["outside_parent"] += 1
        if e["inverted"]:
            n["inverted"] += 1
            n["inverted_nonempty"] += want != ""
    return n


_P_START = re.compile(r'(<p [^>]*class="ltx_p"[^>]*>)([A-Za-z])')
_P_SPAN = re.compile(r'(<span [^>]*class="ltx_text[^"]*"[^>]*>[^<]*)</span>(?=[^<]*</p>)')


def perturb(raw_html, kind):
    """Text-preserving perturbations of a real paper (the replay text must be byte-identical):
    `entity` re-encodes the first letter of each ltx_p as `&amp;#N;` (the parser yields `&#N;`,
    gate 0's unescape yields the letter); `unclosed` drops a span's `</span>` where only text
    follows before `</p>`, so `</p>` closes it implicitly. `straddle` (not text-preserving)
    splits one such entity across an element boundary, which must be refused as a straddle.
    Returns (bytes, number of sites)."""
    s = raw_html.decode("utf-8", errors="replace")
    if kind == "entity":
        s, k = _P_START.subn(lambda m: f"{m[1]}&amp;#{ord(m[2])};", s)
    elif kind == "unclosed":
        s, k = _P_SPAN.subn(lambda m: m[1], s)
    else:
        s, k = _P_START.subn(lambda m: f'{m[1]}&amp;#<span class="ltx_x">{ord(m[2])};</span>',
                             s, count=1)
    return s.encode("utf-8"), k


def test_f1_offset_property_real_papers_counts_only():
    """The F1 property on each real paper as fetched AND on its text-preserving perturbations
    (counts only); a split entity must refuse as a straddle, never be mis-offset."""
    oc = _oracle_cls()
    tot, sites = 0, {"entity": 0, "unclosed": 0, "straddle": 0}
    for pdir, ent in ts.manifest_entries(_data_dir()):
        with open(os.path.join(pdir, "source.html"), "rb") as f:
            raw = f.read()
        bm = ts.load_paper(pdir, ent)
        runs = [("asis", raw, bm, 0)]
        for kind in ("entity", "unclosed"):
            praw, k = perturb(raw, kind)
            sites[kind] += k
            runs.append((kind, praw, ts.build(praw, ent["text_sha256"]), k))
        for kind, praw, pbm, k in runs:
            n = offset_property(praw, pbm["text"], pbm["elems"], oc)
            print(ent["arxiv"], kind, f"sites={k}", " ".join(f"{a}={v}" for a, v in n.items()))
            assert n["elems"] > 0
            assert (n["seg_mismatch"], n["outside_parent"], n["tag_mismatch"],
                    n["inverted_nonempty"]) == (0, 0, 0, 0)
        sraw, k = perturb(raw, "straddle")
        if k:
            sites["straddle"] += 1
            with pytest.raises(ts.TextStructRefusal, match="straddles"):
                ts.build(sraw, ent["text_sha256"])
        tot += 1
    print("perturbation sites", sites)
    assert tot == 10 and min(sites.values()) > 0


F1_INV = [b'<body><p>A</p><span class="ltx_e"></span><p>B</p></body>',
          b'<body><p>A<span class="ltx_e"></span></p><p>B</p></body>',
          b'<body><p>A</p><p><span class="ltx_e"></span>B</p></body>']


def test_f1_inverted_empty_elements_flagged_and_inside_parent():
    oc = _oracle_cls()
    for raw in F1_INV:
        text, elems = ts.replay(raw)
        assert text == "A\nB\n"
        (sp,) = [e for e in elems if e["tag"] == "span"]
        assert sp["inverted"] is True and sp["start"] == sp["end"]
        n = offset_property(raw, text, elems, oc)
        assert (n["inverted"], n["seg_mismatch"], n["outside_parent"]) == (1, 0, 0)
    assert [e["inverted"] for e in ts.replay(F1)[1]] == [False] * len(ts.replay(F1)[1])


def test_f1_inverted_nonempty_refuses_never_clamps():
    raw = "0123456ab \n &#32; z"
    e = {"tag": "span", "id": "x", "start": 5, "end": 3, "raw_start": 7, "raw_end": 9}
    with pytest.raises(ts.TextStructRefusal):
        ts.check_inverted(e, None, raw)  # "ab": text, refuse
    for rs, rend in ((7, 7), (9, 18)):  # raw-empty; whitespace and an escaped space only
        e = {"tag": "span", "id": "y", "start": 5, "end": 3, "raw_start": rs, "raw_end": rend}
        ts.check_inverted(e, None, raw)
        assert e["inverted"] and e["start"] == e["end"] == 3


def test_f1_replay_source_pins_commit_not_branch():
    assert re.fullmatch(r"[0-9a-f]{40}", ts.REPLAY_SOURCE["commit"])
    assert "branch" not in ts.REPLAY_SOURCE
    assert _gate0_extract_text()(F1) == F1_TEXT


# ---- L2b F2: B1 paragraph unit, B2 direct-to-S4 route, N1 unsplit candidates ----
F2 = (b'<body><div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>'
      b'<p class="ltx_p">We show a. then b.</p></div><section class="ltx_section">'
      b'<h2 class="ltx_title ltx_title_section">1 Intro</h2><div class="ltx_para">'
      b'<p class="ltx_p">First p.</p><p class="ltx_p">Second p.</p></div><ul class="ltx_itemize">'
      b'<li class="ltx_item"><span class="ltx_tag ltx_tag_item">1.</span><div class="ltx_para">'
      b'<p class="ltx_p">Item one.</p></div></li></ul></section></body>')
F2_TEXT = "Abstract\nWe show a. then b.\n1 Intro\nFirst p.\nSecond p.\n1.\nItem one.\n"


def test_f2_paragraph_unit_outermost_para_bare_p_item():
    bm = ts.build(F2, sha(F2_TEXT))
    units = [F2_TEXT[e["start"]:e["end"]] for e in ts.paragraphs(bm)]
    # bare-ltx_p abstract is a unit; an ltx_p inside an ltx_para is not its own unit; the
    # ltx_item (tag included) is the unit, not its inner ltx_para
    assert units == ["We show a. then b.", "First p.\nSecond p.", "1.\nItem one."]


def test_f2_unsplit_candidates_counted_not_split():
    c = {}
    t = "We use x. then y. Done e.g. z. In $a. b$ c! ok? 7 fine."
    out = ts.sentences(t, 0, len(t), counts=c)
    # "x. then" and "c! ok" are unsplit candidates; "e.g. z" (abbreviation) and "$a. b$" (math)
    # are not; "y. Done", "z. In" and "ok? 7" split
    assert c == {"unsplit-candidates": 2}
    assert [t[s:e] for s, e in out] == ["We use x. then y.", "Done e.g. z.", "In $a. b$ c! ok?",
                                        "7 fine."]
    # G2: "eq. holds" and "text. ends" (inside the B1 / footnote paragraph)
    assert _paper().counts == {"unsplit-candidates": 2}


def test_f2_ambiguous_and_unplaced_route_s4_direct_never_guessed():
    p = _paper()
    recs = [lad.ladder_s1_s2(p, {"id": i, "quote": q, "part_span": None})
            for i, q in (("a", "Four here"), ("b", "Repeat me"), ("c", "Repeat you"))]
    assert recs[0]["stratum"] == "ladder" and recs[0]["s1"] is not None
    for r, st in ((recs[1], "ambiguous-offset"), (recs[2], "unplaced")):
        assert r["quote_status"] == st and r["stratum"] == "s4-direct"
        assert r["quote"] is None and r["s1"] is None and r["s2"] is None
        assert {"event": st} in r["log"]
    assert lad.stratum_counts(recs) == {("ladder", "ok"): 1, ("s4-direct", "ok"): 1,
                                        ("s4-direct", "fail"): 1}


# Regression tripwire set FROM the measured worst (0.0961, 2007.10914), not an a-priori bound:
# the uncovered text is bibliography, theorem tags and run-in titles, display equations outside
# any ltx_para, ToC, captions and page chrome. 8 of the 10 papers have an ltx_abstract.
F2_UNCOVERED_MAX = 0.10
F2_PAPERS_WITH_ABSTRACT = 8


def test_f2_real_papers_unit_coverage_and_unsplit_counts_only():
    """Counts only: per paper, non-whitespace, non-heading characters inside NO paragraph unit
    (and how many of them are in the abstract, which must be 0), and unsplit-candidates."""
    tot = with_abs = worst = 0
    for pdir, ent in ts.manifest_entries(_data_dir()):
        bm = ts.load_paper(pdir, ent)
        text = bm["text"]
        cov = bytearray(len(text))
        for s, e in [(u["start"], u["end"]) for u in ts.paragraphs(bm)] + ts.headings(bm):
            cov[s:e] = b"\x01" * (e - s)
        unc = sum(1 for i, ch in enumerate(text) if not cov[i] and not ch.isspace())
        abs_chars = abs_unc = 0
        for a in (e for e in bm["elems"] if "ltx_abstract" in e["cls"]):
            for i in range(a["start"], a["end"]):
                if not text[i].isspace():
                    abs_chars += 1
                    abs_unc += 0 if cov[i] else 1
        paper = lad.Paper(bm, _norm())
        print(ent["arxiv"], f"chars={len(text)} uncovered={unc} abstract_chars={abs_chars}",
              f"abstract_uncovered={abs_unc}",
              f"unsplit-candidates={paper.counts['unsplit-candidates']}")
        assert abs_unc == 0
        worst = max(worst, unc / len(text))
        with_abs += abs_chars > 0
        tot += 1
    print(f"worst uncovered fraction {worst:.4f}")
    assert tot == 10 and with_abs == F2_PAPERS_WITH_ABSTRACT and worst <= F2_UNCOVERED_MAX


# ---- L2c A1: quote-outside-unit (cartan seq 1381; the unit definition is FROZEN) ----
A1 = ('<body><section class="ltx_section"><h2 class="ltx_title ltx_title_section">1 Gamma</h2>'
      '<div class="ltx_para"><p class="ltx_p">Alpha one. Alpha two is</p></div>'
      '<table class="ltx_equation"><tr><td><math alttext="E=mc^2"><mi>E</mi></math></td>'
      '<td>(1.1)</td></tr></table>'
      '<div class="ltx_para"><p class="ltx_p">Then more. Last one.</p></div></section></body>').encode()
A1_TEXT = "1 Gamma\nAlpha one. Alpha two is\n$E=mc^2$ (1.1)\nThen more. Last one.\n"


def test_a1_fixture_text_equation_outside_para():
    assert ts.replay(A1)[0] == A1_TEXT
    p = _paper(A1, A1_TEXT)
    eq = A1_TEXT.index("$E")
    assert not any(s <= eq < e for s, e in p.sents)  # the equation line is in no unit


def test_a1_full_case_quote_outside_unit_routes_s4_direct():
    p, r, seg = _rec("(1.1)", A1, A1_TEXT)
    assert r["quote_status"] == "placed" and r["span_check"] == "ok"
    assert r["stratum"] == "s4-direct" and r["reason"] == "quote-outside-unit"
    assert r["s1"] is None and r["s2"] is None and r.get("s3") is None
    assert seg("quote") == "(1.1)"
    assert {"event": "quote-outside-unit"} in r["log"]
    assert not any(ev.get("event") == "quote-outside-para" for ev in r["log"])
    recs = [r, lad.ladder_s1_s2(p, {"id": "l", "quote": "Then more", "part_span": None})]
    assert lad.stratum_counts(recs, by_reason=True) == {
        ("s4-direct", "ok", "quote-outside-unit"): 1, ("ladder", "ok", None): 1}
    assert lad.stratum_counts(recs) == {("s4-direct", "ok"): 1, ("ladder", "ok"): 1}


def test_a1_partial_case_straddling_unit_and_equation_stays_on_ladder():
    _, r, seg = _rec("Alpha two is $E=mc^2$ (1.1)", A1, A1_TEXT)
    assert r["quote_status"] == "placed" and r["span_check"] == "ok"
    assert r["stratum"] == "ladder" and r.get("reason") is None
    assert seg("quote") == "Alpha two is\n$E=mc^2$ (1.1)"
    assert seg("s1") == "Alpha two is\n$E=mc^2$ (1.1)"
    assert any(ev.get("event") == "quote-outside-para" for ev in r["log"])
    assert seg("s2") == "Alpha one. Alpha two is\n$E=mc^2$ (1.1)\nThen more. Last one."


def test_a1_real_papers_display_equation_chars_outside_units_counts_only():
    """Counts only (prices the r1.3 finding; logged, never asserted): per paper, non-heading,
    non-whitespace characters inside NO unit that lie on display-equation lines ($...$ lines)."""
    tot = 0
    for pdir, ent in ts.manifest_entries(_data_dir()):
        bm = ts.load_paper(pdir, ent)
        text = bm["text"]
        cov = bytearray(len(text))
        for s, e in [(u["start"], u["end"]) for u in ts.paragraphs(bm)] + ts.headings(bm):
            cov[s:e] = b"\x01" * (e - s)
        eqc = pos = 0
        for line in text.split("\n"):
            st = line.strip()
            if st.startswith("$") and st.count("$") >= 2:
                eqc += sum(1 for i, ch in enumerate(line, pos) if not cov[i] and not ch.isspace())
            pos += len(line) + 1
        print(ent["arxiv"], f"chars={len(text)} display_eq_uncovered={eqc}")
        tot += 1
    assert tot == 10


# ---- L2c G3: S3, the locator map and the segments ----
s3m = _load("L2_S3", "r1.2a_s3.py", "r1_2a_s3")


def g3_sec(n, title, body, cls="ltx_section", tcls="ltx_title_section", tagc="ltx_tag_section"):
    return (f'<section class="{cls}"><h2 class="ltx_title {tcls}"><span class="ltx_tag {tagc}">{n} </span>'
            f'{title}</h2>{body}</section>')
def g3_para(t):
    return f'<div class="ltx_para"><p class="ltx_p">{t}</p></div>'
def g3_env(kind, tag, body, extra=""):
    return (f'<div class="ltx_theorem ltx_theorem_{kind}"><h6 class="ltx_title ltx_runin ltx_title_theorem">'
            f'<span class="ltx_tag ltx_tag_theorem">{tag}</span>{extra}.</h6>{body}</div>')
def g3_proof(*ps):
    return ('<div class="ltx_proof"><h6 class="ltx_title ltx_runin ltx_title_proof">Proof.</h6>'
            + "".join(g3_para(p) for p in ps) + '</div>')
MAIN = (g3_env("theorem", "Theorem 2.1", g3_para(
            "Cats purr one. Cats purr two. Cats purr three. Cats purr four. Cats purr five (cf. Lemma 2.3)."))
        + g3_proof("First step here.", "Second step here.") + g3_para("Between text one.")
        + g3_env("lemma", "Lemma 2.3", g3_para("Small cats purr too."))
        + g3_env("definition", "Definition 2.4", g3_para("A cat is a feline."), " ([Sch19, Theorem 9.9])")
        + g3_env("remark", "2.5 Remark", g3_para("Remarks are fine.")))
SUB = g3_sec("3.1", "Sub", g3_para("Sub text one. Sub text two."), "ltx_subsection", "ltx_title_subsection",
          "ltx_tag_subsection")
G3 = ("<body>" + g3_sec("1", "Intro", g3_para("We study cats. See the main result below."))
      + g3_sec("2", "Main", MAIN) + g3_sec("3", "Extra", SUB + g3_para("Outside sub para."))
      + g3_sec("4", "Filler", g3_para(" ".join(["Filler words go here."] * 40))) + "</body>").encode()
# Hand-derived from the fixture: element ends exclude the block's trailing newline.
THM = "Theorem 2.1.\nCats purr one. Cats purr two. Cats purr three. Cats purr four. Cats purr five (cf. Lemma 2.3)."
LEM = "Lemma 2.3.\nSmall cats purr too."
SEP = "\n[...]\n"


def _g3(quote, locator, raw=G3):
    t = ts.replay(raw)[0]
    p = _paper(raw, t)
    r = s3m.s3_build(p, lad.ladder_s1_s2(p, {"id": "c", "quote": quote, "part_span": None}), locator)
    seg = lambda k: None if r.get(k) is None else lad.joined(p, r[k], SEP)
    return p, r, seg


def _nested(r):
    """S1 within S2 within S3 within S4, segment-wise, plus the quote within S1."""
    inside = lambda a, b: all(any(y0 <= x0 and x1 <= y1 for y0, y1 in b) for x0, x1 in a)
    return (inside(r["quote"], r["s1"]) and inside(r["s1"], r["s2"]) and inside(r["s2"], r["s3"])
            and inside(r["s3"], r["s4"]))


def test_g3_sep_is_one_fixed_line():
    assert s3m.S3_SEP == SEP


def test_g3_locator_map_forms_case_abbrev_attribution_section():
    p = _paper(G3, ts.replay(G3)[0])
    t = p.text
    thm, lem, dfn = t.index("Theorem 2.1"), t.index("Lemma 2.3.\n"), t.index("Definition 2.4")
    for loc in ("Theorem 2.1", "Thm. 2.1", "theorem 2.1(ii)", "THM 2.1", "thm 2.1"):
        log = []
        got = s3m.map_locator(p, loc, log)
        assert [(k, d["start"]) for k, d in got] == [("env", thm)] and log == [], loc
    log = []
    got = s3m.map_locator(p, "Lemma 2.3 and Def. 2.4", log)
    assert [d["start"] for _, d in got] == [lem, dfn] and log == []
    log = []
    got = s3m.map_locator(p, "Definition 2.4 ([Sch19, Theorem 9.9])", log)
    assert [d["start"] for _, d in got] == [dfn] and log == []  # the attribution is struck
    assert [d["start"] for _, d in s3m.map_locator(p, "Remark 2.5", [])] == [t.index("2.5 Remark")]
    assert [(k, d["start"]) for k, d in s3m.map_locator(p, "§3", [])] == [("section", t.index("3 Extra"))]
    assert [(k, d["start"]) for k, d in s3m.map_locator(p, "§3.1", [])] == [("section", t.index("3.1 Sub"))]
    log = []
    assert s3m.map_locator(p, "Theorem 7.7 and Lemma 2.3", log)[0][1]["start"] == lem
    assert log == [{"event": "locator-unmapped", "ref": ["theorem", "7.7"], "source": "locator"}]


def test_g3_s2_inside_theorem_union_merges_no_repeat_with_proof_and_cf():
    p, r, seg = _g3("purr three", "Thm. 2.1")
    assert seg("s2") == THM.split("\n", 1)[1]  # S2 lies inside the theorem
    assert r["s3_stratum"] == "s3-env" and r["stratum"] == "ladder"
    assert seg("s3") == THM + SEP + "First step here." + SEP + LEM
    assert len(r["s3"]) == 3 and _nested(r)


def test_g3_s3_keeps_the_quote_when_locator_points_elsewhere():
    p, r, seg = _g3("We study cats", "Theorem 2.1")
    # S2 (G2 rule) runs to the next heading's start, so it keeps the block's trailing newline.
    assert seg("s3") == "We study cats. See the main result below.\n" + SEP + THM + SEP + "First step here." + SEP + LEM
    assert _nested(r)


def test_g3_unmapped_result_locator_logged_then_section_route():
    p, r, seg = _g3("Sub text one", "Theorem 7.7")
    assert {"event": "locator-unmapped", "ref": ["theorem", "7.7"], "source": "locator"} in r["log"]
    assert r["s3_stratum"] == "s3-section" and r["stratum"] == "ladder"
    assert seg("s3") == "3.1 Sub\nSub text one. Sub text two.\nOutside sub para."
    assert _nested(r)


def _quarter(extra):
    """Two sections; section 2 is exactly a quarter of the replay text (extra=0), or one character
    over (extra=1, the character lies in section 2). Found by growing section 1's filler."""
    for k in range(1, 4000):
        raw = ("<body>" + g3_sec("1", "A", g3_para("x" * k)) + g3_sec("2", "B", g3_para("Claim here."))
               + "</body>").encode()
        t = ts.replay(raw)[0]
        s = (len(t) - 1) - t.index("2 B")  # section 2 ends before the final newline
        if 4 * s == len(t):
            break
    else:
        raise AssertionError("no exact-quarter fixture")
    if extra:
        raw = raw.replace(b"Claim here.", b"Claim hereX.")
        t = ts.replay(raw)[0]
        assert 4 * ((len(t) - 1) - t.index("2 B")) == len(t) + 3
    return raw


def test_g3_section_exactly_25pct_is_s3_section_one_over_is_oversize_to_s4():
    _, r, seg = _g3("Claim here", "", _quarter(0))
    assert r["s3_stratum"] == "s3-section" and r["stratum"] == "ladder"
    assert seg("s3") == "2 B\nClaim here." and _nested(r)
    p, r, _ = _g3("Claim hereX", "§2", _quarter(1))
    assert r["s3_stratum"] == "s3-oversize" and r["stratum"] == "s3-oversize"
    assert r["s3"] == [[0, len(p.text)]] == r["s4"] and {"event": "s3-oversize"} in r["log"]
    assert _nested(r)


def test_g3_no_section_is_s3_none_counted_at_s4_apart_from_s4_direct():
    raw = ("<body>" + g3_para("Lonely text here. More lonely text.") + "</body>").encode()
    p, r, _ = _g3("Lonely text", "Theorem 1", raw)
    assert r["s3_stratum"] == "s3-none" and r["stratum"] == "s3-none"
    assert r["s3"] == [[0, len(p.text)]] and {"event": "s3-none"} in r["log"] and _nested(r)
    p2, d, _ = _g3("nowhere at all", "", raw)
    assert d["stratum"] == "s4-direct" and d["s3"] is None
    assert lad.stratum_counts([r, d]) == {("s3-none", "ok"): 1, ("s4-direct", "fail"): 1}


def test_g3_real_papers_locator_map_and_nesting_counts_only():
    """Counts only: per paper, environments / labelled / self-mapping uniquely, proofs, numbered
    sections; then synthetic claims (the first sentence of up to 30 labelled environments, with
    the environment's own label as locator, and of up to 30 paragraph units, no locator), their
    strata, and the S1-in-S2-in-S3-in-S4 nesting, which must hold for every claim on the ladder."""
    tot = 0
    for pdir, ent in ts.manifest_entries(_data_dir()):
        p = lad.Paper(ts.load_paper(pdir, ent), _norm())
        st = s3m.structure(p)
        lab = [e for e in st["envs"] if e["keys"]]
        selfmap = sum(1 for e in lab if any(s3m.map_ref(p, k) == ("env", e) for k in e["keys"]))
        claims = []
        for e in lab[:30]:
            s = next(((a, b) for a, b in p.sents if e["start"] <= a and b <= e["end"]), None)
            if s:
                k, n = sorted(e["keys"])[0]
                claims.append((p.text[s[0]:s[1]], f"{k} {n}"))
        for u in p.paras[::max(1, len(p.paras) // 30)][:30]:
            s = next(((a, b) for a, b in p.sents if u["start"] <= a and b <= u["end"]), None)
            if s:
                claims.append((p.text[s[0]:s[1]], ""))
        recs = [s3m.s3_build(p, lad.ladder_s1_s2(p, {"id": str(i), "quote": q, "part_span": None}), loc)
                for i, (q, loc) in enumerate(claims)]
        bad = sum(1 for r in recs if r["s3"] is not None and not _nested(r))
        s3c = {}
        for r in recs:
            s3c[r["s3_stratum"] or r["stratum"]] = s3c.get(r["s3_stratum"] or r["stratum"], 0) + 1
        unm = sum(1 for r in recs for ev in r["log"] if ev.get("event") == "locator-unmapped")
        print(ent["arxiv"], f"envs={len(st['envs'])} labelled={len(lab)} selfmap={selfmap}",
              f"proofs={len(st['proofs'])} secs={len(st['secs'])}",
              f"numbered_secs={sum(1 for s in st['secs'] if s['num'])} claims={len(recs)}",
              f"strata={dict(sorted(s3c.items()))} unmapped_logged={unm} nesting_violations={bad}")
        assert bad == 0
        tot += 1
    assert tot == 10


def test_closeout_2007_10914_uncovered_chars_by_enclosing_class_counts_only():
    """Counts only (cartan seq 1392; logged, never asserted): 2007.10914's non-whitespace,
    non-heading characters inside NO unit, split by the innermost enclosing element's first
    class (its tag if it has none), to check the display-equation attribution."""
    hit = 0
    for pdir, ent in ts.manifest_entries(_data_dir()):
        if ent["arxiv"] != "2007.10914":
            continue
        bm = ts.load_paper(pdir, ent)
        text = bm["text"]
        cov = bytearray(len(text))
        for s, e in [(u["start"], u["end"]) for u in ts.paragraphs(bm)] + ts.headings(bm):
            cov[s:e] = b"\x01" * (e - s)
        inner = [None] * len(text)
        for e in sorted((e for e in bm["elems"] if e["end"] > e["start"]),
                        key=lambda e: -(e["end"] - e["start"])):
            name = e["cls"][0] if e["cls"] else e["tag"]
            for i in range(e["start"], e["end"]):
                if not cov[i]:
                    inner[i] = name
        by = {}
        for i, ch in enumerate(text):
            if not cov[i] and not ch.isspace():
                by[inner[i] or "<none>"] = by.get(inner[i] or "<none>", 0) + 1
        print(ent["arxiv"], f"uncovered={sum(by.values())}",
              sorted(by.items(), key=lambda kv: -kv[1])[:12])
        hit += 1
    assert hit == 1


# ---- L2c G4: S4 fit, citation markers, determinism (packet #23) ----
mk = _load("L2_MARKERS", "r1.2a_markers.py", "r1_2a_markers")


def g4_est(chars, n_claims, reserve=1000):
    """Hand oracle from the rulings (not the module): 12,028 + ceil(0.454 x chars) + 1,000 per claim."""
    return 12028 + -(-454 * chars // 1000) + reserve * n_claims


def g4_min_fit_w(est):
    """Smallest integer W with est <= 0.9 x W."""
    return -(-10 * est // 9)


def test_g4_s4_whole_at_boundary_grader_not_extractor_reserve_per_claim():
    p, r, _ = _g3("Sub text one.", "")
    n = len(p.text)
    est = g4_est(n, 2)
    w = g4_min_fit_w(est)
    assert 10 * est <= 9 * w and 10 * est > 9 * (w - 1)  # the boundary is exact
    # extractor's estimate (30,000 fixed reserve) would NOT fit at w: the two straddle 0.9 x W
    assert 10 * g4_est(n, 0, 0) + 10 * 30000 > 9 * w
    recs = [dict(r, log=list(r["log"])), dict(r, log=list(r["log"]))]
    s3m.s4_assign(p, recs, w)
    assert [x["s4_mode"] for x in recs] == ["s4-whole"] * 2 and recs[0]["s4"] == [[0, n]]
    recs = [dict(r, log=list(r["log"])), dict(r, log=list(r["log"]))]
    s3m.s4_assign(p, recs, w - 1, parts=[[0, n]], kept_parts=[0, 0])  # one over: 2,000 reserve counts
    assert [x["s4_mode"] for x in recs] == ["s4-part"] * 2


def test_g4_s4_part_seam_claim_takes_kept_copy_part_not_first_nor_quote_offset():
    p, r, _ = _g3("Sub text one.", "")
    n, sub = len(p.text), p.text.index("Sub text one.")
    assert r["s3_stratum"] == "s3-section" and sub - 20 > 30
    parts = [[0, sub - 50], [sub - 100, sub + 40], [sub - 20, n]]  # quote in the seam of parts 1, 2
    s3m.s4_assign(p, [r], 1000, parts=parts, fixed=[[0, 30]], kept_parts=[2])
    assert r["s4_mode"] == "s4-part" and r["s4_part"] == 2
    assert r["s4"] == [[0, 30], [sub - 20, n]] and _nested(r)
    assert {"event": "s4-part", "part": 2} in r["log"]


def test_g4_s4_part_rule_strata_kept_s3_none_equals_s4_counted_apart():
    raw = ("<body>" + g3_para("Lonely text here. More lonely text.")
           + g3_para("Far one here. Far two here. Far three here. Far four here.") + "</body>").encode()
    p, r, _ = _g3("Lonely text", "Theorem 1", raw)
    _, d, _ = _g3("nowhere at all", "", raw)
    n, f4 = len(p.text), p.text.index("Far four")
    e2 = r["s2"][0][1]
    assert r["s2"][0][0] == 0 and len(r["s2"]) == 1 and e2 < f4  # S2 is an input here, shape checked
    s3m.s4_assign(p, [r, d], 1, parts=[[0, 10], [f4, n]], kept_parts=[1, 0])
    assert r["s4"] == [[0, e2], [f4, n]] and r["s3"] == r["s4"] and _nested(r)
    assert d["s4"] == [[0, 10]] and d["s3"] is None
    assert (r["stratum"], d["stratum"], d["reason"]) == ("s3-none", "s4-direct", "unplaced")
    assert lad.stratum_counts([r, d], by_reason=True) == {
        ("s3-none", "ok", None): 1, ("s4-direct", "fail", "unplaced"): 1}
    with pytest.raises(ValueError):
        s3m.s4_assign(p, [r], 1)


MKT = ("Cats purr due to [Smi99]. Dogs bark, see [14]. Mice run by induction. Birds fly, see Section 3. "
       "Fish swim following Smith and Jones (1999). Owls hoot cf. Theorem 2 of [Smi99, Thm. 2]. "
       "Bees hum by Lemma 2.3. Ants march [Ant01, Thm. 4]. Rats see Theorem 2.1 here. "
       "Math $[0,1]$ is not one. A gap [...] then [7] cites.")
MK = ("<body>" + g3_sec("1", "Intro", g3_para(MKT)) + "</body>").encode()
MK_ALL = [("due to [Smi99]", "external"), ("see [14]", "external"), ("see Section 3", "internal"),
          ("following Smith and Jones (1999)", "external"),
          ("cf. Theorem 2 of [Smi99, Thm. 2]", "external"), ("by Lemma 2.3", "internal"),
          ("[Ant01, Thm. 4]", "external"), ("see Theorem 2.1", "internal"), ("[7]", "external")]


def _mk():
    t = ts.replay(MK)[0]
    return _paper(MK, t)


def test_g4_markers_kinds_whole_text_no_induction_no_separator_no_math():
    p = _mk()
    n = len(p.text)
    got = mk.scan(p, [[0, n]])
    assert [(m["text"], m["kind"]) for m in got] == MK_ALL
    assert all(m["seg"] == 0 and p.text[m["offset"]:m["offset"] + len(m["text"])] == m["text"] for m in got)
    assert not any(m["text"] in ("[...]", SEP.strip()) or "[...]" in m["text"] for m in got)


def test_g4_markers_window_edges_either_side():
    p = _mk()
    t = p.text
    a = t.index("see [14]")
    b = a + len("see [14]")
    assert [m["text"] for m in mk.scan(p, [[a, b]])] == ["see [14]"]
    assert mk.scan(p, [[a, b - 1]]) == []
    assert [m["text"] for m in mk.scan(p, [[a + 1, b]])] == ["[14]"]  # the phrase is cut, the bracket is whole
    c = t.index("see Theorem 2.1")
    assert mk.scan(p, [[c, c + len("see Theorem 2")]]) == []  # cut from "2.1": not listed
    assert [m["text"] for m in mk.scan(p, [[c, c + len("see Theorem 2.1")]])] == ["see Theorem 2.1"]


def test_g4_markers_per_segment_offsets_with_a_literal_ellipsis_in_the_paper():
    p = _mk()
    t = p.text
    g, s = t.index("A gap [...]"), t.index("then [7]")
    seg1, seg2 = [t.index("Dogs bark"), t.index("Mice run")], [g, len(t.rstrip())]
    got = mk.scan(p, [seg1, seg2])
    assert got == [{"text": "see [14]", "kind": "external", "seg": 0, "offset": len("Dogs bark, ")},
                   {"text": "[7]", "kind": "external", "seg": 1, "offset": s + len("then ") - g}]


def test_g4_markers_s1_window_and_theorem_header_citation_s3_and_s1_only_with_header():
    p = _mk()
    r = lad.ladder_s1_s2(p, {"id": "c", "quote": "Dogs bark", "part_span": None})
    s1 = [m["text"] for m in mk.step_markers(p, r)["s1"]]
    assert s1 == ["see [14]"]  # the next sentence's "by induction" / "see Section 3" are outside S1
    p, r, _ = _g3("A cat is a feline.", "Definition 2.4")
    ms = mk.step_markers(p, r)
    cite = "[Sch19, Theorem 9.9]"
    assert cite not in [m["text"] for m in ms["s1"]]
    hit = [m for m in ms["s3"] if m["text"] == cite]
    assert len(hit) == 1 and hit[0]["kind"] == "external"
    s0 = r["s3"][hit[0]["seg"]][0]
    assert p.text.index(cite) == s0 + hit[0]["offset"]
    hq = p.text[p.text.index("Definition 2.4"):p.text.index("A cat is a feline.") + len("A cat is a feline.")]
    p2, r2, _ = _g3(hq, "Definition 2.4")
    assert cite in [m["text"] for m in mk.step_markers(p2, r2)["s1"]]


def test_g4_determinism_byte_identical_twice_sha_recorded_fixture():
    def run():
        p, r, _ = _g3("Sub text one.", "")
        _, d, _ = _g3("nowhere at all", "")
        s3m.s4_assign(p, [r, d], 10 ** 6)
        return mk.output_bytes(p, [r, d])
    a, b = run(), run()
    assert a == b
    print("g4 fixture output sha256", hashlib.sha256(a).hexdigest())


G4_W = 10 ** 6  # a test parameter (the packet's "W about 1M"), never the grader's real window


def _g4_paper_run(pdir, ent, w, split):
    """One fresh pipeline pass over one paper: synthetic claims (first sentence of up to 8
    labelled environments, own label as locator; of up to 8 paragraph units, no locator; one
    unplaced quote), S1-S3, S4 at W=w; split=True forces s4-part with two halves overlapping by
    1,000 chars, every claim kept in part 0 (synthetic). Returns (bytes, recs)."""
    p = lad.Paper(ts.load_paper(pdir, ent), _norm())
    st = s3m.structure(p)
    claims = []
    for e in [e for e in st["envs"] if e["keys"]][:8]:
        s = next(((a, b) for a, b in p.sents if e["start"] <= a and b <= e["end"]), None)
        if s:
            k, n = sorted(e["keys"])[0]
            claims.append((p.text[s[0]:s[1]], f"{k} {n}"))
    for u in p.paras[::max(1, len(p.paras) // 8)][:8]:
        s = next(((a, b) for a, b in p.sents if u["start"] <= a and b <= u["end"]), None)
        if s:
            claims.append((p.text[s[0]:s[1]], ""))
    claims.append(("zz no such quote zz", ""))
    recs = [s3m.s3_build(p, lad.ladder_s1_s2(p, {"id": str(i), "quote": q, "part_span": None}), loc)
            for i, (q, loc) in enumerate(claims)]
    n = len(p.text)
    if split:
        h = n // 2
        s3m.s4_assign(p, recs, w, parts=[[0, h + 500], [h - 500, n]], fixed=[[0, min(n, 2000)]],
                      kept_parts=[0] * len(recs))
    else:
        s3m.s4_assign(p, recs, w)
    return mk.output_bytes(p, recs), recs


def test_g4_real_papers_fit_determinism_and_s4_counts_only():
    """Counts and shas only: at W=1M every paper's grader call fits (s4-whole); two fresh runs
    give byte-identical output (sha recorded), also in forced s4-part mode (W=1), where S1 in S2
    in S3 in S4 must hold; every claim at S4 by rule keeps its stratum, counted apart."""
    tot, allsha = 0, hashlib.sha256()
    for pdir, ent in ts.manifest_entries(_data_dir()):
        a, recs = _g4_paper_run(pdir, ent, G4_W, False)
        b, _ = _g4_paper_run(pdir, ent, G4_W, False)
        assert a == b and all(r["s4_mode"] == "s4-whole" for r in recs)
        c, prec = _g4_paper_run(pdir, ent, 1, True)
        d, _ = _g4_paper_run(pdir, ent, 1, True)
        assert c == d and all(r["s4_mode"] == "s4-part" for r in prec)
        bad = sum(1 for r in prec if r["s3"] is not None and not _nested(r))
        assert bad == 0
        assert [r["stratum"] for r in recs] == [r["stratum"] for r in prec]
        allsha.update(a + c)
        print(ent["arxiv"], f"claims={len(recs)}", f"strata={dict(sorted(lad.stratum_counts(recs, by_reason=True).items(), key=str))}",
              f"whole_sha={hashlib.sha256(a).hexdigest()[:16]} part_sha={hashlib.sha256(c).hexdigest()[:16]}")
        tot += 1
    print("g4 real-paper output sha256 (all, whole+part)", allsha.hexdigest())
    assert tot == 10


# ---- L2c D1: cartan's G3 findings (G3-a continuations/plurals, G3-b noise, G3-c sections) ----
D1MAIN = (g3_env("lemma", "Lemma 2.1", g3_para("Lemma one holds."))
          + g3_env("lemma", "Lemma 2.2", g3_para("Lemma two holds."))
          + g3_env("remark", "Remark 2.3", g3_para("A remark here."))
          + g3_env("lemma", "Lemma 2.4", g3_para("Lemma four holds."))
          + g3_env("theorem", "Theorem 2.5", g3_para("Big cats purr loudly (see §3 and Lemma 2.1).")))
D1 = ("<body>" + g3_sec("1", "Intro", g3_para("We study cats.")) + g3_sec("2", "Main", D1MAIN)
      + g3_sec("3", "Extra", g3_para("Extra text here."))
      + g3_sec("4", "Filler", g3_para(" ".join(["Filler words go here."] * 40))) + "</body>").encode()


def _d1():
    p = _paper(D1, ts.replay(D1)[0])
    at = {n: p.text.index(n) for n in ("Lemma 2.1", "Lemma 2.2", "Remark 2.3", "Lemma 2.4", "Theorem 2.5",
                                       "1 Intro", "3 Extra")}
    def go(loc):
        log = []
        return [(k, d["start"]) for k, d in s3m.map_locator(p, loc, log)], log
    return p, at, go


def test_d1_g3a_plurals_continuations_and_ranges():
    p, at, go = _d1()
    E = lambda *ns: [("env", at[n]) for n in ns]
    for loc in ("Lemmas 2.1 and 2.4", "Lemma 2.1, 2.4", "Lemma 2.1 & 2.4", "lemmas 2.1, and 2.4"):
        assert go(loc) == (E("Lemma 2.1", "Lemma 2.4"), []), loc
    assert go("Thms. 2.5") == (E("Theorem 2.5"), [])
    # the bare number inherits the previous kind: unmapped as a theorem, never as "and"
    assert go("Theorem 2.5 and 2.6") == (E("Theorem 2.5"), [
        {"event": "locator-unmapped", "ref": ["theorem", "2.6"], "source": "locator"}])
    # a dash range expands over its own kind only when both ends map
    for loc in ("Lemmas 2.1-2.4", "Lemmas 2.1–2.4", "Lemma 2.1 – 2.4"):
        assert go(loc) == (E("Lemma 2.1", "Lemma 2.2", "Lemma 2.4"), []), loc
    assert go("Lemmas 2.1-2.9") == (E("Lemma 2.1"), [
        {"event": "locator-unmapped", "ref": ["lemma", "2.9"], "source": "locator"}])
    assert go("Sections 1 and 3") == ([("section", at["1 Intro"]), ("section", at["3 Extra"])], [])


def test_d1_g3b_closed_vocabulary_other_words_are_noise_not_unmapped():
    p, at, go = _d1()
    got, log = go("proved in 2007 (Eq. 3, Fig. 2) of 10 cases; Theorem 2.5")
    assert got == [("env", at["Theorem 2.5"])]
    assert log == [{"event": "locator-noise", "ref": [w, n], "source": "locator"}
                   for w, n in (("in", "2007"), ("Eq", "3"), ("Fig", "2"), ("of", "10"))]
    assert s3m.parse_refs("Eq. 3 and Remark 2.3") == [("remark", "2.3")]


def test_d1_g3c_mapped_section_logged_in_s3_build_and_cf():
    p, at, go = _d1()
    env = next(e for e in s3m.structure(p)["envs"] if e["start"] == at["Theorem 2.5"])
    log = []
    assert [t["start"] for t in s3m.cf_targets(p, env, log)] == [at["Lemma 2.1"]]
    assert log == [{"event": "locator-section-ignored"}]  # "see §3" in the theorem body
    p, r, seg = _g3("Big cats purr loudly", "Theorem 2.5 and §3", D1)
    assert r["s3_stratum"] == "s3-env"
    assert r["log"].count({"event": "locator-section-ignored"}) == 2  # the locator's §3 + the cf §3
    p, r, seg = _g3("We study cats", "§3", D1)
    assert r["log"].count({"event": "locator-section-ignored"}) == 1 and _nested(r)
