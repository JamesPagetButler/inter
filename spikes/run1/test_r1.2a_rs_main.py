"""Tests for r1.2a_rs_main.py and r1.2a_rs_cost.py (packet #45). Every property has a named
assertion message so a mutant that dies on an exception only shows as such in the log."""
import hashlib
import importlib.util
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


M = _load("r1.2a_rs_main.py", "r1_2a_rs_main_t")
C = M.C
R = M.RSRefusal
GA, GB = "opus", "gemini"
STRATA = {1: "s1", 2: "s1", 3: "s3", 4: "s4-direct", 5: "s3", 6: "s4", 7: "s4"}


def _rows(pairs, move=()):
    return {g: [{"n": n, "grade": pr[i], "status": "graded", "move_up": n in move} for n, pr in pairs.items()]
            for i, g in enumerate((GA, GB))}


def _result(pid, span_fail=False):
    placed = {1: ("faithful", "faithful"), 2: ("wrong-direction", "wrong-relation"), 3: ("faithful", "faithful"),
              5: ("faithful", "faithful"), 6: ("faithful", "faithful"), 7: ("faithful", "faithful")}
    mv = (3, 5, 6, 7)
    return {"graders": [GA, GB],
            "rows": {"s1": _rows(placed, mv), "s2": _rows(placed, mv),
                     "s3": _rows({3: ("faithful", "faithful"), 5: ("not-in-paper", "not-in-paper")}),
                     "s4": _rows({4: ("faithful", "faithful"), 6: ("faithful", "wrong-locator"),
                                  7: ("not-in-paper", "not-in-paper")})},
            "census": [{"n": n, "stratum": s, "reason": "rule" if s == "s4-direct" else None} for n, s in STRATA.items()],
            "final": [{"n": 1, "step": "s1", "outcome": "agreed", "grade": "faithful"},
                      {"n": 2, "step": "s1", "outcome": "resolved", "grade": "faithful",
                       "revised": {GA: "faithful", GB: "faithful"}, "revised_changed": {GA: True, GB: True}},
                      {"n": 3, "step": "s3", "outcome": "agreed", "grade": "faithful"},
                      {"n": 4, "step": "s4", "outcome": "agreed", "grade": "faithful"},
                      {"n": 5, "step": "s3", "outcome": "agreed", "grade": "not-in-paper"},
                      {"n": 6, "step": "s4", "outcome": "unresolved", "grade": None},
                      {"n": 7, "step": "s4", "outcome": "agreed", "grade": "not-in-paper"}],
            "log": [{"event": "span_check_fail", "n": 2}] if span_fail else [],
            "strata": {pid: {"n_placed": 6, "n_routed_s4": 1}}}


def _paper(pid, half, chunked, span_fail=False):
    return {"paper": pid, "half": half, "chunked": chunked, "result": _result(pid, span_fail),
            "claims": [{"n": n, "relation_type": "has-property" if n == 1 else "applies-to"} for n in STRATA]}


def _usage(i, c, o, r):
    return {"input_tokens": i, "cache_creation_input_tokens": c, "output_tokens": o, "cache_read_input_tokens": r}


def _line(paper, step, sha, rc, u):
    ln = _line0(paper, step, sha, rc, u)
    ln["weighted"] = ln["weighted_x10"] / 10
    return ln


def _line0(paper, step, sha, rc, u):
    return {"paper": paper, "step": step, "grader": GA if step != "s3" else GB, "model": "opus", "call_sha256": sha,
            "rc": rc, "usage": u, "weighted_x10": 10 * (u["input_tokens"] + u["cache_creation_input_tokens"]
                                                         + u["output_tokens"]) + u["cache_read_input_tokens"]}


LINES = [_line("P1", "extract", "c1", 0, _usage(100, 50, 20, 0)), _line("P1", "s1", "c2", 0, _usage(10, 0, 30, 200)),
         _line("P2", "s1", "c3", 1, _usage(5, 5, 5, 0)), _line("P2", "s3", "c4", 0, _usage(10, 0, 10, 100))]
CARRIED = {"c1": 7, "c2": 6, "c3": 6, "c4": 2}


def _data(tmp, sha_ok=True, sha_file=True, presel=True):
    v = b'{"counts":{"evidence_missing":1,"span_check_fail":2,"span_check_none":3},"items":[]}'
    (tmp / "verdicts.json").write_bytes(v)
    if sha_file:
        sha = hashlib.sha256(v).hexdigest() if sha_ok else "0" * 64
        (tmp / "verdicts.sha256").write_text(f"{sha}  verdicts.json\n")
    if presel:
        (tmp / "audit-preselection.json").write_text('{"ids":[]}')
    return tmp


def _inputs(tmp, **kw):
    papers = [_paper("P1", "in-sample", False, span_fail=True), _paper("P2", "in-sample", True),
              _paper("P3", "out-of-sample", False), _paper("P4", "out-of-sample", True)]
    papers[2]["result"]["census"][0]["stratum"] = "s4-direct"
    papers[2]["result"]["census"][0]["reason"] = "rule"  # out-of-sample has 2 + 1 s4-direct
    inp = {"papers": papers, "data_dir": str(_data(tmp, **kw)), "B": 20, "seed": 1, "cost_lines": LINES,
           "claims_carried": CARRIED,
           "audit": [{"paper": "P1", "n": 1, "agreed_grade": "faithful", "adjudicator_grade": "faithful",
                      "span_check": "ok"}]}
    return inp


def _keys(o):
    if isinstance(o, dict):
        for k, v in o.items():
            yield k
            yield from _keys(v)
    elif isinstance(o, list):
        for v in o:
            yield from _keys(v)


def test_assemble_named_keys_values_only(tmp_path):
    out = M.assemble(_inputs(tmp_path))
    for k in ("kappa", "by_rule", "chunked_papers", "agreement", "changes", "move_up", "tiebreak_rate",
              "audit_error_rate", "relation_split", "disagreement_matrix", "ingest_counts", "per_paper_strata", "cost"):
        assert k in out, f"named key {k} missing"
    assert set(out["kappa"]["s1"]["halves"]) == {"in-sample", "out-of-sample"}, "kappa not per half"
    assert not {"pass", "fail", "verdict", "exit_code"} & set(_keys(out)), "a pass/fail key is in the output"
    assert out["ingest_counts"]["span_check_none"] == 3, "ingest counts not from verdicts.json counts"
    assert out["chunked_papers"]["in-sample"]["papers"] == ["P2"], "chunked papers wrong"


def test_refuse_no_verdict_sha(tmp_path):
    with pytest.raises(R, match="verdicts.sha256"):
        M.assemble(_inputs(tmp_path, sha_file=False))


def test_refuse_verdict_sha_mismatch(tmp_path):
    with pytest.raises(R, match="sha256 differs"):
        M.assemble(_inputs(tmp_path, sha_ok=False))


def test_order_verdict_hash_before_any_kappa(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(M, "_kappas", lambda *a: calls.append(a) or {})
    inp = _inputs(tmp_path, sha_ok=False)
    inp["papers"][0]["half"] = "pilot"
    with pytest.raises(R, match="sha256 differs"):
        M.assemble(inp)
    assert calls == [], "kappa computed before the verdict hash check (condition 5)"


def test_refuse_no_preselection(tmp_path):
    with pytest.raises(R, match="no audit-preselection.json"):
        M.assemble(_inputs(tmp_path, presel=False))


def test_refuse_no_half(tmp_path):
    inp = _inputs(tmp_path)
    del inp["papers"][1]["half"]
    with pytest.raises(R, match="has no half"):
        M.assemble(inp)


def test_refuse_half_outside(tmp_path):
    inp = _inputs(tmp_path)
    inp["papers"][1]["half"] = "pilot"
    with pytest.raises(R, match="outside"):
        M.assemble(inp)


def test_refuse_duplicate_paper(tmp_path):
    inp = _inputs(tmp_path)
    inp["papers"][3]["paper"] = "P3"
    inp["papers"][3]["result"]["strata"] = {"P3": inp["papers"][3]["result"]["strata"]["P4"]}
    with pytest.raises(R, match="duplicate paper id P3"):
        M.assemble(inp)


def test_refuse_census_vs_extraction(tmp_path):
    inp = _inputs(tmp_path)
    inp["papers"][0]["claims"].pop()
    with pytest.raises(R, match="census count 7 differs from extraction count 6"):
        M.assemble(inp)


def test_by_rule_per_half_never_pooled(tmp_path):
    out = M.assemble(_inputs(tmp_path))
    assert out["by_rule"]["in-sample"]["counts"]["s4-direct"] == 2, "by-rule counts computed over both halves"
    assert out["by_rule"]["out-of-sample"]["counts"]["s4-direct"] == 3, "out-of-sample by-rule count wrong"


def test_with_and_without_span_check_fail_differ(tmp_path):
    ag = M.assemble(_inputs(tmp_path))["agreement"]["in-sample"]
    assert ag["with_span_check_fail"]["n_final"] == 14, "with figure wrong"
    assert ag["without_span_check_fail"]["n_final"] == 13, "without figure equals the with figure"


def test_two_runs_byte_identical_and_sha_recorded(tmp_path):
    a, b = M.assemble(_inputs(tmp_path)), M.assemble(_inputs(tmp_path))
    assert M.canonical(a)[0] == M.canonical(b)[0], "two runs not byte-identical"
    s1, s2 = M.write_output(a, tmp_path / "o1.json"), M.write_output(b, tmp_path / "o2.json")
    assert s1 == s2 == hashlib.sha256((tmp_path / "o1.json").read_bytes()).hexdigest(), "sha256 not recorded"
    assert (tmp_path / "o1.json.sha256").read_text() == f"{s1}  o1.json\n", "sha256 file wrong"


def test_env_data_dir_and_none_refused(tmp_path, monkeypatch):
    inp = _inputs(tmp_path)
    d = inp.pop("data_dir")
    monkeypatch.delenv("CONTEXTUS_R12A_DATA", raising=False)
    with pytest.raises(R, match="no data directory"):
        M.assemble(inp)
    monkeypatch.setenv("CONTEXTUS_R12A_DATA", d)
    assert M.assemble(inp)["inputs"]["n_papers"] == 4, "env data dir not used"


def test_cost_weighted_exact_from_weighted_x10():
    c = C.cost(LINES, CARRIED, ["P1", "P2"])
    assert c["total_weighted"] == 275.0, "total weighted not sum(weighted_x10)/10 (a usage term dropped)"
    assert c["by_step"]["extract"]["weighted"] == 170.0, "extraction weighted lost cache_creation or output"
    assert c["per_100_papers"]["by_stage"]["extraction"]["weighted"] == 170.0, "stage sum"


def test_cost_rc_nonzero_counted_not_dropped():
    c = C.cost(LINES, CARRIED, ["P1", "P2"])
    assert c["calls"] == 4, "a call with rc != 0 was dropped from the count"
    assert c["nonzero_rc"] == 1, "non-zero rc count wrong"


def test_per_100_papers_over_n_papers():
    p = C.cost(LINES, CARRIED, ["P1", "P2"])["per_100_papers"]
    assert p["n_papers"] == 2 and p["value"] == 13750.0, "per_100_papers over the wrong n"
    assert p["label"] == "descriptive, not a forecast", "label missing"
    assert p["by_stage"]["move_ups"]["per_100_papers"] == 1500.0, "stage per 100 papers wrong"


def test_named_outputs_and_build_cost_copied():
    c = C.cost(LINES, CARRIED, ["P1", "P2"], build_cost_weighted=123.5)
    b = c["named_outputs_r46"]["b_batched_s1_s2_output_tokens_per_grade"]["s1"]
    assert (b["calls"], b["output_tokens"], b["grades_carried"]) == (2, 35, 12), "batched S1 outputs wrong"
    d = c["named_outputs_r46"]["d_cache_read_share_cold_warm"]
    assert d["cold"]["calls"] == 2 and d["warm"]["calls"] == 2, "cold/warm split wrong"
    assert d["warm"]["cache_read_share"] == 300 / 320, "warm cache-read share wrong"
    assert c["build_cost_weighted"]["value"] == 123.5 and "copied through" in c["build_cost_weighted"]["label"], \
        "build cost not copied through labelled"


def test_cold_warm_by_observed_cache_read():
    """cartan seq 1669: a paper's FIRST call that reads cache is warm; a LATER call with zero cache read
    is cold; a call with no usable Claude usage is unclassified (never cold or warm)."""
    gem = _gem("P1", "s3", "g1")
    lines = [_line("P1", "extract", "w1", 0, _usage(100, 0, 10, 40)), gem,
             _line("P1", "s1", "k1", 0, _usage(60, 0, 5, 0)), _null("P1", "s1", "n1")]
    d = C.cost(lines, {"w1": 1, "k1": 1}, ["P1"])["named_outputs_r46"]["d_cache_read_share_cold_warm"]
    assert d["warm"]["calls"] == 1 and d["warm"]["cache_read_share"] == 40 / 140, \
        f"coldwarm property: the first call that reads cache is not warm ({d})"
    assert d["cold"]["calls"] == 1 and d["cold"]["cache_read_share"] == 0, \
        f"coldwarm property: the later zero-cache-read call is not cold ({d})"
    assert d["unclassified"]["calls"] == 2, f"coldwarm property: the Gemini and usage-null calls are not unclassified ({d})"
    assert "observed" in d["definition"], "coldwarm property: the definition is not the observed rule"


GU = {"prompt_token_count": 800, "candidates_token_count": 60, "thoughts_token_count": 90,
      "total_token_count": 950, "cached_content_token_count": 30}


def _gem(paper, step, sha):
    return {"paper": paper, "step": step, "grader": GB, "model": "gemini-x", "provider": "gemini",
            "call_sha256": sha, "rc": 0, "usage": dict(GU), "gemini_units": 950}


def _null(paper, step, sha):
    return {"paper": paper, "step": step, "grader": GA, "model": "opus", "provider": "claude",
            "call_sha256": sha, "rc": 0, "usage": None}


MIXED = LINES + [_gem("P1", "s1", "g1"), _gem("P2", "s3", "g2"), _null("P2", "s2", "n1")]


def test_split_mixed_log_claude_gemini_unreadable():
    """packet #52 item 0: a mixed log gives the Claude total, the Gemini units and the unreadable count."""
    c = C.cost(MIXED, CARRIED, ["P1", "P2"])
    assert c["total_weighted"] == 275.0, "split: Gemini folded into the Claude figure"
    assert c["claude_calls"] == 4 and c["calls"] == 7, "split: Claude call count or log line count wrong"
    g = c["gemini"]
    assert (g["prompt"], g["thoughts"], g["candidates"], g["cached"], g["units"], g["calls"]) == \
        (1600, 180, 120, 60, 1900, 2), f"split: Gemini block wrong ({g})"
    assert g["by_step"]["s1"]["units"] == 950 and g["by_step"]["s3"]["calls"] == 1, "split: Gemini per step wrong"
    assert c["unreadable_calls"] == {"calls": 1, "steps": ["s2"]}, "split: usage-null not counted apart"
    assert c["per_claim_by_step"]["s1"]["calls"] == 2, "split: Gemini line in the Claude per-claim figure"
    b = c["named_outputs_r46"]["b_batched_s1_s2_output_tokens_per_grade"]["s1"]
    assert (b["calls"], b["output_tokens"]) == (2, 35), "split: Gemini line in the batched Claude output sum"
    assert c["per_100_papers"]["value"] == 13750.0, "split: per_100_papers not Claude-only"


def test_split_null_never_zero_claude():
    c = C.cost(LINES + [_null("P1", "s1", "n9")], CARRIED, ["P1", "P2"])
    assert c["unreadable_calls"]["calls"] == 1 and c["claude_calls"] == 4, \
        "split: a usage-null line was counted as a zero Claude call"


def test_split_unknown_line_refused():
    bad = {"paper": "P1", "step": "s1", "call_sha256": "x1", "rc": 0, "usage": {"tokens": 3}}
    with pytest.raises(R, match="neither Claude"):
        C.cost(LINES + [bad], CARRIED, ["P1", "P2"])


def test_split_claude_claims_unknown_still_refused():
    with pytest.raises(R, match="claims carried unknown"):
        C.cost(MIXED, {k: v for k, v in CARRIED.items() if k != "c2"}, ["P1", "P2"])


def test_cost_paper_outside_set_refused():
    with pytest.raises(R, match="not in the paper set"):
        C.cost(LINES, CARRIED, ["P1"])


def test_probe_result_refused_by_assemble(tmp_path):
    """L5 item 11 (packet #46): a result whose purpose is "probe" is never assembled."""
    M = [v for v in list(globals().values()) if hasattr(v, "assemble") and hasattr(v, "RSRefusal")][0]
    inp = _inputs(tmp_path)
    inp["papers"][0]["purpose"] = "probe"
    try:
        M.assemble(inp)
    except M.RSRefusal as e:
        assert "probe" in str(e), "NAMED probe-refusal-message"
    else:
        pytest.fail("NAMED probe-result-assembled: a purpose-probe result was accepted into assemble")
