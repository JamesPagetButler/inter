"""Tests for round 1.2a line L2 (packet #17): r1.2a_textstruct.py, r1.2a_ladder.py, r1.2a_markers.py.

Run only under boxrun, with --import-mode=importlib. Module paths may be overridden by the
mutation script (L2_TEXTSTRUCT, L2_LADDER, L2_MARKERS). The real-paper KAT reads the snapshot
data directory from the environment variable CONTEXTUS_R12A_DATA (never written into a file)
and prints/asserts counts and shas only. Expected values are hand-derived, never taken from the
module under test; the replay is also checked against gate 0's own extract_text (git show).
"""
import hashlib
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent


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


def _gate0_extract_text():
    ref = f"{ts.REPLAY_SOURCE['branch']}:{ts.REPLAY_SOURCE['path']}"
    src = subprocess.run(["git", "-C", str(REPO), "show", ref], check=True,
                         capture_output=True).stdout
    assert hashlib.sha256(src).hexdigest() == ts.REPLAY_SOURCE["sha256"]
    ns = {"__name__": "gate0_snapshot_fetch"}
    exec(compile(src, "gate0_snapshot_fetch", "exec"), ns)
    return ns["extract_text"]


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
