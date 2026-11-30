"""Tests for analysis_r11_a8.py (amendment 8). Run: python3 -I test_analysis_r11_a8.py (under boxrun)."""
import copy, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analysis_r11 as an  # noqa: E402
import analysis_r11_a8 as a8  # noqa: E402
import test_analysis_r11 as T  # noqa: E402

RUN1 = HERE.parent
NONE = {}


def _raises(fn):
    try:
        fn()
    except SystemExit as e:
        return str(e)
    return None


def test_a_full_coverage_equals_frozen():
    b = T._bundle(checker_flip=False)
    ref = an.analyse(b, RUN1, B=300)
    got = a8.analyse_a8(b, RUN1, B=300, excl_v=NONE, excl_c=NONE)["with_W1820708574"]
    assert got["kappa_both_graded"] == ref["kappa_120"]
    assert got["kappa_without_W7160385925"] == ref["kappa_without_W7160385925"]
    assert got["audit"]["confirmed_by_both"] == ref["audit"]["confirmed_by_both"]
    assert got["audit"]["g2_pass"] == ref["audit"]["g2_pass"]
    assert got["precision_headline"]["arms"] == ref["precision_headline"]["arms"]
    assert got["predictions"]["P1"] == ref["predictions"]["P1"]
    assert got["decision"]["outcome"] == ref["decision"]["outcome"]


def _drop_paper_verifier(b, p):
    b = copy.deepcopy(b); b["verifier"].pop(p); return b


def test_b_unnamed_missing_claim_aborts():
    b = T._bundle()
    p, n = b["double_graded"][0]
    b2 = copy.deepcopy(b); b2["verifier"][p].pop(str(n))
    assert "verifier gaps != named" in (_raises(lambda: a8.analyse_a8(b2, RUN1, B=20, excl_v=NONE, excl_c=NONE)) or "")


def test_c_named_exclusion_present_aborts():
    b = T._bundle()
    p = b["double_graded"][0][0]
    msg = _raises(lambda: a8.analyse_a8(b, RUN1, B=20, excl_v={p: "x"}, excl_c=NONE))
    assert msg and "verifier gaps != named" in msg


def test_c2_named_exclusion_works_when_absent():
    b = T._bundle()
    p = b["double_graded"][0][0]
    b2 = _drop_paper_verifier(b, p)
    b2["audit"] = [a for a in b2["audit"] if a["paper"] != p]
    for s in ("labeller_a", "labeller_b"):
        b2["audit_labellers"][s]["records"] = [r for r in b2["audit_labellers"][s]["records"] if r["paper"] != p]
    r = a8.analyse_a8(b2, RUN1, B=20, excl_v={p: "x"}, excl_c=NONE)["with_W1820708574"]
    assert r["coverage"]["both_graded"] == 120 - sum(1 for c in b["double_graded"] if c[0] == p)


def test_d_short_sha_voids_g2():
    b = T._bundle(a_sha="f950c385…ed23")
    r = a8.analyse_a8(b, RUN1, B=20, excl_v=NONE, excl_c=NONE)["with_W1820708574"]
    assert r["audit"]["g2_pass"] == "void" and r["audit"]["labeller_parity"]["labeller_a"]["status"] == "void"


def test_e_partial_labeller_b_reads_inconclusive():
    b = T._bundle()
    b["audit_labellers"]["labeller_b"]["records"] = b["audit_labellers"]["labeller_b"]["records"][:8]
    r = a8.analyse_a8(b, RUN1, B=20, excl_v=NONE, excl_c=NONE)["with_W1820708574"]
    assert r["audit"]["usable_both_labellers"] == 8 and r["audit"]["g2_pass"] is None
    assert r["audit"]["g2_reading"].startswith("inconclusive (8 of 20")


if __name__ == "__main__":
    fails = 0
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            try:
                f(); print("PASS", k)
            except Exception as e:
                fails += 1; print("FAIL", k, repr(e)[:300])
    sys.exit(1 if fails else 0)
