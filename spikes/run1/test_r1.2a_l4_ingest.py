"""Tests for line L4 items 4, 5, 7, 8 (packet #41; spec L4 rev3): r1.2a_l4_ingest.py on fake
dispatch logs over real packet files. Run ONLY under boxrun. L3_REPO names the git repo holding
the pinned normalise (default: this checkout)."""
import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FX = _load("fake_l4.py", "fake_l4_in")
A = _load("r1.2a_l4_audit.py", "r1_2a_l4_audit_it")
K = _load("r1.2a_l4_packet.py", "r1_2a_l4_packet_it")
I = _load("r1.2a_l4_ingest.py", "r1_2a_l4_ingest_t")
NORM = I.load_normalise(FX.H.REPO)
SEED = "l4-ingest-seed"
TB = ["pA/2", "pA/3", "pB/2", "pB/3"]
AUDIT = ["pA/1", "pB/4"]
MODULES = ("r1.2a_l4_audit.py", "r1.2a_l4_packet.py", "r1.2a_l4_ingest.py")


def iid(cid):
    return hashlib.sha256((SEED + "item" + cid).encode("utf-8")).hexdigest()[:12]


def setup(tmp_path):
    d = tmp_path / "pk"
    K.write_packets(d, SEED, K.build(SEED, FX.papers(), AUDIT))
    man = json.loads((d / "manifest.json").read_bytes())
    return d, {e["id"]: e["sha256"] for e in man["items"]}


def run(tmp_path, d, recs):
    log = tmp_path / "dispatch.jsonl"
    FX.write_log(log, recs)
    return I.ingest(log, d, NORM)


def rec(sha, cid, **over):
    return FX.record(iid(cid), sha[iid(cid)], **over)


def by_id(res):
    return {v["id"]: v for v in res["verdicts"]}


def test_g4_grade_stands_claim_mapped_dispatch_recorded(tmp_path):
    d, sha = setup(tmp_path)
    recs = [rec(sha, c, dispatch_sha256=f"{k:064x}") for k, c in enumerate(TB + AUDIT)]
    res = run(tmp_path, d, recs)
    assert res["refused"] == [] and res["accepted_n"] == 6
    v = by_id(res)
    for k, c in enumerate(TB + AUDIT):
        x = v[iid(c)]
        assert x.get("claim") == c
        assert x.get("grade") == "wrong-modality"  # neither candidate: the adjudicator's grade stands
        assert x.get("dispatch_sha256") == f"{k:064x}"
        assert x.get("model") == "adjudicator-test" and x.get("settings") == {"temperature": 0}


@pytest.mark.parametrize("why,over", [
    ("no-reason", {"reason": ""}),
    ("no-reason", {"reason": FX.DROP}),
    ("grade-outside-six", {"grade": "bogus"}),
    ("packet-sha-mismatch", {"packet_sha256": "0" * 64}),
    ("no-dispatch-sha", {"dispatch_sha256": ""}),
    ("no-dispatch-sha", {"dispatch_sha256": FX.DROP}),
])
def test_g4_refused_and_logged_never_defaulted(tmp_path, why, over):
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [rec(sha, "pA/2", **over), rec(sha, "pA/3")])
    assert res["refused"] == [{"line": 1, "id": iid("pA/2"), "why": why}]
    assert list(by_id(res)) == [iid("pA/3")]


def test_g4_unknown_id_refused(tmp_path):
    d, sha = setup(tmp_path)
    try:
        res = run(tmp_path, d, [FX.record("000000000000", sha[iid("pA/2")]), rec(sha, "pA/3")])
    except KeyError as e:
        pytest.fail(f"I7 property: unknown id not refused; ingest read past it and raised KeyError {e}")
    assert res["refused"] == [{"line": 1, "id": "000000000000", "why": "unknown-id"}]
    assert list(by_id(res)) == [iid("pA/3")]


def test_g4_duplicate_id_every_record_refused(tmp_path):
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [rec(sha, "pA/2"), rec(sha, "pA/3"), rec(sha, "pA/2", grade="faithful")])
    assert [(r["line"], r["why"]) for r in res["refused"]] == [(1, "duplicate-id"), (3, "duplicate-id")]
    assert list(by_id(res)) == [iid("pA/3")]


def test_g4_grade_evidence_missing_refused_never_mapped_to_flag(tmp_path):
    """cartan seq 1583 (2): an adjudicator writing grade "evidence_missing" is REFUSED as a grade
    outside the six and never mapped to the evidence_missing flag."""
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [rec(sha, "pA/2", grade="evidence_missing"), rec(sha, "pA/3")])
    assert res["refused"] == [{"line": 1, "id": iid("pA/2"), "why": "grade-outside-six"}]
    assert iid("pA/2") not in by_id(res)
    assert res["counts"]["evidence_missing"] == 0


def test_g4_evidence_missing_field_counted_never_lost(tmp_path):
    """cartan seq 1583 (1): a non-empty evidence_missing is kept and counted, never refused or dropped."""
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [rec(sha, "pA/2", grade="not-in-paper", evidence_missing="needs Table 3"),
                            rec(sha, "pA/3")])
    assert res["refused"] == []
    v = by_id(res)
    assert iid("pA/2") in v, "I2 property: a record with evidence_missing set was dropped"
    assert v[iid("pA/2")].get("evidence_missing") == "needs Table 3"
    assert v[iid("pA/2")].get("grade") == "not-in-paper"
    assert res["counts"]["evidence_missing"] == 1


def test_g4_span_check_fail_counted_grade_stands(tmp_path):
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [
        rec(sha, "pA/2", reason='"Every zorbic lattice is finite" is stated'),
        rec(sha, "pA/3", reason='"zorbic lattices are infinite" is claimed'),
        rec(sha, "pB/2", reason="no quoted span here"),
    ])
    v = by_id(res)
    assert len(v) == 3
    assert v[iid("pA/2")].get("span_check") == "ok"
    assert v[iid("pA/3")].get("span_check") == "fail"
    assert v[iid("pB/2")].get("span_check") == "none"
    assert v[iid("pA/3")].get("grade") == "wrong-modality"
    assert res["counts"]["span_check_fail"] == 1


def test_g5_rule_questions_logged_never_block_proves_predicts_apart(tmp_path):
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [
        rec(sha, "pA/2", rule_question=True, rule_question_text="does 'proves' cover a sketch?"),
        rec(sha, "pA/3", rule_question=True, rule_question_text="is a corollary a definition?"),
        rec(sha, "pB/2"),
    ])
    v = by_id(res)
    assert len(v) == 3 and all(x.get("grade") == "wrong-modality" for x in v.values())
    assert res["rule_question_log"] == [
        {"id": iid("pA/2"), "text": "does 'proves' cover a sketch?"},
        {"id": iid("pA/3"), "text": "is a corollary a definition?"}]
    assert res["counts"]["rule_questions"] == 2
    assert res["counts"]["rule_questions_proves_predicts"] == 1


def test_g4_verdicts_committed_check(tmp_path):
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [rec(sha, c) for c in TB])
    out = tmp_path / "v"
    out.mkdir()
    assert I.verdicts_committed(out) is False
    h = I.write_verdicts(out, res)
    assert (out / "verdicts.sha256").exists(), "I4 property: verdicts.sha256 not written with verdicts.json"
    assert (out / "verdicts.sha256").read_text() == f"{h}  verdicts.json\n"
    assert h == hashlib.sha256((out / "verdicts.json").read_bytes()).hexdigest()
    assert I.verdicts_committed(out) is True
    (out / "verdicts.json").write_bytes(b"{}\n")
    assert I.verdicts_committed(out) is False
    (out / "verdicts.sha256").unlink()
    assert I.verdicts_committed(out) is False


def test_g7_no_statistic_threshold_or_exit_code_in_modules():
    for f in MODULES:
        src = (HERE / f).read_text(encoding="utf-8")
        assert not re.search(r"(?i)(kappa|κ)\w*\s*(==|<=|>=|=|<|>)\s*[-0-9.]", src), f
        assert "sys.exit" not in src and not re.search(r"(?<![\w.])exit\(", src), f
        assert not re.search(r"(?i)def \w*(kappa|analysis)", src), f


def _pipeline(base):
    base.mkdir()
    A.write_preselection(base / "audit-preselection.json", SEED, FX.census(), [base / "grading.json"])
    K.write_packets(base / "pk", SEED, K.build(SEED, FX.papers(), AUDIT))
    man = json.loads((base / "pk" / "manifest.json").read_bytes())
    sha = {e["id"]: e["sha256"] for e in man["items"]}
    FX.write_log(base / "dispatch.jsonl", [rec(sha, c, reason='"Every zorbic" holds') for c in TB + AUDIT])
    I.write_verdicts(base, I.ingest(base / "dispatch.jsonl", base / "pk", NORM))
    return {str(p.relative_to(base)): p.read_bytes() for p in sorted(base.rglob("*")) if p.is_file()}


def test_g8_two_runs_byte_identical(tmp_path):
    a, b = _pipeline(tmp_path / "a"), _pipeline(tmp_path / "b")
    assert a == b
    for name, data in a.items():
        print(f"L4 DETERMINISM {hashlib.sha256(data).hexdigest()}  {name}")


def test_g4_span_check_none_counted_visibly(tmp_path):
    d, sha = setup(tmp_path)
    res = run(tmp_path, d, [
        rec(sha, "pA/2", reason='"Every zorbic lattice is finite" is stated'),
        rec(sha, "pB/2", reason="no quoted span here"),
        rec(sha, "pB/3", reason="also no quote at all"),
    ])
    assert res["counts"].get("span_check_none") == 2, \
        "I14 property: adjudicator reasons with no quote are not counted as span_check none"
    assert res["counts"]["span_check_fail"] == 0
