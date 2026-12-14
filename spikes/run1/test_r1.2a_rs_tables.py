"""Tests for r1.2a_rs_tables.py (packet #44, spec L4 item 6). Run ONLY under boxrun with
--import-mode=importlib; L3_REPO names the git repo holding commit 7163c7f. Every expected value is
hand-computed from the fixture below (worked in the comments), never taken from the module."""
import importlib.util
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = _load("r1.2a_rs_tables.py", "r1_2a_rs_tables_t")
F, WR, WD, WL, NIP = "faithful", "wrong-relation", "wrong-direction", "wrong-locator", "not-in-paper"
X = pytest.approx


def row(n, g, mu=False):
    if g is None:
        return {"n": n, "status": "grade-invalid", "error": "x"}
    return {"n": n, "status": "graded", "grade": g, "reason": "r", "move_up": mu, "move_up_reason": "m" if mu else ""}


def fixture():
    # P1 in-sample. S1 sealed (grade, move_up): A n1 F/no n2 F/yes n3 WD/no n4 F/no;
    # B n1 F/no n2 WR/yes n3 F/yes n4 F/yes. S4: n5 A F, B grade-invalid.
    p1 = {"paper": "P1", "half": "in-sample", "chunked": False,
          "claims": [{"n": 1, "relation_type": "has-property"}, {"n": 2, "relation_type": "has-property"},
                     {"n": 3, "relation_type": "implies"}, {"n": 4, "relation_type": "has-property"},
                     {"n": 5, "relation_type": "implies"}],
          "result": {"graders": ["A", "B"],
                     "rows": {"s1": {"A": [row(1, F), row(2, F, True), row(3, WD), row(4, F)],
                                     "B": [row(1, F), row(2, WR, True), row(3, F, True), row(4, F, True)]},
                              "s4": {"A": [row(5, F)], "B": [row(5, None)]}},
                     "final": [{"n": 1, "step": "s1", "grade": F, "outcome": "agreed"},
                               {"n": 2, "step": "s1", "grade": WR, "outcome": "resolved", "revised": {"A": WR, "B": WR},
                                "revised_changed": {"A": True, "B": False}},
                               {"n": 3, "step": "s1", "grade": None, "outcome": "unresolved", "revised": {"A": WR, "B": F},
                                "revised_changed": {"A": True, "B": False}},
                               {"n": 4, "step": "s1", "grade": F, "outcome": "agreed"},
                               {"n": 5, "step": "s4", "grade": None, "outcome": "grade-invalid"}],
                     "census": [{"paper": "P1", "n": n, "stratum": "placed"} for n in (1, 2, 3, 4)]
                     + [{"paper": "P1", "n": 5, "stratum": "s4-direct", "reason": "r-x"}],
                     "strata": {"P1": {"n_claims": 5, "n_placed": 4, "n_routed_s4": 1}},
                     "log": [{"event": "span_check_fail", "step": "s1", "grader": "A", "n": 3}]}}
    p2 = {"paper": "P2", "half": "out-of-sample", "chunked": False,
          "claims": [{"n": 1, "relation_type": "has-property"}, {"n": 2, "relation_type": "implies"}],
          "result": {"graders": ["A", "B"],
                     "rows": {"s1": {"A": [row(1, F), row(2, NIP, True)], "B": [row(1, F), row(2, NIP, True)]}},
                     "final": [{"n": 1, "step": "s1", "grade": F, "outcome": "agreed"},
                               {"n": 2, "step": "s1", "grade": NIP, "outcome": "agreed"}],
                     "census": [{"paper": "P2", "n": n, "stratum": "placed"} for n in (1, 2)],
                     "strata": {"P2": {"n_claims": 2, "n_placed": 2, "n_routed_s4": 0}}, "log": []}}
    audit = [{"paper": "P1", "n": 1, "agreed_grade": F, "adjudicator_grade": F, "span_check": "ok"},
             {"paper": "P1", "n": 4, "agreed_grade": F, "adjudicator_grade": WL, "span_check": "fail"},
             {"paper": "P2", "n": 2, "agreed_grade": NIP, "adjudicator_grade": F, "span_check": "ok"}]
    return [p1, p2], audit


def ww(fn):
    papers, audit = fixture()
    return T.with_without(fn, papers, audit)


def test_span_fail_items_from_log_and_audit_and_halves_apart():
    r = ww(T.post_resolution_agreement)
    assert r["in-sample"]["n_span_check_fail_items"] == 2 and r["out-of-sample"]["n_span_check_fail_items"] == 0
    assert r["in-sample"]["with_span_check_fail"]["n_final"] == 5, "halves property: in-sample must hold P1 alone (5 final rows)"
    # without P1 n3 (log) and n4 (audit span_check fail): agreed 1, resolved 1, unresolved 0, invalid 1
    w = r["in-sample"]["without_span_check_fail"]
    assert (w["n_final"], w["agreed"], w["resolved"], w["unresolved"], w["grade_invalid"]) == (3, 1, 1, 0, 1), "span property: the span_check_fail items were not excluded"


def test_post_resolution_agreement_hand():
    r = ww(T.post_resolution_agreement)
    # with: (agreed 2 + resolved 1) / (5 - 1 invalid) = 3/4; without: 2/2; out-of-sample 2/2
    assert r["in-sample"]["with_span_check_fail"]["post_resolution_agreement"] == X(0.75), "post-resolution property: hand value 3/4"
    assert r["in-sample"]["without_span_check_fail"]["post_resolution_agreement"] == X(1.0)
    assert r["out-of-sample"]["with_span_check_fail"]["post_resolution_agreement"] == X(1.0)


def test_change_rate_and_direction_hand():
    r = ww(T.change_rate)["in-sample"]
    # disputed n2, n3. A changed both: n2 to WR = B's sealed WR (toward), n3 to WR vs B's sealed F (third).
    a, b = r["with_span_check_fail"]["A"], r["with_span_check_fail"]["B"]
    assert (a["toward_other"], a["to_third_grade"]) == (1, 1), "direction property: toward-other / third-grade split wrong"
    assert (a["n_disputed"], a["n_changed"]) == (2, 2) and a["change_rate"] == X(1.0), "change-rate property: hand value 2/2"
    assert (b["n_changed"], b["change_rate"]) == (0, X(0.0))
    a2 = r["without_span_check_fail"]["A"]
    assert (a2["n_disputed"], a2["n_changed"], a2["toward_other"], a2["change_rate"]) == (1, 1, 1, X(1.0))


def test_move_up_rate_and_agreement_on_move_up_hand():
    r = ww(T.move_up)["in-sample"]["with_span_check_fail"]
    s1 = r["s1"]
    assert s1["per_grader"]["A"] == {"n": 4, "moved_up": 1, "move_up_rate": X(0.25)}
    assert s1["per_grader"]["B"] == {"n": 4, "moved_up": 3, "move_up_rate": X(0.75)}
    # pairs (0,0),(1,1),(0,1),(0,1): raw 2/4; kappa: po .5, pe .25*.75+.75*.25=.375, (.5-.375)/.625=.2
    ag = s1["agreement_on_move_up"]
    assert ag["n"] == 4 and ag["raw_agreement"] == X(0.5) and ag["kappa_binary"] == X(0.2), "move-up agreement property: hand raw .5 kappa .2"
    assert r["s2"] == {"per_grader": {}, "agreement_on_move_up": {"n": 0, "raw_agreement": None, "kappa_binary": None}}


def test_tiebreak_rate_grade_invalid_apart():
    r = ww(T.tiebreak_rate)["in-sample"]["with_span_check_fail"]
    assert (r["n_census"], r["unresolved"], r["grade_invalid"]) == (5, 1, 1), "tiebreak property: grade-invalid counted as a tiebreak call"
    assert r["tiebreak_call_rate"] == X(0.2) and "grade-invalid" in r["definition"]


def test_audit_error_rate_over_audited_claims():
    r = ww(T.audit_error_rate)
    w = r["in-sample"]["with_span_check_fail"]
    assert (w["n_audited"], w["errors"], w["n_claims_context"]) == (2, 1, 5)
    assert w["error_rate"] == X(0.5), "audit property: errors must be over AUDITED claims (1/2), not all claims (1/5)"
    assert r["in-sample"]["without_span_check_fail"]["error_rate"] == X(0.0)
    assert r["out-of-sample"]["with_span_check_fail"]["error_rate"] == X(1.0)


def test_relation_split_has_property_with_wrong_relation_rate():
    r = ww(T.relation_split)["in-sample"]
    hp, ot = r["with_span_check_fail"]["has-property"], r["with_span_check_fail"]["other"]
    assert hp["n_claims"] == 3 and hp["share_of_claims"] == X(0.6) and ot["share_of_claims"] == X(0.4)
    assert hp["agreement"] == X(2 / 3) and hp["correctness"] == X(2 / 3)
    assert hp.get("wrong_relation_rate") == X(1 / 3), "has-property property: the share is reported without the wrong-relation rate (hand 1/3)"
    assert ot["n_graded"] == 1 and ot["agreement"] == X(0.0) and ot["correctness"] is None
    hp2 = r["without_span_check_fail"]["has-property"]
    assert hp2["share_of_claims"] == X(2 / 3) and hp2["wrong_relation_rate"] == X(0.5)


def test_disagreement_matrix_first_grader_rows():
    r = ww(T.disagreement_matrix)["in-sample"]
    m = r["with_span_check_fail"]["matrix"]
    assert r["with_span_check_fail"]["n_disagreements"] == 2
    assert m[F][WR] == 1 and m[WD][F] == 1 and m[WR][F] == 0, "matrix property: rows must be the first grader's sealed grade"
    assert r["without_span_check_fail"]["n_disagreements"] == 1


def test_ingest_counts_and_per_paper_strata():
    c = T.ingest_counts({"span_check_fail": 1, "span_check_none": 4, "evidence_missing": 2, "rule_questions": 0})
    assert c == {"evidence_missing": 2, "span_check_none": 4, "span_check_fail": 1}, "ingest-count property"
    papers, _ = fixture()
    s = T.per_paper_strata(papers)
    assert s == {"P1": {"half": "in-sample", "n_placed": 4, "n_routed_s4": 1},
                 "P2": {"half": "out-of-sample", "n_placed": 2, "n_routed_s4": 0}}, "per-paper strata property"


def test_cost_per_claim_by_step(tmp_path):
    p = tmp_path / "cost.jsonl"
    p.write_text('{"step": "s1", "call_sha256": "a", "weighted_x10": 300, "weighted": 30.0}\n'
                 '{"step": "s1", "call_sha256": "b", "weighted_x10": 100, "weighted": 10.0}\n\n'
                 '{"step": "s3", "call_sha256": "c", "weighted_x10": 90, "weighted": 9.0}\n')
    r = T.cost_per_claim(T.read_cost_log(p), {"a": 3, "b": 1, "c": 3})
    # s1: 40 weighted / 4 claims = 10 (2 calls); s3: 9 / 3 = 3
    assert r["s1"]["weighted_per_claim"] == X(10.0) and r["s3"]["weighted_per_claim"] == X(3.0), "cost property: weighted / claims carried"
    try:
        T.cost_per_claim(T.read_cost_log(p), {"a": 3})
    except T.RSRefusal:
        pass
    else:
        pytest.fail("cost property: a call with unknown claims carried was not refused")


def _bools(o, path="out"):
    if isinstance(o, bool):
        yield path
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _bools(v, f"{path}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from _bools(v, f"{path}[{i}]")


def test_tables_return_no_bool_verdict():
    papers, audit = fixture()
    outs = [ww(fn) for fn in (T.post_resolution_agreement, T.change_rate, T.move_up, T.tiebreak_rate,
                              T.audit_error_rate, T.relation_split, T.disagreement_matrix)]
    outs += [T.per_paper_strata(papers), T.ingest_counts({"span_check_fail": 0, "span_check_none": 0, "evidence_missing": 0})]
    found = [p for o in outs for p in _bools(o)]
    assert not found, f"R8 property: a bool verdict is returned at {found}"
