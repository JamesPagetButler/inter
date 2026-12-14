"""Tests for line L4 item 1 (packet #41; spec L4 rev3 item 1): r1.2a_l4_audit.py. Oracles are
computed here with hashlib, never taken from the module. Run ONLY under boxrun."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FX = _load("fake_l4.py", "fake_l4_au")
A = _load("r1.2a_l4_audit.py", "r1_2a_l4_audit_t")
SEED = "test-seed-l4-audit"


def h(tag, i, seed=SEED):
    return hashlib.sha256((seed + tag + i).encode("utf-8")).hexdigest()


def u(cid):
    return int(h("audit", cid)[:8], 16) / 16 ** 8


def big_census():
    rows = [{"paper": f"p{k}", "n": n, "stratum": "ladder", "status": "graded"}
            for k in range(3) for n in range(1, 101)]
    return list(reversed(rows))


def ids_of(c):
    return sorted(f"{r['paper']}/{r['n']}" for r in c)


def test_g1_preselection_rule_independent_oracle():
    c = big_census()
    ids = ids_of(c)
    want = [i for i in ids if u(i) < 0.10]
    assert 0 < len(want) < len(ids)
    rec = A.preselection_record(SEED, c)
    assert rec["preselected"] == want
    assert rec["census_sha256"] == hashlib.sha256("\n".join(ids).encode("utf-8")).hexdigest()
    assert rec["seed_sha256"] == hashlib.sha256(SEED.encode("utf-8")).hexdigest()
    assert rec["census_n"] == 300 and rec["domain_tag"] == "audit"


def test_g1_threshold_is_a_tenth():
    assert A.THRESHOLD == 0.10
    c = big_census()
    edge = [i for i in ids_of(c) if 0.10 <= u(i) < 0.20]
    assert edge
    assert not set(A.preselect(SEED, c)) & set(edge)
    assert A.preselection_record(SEED, c)["threshold"] == 0.10


def test_g1_seed_required_never_in_file(tmp_path):
    with pytest.raises(ValueError):
        A.preselect("", big_census())
    p = tmp_path / "audit-preselection.json"
    sha = A.write_preselection(p, SEED, big_census(), [tmp_path / "grading-out.json"])
    b = p.read_bytes()
    assert hashlib.sha256(b).hexdigest() == sha
    assert SEED.encode("utf-8") not in b


def test_g1_preselection_refused_once_grading_output_exists(tmp_path):
    out = tmp_path / "grading-out.json"
    out.write_text("{}")
    p = tmp_path / "audit-preselection.json"
    with pytest.raises(FileExistsError):
        A.write_preselection(p, SEED, big_census(), [tmp_path / "other.json", out])
    assert not p.exists()
    with pytest.raises(ValueError):
        A.write_preselection(p, SEED, big_census(), [])
    assert not p.exists()


def test_g1_audit_set_only_preselected_and_agreed():
    res = {"pA": FX.result()}
    pre = ["pA/1", "pA/2", "pA/3", "pA/4"]
    assert A.audit_set(pre, res) == ["pA/1", "pA/4"]
    assert A.audit_set(["pA/2", "pA/4"], res) == ["pA/4"]
    rep = A.audit_report(pre, res)
    assert rep["audit_n"] == 2 and rep["preselected_n"] == 4 and rep["sealed_agreement_n"] == 2


def test_g1_reproducible(tmp_path):
    a = A.write_preselection(tmp_path / "a.json", SEED, big_census(), [tmp_path / "g.json"])
    b = A.write_preselection(tmp_path / "b.json", SEED, list(reversed(big_census())), [tmp_path / "g.json"])
    assert a == b
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()
    assert json.loads((tmp_path / "a.json").read_bytes())["preselected"] == A.preselect(SEED, big_census())
