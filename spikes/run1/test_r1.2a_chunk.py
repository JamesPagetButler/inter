"""Tests for the round 1.2a chunker (packet #42; pre-reg r51 item 3): r1.2a_chunk.py on SYNTHETIC
LaTeXML-style HTML built here (the pinned real papers are never used). Oracles (offsets, shas, the
estimate formula, expected cuts) are computed here from the fixture text, never taken from the
module. Run ONLY under boxrun, with --import-mode=importlib; L3_REPO names the git repo holding the
pinned normalise (default: this checkout)."""
import hashlib
import importlib.util
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CK = _load("r1.2a_chunk.py", "r1_2a_chunk_t")
TS = CK.TS
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
W = 1_000_000
WSRC = "test: synthetic W"


def est(chars):  # the pre-reg's 12,028 + 0.454 x chars, written here, not taken from the module
    return 12028 + (454 * chars + 999) // 1000


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def para(tag, chars):
    out, t = [], 0
    while len(" ".join(out)) < chars:
        out.append(f"This is sentence {t} of {tag}.")
        t += 1
    return " ".join(out)


def html(sections, abstract="We study zorbic lattices and their flurb index."):
    h = ['<html><body><article class="ltx_document">',
         '<h1 class="ltx_title ltx_title_document">A Synthetic Paper</h1>',
         '<div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>'
         f'<p class="ltx_p">{abstract}</p></div>']
    P = lambda x: f'<div class="ltx_para"><p class="ltx_p">{x}</p></div>'
    for title, blocks in sections:
        h.append(f'<section class="ltx_section"><h2 class="ltx_title ltx_title_section">{title}</h2>')
        for b in blocks:
            if b[0] == "p":
                h.append(P(b[1]))
            elif b[0] == "thm":
                _, kind, label, ps = b
                h.append(f'<div class="ltx_theorem ltx_theorem_{kind}"><h6 class="ltx_title ltx_runin '
                         f'ltx_title_theorem">{label}</h6>' + "".join(P(x) for x in ps) + "</div>")
        h.append("</section>")
    h.append("</article></body></html>")
    return "".join(h).encode("utf-8")


def bm_of(sections):
    text, elems = TS.replay(html(sections))
    return {"text": text, "elems": elems}


def span(text, s):
    assert text.count(s) == 1
    a = text.index(s)
    return [a, a + len(s)]


def within_S(res, S):
    for c in res["calls"]:
        assert est(len(c)) <= S, "C16 property: a part's call text (fixed context + part) exceeds S"


def covers(res, text):
    ps = res["log"]["parts"]
    assert ps[0]["start"] == 0 and ps[-1]["end"] == len(text), \
        "C12 property: the parts do not run from 0 to the end of the text (truncated)"
    rebuilt = text[ps[0]["start"]:ps[0]["end"]]
    for a, b in zip(ps, ps[1:]):
        assert b["start"] <= a["end"]
        rebuilt += text[a["end"]:b["end"]]
    assert rebuilt == text, "C12 property: the parts do not rebuild the text exactly"


def fx_a():
    ps = {t: para(t, 1000) for t in ("a1", "a2", "b1", "b2", "c1", "c2", "c3")}
    bm = bm_of([("1 Introduction", [("p", ps["a1"]), ("p", ps["a2"])]),
                ("2 Methods", [("p", ps["b1"]), ("p", ps["b2"])]),
                ("3 Results", [("p", ps["c1"]), ("p", ps["c2"]), ("p", ps["c3"])])])
    t = bm["text"]
    h3 = t.index("3 Results")
    return bm, {"h3": h3, "b2": span(t, ps["b2"]), "S": est(h3 + 600)}


def fx_b():
    ps = [para(f"x{j}", 1000) for j in range(1, 9)]
    bm = bm_of([("1 Introduction", [("p", x) for x in ps])])
    return bm, [span(bm["text"], x) for x in ps]


def fx_d():
    d0a, d0b, d1, t1, t2, d2 = (para(t, c) for t, c in (("d0a", 600), ("d0b", 600), ("d1", 400),
                                                       ("t1", 600), ("t2", 600), ("d2", 300)))
    bm = bm_of([("1 Introduction", [("p", d0a), ("p", d0b), ("p", d1),
                                    ("thm", "theorem", "Theorem 1.", [t1, t2]), ("p", d2)])])
    t = bm["text"]
    return bm, {"th": t.index("Theorem 1."), "t2": span(t, t2), "d1": span(t, d1)}


def fx_e(stmt_chars, g_chars):
    s = {k: para(k, stmt_chars) for k in ("s1", "s2", "s3")}
    bm = bm_of([("1 Introduction", [("p", para("f1", 800)),
                                    ("thm", "theorem", "Theorem 1.", [s["s1"]]),
                                    ("thm", "lemma", "Lemma 2.", [s["s2"]]),
                                    ("thm", "definition", "Definition 3.", [s["s3"]])]),
                ("2 Main", [("p", para("g1", g_chars)), ("thm", "corollary", "Corollary 4.", [para("s4", 300)]),
                            ("p", para("g2", g_chars))])])
    return bm, s, bm["text"].index("2 Main")


def index_part(call):
    return call.split("[Statement index of earlier parts]\n", 1)[1].split("\n[Part text]\n", 1)[0]


# ---- (1) one part whole / S an argument ----
def test_g1_short_paper_is_one_part_whole():
    bm = bm_of([("1 Introduction", [("p", para("w1", 300)), ("p", para("w2", 300))])])
    res = CK.plan(bm, W, WSRC)
    assert res["log"]["k"] == 1 and res["calls"] == [bm["text"]] and res["log"]["chunked"] is False, \
        "C1 property: a paper whose estimate is at most S was chunked or wrapped"
    assert res["log"]["cuts"] == [] and res["log"]["parts"][0]["cut_rule"] == "whole"


def test_g1_S_is_an_argument_longer_paper_k_at_least_2():
    bm, f = fx_a()
    assert est(len(bm["text"])) > f["S"]
    small = CK.plan(bm, W, WSRC, S=f["S"])
    assert small["log"]["S"] == f["S"] and small["log"]["k"] == 2, "C13 property: S was not taken from the argument"
    assert CK.plan(bm, W, WSRC)["log"]["k"] == 1  # the default S = 80,000 holds this paper whole
    assert CK.S_DEFAULT == 80000


# ---- (2) cuts ----
def test_g2_cut_at_last_section_heading_that_fits():
    bm, f = fx_a()
    res = CK.plan(bm, W, WSRC, S=f["S"])
    assert res["log"]["cuts"] == [{"at": f["h3"], "rule": "section-heading"}], \
        "C2 property: not cut at the last section heading that fits"
    within_S(res, f["S"])
    covers(res, bm["text"])


def test_g2_paragraph_cut_only_inside_a_section_larger_than_the_budget():
    bm, xs = fx_b()
    S = est(xs[3][0] + 500)
    res = CK.plan(bm, W, WSRC, S=S)
    cuts = res["log"]["cuts"]
    assert cuts[0] == {"at": xs[3][0], "rule": "paragraph"}, \
        "C15 property: a section larger than the part budget was cut at its heading, not at a paragraph"
    assert len(cuts) >= 2 and {c["rule"] for c in cuts} == {"paragraph"}
    within_S(res, S)
    covers(res, bm["text"])


def test_g2_fixed_context_counts_in_the_estimate():
    bm, xs = fx_b()
    S = est(xs[3][0] + 100)  # x4 would fit only if the ~250-char fixed context were not counted
    res = CK.plan(bm, W, WSRC, S=S)
    assert res["log"]["cuts"][0]["at"] == xs[2][0], \
        "C16 property: the fixed context (prefix, abstract, map, index) was not counted against S"
    within_S(res, S)


def test_g2_never_cut_inside_an_environment():
    bm, f = fx_d()
    S = est(f["t2"][0] + 553)  # the budget ends inside the theorem's second paragraph
    res = CK.plan(bm, W, WSRC, S=S)
    assert res["log"]["cuts"][0] == {"at": f["th"], "rule": "paragraph"}, \
        "C3 property: a cut fell inside an environment"
    env = (f["th"], f["t2"][1])
    for c in res["log"]["cuts"]:
        assert not env[0] < c["at"] < env[1], "C3 property: a cut fell inside an environment"
    within_S(res, S)
    covers(res, bm["text"])


def test_g2_environment_larger_than_budget_refused_over_window_never_cut():
    e1, e2 = para("e1", 600), para("e2", 600)
    bm = bm_of([("1 Introduction", [("p", e1), ("p", e2),
                                    ("thm", "lemma", "Lemma 2.", [para(f"l{j}", 600) for j in range(5)])])])
    S = est(span(bm["text"], e2)[1] + 600)
    try:
        CK.plan(bm, W, WSRC, S=S)
    except CK.ChunkRefusal as e:
        assert e.over_window and "over-window" in str(e) and "environment" in str(e)
    else:
        pytest.fail("C14 property: an environment larger than the part budget was cut, not refused")


# ---- (3) overlap ----
def test_g3_each_seam_repeats_exactly_one_paragraph():
    bm, f = fx_a()
    t = bm["text"]
    p1, p2 = CK.plan(bm, W, WSRC, S=f["S"])["log"]["parts"]
    assert p2["start"] == f["b2"][0], "C4 property: the next part does not start at the overlap paragraph"
    assert p2["overlap_in"] == f["b2"], "C5 property: the overlap is not exactly the last paragraph before the cut"
    assert t[p2["start"]:p1["end"]].strip() == t[f["b2"][0]:f["b2"][1]]
    bm, xs = fx_b()
    paras = {tuple(x) for x in xs}
    ps = CK.plan(bm, W, WSRC, S=est(xs[3][0] + 500))["log"]["parts"]
    for a, b in zip(ps, ps[1:]):
        assert tuple(b["overlap_in"]) in paras and b["start"] == b["overlap_in"][0], \
            "C5 property: a seam does not repeat exactly one paragraph"
        assert b["overlap_in"][1] <= a["end"] and not any(b["start"] < x[0] < a["end"] for x in xs), \
            "C5 property: a seam repeats more than one paragraph"


# ---- (4) fixed context and statement index ----
def test_g4_statement_index_of_earlier_parts_cut_to_first_sentence_over_10pct():
    bm, s, h2 = fx_e(1200, 800)
    S = est(h2 + 600)
    try:
        res = CK.plan(bm, W, WSRC, S=S)
    except CK.ChunkRefusal as e:
        pytest.fail("C6 property: the planner refused (" + str(e) + ") because the statement index "
                    "was not cut to label + first sentence")
    assert res["log"]["k"] == 2 and res["log"]["cuts"] == [{"at": h2, "rule": "section-heading"}]
    assert not any(p.get("f2") for p in res["log"]["parts"]), "F2 must not rescue a step the registered C6 rule plans (C6 off would hide behind it)"
    c1, c2 = res["calls"]
    assert index_part(c1) == "(none)", "C7 property: part 1's index holds statements of its own or later parts"
    ix = index_part(c2)
    want = ["Theorem 1. This is sentence 0 of s1.", "Lemma 2. This is sentence 0 of s2.",
            "Definition 3. This is sentence 0 of s3."]
    assert ix == "\n".join(want), "C6 property: the index over 10% of S was not cut to label + first sentence"
    assert "Corollary 4." not in ix, "C7 property: part 2's index holds its own statement"
    assert res["log"]["index_cut_parts"] == [2] and res["log"]["parts"][1]["index_cut"] is True
    for c in (c1, c2):
        assert "We study zorbic lattices" in c and "\n2 Main\n" in c.split("[Statement index")[0]
    within_S(res, S)


def test_g4_statement_index_full_when_under_10pct():
    bm, s, h2 = fx_e(100, 400)
    S = est(h2 + 1000)
    res = CK.plan(bm, W, WSRC, S=S)
    assert res["log"]["k"] == 2
    ix = index_part(res["calls"][1])
    assert ix.splitlines()[0] == "Theorem 1. " + s["s1"] and res["log"]["index_cut_parts"] == []
    within_S(res, S)


# ---- (5) call text ----
def test_g5_prefix_line_fixed_context_then_part():
    bm, f = fx_a()
    t = bm["text"]
    res = CK.plan(bm, W, WSRC, S=f["S"])
    for i, (p, c) in enumerate(zip(res["log"]["parts"], res["calls"]), 1):
        assert c.split("\n", 1)[0] == f"[Part {i} of 2 of the paper's text. Extract claims only from this part.]", \
            "C8 property: the prefix line is not the pinned one"
        assert c.endswith("\n[Part text]\n" + t[p["start"]:p["end"]])
        assert p["call_sha256"] == sha(c)


# ---- (6) the log ----
def test_g6_log_offsets_shas_rules_two_runs_byte_identical():
    bm, f = fx_a()
    t = bm["text"]
    r1, r2 = (CK.plan(bm, W, WSRC, S=f["S"]) for _ in range(2))
    assert r1["log_bytes"] == r2["log_bytes"], "C10 property: two runs are not byte-identical"
    assert r1["log_sha256"] == hashlib.sha256(r1["log_bytes"]).hexdigest()
    lg = r1["log"]
    assert (lg["chunked"], lg["k"], lg["S"], lg["W"], lg["W_source"]) == (True, 2, f["S"], W, WSRC)
    assert lg["cuts"] == [{"at": f["h3"], "rule": "section-heading"}], "C9 property: a cut's rule is not logged"
    assert lg["overlaps"] == [f["b2"]]
    for p in lg["parts"]:
        assert p["sha256"] == sha(t[p["start"]:p["end"]])
    print(f"CHUNK DETERMINISM log_sha256={r1['log_sha256']}")


# ---- (9) never truncate; over-window ----
def test_g9_over_window_refused_with_no_output():
    bm, f = fx_a()
    for S in (f["S"], CK.S_DEFAULT):  # chunked, and whole
        try:
            res = CK.plan(bm, 40000, WSRC, S=S)
        except CK.ChunkRefusal as e:
            assert e.over_window and "over-window" in str(e)
        else:
            pytest.fail(f"C11 property: a call over 0.9 x W was not refused (k={res['log']['k']})")


def test_g9_never_truncates():
    bm, f = fx_a()
    covers(CK.plan(bm, W, WSRC, S=f["S"]), bm["text"])
    bm, xs = fx_b()
    covers(CK.plan(bm, W, WSRC, S=est(xs[3][0] + 500)), bm["text"])
    bm, g = fx_d()
    covers(CK.plan(bm, W, WSRC, S=est(g["t2"][0] + 553)), bm["text"])


# ---- (7, 8) merge and dedup ----
NORM = CK.load_normalise(REPO)
P_A = "Let $x$ be “given”. Foo implies Bar in the first part. Repeated phrase here. Theorem 5 is cited later. "
P_OV = "Zed depends on Qux in the overlap. Moo equals Nil here. Kip bounds Lop too. "
P_B = "Baz is a Quux in the second part. Repeated phrase here. Echo echo once. Echo echo once. Theorem 5 holds for all x. "
MT = P_A + "\n" + P_OV + "\n" + P_B + "\n"
OA = len(P_A) + 1
OB = OA + len(P_OV)
MPARTS = [{"start": 0, "end": OB + 1, "overlap_in": None}, {"start": OA, "end": len(MT), "overlap_in": [OA, OB]}]


def cl(n, subject, rel, obj, loc, quote):
    return {"n": n, "subject": subject, "relation_type": rel, "object": obj, "locator": loc, "quote": quote}


ONE = [cl(1, "Foo", "implies", "Bar", "Sec. 1", "Foo implies Bar in the first part"),
       cl(2, "Zed", "depends-on", "Qux", "Sec. 2", "Zed depends on Qux"),
       cl(3, "Moo", "equals", "Nil", "Sec. 2", "Moo equals Nil here"),
       cl(4, "Rep", "states", "Phrase", "Sec. 1", "Repeated phrase here"),
       cl(5, "U", "states", "V", "Sec. 1", "This sentence is not in the paper"),
       cl(6, "Thm", "cites", "Five", "Theorem 5", "Theorem 5 is cited later"),
       cl(7, "Kip", "bounds", "Lop", "Sec. 2", "Kip bounds Lop")]
TWO = [cl(1, "Zed", "depends-on", "Qux", "Section 2", "Zed depends on Qux in the overlap"),
       cl(2, "Moo", "defines", "Nil", "Sec. 2", "Moo equals Nil"),
       cl(3, "Rep", "states", "Phrase", "Sec. 3", "Repeated phrase here"),
       cl(4, "E", "states", "E", "Sec. 3", "Echo echo once"),
       cl(5, "Foo", "implies", "Bar", "Sec. 1", "Baz is a Quux in the second part"),
       cl(6, "Foo", "implies", "Bar", "Sec. 3", "Baz is a Quux")]


def merged():
    res = CK.merge(MT, MPARTS, [ONE, TWO], NORM)
    return res, {(c["part"], c["orig_n"]): c for c in res["claims"]}


def test_g7_overlap_pair_kept_once_confirmation_logged_locator_not_keyed():
    res, k = merged()
    assert len(res["confirmations"]) == 1, "D2 property: the overlap match was keyed on the locator"
    assert (2, 1) not in k and (1, 2) in k, "D1 property: a cross-part pair inside the overlap was not kept once"
    c = res["confirmations"][0]
    assert c["first"] == [1, 2] and c["second"] == [2, 1]
    assert c["locators"] == ["Sec. 2", "Section 2"] and c["locator_equal"] is False


def test_g7_seam_disagreement_counted_both_kept():
    res, k = merged()
    assert res["counts"]["seam_disagreements"] == 1 and (1, 3) in k and (2, 2) in k, \
        "D3 property: a same-span different-relation_type pair was not counted with both copies kept"
    assert res["seam_disagreements"][0]["relation_types"] == ["equals", "defines"]


def test_g7_unplaceable_quote_kept_and_counted():
    res, k = merged()
    assert res["counts"]["unlocated"] == 1, "D4 property: an unplaceable quote was not counted"
    assert k[(1, 5)]["locate"] == "unlocated" and k[(1, 5)]["offset"] is None


def test_g7_repeated_quote_takes_in_part_occurrence_ambiguous_counted():
    res, k = merged()
    a = MT.index("Repeated phrase here")
    b = MT.rindex("Repeated phrase here")
    assert k[(1, 4)]["offset"] == [a, a + 20] and k[(2, 3)]["offset"] == [b, b + 20], \
        "D5 property: a repeated quote did not take the occurrence inside its own part"
    assert res["counts"]["ambiguous_offset"] == 1 and k[(2, 4)]["locate"] == "ambiguous", \
        "D6 property: a quote still ambiguous inside its part was not counted ambiguous-offset"


def test_g7_exact_duplicate_dropped_near_duplicate_kept():
    res, k = merged()
    assert (2, 5) not in k and res["counts"]["exact_duplicates_dropped"] == 1, \
        "D7 property: an exact duplicate (relation_type, subject, object, locator) was not dropped"
    assert (2, 6) in k and (2, 3) in k, "D8 property: a near-duplicate (different locator) was dropped"


def test_g7_pair_outside_overlap_kept_and_left_out_of_seam_recall():
    res, k = merged()
    assert (1, 4) in k and (2, 3) in k
    assert res["seam_recall"] == {"both": 2, "miss": 1, "n": 3}, \
        "D9 property: claims outside the overlap entered the seam match or seam recall"


def test_g7_claim_whose_locator_sits_in_part_2_is_kept():
    _, k = merged()
    assert (1, 6) in k, "D10 property: a part-1 claim whose locator sits in part 2 was dropped"


def test_g8_claim_found_by_one_part_is_a_seam_miss():
    res, _ = merged()
    assert res["counts"]["seam_miss"] == 1, "D11 property: a claim in the overlap found by one part was not counted a seam miss"


def test_g7_merged_in_order_and_renumbered():
    res, _ = merged()
    assert [c["n"] for c in res["claims"]] == list(range(1, 12)), "D12 property: the merged claims are not renumbered"
    assert [(c["part"], c["orig_n"]) for c in res["claims"]] == \
        [(1, n) for n in range(1, 8)] + [(2, 2), (2, 3), (2, 4), (2, 6)]


def test_g7_offsets_are_in_the_original_text():
    _, k = merged()
    a = MT.index("Foo implies Bar in the first part")
    assert k[(1, 1)]["offset"] == [a, a + len("Foo implies Bar in the first part")], \
        "D13 property: a quote offset is not in the ORIGINAL text"
