"""Tests for the L5 projection gate, purpose, preselection guard and manifest (packet #46; spec L5 rev3
items 1, 6, 7, 11). Synthetic paper and fake runners only; oracles written here. Run ONLY under boxrun,
with --import-mode=importlib; L3_REPO names the git repo holding the pinned normalise."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("r1.2a_pilot.py", "r1_2a_pilot_gt")
F = _load("fake_pilot.py", "fake_pilot_gt")
G, CK = P.G, P.CK
TS = CK.TS
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
NORM = CK.load_normalise(REPO)
W, WSRC = 1_000_000, "test: synthetic W"
S_SMALL = 12028 + 700


class Spent:
    def __init__(self, x10=0):
        self.spent = {"P": x10}


def named(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        pytest.fail(f"NAMED {name}: raised {type(e).__name__}: {e}")


def run(tmp, **kw):
    bm = F.bm_of(TS, F.sections())
    args = dict(out_dir=tmp, runners=F.runners(F.FakeRunner()), stop=10_000_000, purpose="probe",
                normalise=NORM, check=F.FakeCheck(), W=W, W_source=WSRC, head="f15022b",
                inputs_sha256={"prompt": "0" * 64}, seed="test-seed", stages=("A", "B"), clock=F.Clock())
    args.update(kw)
    return P.run_probe("P1", bm, **args), bm


def proj(chars, reserve=30000):
    return 12028 + -(-454 * chars // 1000) + reserve


# ---- item 1: the projection gate
def test_projection_oracle():
    assert G.projected(1000) == 12028 + 454 + 30000, "NAMED projection-formula"
    assert G.projected(1001, "0.454", 0) == 12028 + 455, "NAMED projection-ceil"


def test_gate_checks_spent_plus_projection():
    g = G.Gate(Spent(10 * 1000), "P", stop=1000 + proj(500))
    assert g.check("A", "k1", 500) == proj(500), "NAMED gate-equal: spent + projected == stop passes"
    g2 = G.Gate(Spent(10 * 1000), "P", stop=1000 + proj(500) - 1)
    try:
        g2.check("A", "k1", 500)
    except G.StageHalt:
        pass
    else:
        pytest.fail("NAMED gate-ignores-projection: spent + projected > stop was not halted")


def test_gate_uses_this_calls_projection():
    g = G.Gate(Spent(0), "P", stop=proj(100))
    g.check("A", "small", 100)
    try:
        g.check("A", "big", 10000)
    except G.StageHalt:
        pass
    else:
        pytest.fail("NAMED gate-previous-projection: the big call was gated on the previous call's projection")


# ---- item 11: purpose
def test_purpose_required_never_defaulted(tmp_path):
    with pytest.raises(G.PilotRefusal, match="purpose"):
        run(tmp_path, purpose=None)
    assert not (tmp_path / "manifest.json").exists(), "NAMED purpose-defaulted: no manifest without a purpose"
    with pytest.raises(G.PilotRefusal, match="purpose"):
        G.check_purpose("full")
    assert G.check_purpose("pilot") == "pilot", "NAMED purpose-pilot"


# ---- item 7: the preselection precedes grading
def test_grading_refuses_without_preselection(tmp_path):
    with pytest.raises(G.PilotRefusal, match="preselection"):
        G.require_preselection(tmp_path / "audit-preselection.json")


def test_preselection_written_before_grading(tmp_path):
    seen = {}

    def stage_c(ctx):
        out = ctx["out_dir"]
        seen["pre"] = (out / "audit-preselection.json").exists()
        seen["l3"] = (out / "l3-result.json").exists()

    man, _ = named("grading-without-file", run, tmp_path, stages=("A", "B", "C"), stage_c=stage_c)
    assert seen.get("pre") is True and seen.get("l3") is False, "NAMED grading-without-file: preselection first"
    pre = json.loads((tmp_path / "audit-preselection.json").read_text())
    assert pre["census_n"] == 9, "NAMED preselection-census: one id per extracted claim"
    assert man["stages_run"] == ["A", "B", "C"], "NAMED stages-run"


def test_stage_c_default_names_seat_2(tmp_path):
    with pytest.raises(Exception, match="grading arguments"):
        run(tmp_path, stages=("A", "B", "C"))


# ---- item 6: manifest and determinism
def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"


def test_manifest_fields_and_two_runs_byte_identical(tmp_path):
    a, bm = named("run-a", run, tmp_path / "a", S=S_SMALL)
    named("run-b", run, tmp_path / "b", S=S_SMALL)
    names = sorted(p.name for p in (tmp_path / "a").iterdir())
    assert names == ["cost.jsonl", "extraction.json", "ladder.json", "manifest.json"], "NAMED outputs"
    for n in names:
        assert (tmp_path / "a" / n).read_bytes() == (tmp_path / "b" / n).read_bytes(), f"NAMED determinism: {n} differs"
    man = json.loads((tmp_path / "a" / "manifest.json").read_text())
    assert man["purpose"] == "probe" and man["head"] == "f15022b" and man["stop"] == 10_000_000, "NAMED manifest-fields"
    assert man["stages_run"] == ["A", "B"] and man["halted"] is None, "NAMED manifest-stages"
    assert man["inputs_sha256"]["paper_text"] == hashlib.sha256(bm["text"].encode("utf-8")).hexdigest(), "NAMED input-sha"
    ext = json.loads((tmp_path / "a" / "extraction.json").read_text())
    lad = json.loads((tmp_path / "a" / "ladder.json").read_text())
    assert man["result_sha256"] == hashlib.sha256(canon({"extraction": ext, "ladder": lad})).hexdigest(), "NAMED result-sha"
    for n in names:
        if n != "manifest.json":
            assert man["outputs_sha256"][n] == hashlib.sha256((tmp_path / "a" / n).read_bytes()).hexdigest(), f"NAMED output-sha {n}"
    raw = (tmp_path / "a" / "manifest.json").read_bytes()
    assert str(tmp_path).encode() not in raw and (b"/ho" + b"me/") not in raw, "NAMED host-path: none in the manifest"
