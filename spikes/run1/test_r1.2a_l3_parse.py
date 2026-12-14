"""Tests for line L3 seat 2 (packet #31; spec L3 rev2 items 4-5): r1.2a_l3_parse.py on the fake
grader's real output for seat 1's built calls. Run ONLY under boxrun. L3_REPO names the git
repo holding the pinned v3 rubric blob (default: this checkout)."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _load("test_r1.2a_l3_call.py", "test_r1_2a_l3_call_h")
L3, FAKE = H.L3, H.FAKE
P = _load("r1.2a_l3_parse.py", "r1_2a_l3_parse_t")


def rubric_id():
    b = subprocess.run(["git", "-C", H.REPO, "cat-file", "-p", H.BLOBS["rubric"]],
                       capture_output=True, check=True).stdout
    return b.decode("utf-8").split("\n", 1)[0]


RID = rubric_id()


def graded(monkeypatch, mode="", step="s1"):
    """Build seat 1's call, run the fake grader in `mode`, parse -> (call, stdout, parsed)."""
    monkeypatch.setenv("FAKE_L3_RUBRIC_ID", RID)
    monkeypatch.setenv("FAKE_L3_MODE", mode)
    call = H.build(step)["calls"][0]
    rc, out = L3.run_grader(FAKE, call["text"])
    assert rc == 0
    return call, out, P.parse(out, call["ns"], RID)


def by_n(parsed):
    return {r["n"]: r for r in parsed["rows"]}


# ---- item 4: output contract and parser ----
def test_g2_rubric_id_is_the_v3_rubrics_first_line():
    assert RID.startswith("RUBRIC-ID: ") and "\n" not in RID


def test_g2_clean_output_all_graded(monkeypatch):
    call, out, p = graded(monkeypatch)
    assert p["call_error"] is None and [r["n"] for r in p["rows"]] == call["ns"] == [1, 2, 3]
    want = H.grades(out)
    for r in p["rows"]:
        assert r["status"] == "graded" and r["grade"] == want[r["n"]] and r["grade"] in P.GRADES
        assert set(r) == {"n", "grade", "reason", "move_up", "move_up_reason", "status"}
    assert p["p4"] == {"friction": "FAKE-P4-SENTINEL"}


@pytest.mark.parametrize("mode,why", [
    ("badline", "unparseable-line"), ("badrubric", "rubric-id-mismatch"),
    ("noend", "grades-end-count"), ("twoend", "grades-end-count"), ("twop4", "p4-count"),
    ("nop4", "p4-count"), ("extran", "n-not-in-call")])
def test_g2_whole_call_invalid(monkeypatch, mode, why):
    call, _, p = graded(monkeypatch, mode)
    assert p["call_error"] == why
    assert [r["n"] for r in p["rows"]] == call["ns"]
    assert all(r["status"] == "grade-invalid" and "grade" not in r for r in p["rows"])


def test_g2_rubric_id_missing_is_whole_call(monkeypatch):
    monkeypatch.setenv("FAKE_L3_RUBRIC_ID", RID)
    call = H.build("s1")["calls"][0]
    out = L3.run_grader(FAKE, call["text"])[1].decode("utf-8").split("\n")
    out = [s for s in out if not s.startswith('{"rubric_id"')]
    p = P.parse("\n".join(out).encode("utf-8"), call["ns"], RID)
    assert p["call_error"] == "rubric-id-missing"


@pytest.mark.parametrize("mode,why", [("missing", "missing"), ("dup", "duplicate-n"),
                                      ("badgrade", "unknown-grade"),
                                      ("extrakey", "keys-not-pinned")])
def test_g2_per_claim_invalid_only_that_claim(monkeypatch, mode, why):
    _, out, p = graded(monkeypatch, mode)
    clean = H.grades(graded(monkeypatch)[1])
    assert p["call_error"] is None
    bad = [r for r in p["rows"] if r["status"] == "grade-invalid"]
    if mode == "badgrade":
        assert len(bad) == 3 and all(r["error"] == why for r in bad)
        return
    assert [r["error"] for r in bad] == [why] and "grade" not in bad[0]
    ok = [r for r in p["rows"] if r["status"] == "graded"]
    assert len(ok) == 2 and all(r["grade"] == clean[r["n"]] for r in ok)


def test_g2_duplicate_identical_never_merged(monkeypatch):
    _, out, p = graded(monkeypatch, "dup")
    r = by_n(p)[1]
    assert r["status"] == "grade-invalid" and r["error"] == "duplicate-n" and "grade" not in r


def test_g2_wrong_types_invalid():
    ns = [1]
    def run(line):
        out = "\n".join([json.dumps(line), json.dumps({"rubric_id": RID}), "GRADES-END",
                         json.dumps({"p4": {}})]) + "\n"
        return P.parse(out.encode("utf-8"), ns, RID)
    good = {"n": 1, "grade": "faithful", "reason": "r", "move_up": False, "move_up_reason": ""}
    assert run(good)["rows"][0]["status"] == "graded"
    for k, v in (("move_up", "false"), ("reason", 3), ("move_up_reason", None)):
        assert run(dict(good, **{k: v}))["rows"][0]["error"] == "field-type"
    assert run(dict(good, n=True))["call_error"] == "n-not-in-call"
    assert run(dict(good, wrong_relation="x"))["rows"][0]["error"] == "keys-not-pinned"
    assert P.parse(b"\xff\xfe", ns, RID)["call_error"] == "not-utf8"


def test_g2_p4_stored_apart_never_a_grade_or_shown(monkeypatch):
    call, _, p = graded(monkeypatch)
    rows = json.dumps(p["rows"], sort_keys=True)
    view = json.dumps(P.peer_view(p), sort_keys=True)
    assert "FAKE-P4-SENTINEL" not in rows and "FAKE-P4-SENTINEL" not in view
    assert P.peer_view(p) == [{"n": r["n"], "grade": r["grade"]} for r in p["rows"]]
    assert "FAKE-P4-SENTINEL" not in call["text"].decode("utf-8")


# ---- item 5: census and strata ----
def all_strata():
    """Seat 1's four records plus one of each other stratum / s4-direct reason (ids 5-8)."""
    rs = H.recs()
    rs += [{"id": 5, "stratum": "s3-none"}, {"id": 6, "stratum": "s3-oversize"},
           {"id": 7, "stratum": "s4-direct", "reason": "ambiguous-offset"},
           {"id": 8, "stratum": "s4-direct", "reason": "quote-outside-unit"}]
    return rs


def test_g2_census_one_row_each_stratum_apart_from_status(monkeypatch):
    _, _, p = graded(monkeypatch)
    rs = all_strata()
    rows = P.census("paperA", rs, [p], over_window=[6])
    assert len(rows) == len(rs) and [r["n"] for r in rows] == [r["id"] for r in rs]
    st = {r["n"]: (r["stratum"], r.get("reason"), r["status"]) for r in rows}
    assert st == {1: ("ladder", None, "graded"), 2: ("ladder", None, "graded"),
                  3: ("ladder", None, "graded"), 4: ("s4-direct", "unplaced", "incomplete"),
                  5: ("s3-none", None, "incomplete"), 6: ("s3-oversize", None, "over-window"),
                  7: ("s4-direct", "ambiguous-offset", "incomplete"),
                  8: ("s4-direct", "quote-outside-unit", "incomplete")}
    assert all(r["status"] in P.STATUSES for r in rows)


def test_g2_census_invalid_and_uncovered(monkeypatch):
    _, _, ok = graded(monkeypatch)
    _, _, bad = graded(monkeypatch, "missing")
    rows = {r["n"]: r["status"] for r in P.census("paperA", H.recs(), [ok, bad])}
    assert rows == {1: "graded", 2: "graded", 3: "grade-invalid", 4: "incomplete"}
    rows = {r["n"]: r["status"] for r in P.census("paperA", H.recs(), [])}
    assert set(rows.values()) == {"incomplete"} and len(rows) == 4


def test_g2_census_refuses_unknown_or_duplicate():
    for bad in ({"id": 9, "stratum": "s5"}, {"id": 9, "stratum": "s4-direct", "reason": "x"},
                {"id": 1, "stratum": "ladder"}):
        with pytest.raises(P.Refusal):
            P.census("paperA", H.recs() + [bad], [])


def test_g2_strata_counted_per_paper_never_pooled(monkeypatch):
    _, _, p = graded(monkeypatch)
    a = P.census("paperA", all_strata(), [p], over_window=[6])
    b = P.census("paperB", H.recs()[:2], [])
    c = P.strata_counts(a + b)
    assert sorted(c) == ["paperA", "paperB"]
    assert c["paperA"]["n_claims"] == 8 and c["paperA"]["n_placed"] == 5
    assert c["paperA"]["n_routed_s4"] == 3
    assert c["paperA"]["by_stratum"] == {"ladder": 3, "s4-direct": 3, "s3-none": 1,
                                         "s3-oversize": 1}
    assert c["paperA"]["by_s4_reason"] == {"ambiguous-offset": 1, "unplaced": 1,
                                           "quote-outside-unit": 1}
    assert c["paperA"]["by_status"] == {"graded": 3, "over-window": 1, "incomplete": 4,
                                        "grade-invalid": 0, "stage-not-run": 0}
    assert c["paperB"]["n_claims"] == 2 and c["paperB"]["by_status"]["incomplete"] == 2


# ---- L3 G6 (packet #36): named assertions for mutants L19 and L30 ----
def test_g6_unparseable_line_is_whole_call_invalid_never_repaired(monkeypatch):
    """L19: a grade line followed by a non-JSON garbage line is `unparseable-line`: every row
    grade-invalid, no grade repaired, the claim count unchanged. The parser must refuse the
    call itself; raising past the check is a violation of the same property."""
    call, out, _ = graded(monkeypatch)
    assert out.split(b"\n")[0].startswith(b"{"), "fixture: first line is a grade line"
    bad = out.replace(b"GRADES-END", b"{not json\nGRADES-END", 1)
    try:
        p = P.parse(bad, call["ns"], RID)
    except Exception as e:  # noqa: BLE001
        pytest.fail(f"L19 property: unparseable line not refused as 'unparseable-line'; "
                    f"parser read past it and raised {type(e).__name__}: {e}")
    assert p["call_error"] == "unparseable-line", "unparseable line must fail the whole call"
    assert [r["n"] for r in p["rows"]] == call["ns"], "claim count must be unchanged"
    for r in p["rows"]:
        assert r["status"] == "grade-invalid", f"claim {r['n']} not grade-invalid"
        assert r.get("grade") not in P.GRADES, f"claim {r['n']} grade repaired: {r.get('grade')}"


def test_g6_census_never_skips_a_claim_uncovered_all_incomplete():
    """L30: with no call covering anything, the census has exactly one row per extracted claim,
    every one `incomplete`; a claim is never silently skipped."""
    want = [r["id"] for r in H.recs()]
    assert len(want) == 4, "fixture: 4-claim extraction"
    try:
        rows = P.census("paperA", H.recs(), [])
    except P.Refusal as e:
        pytest.fail(f"L30 property: a claim was skipped from the census rows; "
                    f"census refused on its own length check instead: {e}")
    got = [r["n"] for r in rows]
    assert sorted(got) == sorted(want) and len(got) == 4, f"claims missing from census: {got}"
    assert all(r["status"] == "incomplete" for r in rows), f"not all incomplete: {rows}"


def test_echo_label_strict():
    """packet #56 (r60): the parser stays strict. An echo without the `RUBRIC-ID: ` label (the
    probe's Gemini shape: 11 characters short, every other character equal) is still
    rubric-id-mismatch; the whole line, label inside the string, parses."""
    assert RID.startswith("RUBRIC-ID: ")
    good = {"n": 1, "grade": "faithful", "reason": "r", "move_up": False, "move_up_reason": ""}

    def run(echo):
        out = "\n".join([json.dumps(good), json.dumps({"rubric_id": echo}), "GRADES-END",
                         json.dumps({"p4": {}})]) + "\n"
        return P.parse(out.encode("utf-8"), [1], RID)
    bare = run(RID[len("RUBRIC-ID: "):])
    assert bare["call_error"] == "rubric-id-mismatch"
    assert all(r["status"] == "grade-invalid" for r in bare["rows"])
    ok = run(RID)
    assert not ok.get("call_error") and ok["rows"][0]["status"] == "graded"
