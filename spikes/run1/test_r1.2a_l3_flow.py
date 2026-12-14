"""Tests for line L3 seat 3b, G3 (packet #33; spec L3 rev2 items 6-8): r1.2a_l3_flow.py on the
fake grader's real output for seat 1's built calls. Run ONLY under boxrun. L3_REPO names the git
repo holding the pinned blobs and the pinned normalise (default: this checkout)."""
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _load("test_r1.2a_l3_call.py", "test_r1_2a_l3_call_hf")
L3 = H.L3
PT = _load("test_r1.2a_l3_parse.py", "test_r1_2a_l3_parse_hf")
P = PT.P
F = _load("r1.2a_l3_flow.py", "r1_2a_l3_flow_t")
RID = PT.RID
NORM = F.load_normalise(H.REPO)
ASM = L3.load_system(H._blobs(Path(tempfile.mkdtemp(prefix="r64-asm-"))), "temperature=default")["system"]
SPAN1 = "Let X be a zorbic lattice."  # verbatim in claim 1's S2 context (P0 + P1)


def gem(w=10 ** 7):
    return L3.grader("gemini", "gemini-test", w, fixed=12028, milli_per_char=454, out_per_claim=1000)


class Runner:
    """Records (grader, call text) for every call; per-grader fake env via `env K=V`."""

    def __init__(self, env=None, usage=None):
        self.env, self.usage, self.calls = env or {}, usage, []
        self.systems, self.s4calls = [], []

    def make_runner(self, g, system, sha):
        """r61 G4: the S4 system-file runner (a fake: meta = the sha of the bytes it was given)."""
        self.systems.append((g["name"], system))

        def r(text):
            self.s4calls.append((g["name"], text))
            return self(g, text)
        r.meta = {"system_file_sha256": hashlib.sha256(system).hexdigest()}
        return r

    def s4(self):
        return {"assembled": ASM, "make_runner": self.make_runner}

    def __call__(self, g, text):
        self.calls.append((g["name"], text))
        e = self.env.get(g["name"], {})
        argv = ["env"] + [f"{k}={json.dumps(v)}" for k, v in sorted(e.items())] + H.FAKE
        rc, out = L3.run_grader(argv, text)
        return (rc, out) if self.usage is None else (rc, out, dict(self.usage))


def run(monkeypatch, env=None, rs=None, state=None, hooks=None, runner=None):
    monkeypatch.setenv("FAKE_L3_RUBRIC_ID", RID)
    monkeypatch.delenv("FAKE_L3_MODE", raising=False)
    runner = runner or Runner(env)
    r = F.run_paper("p1", H.Paper(H.TEXT), H.claims(), rs or H.recs(), [H.opus(), gem()], runner,
                    state if state is not None else F.State(), RID, NORM, hooks,
                    s4=runner.s4() if hasattr(runner, "s4") else None)
    return r, runner


def rows_at(r, step, g):
    return {x["n"]: x for x in r["rows"][step][g]}


def res_calls(rn):
    return [(g, [json.loads(s) for s in t.decode("utf-8").splitlines()])
            for g, t in rn.calls if b'"own":' in t]


def grade_calls(rn):
    return [(g, t) for g, t in rn.calls if b'"own":' not in t]


def fin(r):
    return {x["n"]: x for x in r["final"]}


def disagree(monkeypatch):
    """claim 1's default S2 grade (both graders agree on it) and a different grade."""
    base, _ = run(monkeypatch)
    d = rows_at(base, "s2", "gemini")[1]["grade"]
    return d, next(x for x in P.GRADES if x != d)


# ---- item 6: independence, S1 and S2 ----
def test_g3_both_graders_every_placed_claim_s1_and_s2(monkeypatch):
    r, rn = run(monkeypatch)
    for s in ("s1", "s2"):
        for g in ("opus", "gemini"):
            got = rows_at(r, s, g)
            assert sorted(got) == [1, 2, 3] and all(x["status"] == "graded" for x in got.values())
            assert f"{s}/{g}/0" in r["seals"]
    assert [g for g, _ in grade_calls(rn)] == ["opus", "gemini"] * 3  # s1, s2, s4 (claim 4 direct)
    assert not res_calls(rn) and r["tiebreak"] == []


def test_g3_grader2_never_sees_grader1_output(monkeypatch):
    r, rn = run(monkeypatch)
    want = [H.build(s, ns=ns)["calls"][0]["text"] for s, ns in (("s1", [1, 2, 3]), ("s2", [1, 2, 3]))]
    want.append(F.S4L.build_s4("p1", H.Paper(H.TEXT), H.claims(), H.recs(), H.opus(), ASM, [4])["calls"][0]["text"])  # r61 G4 shape
    assert [t for _, t in rn.calls] == [want[0], want[0], want[1], want[1], want[2], want[2]]
    for _, t in rn.calls:
        assert b"GRADES-END" not in t and b"SENTINEL" not in t and b"rubric_id" not in t


# ---- item 7: move-up together, nesting ----
def test_g3_either_grader_moves_both(monkeypatch):
    r, _ = run(monkeypatch, {"gemini": {"FAKE_L3_MOVEUP": {"2": "The proof is outside this paragraph."}}})
    for g in ("opus", "gemini"):
        assert sorted(rows_at(r, "s4", g)) == [2, 4]
    f = fin(r)
    assert f[2]["step"] == "s4" and f[1]["step"] == "s2" and f[4]["step"] == "s4"
    assert {(p["n"], p["step"], p["grader"]) for p in r["provisional"]} == {(2, "s1", "gemini"), (2, "s2", "gemini")}
    assert all(p["provisional"] is True for p in r["provisional"])


def test_g3_move_needs_a_stated_reason(monkeypatch):
    r, _ = run(monkeypatch, {"gemini": {"FAKE_L3_MOVEUP": {"2": "  "}}})
    assert rows_at(r, "s2", "gemini")[2]["move_up"] is True
    for g in ("opus", "gemini"):
        assert sorted(rows_at(r, "s4", g)) == [4]
    assert fin(r)[2]["step"] == "s2"


def test_g3_s3_then_s4_same_step_for_both(monkeypatch):
    rs = H.recs()
    p0, p2 = H.span(H.P0), H.span(H.P2)
    rs[1]["s3"] = [[p0[0], p2[1]]]
    r, _ = run(monkeypatch, {"gemini": {"FAKE_L3_MOVEUP": {"2": "Needs the lattice definition."}}}, rs=rs)
    for g in ("opus", "gemini"):
        assert sorted(rows_at(r, "s3", g)) == [2] and sorted(rows_at(r, "s4", g)) == [2, 4]
    assert fin(r)[2]["step"] == "s4"
    assert (2, "s3", "gemini") in {(p["n"], p["step"], p["grader"]) for p in r["provisional"]}


def test_g3_nesting_asserted(monkeypatch):
    for rec in H.recs():
        F.check_nesting(rec)
    rs = H.recs()
    rs[0]["s1"] = [H.span(H.P3)]
    with pytest.raises(F.Refusal):
        run(monkeypatch, rs=rs)


# ---- item 8: seal, reveal ----
def test_g3_reveal_only_when_all_sealed():
    st = F.State()
    st.seal("a", b"x")
    with pytest.raises(F.Refusal):
        st.reveal(["a", "b"])
    assert st.reveal(["a"]) == {"a": b"x"}


def test_g3_revealed_bytes_must_match_seal():
    st = F.State()
    st.seal("a", b"x")
    st._vault["a"] = b"y"
    with pytest.raises(F.Refusal):
        st.reveal(["a"])


# ---- item 8: resolution, through the flow ----
def test_g3_one_simultaneous_round_on_sealed_grades(monkeypatch):
    d, other = disagree(monkeypatch)
    env = {"opus": {"FAKE_L3_GRADE": {"1": other},
                    "FAKE_L3_RES": {"1": {"grade": d, "changed": True, "span": SPAN1, "reason": "The span decides it."}}}}
    r, rn = run(monkeypatch, env)
    rc = res_calls(rn)
    assert [g for g, _ in rc] == ["opus", "gemini"]  # one round, once, at the highest step only
    ls = dict(rc)
    assert [x["n"] for x in ls["opus"]] == [1] == [x["n"] for x in ls["gemini"]]
    o2 = rows_at(r, "s2", "opus")[1]
    assert ls["gemini"][0]["other"] == {"grade": other, "reason": o2["reason"]}  # sealed, not revised
    assert ls["opus"][0]["other"]["grade"] == d and ls["opus"][0]["own"]["grade"] == other
    for _, t in rn.calls:
        assert b"SENTINEL" not in t
    f = fin(r)
    assert f[1]["outcome"] == "resolved" and f[1]["grade"] == d and r["tiebreak"] == []


def test_g3_kept_grades_go_to_tiebreak(monkeypatch):
    d, other = disagree(monkeypatch)
    r, _ = run(monkeypatch, {"opus": {"FAKE_L3_GRADE": {"1": other}}})
    assert fin(r)[1]["outcome"] == "unresolved" and fin(r)[1]["grade"] is None and r["tiebreak"] == [1]


def test_g3_swap_is_unresolved(monkeypatch):
    d, other = disagree(monkeypatch)
    env = {"opus": {"FAKE_L3_GRADE": {"1": other},
                    "FAKE_L3_RES": {"1": {"grade": d, "changed": True, "span": SPAN1, "reason": "r"}}},
           "gemini": {"FAKE_L3_RES": {"1": {"grade": other, "changed": True, "span": SPAN1, "reason": "r"}}}}
    r, _ = run(monkeypatch, env)
    f = fin(r)
    assert f[1]["outcome"] == "unresolved" and f[1]["revised"] == {"opus": d, "gemini": other}
    assert r["tiebreak"] == [1]


def test_g3_unresolved_flag_goes_to_tiebreak(monkeypatch):
    d, other = disagree(monkeypatch)
    env = {"opus": {"FAKE_L3_GRADE": {"1": other},
                    "FAKE_L3_RES": {"1": {"grade": d, "changed": True, "span": SPAN1, "reason": "r"}}},
           "gemini": {"FAKE_L3_RES": {"1": {"unresolved": True, "reason": "The proof text is missing."}}}}
    r, _ = run(monkeypatch, env)
    assert fin(r)[1]["outcome"] == "unresolved" and r["tiebreak"] == [1]


# ---- item 8: resolution parser, binding to the pinned resolution format ----
OWN = {1: {"grade": "faithful", "reason": "r"}}
CTX = {1: H.P0 + H.P1}


def rrow(**kw):
    o = {"n": 1, "grade": "faithful", "changed": False, "span": "", "reason": "I keep it.", "unresolved": False}
    o.update(kw)
    return o


def res_bytes(rows, rid=None, end=1, p4=1):
    ls = [json.dumps(x, sort_keys=True) for x in rows] + [json.dumps({"rubric_id": rid or RID})]
    ls += ["RESOLUTION-END"] * end + [json.dumps({"p4": {"friction": ""}})] * p4
    return ("\n".join(ls) + "\n").encode("utf-8")


def pr(rows, **kw):
    log = []
    p = F.parse_resolution(res_bytes(rows, **kw), [1], RID, OWN, CTX, NORM, log, "opus", "s2")
    return p, log


def test_g3_res_keep_is_graded():
    p, log = pr([rrow()])
    assert p["call_error"] is None and p["rows"][1]["status"] == "graded"
    assert p["rows"][1]["grade"] == "faithful" and p["rows"][1]["span_check_fail"] is False and log == []


def test_g3_res_valid_change_accepted():
    p, log = pr([rrow(grade="wrong-modality", changed=True, span=SPAN1)])
    assert p["rows"][1]["grade"] == "wrong-modality" and p["rows"][1]["changed"] is True and log == []


def test_g3_res_changed_true_same_grade_invalid():
    p, _ = pr([rrow(changed=True, span=SPAN1)])
    assert p["rows"][1]["status"] == "grade-invalid" and p["rows"][1]["error"] == "changed-contradicts-grade"


def test_g3_res_changed_false_other_grade_invalid():
    p, _ = pr([rrow(grade="wrong-locator")])
    assert p["rows"][1]["status"] == "grade-invalid" and p["rows"][1]["error"] == "changed-contradicts-grade"


def test_g3_res_unresolved_needs_reason():
    p, _ = pr([rrow(unresolved=True, reason=" ")])
    assert p["rows"][1]["status"] == "grade-invalid" and p["rows"][1]["error"] == "unresolved-without-reason"
    p, _ = pr([rrow(unresolved=True, reason="The proof is missing.")])
    assert p["rows"][1]["status"] == "graded" and p["rows"][1]["unresolved"] is True


def test_g3_res_change_without_span_unchanged_and_logged():
    p, log = pr([rrow(grade="wrong-modality", changed=True, span="")])
    r = p["rows"][1]
    assert r["status"] == "graded" and r["grade"] == "faithful" and r["changed"] is False and r["span_check_fail"] is True
    assert log == [{"event": "span_check_fail", "step": "s2", "grader": "opus", "n": 1, "why": "empty-span"}]


def test_g3_res_span_not_in_context_unchanged_and_logged():
    p, log = pr([rrow(grade="wrong-modality", changed=True, span="induction on the rank")])
    r = p["rows"][1]
    assert r["grade"] == "faithful" and r["span_check_fail"] is True
    assert [x["why"] for x in log] == ["span-not-in-context"]


def test_g3_res_strict_contract():
    p, _ = pr([dict(rrow(), confidence=0.9)])
    assert p["rows"][1]["error"] == "keys-not-pinned"
    assert pr([rrow()], rid=RID + " (edited)")[0]["call_error"] == "rubric-id-mismatch"
    assert pr([rrow()], end=0)[0]["call_error"] == "resolution-end-count"
    assert pr([rrow()], end=2)[0]["call_error"] == "resolution-end-count"
    assert pr([rrow()], p4=2)[0]["call_error"] == "p4-count"
    assert pr([rrow()], p4=0)[0]["call_error"] == "p4-count"
    assert pr([rrow(), rrow()])[0]["rows"][1]["error"] == "duplicate-n"
    assert pr([])[0]["rows"][1]["error"] == "missing"
    assert pr([rrow(n=7)])[0]["call_error"] == "n-not-in-call"
    assert pr([rrow(grade="mostly-faithful")])[0]["rows"][1]["error"] == "unknown-grade"
    bad = F.parse_resolution(b"{not json\nRESOLUTION-END\n{}\n", [1], RID, OWN, CTX, NORM, [], "opus", "s2")
    assert bad["call_error"] == "unparseable-line"
    for row in (p, ):
        assert "p4" not in row["rows"][1]


# ---- G7 (packet #42 item 0b; cartan seq 1610 choice 2): resolution reasons reach the final row ----
def test_g7_final_row_carries_resolution_reasons_and_changed(monkeypatch):
    d, other = disagree(monkeypatch)
    ra = f"Moved to {d}: the span decides it; my sealed reason argued {other} from the wrong sentence."
    env = {"opus": {"FAKE_L3_GRADE": {"1": other},
                    "FAKE_L3_RES": {"1": {"grade": d, "changed": True, "span": SPAN1, "reason": ra}}},
           "gemini": {"FAKE_L3_RES": {"1": {"grade": other, "changed": True,
                                              "span": "This sentence is nowhere in the paper.",
                                              "reason": "rb argues the other grade"}}}}
    r, _ = run(monkeypatch, env)
    f = fin(r)[1]
    assert f["revised"] == {"opus": d, "gemini": d}
    assert (f.get("revised_reasons") or {}).get("opus") == ra, \
        "L60 property: the final row lost the changed grader's resolution reason"
    assert f.get("revised_changed") == {"opus": True, "gemini": False}, \
        "L61 property: a span_check_fail change (or no change) was recorded as a change"
    K = _load("r1.2a_l4_packet.py", "r1_2a_l4_packet_l3g7")
    sealed_g = rows_at(r, "s2", "gemini")[1]["reason"]
    got = sorted(json.dumps(c, sort_keys=True) for c in K.candidates("seed", "p1/1", r, 1))
    want = sorted(json.dumps(c, sort_keys=True) for c in ({"grade": d, "reason": ra},
                                                          {"grade": d, "reason": sealed_g}))
    assert got == want


# ---- L5 seat 2 (packet #48, spec L5 rev3 item 4): max_step and check_call ----
MOVE2 = {"gemini": {"FAKE_L3_MOVEUP": {"2": "The proof is outside this paragraph."}}}


class Hooks:
    def __init__(self):
        self.recs = []

    def before(self, paper_id, key):
        pass

    def after(self, paper_id, rec):
        self.recs.append(dict(rec))

    def clock(self):
        return 0.0


def run_s2(monkeypatch, env=MOVE2, rs=None, check_call=None, hooks=None):
    monkeypatch.setenv("FAKE_L3_RUBRIC_ID", RID)
    monkeypatch.delenv("FAKE_L3_MODE", raising=False)
    rn = Runner(env)
    r = F.run_paper("p1", H.Paper(H.TEXT), H.claims(), rs or H.recs(), [H.opus(), gem()], rn, F.State(),
                    RID, NORM, hooks, max_step="s2", check_call=check_call)
    return r, rn


def _s3_recs():
    rs = H.recs()
    p0, p2 = H.span(H.P0), H.span(H.P2)
    rs[1]["s3"] = [[p0[0], p2[1]]]
    return rs


def test_l5_s2_stops_after_s2_no_s3_s4_or_resolution(monkeypatch):
    r, rn = run_s2(monkeypatch, rs=_s3_recs())
    assert sorted(r["rows"]) == ["s1", "s2"], f"NAMED s2-runs-s3: steps graded {sorted(r['rows'])}"
    assert not res_calls(rn), "NAMED s2-runs-s3: a resolution call ran at max_step s2"
    assert len(grade_calls(rn)) == 4, f"NAMED s2-runs-s3: {len(grade_calls(rn))} grade calls, want S1+S2 x 2"
    assert rows_at(r, "s2", "gemini")[2]["move_up"] is True, "NAMED move-up-recorded"
    assert r["max_step"] == "s2" and r["stage_not_run"] == [2, 4]


def test_l5_stage_not_run_kept_apart_from_graded_and_incomplete(monkeypatch):
    r, _ = run_s2(monkeypatch)
    st = {c["n"]: c["status"] for c in r["census"]}
    assert st[2] == "stage-not-run" and st[4] == "stage-not-run", f"NAMED stage-not-run-counted-graded: {st}"
    assert st[1] == "graded" and st[3] == "graded"
    bs = r["strata"]["p1"]["by_status"]
    assert bs["stage-not-run"] == 2 and bs["graded"] == 2 and bs["incomplete"] == 0, f"NAMED stage-not-run-counted-graded: {bs}"
    assert 2 not in fin(r) and 4 not in fin(r), "NAMED stage-not-run-counted-graded: a left claim has a final row"
    assert r["halted"] is False


def test_l5_default_max_step_unchanged(monkeypatch):
    a, _ = run(monkeypatch, MOVE2)
    assert "max_step" not in a and sorted(a["rows"]) == ["s1", "s2", "s4"]


def test_l5_max_step_refusals(monkeypatch):
    with pytest.raises(F.Refusal):
        F.run_paper(
            "p1", H.Paper(H.TEXT), H.claims(), H.recs(), [H.opus(), gem()], Runner(), F.State(), RID, NORM,
            max_step="s3")
    with pytest.raises(F.Refusal):
        F.run_paper("p1", H.Paper(H.TEXT), H.claims(), H.recs(), [H.opus(), gem()], Runner(), F.State(), RID,
                    NORM, max_step="s4", check_call={"n": 2, "step": "s4", "stop": 10 ** 9})


def test_l5_check_call_one_claim_one_step_logged_check(monkeypatch):
    hk = Hooks()
    r, rn = run_s2(monkeypatch, rs=_s3_recs(), hooks=hk, check_call={"n": 1, "step": "s4", "stop": 10 ** 9})
    ck = r["check"]
    assert ck["stage"] == "check" and ck["step"] == "s4" and ck["resolved"] is False and ck["halted"] is None
    chk = [x for x in hk.recs if x["key"].startswith("check/")]
    assert len(chk) == 2, f"NAMED check-runs-second-claim: {len(chk)} check calls, want one per grader"
    assert all(x["stage"] == "check" for x in chk), f"NAMED check-logged-as-grade: {[x['stage'] for x in chk]}"
    assert all(x["stage"] == "grade" for x in hk.recs if not x["key"].startswith("check/"))
    for g, t in rn.calls[-2:]:
        ns = [json.loads(s)["n"] for s in t.decode("utf-8").splitlines()]
        assert ns == [1], f"NAMED check-runs-second-claim: check call carried claims {ns}"
    assert sorted(r["rows"]) == ["s1", "s2"], "NAMED check-in-result: the check step entered the rows"
    assert all(c["status"] != "graded" or c["n"] in (1, 3) for c in r["census"])
    assert not res_calls(rn), "NAMED check-resolved: a resolution ran"


def test_l5_check_call_needs_its_own_stop(monkeypatch):
    for bad in ({"n": 1, "step": "s4"}, {"n": 1, "step": "s4", "stop": 0}):
        try:
            r, _ = run_s2(monkeypatch, check_call=bad)
        except F.Refusal as e:
            assert "own stop" in str(e)
        else:
            pytest.fail(f"NAMED check-without-own-stop: accepted {bad}")
    with pytest.raises(F.Refusal):
        run_s2(monkeypatch, check_call={"n": 1, "step": "s2", "stop": 10 ** 9})
    r, rn = run_s2(monkeypatch, check_call={"n": 1, "step": "s4", "stop": 5})
    assert r["check"]["halted"] and not [k for k in r["check"]["keys"]], "NAMED check-own-stop-ignored"
    assert len(rn.calls) == 4


# ---- L5 seat 4 (packet #50, cartan seq 1682): s3-none / s3-oversize graded, S3 absent ----
RK = _load("r1.2a_rs_kappa.py", "r1_2a_rs_kappa_l3s4")
MOVE12 = {"gemini": {"FAKE_L3_MOVEUP": {"1": "The proof is outside this paragraph.",
                                        "2": "The proof is outside this paragraph."}}}


def _s3x_recs():
    """claim 2 s3-oversize carrying an S3 span (it must be ignored); claim 3 s3-none."""
    rs = H.recs()
    p0, p2 = H.span(H.P0), H.span(H.P2)
    rs[1].update(stratum="s3-oversize", s3=[[p0[0], p2[1]]])
    rs[2]["stratum"] = "s3-none"
    return rs


def test_s4_s3_strata_graded_at_s1_and_s2(monkeypatch):
    r, _ = run(monkeypatch, MOVE12, rs=_s3x_recs())
    for s in ("s1", "s2"):
        for g in ("opus", "gemini"):
            got = rows_at(r, s, g)
            assert 2 in got and 3 in got, f"NAMED s3-strata-not-graded: {s}/{g} graded {sorted(got)}"


def test_s4_s3_stratum_label_survives_to_census(monkeypatch):
    r, _ = run(monkeypatch, MOVE12, rs=_s3x_recs())
    st = {c["n"]: c["stratum"] for c in r["census"]}
    assert st[2] == "s3-oversize" and st[3] == "s3-none", f"NAMED s3-label-lost: census {st}"
    assert fin(r)[2]["stratum"] == "s3-oversize" and fin(r)[3]["stratum"] == "s3-none"


def test_s4_s3_oversize_span_never_graded_at_s3(monkeypatch):
    r, rn = run(monkeypatch, MOVE12, rs=_s3x_recs())
    assert "s3" not in r["rows"], f"NAMED s3-oversize-graded-at-s3: {r['rows'].get('s3')}"
    assert all(2 not in rows_at(r, "s3", g) for g in r["rows"].get("s3", {}))
    assert fin(r)[2]["step"] == "s4", f"NAMED s3-mover-not-sent-to-s4: final {fin(r)[2]}"


def test_s4_s3_mover_s4_grade_in_rule_counts_not_kappa_pool(monkeypatch):
    r, _ = run(monkeypatch, MOVE12, rs=_s3x_recs())
    for g in ("opus", "gemini"):
        assert 2 in rows_at(r, "s4", g), f"NAMED s3-mover-not-sent-to-s4: {g} s4 graded {sorted(rows_at(r, 's4', g))}"
    pp = [{"paper": "p1", "half": "in-sample", "chunked": False, "result": r}]
    c = RK.by_rule_counts(pp)["counts"]
    assert c["s3-oversize"] == 1 and c["s3-none"] == 1, f"NAMED s3-label-lost: by-rule {c}"
    cm = RK.conditional_move_up(pp, "s4")["halves"]["in-sample"]["unchunked"]
    assert cm["n"] == 1, f"NAMED s3-mover-pooled-in-kappa: conditional n {cm['n']}, want 1 (claim 1 only)"
    assert cm["by_rule"]["counts"]["s3-oversize"] == 1
