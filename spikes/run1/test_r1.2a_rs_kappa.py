"""Tests for r1.2a_rs_kappa.py (packet #44, spec L4 item 6). Run ONLY under boxrun with
--import-mode=importlib; L3_REPO names the git repo holding commit 7163c7f. Every expected value
below is hand-computed (shown in the comments), never taken from the module under test."""
import ast
import importlib.util
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


K = _load("r1.2a_rs_kappa.py", "r1_2a_rs_kappa_t")
F, WR, WD, NIP = "faithful", "wrong-relation", "wrong-direction", "not-in-paper"
X = pytest.approx


def row(n, g, mu=False):
    if g is None:
        return {"n": n, "status": "grade-invalid", "error": "x"}
    return {"n": n, "status": "graded", "grade": g, "reason": "r", "move_up": mu, "move_up_reason": "m" if mu else ""}


def paper(pid, half, chunked, steps, census, final=()):
    rows = {s: {"A": [row(n, v[0]) for n, v in sorted(d.items())],
                "B": [row(n, v[1]) for n, v in sorted(d.items())]} for s, d in steps.items()}
    cen = [{"paper": pid, "n": n, "stratum": st, **({"reason": rs} if rs else {})} for n, (st, rs) in sorted(census.items())]
    return {"paper": pid, "half": half, "chunked": chunked,
            "result": {"paper": pid, "graders": ["A", "B"], "rows": rows, "final": list(final), "census": cen}}


# Q1 S1: binary a=1,1,1,0,0,0 b=1,1,0,0,0,1: po=4/6, pe=.5*.5+.5*.5=.5, kappa=1/3.
# six-category: po=3/6; A {F3,WR1,NIP1,WD1}, B {F3,WR3}; pe=(9+3)/36=1/3; kappa6=(1/2-1/3)/(2/3)=1/4.
Q1_S1 = {1: (F, F), 2: (F, F), 3: (F, WR), 4: (WR, WR), 5: (NIP, WR), 6: (WD, F), 7: (F, WR)}
Q1_CEN = {**{n: ("placed", None) for n in (1, 2, 3, 4, 5, 6, 8, 9)}, 7: ("s4-direct", "r-a"),
          10: ("s3-oversize", None), 11: ("s3-none", None), 12: ("s4-direct", "r-b")}
Q1_S3 = {8: (F, F), 9: (F, WR), 10: (WR, WR), 11: (F, NIP)}
# a final row whose REVISED grades differ from the sealed ones (sealed must win).
Q1_FINAL = [{"n": 3, "step": "s1", "grade": WR, "outcome": "resolved", "revised": {"A": WR, "B": WR}}]


def fixture():
    q1 = paper("Q1", "in-sample", False, {"s1": Q1_S1, "s3": Q1_S3}, Q1_CEN, Q1_FINAL)
    # Q2 out-of-sample: a=1,0,1 b=1,0,0: po=2/3, pe=2/9+2/9=4/9, kappa=(2/9)/(5/9)=0.4
    q2 = paper("Q2", "out-of-sample", False, {"s1": {1: (F, F), 2: (WR, WR), 3: (F, NIP)}},
               {n: ("placed", None) for n in (1, 2, 3)})
    # Q3 in-sample CHUNKED: a=1,0 b=1,1: po=.5, pe=.5, kappa=0
    q3 = paper("Q3", "in-sample", True, {"s1": {1: (F, F), 2: (WR, F)}}, {n: ("placed", None) for n in (1, 2)})
    return [q1, q2, q3]


def test_pinned_constants_and_default_interval_use_B_10000_seed_251117():
    P = K.pinned()
    assert (P["B"], P["SEED"], P["DROP_CEILING_PCT"]) == (10000, 251117, 1), "pinned constants changed"
    iv = K.paper_interval({"x": [(F, F), (WR, F), (F, WR)]})
    assert iv["B"] == 10000 and iv["seed"] == 251117, "default B / seed property: the interval does not use the pinned B=10000 and seed 251117"


def test_pinned_sha_check_refuses_a_changed_file():
    src = K.pinned_source()
    assert K.load(src)["B"] == 10000
    try:
        K.load(src + b"\n# changed\n")
    except K.RSRefusal:
        pass
    else:
        pytest.fail("sha property: a pinned file with a different sha256 was loaded")


def test_pinned_segments_need_only_numpy():
    segs = K.extract_segments(K.pinned_source().decode())
    assert K.free_names(segs) == ["np"], "pinned segments need a free name other than np"


def test_kappa_block_hand_computed_binary_and_six_category_differ():
    pairs = [Q1_S1[n] for n in range(1, 7)]
    b = K.kappa_block(pairs)
    assert b["n"] == 6 and b["kappa_binary"] == X(1 / 3), "binary kappa property: hand value 1/3"
    assert b["raw_agreement_binary"] == X(4 / 6) and b["prevalence_faithful"] == X(0.5)
    assert b["kappa_6cat_descriptive"] == X(0.25), "six-category property: kappa6 must be 1/4, not the binary 1/3"
    assert b["raw_agreement_6cat"] == X(0.5)


def test_by_step_halves_apart_chunked_apart_placed_only():
    r = K.by_step(fixture(), "s1", B=50, seed=3)["halves"]
    ins, oos = r["in-sample"], r["out-of-sample"]
    assert oos["unchunked"]["n"] == 3 and oos["unchunked"]["kappa_binary"] == X(0.4), "halves property: out-of-sample must hold Q2 alone (n 3, kappa .4)"
    assert ins["unchunked"]["n"] == 6, "placed/halves/chunked property: in-sample unchunked must be Q1's 6 placed S1 claims (not n7 s4-direct, not Q2, not Q3)"
    assert ins["unchunked"]["kappa_binary"] == X(1 / 3)
    assert ins["chunked"]["n"] == 2 and ins["chunked"]["kappa_binary"] == X(0.0), "chunked property: Q3 must be its own condition (n 2, kappa 0)"
    assert oos["chunked"]["n"] == 0 and oos["chunked"]["interval"] is None


def test_kappa_uses_sealed_grades_not_revised():
    r = K.by_step(fixture(), "s1", B=20, seed=1)["halves"]["in-sample"]["unchunked"]
    # revised (WR for A at n3) would give a=1,1,0,0,0,0: po=5/6, pe=1/6+1/3=1/2, kappa=2/3
    assert r["kappa_binary"] == X(1 / 3), "sealed property: kappa was computed on the revised grades, not the sealed ones"


def test_one_paper_interval_is_degenerate_at_the_kappa():
    # one cluster: every replicate is the whole paper, so both ends equal its kappa (1/3)
    r = K.by_step(fixture(), "s1", B=40, seed=5)["halves"]["in-sample"]["unchunked"]["interval"]
    assert r["n_clusters"] == 1 and r["ci95"] == [X(1 / 3), X(1 / 3)], "clustered property: one paper must give a degenerate interval at 1/3 (an item-level interval is wider)"
    assert r["undefined"] == 0 and r["drop_rule"] is None


def test_interval_is_the_pinned_cluster_bootstrap_on_papers():
    pbp = {"x": [(F, F), (WR, F), (F, WR)], "y": [(F, F), (NIP, NIP)], "z": [(WD, F), (F, F), (F, F), (WR, WR)]}
    iv = K.paper_interval(pbp, B=200, seed=7)
    ref = K.pinned()["cluster_bootstrap_kappa"]({p: [K._bin(x) for x in v] for p, v in sorted(pbp.items())}, B=200, seed=7)
    assert iv["n_clusters"] == 3 and iv["ci95"] == ref["ci95"], "clustered property: the interval is not the pinned bootstrap over PAPERS (independent items?)"
    assert iv["undefined"] == ref["undefined"]


def test_drop_rule_shown_beside_the_interval():
    iv = K.paper_interval({"x": [(F, F)] * 3}, B=100, seed=1)  # every replicate pe == 1 -> undefined
    assert iv["undefined"] == 100 and iv["ci95"] is None
    assert iv["drop_rule"] == "inconclusive: bootstrap drops > 1% of B", "drop-rule property: more than 1% undefined must read inconclusive"


def test_conditional_move_up_by_rule_strata_never_pooled():
    r = K.conditional_move_up(fixture(), "s3", B=20, seed=2)["halves"]["in-sample"]["unchunked"]
    # moved: n8 (F,F), n9 (F,WR): a=1,1 b=1,0: po=.5, pe=.5*1+.5*0=.5, kappa=0
    assert r["n_moved"] == 2, "stratum property: a by-rule stratum (s3-none / s3-oversize) was pooled into the move-up kappa"
    assert r["kappa_binary"] == X(0.0)
    assert r["by_rule"] == {"counts": {"s4-direct": 2, "s3-none": 1, "s3-oversize": 1},
                            "s4_direct_reasons": {"r-a": 1, "r-b": 1}}, "by-rule counts property"


def test_wrong_steps_refused():
    with pytest.raises(K.RSRefusal):
        K.by_step(fixture(), "s3")
    with pytest.raises(K.RSRefusal):
        K.conditional_move_up(fixture(), "s1")


def _bools(o, path="out"):
    if isinstance(o, bool):
        yield path
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from _bools(v, f"{path}.{k}")
    elif isinstance(o, (list, tuple)):
        for i, v in enumerate(o):
            yield from _bools(v, f"{path}[{i}]")


def test_no_verdict_no_exit_in_either_module():
    outs = [K.kappa_block([(F, F), (F, WR)]), K.by_step(fixture(), "s1", B=10, seed=1),
            K.conditional_move_up(fixture(), "s3", B=10, seed=1), K.paper_interval({"x": [(F, F)]}, B=10, seed=1)]
    found = [p for o in outs for p in _bools(o)]
    assert not found, f"R8 property: a bool verdict is returned at {found}"
    for f in ("r1.2a_rs_kappa.py", "r1.2a_rs_tables.py"):
        for node in ast.walk(ast.parse((HERE / f).read_text())):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", "")
                assert name not in ("exit", "quit", "_exit", "SystemExit"), f"R8 property: {f} calls {name} (an exit code from a statistic)"
            if isinstance(node, ast.Raise) and "SystemExit" in ast.dump(node):
                pytest.fail(f"R8 property: {f} raises SystemExit")
