#!/usr/bin/env python3
"""Tests for l1_ingest.py (round 1.1 L1 ingest). Plain script; prints ALL PASS at the end.

Fixtures are built in a temp dir by code (no model or API call). The pinned parser is loaded the
real way (git show 4448e85 + sha check) in every test that ingests an L1 dir.
Mutants: each is a text substitution of l1_ingest.py, loaded from a temp copy; KILLED iff at least
one test fails against it.
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import escalation_router  # noqa: E402

RUN1 = HERE.parent
SRC = HERE / "l1_ingest.py"
RUBRIC_SHA = "f950c385c016e8c0b23b6e8e8941d0448fcb049a31eb7fa404f3ed7f1b4eed23"
RUBRIC_ID = (RUN1 / "vocab" / "relation-rubric-v1.txt").read_text(encoding="utf-8").splitlines()[0]
VER_PROMPT = "6d417edb1ea05eb3c9870208a479d7c523c2b02c71969a3377fbd3b668176289"
CHK_PROMPT = "cc4c6c2fd740cac29829921c9d1f0ecbef50b85668137ff9dca021a096ac8803"
B1 = "W1820708574"
PA, PX = "WFIXA", "WFIXINC"

# known answer: PA (v2): 3 claims, doubt {2}; B1 (batch 1): 3 claims, doubts {1, 3};
# PX (v2): budget-incomplete (3 calls), its doubts never in the list.
VGRADES = {PA: [("faithful", False), ("wrong-relation", True), ("faithful", False)],
           B1: [("not-in-paper", True), ("faithful", False), ("wrong-locator", True)],
           PX: [("faithful", True), ("faithful", False), ("faithful", False)]}
L1GRADES = {PA: ["wrong-modality", "faithful", "wrong-direction"],    # n=2 -> faithful (split vs verifier)
            B1: ["not-in-paper", "faithful", "faithful"]}               # n=1 agrees, n=3 splits
DOUBTS = {PA: [2], B1: [1, 3]}


def verifier_out(gs):
    ls = [json.dumps({"n": i + 1, "grade": g, "reason": "r", "doubt": d, "doubt_reason": "why" if d else ""})
          for i, (g, d) in enumerate(gs)]
    ls += [json.dumps({"rubric_id": RUBRIC_ID}), "GRADES-END",
           json.dumps({"p4": {k: "" for k in ("friction", "doubt", "missing_context", "proposed_change",
                                               "process_observation")}})]
    return "\n".join(ls) + "\n"


def l1_answer(gs, drop=(), fenced=False):
    ls = [json.dumps({"n": i + 1, "grade": g, "reason": "r"}) for i, g in enumerate(gs) if i + 1 not in drop]
    ls.append("GRADES-END")
    if fenced:
        ls = ["```json"] + ls + ["```"]
    return "\n".join(ls) + "\n"


def make_fixture(l1=True, fenced_b1=True, drop_pa=(), pa_answer=None, omit_l1=()):
    d = Path(tempfile.mkdtemp(prefix="l1fix_"))
    gi, v2, b1d, l1d = d / "gi", d / "v2", d / "b1", d / "l1"
    for x in (gi, v2, b1d):
        x.mkdir()
    for p in VGRADES:
        claims = [json.dumps({"n": n, "subject": "s"}) for n in (1, 2, 3)]
        (gi / f"{p}.grader_input.txt").write_text("text\n## Claims\n\n" + "\n".join(claims) + "\n")
    for p, where, calls, tot in ((PA, v2, 2, 90_000), (PX, v2, 3, 133_289), (B1, b1d, 2, 85_505)):
        (where / f"{p}.out").write_text(verifier_out(VGRADES[p]))
        (where / f"{p}.meta.json").write_text(json.dumps({"paper": p, "api_calls": calls, "sum_all": tot,
                                                          "rubric_sha": RUBRIC_SHA, "prompt_sha": VER_PROMPT}))
    (d / "doubts.json").write_text(json.dumps(DOUBTS))
    if l1:
        l1d.mkdir()
        for p in (PA, B1, PX):   # PX has an L1 answer on disk too: it must never be read
            if p in omit_l1:
                continue
            gs = L1GRADES.get(p, ["faithful"] * 3)
            txt = (pa_answer if (p == PA and pa_answer is not None) else
                   l1_answer(gs, drop=drop_pa if p == PA else (), fenced=(fenced_b1 and p == B1)))
            (l1d / f"{p}.answer_RAW.txt").write_text(txt)
            (l1d / f"{p}.meta.json").write_text(json.dumps({"label": p, "run_index": None, "rubric_sha": RUBRIC_SHA,
                                                            "prompt_sha": CHK_PROMPT, "rater": "gemini-checker-v1"}))
    return d


def run_fixture(m, d):
    return m.ingest(d / "doubts.json", d / "v2", d / "b1" / f"{B1}.out", d / "l1", grader_inputs_dir=d / "gi")


def expect_raise(exc, fn):
    try:
        fn()
    except exc as e:
        return str(e)
    except Exception as e:  # wrong exception type is a failure
        raise AssertionError(f"expected {exc.__name__}, got {type(e).__name__}: {e}")
    raise AssertionError(f"expected {exc.__name__}, nothing raised")


# ---------------- tests ----------------

def t_known_answer(m):
    d = make_fixture()
    items, s = run_fixture(m, d)
    got = {(i["id"][0], i["id"][1]): (i["l0"], i["verifier"]["grade"], i["verifier"]["doubt"],
                                      i["l1"]["grade"] if i["l1"] else None) for i in items}
    want = {(PA, 1): ("ok", "faithful", False, None), (PA, 2): ("ok", "wrong-relation", True, "faithful"),
            (PA, 3): ("ok", "faithful", False, None),
            (B1, 1): ("ok", "not-in-paper", True, "not-in-paper"), (B1, 2): ("ok", "faithful", False, None),
            (B1, 3): ("ok", "wrong-locator", True, "faithful")}
    assert got == want, got
    r = escalation_router.route_all(items)
    st = {tuple(x["id"]): (x["status"], x["at"]) for x in r["results"]}
    assert st[(B1, 1)] == ("settled", "L1") and st[(PA, 2)] == ("pending", "L2") and st[(B1, 3)] == ("pending", "L2")
    assert st[(PA, 1)] == ("settled", "L0")
    assert s["counts"] == {"verifier_items": 6, "l0_ok_items": 6, "doubted": 3, "l1_graded": 3, "papers": 2,
                           "l1_l0_reject_items": 0, "l1_l0_reject_papers": 0}, s["counts"]
    assert s["counts_without_" + B1] == {"verifier_items": 3, "l0_ok_items": 3, "doubted": 1, "l1_graded": 1,
                                         "papers": 1, "l1_l0_reject_items": 0, "l1_l0_reject_papers": 0}
    assert s["run_validity"]["status"] == "valid" and s["l1_status"] == "ingested" and s["l1_l0_reject"] == []


def t_set_equality_holds(m):
    items, _ = run_fixture(m, make_fixture())
    graded = {(i["id"][0], i["id"][1]) for i in items if i["l1"] is not None}
    assert graded == {(p, n) for p, ns in DOUBTS.items() for n in ns}


def assert_pa_l1_reject(m, d, reason_part):
    items, s = run_fixture(m, d)   # must not raise
    assert [r["paper"] for r in s["l1_l0_reject"]] == [PA], s["l1_l0_reject"]
    assert reason_part in s["l1_l0_reject"][0]["reason"] and s["l1_l0_reject"][0]["doubted_n"] == [2]
    it = {tuple(i["id"]): i for i in items}
    assert it[(PA, 2)]["l1"] is None and it[(B1, 1)]["l1"] == {"grade": "not-in-paper"}
    st = {tuple(x["id"]): (x["status"], x["at"]) for x in escalation_router.route_all(items)["results"]}
    assert st[(PA, 2)] == ("pending", "L1"), st[(PA, 2)]
    assert s["counts"]["l1_l0_reject_items"] == 1 and s["counts"]["l1_l0_reject_papers"] == 1
    assert s["counts_without_" + B1]["l1_l0_reject_items"] == 1 and s["counts"]["l1_graded"] == 2


def t_dropped_doubted_claim_raises(m):
    # (a) the answer omits doubted n=2: the pinned parser refuses it (n-set) -> an L1 L0 reject, named
    assert_pa_l1_reject(m, make_fixture(drop_pa=(2,)), "n-set mismatch")

    # (b) a SUCCESSFUL parse that lacks a doubted n still raises (injected parser)
    def parse_without_2(text, ns):   # drops n=2 from PA's answer only (PA's n=1 is wrong-modality)
        return {n: "faithful" for n in ns if not (n == 2 and "wrong-modality" in text)}, False
    d = make_fixture()
    msg = expect_raise(m.L1AnswerError, lambda: m.ingest(d / "doubts.json", d / "v2", d / "b1" / f"{B1}.out",
                                                         d / "l1", grader_inputs_dir=d / "gi", parse=parse_without_2))
    assert PA in msg and "n=2" in msg, msg


def t_one_ended_fence_rejects(m):
    # real-data shape (contextus-spike caf58d2): opens ```json, never closes. Frozen parser refuses it.
    txt = "```json\n" + l1_answer(L1GRADES[PA])
    assert_pa_l1_reject(m, make_fixture(pa_answer=txt), "not JSON")


def t_rejected_answer_with_void_meta_raises(m):
    d = make_fixture(pa_answer="```json\n" + l1_answer(L1GRADES[PA]))
    (d / "l1" / f"{PA}.meta.json").write_text(json.dumps({"label": PA, "rubric_sha": "0" * 64, "prompt_sha": CHK_PROMPT}))
    expect_raise(m.L1ParityVoid, lambda: run_fixture(m, d))


def t_missing_doubted_paper_raises(m):
    # a doubted paper's whole L1 answer is absent: the set-equality check names the missing claims
    msg = expect_raise(m.L1SetMismatch, lambda: run_fixture(m, make_fixture(omit_l1=(B1,))))
    assert f"('{B1}', 1)" in msg and f"('{B1}', 3)" in msg, msg


def t_extra_l1_claim_not_read(m):
    # PA's answer grades n=1 and n=3 too (not doubted), and PX has an answer: none of it is read
    items, _ = run_fixture(m, make_fixture())
    assert all(i["l1"] is None for i in items if not i["verifier"]["doubt"])
    assert not any(i["id"][0] == PX for i in items)
    escalation_router.route_all(items)   # the router refuses escalation records on non-doubted items


def t_fenced_parses(m):
    items, s = run_fixture(m, make_fixture(fenced_b1=True))
    assert s["defenced"] == 1 and s["l1_meta"][B1]["defenced"] is True and s["l1_meta"][PA]["defenced"] is False
    _, s2 = run_fixture(m, make_fixture(fenced_b1=False))
    assert s2["defenced"] == 0


def t_non_json_rejects(m):
    # per the coordinator's ruling, a pinned-parser rejection is an L1 L0 reject (recorded), not a raise
    assert_pa_l1_reject(m, make_fixture(pa_answer="I think n=2 is faithful.\n"), "GRADES-END")
    assert_pa_l1_reject(m, make_fixture(
        pa_answer='{"n": 1, "grade": "faithful", "reason": "r"}\nnot json\nGRADES-END\n'), "not JSON")


def t_budget_incomplete_excluded(m):
    items, s = run_fixture(m, make_fixture())
    assert not any(i["id"][0] == PX for i in items)
    assert [b["paper"] for b in s["budget_incomplete"]] == [PX], s["budget_incomplete"]
    # sum_all over the stop alone also excludes
    d = make_fixture()
    (d / "v2" / f"{PX}.meta.json").write_text(json.dumps({"paper": PX, "api_calls": 2, "sum_all": 110_001,
                                                          "rubric_sha": RUBRIC_SHA, "prompt_sha": VER_PROMPT}))
    _, s = run_fixture(m, d)
    assert [b["paper"] for b in s["budget_incomplete"]] == [PX]
    # exactly at the stop counts
    (d / "v2" / f"{PX}.meta.json").write_text(json.dumps({"paper": PX, "api_calls": 2, "sum_all": 110_000,
                                                          "rubric_sha": RUBRIC_SHA, "prompt_sha": VER_PROMPT}))
    expect_raise(m.DoubtListMismatch, lambda: run_fixture(m, d))   # PX now counts; its doubt is not listed


def t_b1_included_and_only_b1(m):
    items, _ = run_fixture(m, make_fixture())
    assert sum(i["id"][0] == B1 for i in items) == 3
    d = make_fixture()
    shutil.copy(d / "b1" / f"{B1}.out", d / "b1" / "W1665497193.out")
    expect_raise(m.VerifierInputError, lambda: m.ingest(d / "doubts.json", d / "v2", d / "b1" / "W1665497193.out",
                                                        d / "l1", grader_inputs_dir=d / "gi"))


def t_void_surfaces(m):
    d = make_fixture(l1=False)
    (d / "v2" / f"{PA}.meta.json").write_text(json.dumps({"paper": PA, "api_calls": 2, "sum_all": 1,
                                                          "rubric_sha": "0" * 64, "prompt_sha": VER_PROMPT}))
    items, s = run_fixture(m, d)
    assert s["l0_void_papers"] == [PA] and s["run_validity"]["status"] == "void"
    assert all(i["l0"] == "void" for i in items if i["id"][0] == PA)


def t_l1_parity_void(m):
    d = make_fixture()
    (d / "l1" / f"{PA}.meta.json").write_text(json.dumps({"label": PA, "rubric_sha": RUBRIC_SHA, "prompt_sha": "x"}))
    expect_raise(m.L1ParityVoid, lambda: run_fixture(m, d))


def t_parser_pin(m):
    real = m.git_show_bytes()
    m.load_pinned_parser(real)   # the pinned bytes load
    expect_raise(m.ParserPinError, lambda: m.load_pinned_parser(real + b"\n# tampered\n"))
    expect_raise(m.ParserPinError, lambda: m.load_pinned_parser(real, pin="0" * 64))


def t_real_inputs_no_l1(m):
    rr = RUN1 / "s5_r1.1_run"
    items, s = m.ingest(rr / "verifier_doubts_all_r11.json", rr / "verifier_v2", rr / "verifier" / f"{B1}.out",
                        Path(tempfile.mkdtemp()) / "absent_l1")
    assert len(items) == 367, len(items)
    assert sum(i["verifier"]["doubt"] for i in items) == 78
    assert all(i["l0"] == "ok" for i in items), s["l0_reject_papers"] + s["l0_void_papers"]
    assert [b["paper"] for b in s["budget_incomplete"]] == ["W4235693166"], s["budget_incomplete"]
    assert s["counts"]["papers"] == 19 and s["counts"]["l1_graded"] == 0
    r = escalation_router.route_all(items)
    assert r["summary"]["pending"]["L1"] == 78 and r["summary"]["settled"] == 367 - 78, r["summary"]
    wo = s["counts_without_" + B1]
    assert wo["verifier_items"] == 367 - sum(i["id"][0] == B1 for i in items)
    assert wo["doubted"] == 78 - 4


TESTS = [t_known_answer, t_set_equality_holds, t_dropped_doubted_claim_raises, t_missing_doubted_paper_raises,
         t_one_ended_fence_rejects, t_rejected_answer_with_void_meta_raises,
         t_extra_l1_claim_not_read, t_fenced_parses, t_non_json_rejects, t_budget_incomplete_excluded,
         t_b1_included_and_only_b1, t_void_surfaces, t_l1_parity_void, t_parser_pin, t_real_inputs_no_l1]

MUTANTS = {
    "M1 doubt filter removed": ("        for n in sorted(doubts[paper]):\n", "        for n in sorted(grades):\n"),
    "M2 set-equality check removed": ("        check_set_equality(graded, doubts, rejected)\n", "        pass\n"),
    "M3 budget-incomplete exclusion removed": ("        if calls > MAX_API_CALLS or total > PER_RUN_STOP:\n",
                                               "        if False:\n"),
    "M4 parser pin check bypassed": ("    if got != pin:\n", "    if False:\n"),
    "M5 L1 reject turned back into a raise": (
        '            print(f"!!! L1 L0 REJECT: {paper}: {e} -- doubted items stay pending at L1", file=sys.stderr)\n',
        "            raise L1AnswerError(f\"{paper}: {e}\")\n"),
    "M6 L1 reject treated as settled": (
        '                it["l1"] = None   # L1 L0 reject: unusable, never repaired -> pending at L1\n',
        '                it["l1"] = {"grade": it["verifier"]["grade"]}\n'),
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_suite(m, verbose):
    fails = []
    for t in TESTS:
        try:
            t(m)
            if verbose:
                print(f"PASS {t.__name__}")
        except Exception as e:
            fails.append(t.__name__)
            if verbose:
                print(f"FAIL {t.__name__}: {type(e).__name__}: {e}")
                traceback.print_exc()
    return fails


def main():
    fails = run_suite(load(SRC, "l1_ingest_real"), verbose=True)
    src = SRC.read_text(encoding="utf-8")
    here_line = "HERE = Path(__file__).resolve().parent\n"
    survived = []
    for name, (old, new) in MUTANTS.items():
        assert src.count(old) == 1 and src.count(here_line) == 1, f"mutant {name} does not apply exactly once"
        msrc = src.replace(old, new).replace(here_line, f"HERE = Path({str(HERE)!r})\n")
        tmp = Path(tempfile.mkdtemp(prefix="l1mut_")) / "l1_ingest_mut.py"
        tmp.write_text(msrc, encoding="utf-8")
        mf = run_suite(load(tmp, "l1_ingest_mut"), verbose=False)
        verdict = "KILLED" if mf else "SURVIVED"
        print(f"{verdict} {name} (failing tests: {', '.join(mf) or 'none'})")
        if not mf:
            survived.append(name)
    if fails or survived:
        print(f"FAILURES: tests {fails}, survived mutants {survived}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
