"""Packet #101 (chunker F2, spec-r1.2a-chunker-F2; beekeeper ruling 2026-12-21): the registered chunker runs first; only where
it refuses is the index capped (level 1), and if that also refuses the carried overlap is dropped (level 2). SYNTHETIC
fixtures plus the ten pinned papers (data dir from CONTEXTUS_R12A_DATA, never a file). Oracles are written here.
Run ONLY under boxrun, --import-mode=importlib, L3_REPO set."""
import importlib.util
import json
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

T = _load("test_r1.2a_chunk.py", "t_chunk_r101")
CK, TS, W, WSRC, est, para, bm_of = T.CK, T.CK.TS, T.W, T.WSRC, T.est, T.para, T.bm_of
within_S, covers, index_part = T.within_S, T.covers, T.index_part
CAP = 12000  # written here, not taken from the module (a test of the pre-registered number)
SRC = "Anthropic model documentation (pointer), 2026-12-14"
# aggregate digest per paper at S=30000 of sha256(concat of the per-part call sha256), from the REGISTERED chunker
# (a94ee30), computed before F2 existed; checked equal for the new chunker (cartan 2321 item 1).
GOLDEN = {"2605.03655": (21, "4cc5de9f545a129599fc850aed92f3de4093426321054c24e5dc6ac0ff37e110"),
          "2607.10184": (3, "bb7146a25fcb1f09a07c62dde048e61f9805a1bf950cad5166689dc14bafd25d"),
          "1510.02402": (2, "913439b7e6857984b9cdd894a5d52719eadf8392bcc2c507d1d99009d7d105f9"),
          "1911.01991": (13, "5586f9855ef11543ca73c28d377adbdf436999e0c51bd1c7b94d6ca6651f631d"),
          "2609.18162": (2, "a608edd30dfb59822f5659e9710f0102fcbb00e98fecb5304b8bfd5642c1a163"),
          "hep-th/9606001": (2, "dadeaad5f62605a06413e93ff6e9a5e0e71bb9811a99856a7628f1a8feba9a79"),
          "hep-th/0608221": (1, "a2d97a2dff62858671685f30d47395bd2b1ac5b7d79571eeab69b2652c432510"),
          "2011.08808": (12, "7cabf15b2f52d97e9a2be967aec4611648ac826343d2700703653eb9dafaa8e1")}
# produced by the implementation, then checked by hand against the spec: kept/dropped re-derived independently, the
# next older line would push the joined text past 12,000, est_in of the call under S (2026-12-21).
F2_PAPERS = {"2007.10914": (13, [11], True), "1709.07343": (42, None, False)}


def _plan(arxiv):
    d = os.environ.get("CONTEXTUS_R12A_DATA")
    assert d, "set CONTEXTUS_R12A_DATA to the snapshot data directory (argument, never a file)"
    for pdir, ent in TS.manifest_entries(d):
        if ent["arxiv"] == arxiv:
            return CK.plan(TS.load_paper(pdir, ent), 1_000_000, SRC, 30000)
    raise AssertionError(arxiv)


def _agg(res):
    return CK.sha256("".join(CK.sha256(c) for c in res["calls"]))


@pytest.mark.parametrize("arxiv", sorted(GOLDEN))
def test_golden_eight_papers_keep_their_registered_calls_and_no_f2(arxiv):
    res = _plan(arxiv)
    assert (res["log"]["k"], _agg(res)) == GOLDEN[arxiv]  # F2h-anchor: the call text is the registered text
    assert not any("f2" in p for p in res["log"]["parts"]) and '"f2":' not in json.dumps(res["log"])  # F2e-anchor


def test_2011_08808_calls_equal_the_12_21_run_rows_one_for_one():
    d = os.environ["CONTEXTUS_R12A_DATA"]
    rows = [json.loads(s) for s in open(os.path.join(d, "extract1", "out-run98", "cost.jsonl")) if s.strip()]
    run = [r["call_sha256"] for r in rows if r.get("stage") == "extract" and r["paper"] == "2011.08808"]
    assert len(run) == 12 and [CK.sha256(c) for c in _plan("2011.08808")["calls"]] == run


@pytest.mark.parametrize("arxiv", sorted(F2_PAPERS))
def test_the_two_refused_papers_now_plan_and_f2_fires_only_where_expected(arxiv):
    k, parts, dropped_overlap = F2_PAPERS[arxiv]
    res = _plan(arxiv)
    fp = [p for p in res["log"]["parts"] if p.get("f2")]
    assert res["log"]["k"] == k and fp and all(p["f2"]["cap"] == CAP for p in fp)
    if parts: assert [p["i"] for p in fp] == parts  # noqa: E701
    assert any(p["f2"].get("overlap_dropped") for p in fp) == dropped_overlap
    within_S(res, 30000)


# ---- unit cases on context_f2 with controlled statements (no paper) ----
def _st(lines):
    return {"abstract": "A", "head_texts": ["1 H"], "stmts": [{"end": i + 1, "label": f"L{i}.", "first": ln} for i, ln in enumerate(lines)]}

def _idx(st, prev_end=10 ** 9):
    ctx, kept, dropped = CK.context_f2(st, prev_end)
    return ctx.split("[Statement index of earlier parts]\n", 1)[1].split("\n[Part text]\n", 1)[0], kept, dropped

def test_cap_boundary_exactly_cap_fits_cap_plus_one_drops_the_oldest():
    a = "x" * (CAP // 2 - len("L0. ") - 0)  # two lines: (len(l0) + 1 + len(l1)) == CAP exactly
    l0, l1 = "L0. " + a, "L1. " + "y" * (CAP - len("L0. ") - len(a) - 1 - len("L1. "))
    assert len(l0) + 1 + len(l1) == CAP
    ix, kept, dropped = _idx(_st([a, "y" * (len(l1) - len("L1. "))]))
    assert (kept, dropped) == (2, 0) and ix == l0 + "\n" + l1  # no marker when nothing is dropped
    ix, kept, dropped = _idx(_st([a, "y" * (len(l1) - len("L1. ") + 1)]))
    assert (kept, dropped) == (1, 1)  # F2b-anchor/F2c-anchor: one character over, the OLDEST goes
    assert ix.splitlines()[0] == "(1 earlier entries omitted)" and ix.splitlines()[1].startswith("L1. ")

def test_the_newest_are_kept_oldest_to_newest_and_the_marker_is_the_first_line_not_counted_in_cap():
    lines = [f"sentence {j} " + "z" * 3000 for j in range(6)]  # each entry ~3,020 chars: three fit in 12,000? 3*3020+2 < 12,000
    ix, kept, dropped = _idx(_st(lines))
    body = ix.splitlines()
    assert dropped == 6 - kept and kept == 3 and body[0] == "(3 earlier entries omitted)"  # F2d-anchor
    assert [b.split(" ")[0] for b in body[1:]] == ["L3.", "L4.", "L5."], "kept entries are the NEWEST, oldest first"
    assert len("\n".join(body[1:])) <= CAP

def test_the_newest_entry_longer_than_cap_keeps_none_and_the_block_is_the_marker_alone():
    ix, kept, dropped = _idx(_st(["a short one", "q" * (CAP + 5)]))
    assert (kept, dropped) == (0, 2) and ix == "(2 earlier entries omitted)"  # never "(none)" with entries dropped

def test_no_earlier_statements_is_none_and_only_statements_before_the_cut_count():
    assert _idx(_st(["one", "two"]), prev_end=0)[0] == "(none)"
    ix, kept, dropped = _idx(_st(["one", "two", "three"]), prev_end=2)
    assert (kept, dropped) == (2, 0) and "L2." not in ix


# ---- synthetic witnesses: each level is found by searching S, then invariants are checked on the result ----
def fx_many(n_stmts, para_chars, n_paras):
    st = [("thm", "lemma", f"Lemma {j}.", [para(f"m{j}", 60)]) for j in range(n_stmts)]
    return bm_of([("1 Statements", st), ("2 Main", [("p", para(f"g{j}", para_chars)) for j in range(n_paras)])])

def _levels(bm, lo, hi, step):
    out = {}
    for S in range(lo, hi, step):
        try:
            r = CK.plan(bm, W, WSRC, S=S)
        except CK.ChunkRefusal:
            out.setdefault("refused", S); continue
        fs = [p["f2"] for p in r["log"]["parts"] if p.get("f2")]
        key = "l2" if any(f.get("overlap_dropped") for f in fs) else ("l1" if fs else "none")
        out.setdefault(key, (S, r))
    return out

def test_level_one_witness_the_capped_index_rescues_a_refusing_step_and_keeps_the_overlap():
    bm = fx_many(500, 900, 24)
    lv = _levels(bm, 17000, 30000, 250)
    assert "l1" in lv, sorted(lv)
    S, r = lv["l1"]
    p = next(p for p in r["log"]["parts"] if p.get("f2"))
    assert not p["f2"].get("overlap_dropped") and p["overlap_in"] is not None and p["start"] == p["overlap_in"][0]
    call = r["calls"][p["i"] - 1]
    ix = index_part(call).splitlines()
    n = p["f2"]["dropped"]
    assert n > 0 and ix[0] == f"({n} earlier entries omitted)" and len(ix) - 1 == p["f2"]["kept"]  # F2d/F2e-anchor
    assert len("\n".join(ix[1:])) <= CAP
    assert p["est_in_tokens"] == est(len(call)) and p["est_in_tokens"] <= S  # F2h-anchor: the F2 call text is what is estimated
    within_S(r, S); T.covers(r, bm["text"])

def test_level_two_witness_the_overlap_is_dropped_only_after_the_capped_index_also_refuses():
    ps = [para(f"v{j}", 2000) for j in range(10)]
    bm = bm_of([("1 Intro", [("p", ps[0]), ("p", ps[1]), ("p", ps[2]), ("thm", "lemma", "Lemma 1.", [para("big", 3000)]),
                             ("p", ps[3]), ("p", ps[4]), ("thm", "lemma", "Lemma 2.", [para("big2", 3000)]),
                             ("p", ps[5]), ("p", ps[6]), ("p", ps[7])])])
    lv = _levels(bm, 13900, 14500, 20)
    assert "l2" in lv, sorted(lv)
    S, r = lv["l2"]
    parts = r["log"]["parts"]
    i = next(p["i"] for p in parts if p.get("f2", {}).get("overlap_dropped"))
    p, prev = parts[i - 1], parts[i - 2]
    assert p["start"] == prev["end"] and p["overlap_in"] is None  # F2i-anchor: starts at the previous cut, no carried paragraph
    assert r["log"]["overlaps"][i - 2] is None
    within_S(r, S); T.covers(r, bm["text"])

def test_a_retry_that_also_refuses_stands_with_the_over_window_message():
    bm = fx_many(500, 900, 24)
    with pytest.raises(CK.ChunkRefusal) as e:
        CK.plan(bm, W, WSRC, S=12100)  # the fixed context alone exceeds S even capped
    assert e.value.over_window and "over-window" in str(e.value)  # F2g-anchor

def test_the_over_window_check_runs_on_the_f2_call_text():
    bm = fx_many(500, 900, 24)
    S, r = _levels(bm, 17000, 30000, 250)["l1"]
    p = next(p for p in r["log"]["parts"] if p.get("f2"))
    e_call = p["est_call_tokens"]
    with pytest.raises(CK.ChunkRefusal) as e:
        CK.plan(bm, (e_call * 10) // 9 - 5, WSRC, S=S)  # 0.9 x W is just below the F2 part's call estimate
    assert e.value.over_window and "over-window" in str(e.value)
