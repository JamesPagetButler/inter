"""Packet #71 (round 1.2a, G6): the S4 plan-stop (cartan 1846) and the mutation harness refusal
(cartan 1863). BUILD ONLY: stub binaries, no model call, no network. Run with
--import-mode=importlib; L3_REPO names the git repo holding the pinned blobs (as test_r1.2a_probe_run)."""
import importlib.util
import io
import shutil
import subprocess
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PRT = _load("test_r1.2a_probe_run.py", "test_r1_2a_probe_run_s4p")
PR = PRT.PR
S3 = PR.L3.s3
env = PRT.env  # the probe-run fixture: one small paper, W = 1,000,000 for both graders


class _Paper:
    def __init__(self, n):
        self.text = "x" * n


# (chars, n_claims, W, mode). Oracle by hand, not from s3: est = 12028 + ceil(0.454 chars) + 1000 n;
# chars 8 -> ceil 3.632 = 4, est 13032, and 10 x 13032 = 130320 = 9 x 14480: the exact boundary.
TABLE = [(8, 1, 14480, "s4-whole"),   # exact boundary: fits (<=)
         (8, 1, 14479, "s4-part"),    # window one under
         (9, 1, 14480, "s4-part"),    # chars 9 -> ceil 4.086 = 5, est 13033: one over
         (6, 1, 14480, "s4-whole"),   # chars 6 -> ceil 2.724 = 3, est 13031: one under
         (1000, 3, 10 ** 6, "s4-whole"), (2 * 10 ** 6, 3, 10 ** 6, "s4-part")]  # est 12028 + 908000 + 3000


def test_s4_mode_boundary_table_agrees_with_s4_assign():
    for chars, n, w, want in TABLE:
        assert S3.s4_mode(chars, n, w) == want, f"s4_mode{(chars, n, w)} != {want}"
        recs = [{"log": [], "s3_stratum": "s3-env", "s3": [[0, 1]]} for _ in range(n)]
        S3.s4_assign(_Paper(chars), recs, w, parts=[[0, chars]], kept_parts=[0] * n)
        assert {r["s4_mode"] for r in recs} == {want}, f"s4_assign{(chars, n, w)} disagrees with s4_mode"


def test_s4_modes_use_each_graders_own_window():
    gs = [{"name": "opus", "window": 10 ** 6}, {"name": "gemini", "window": 14000}]
    # est(1000 chars, 1 claim) = 12028 + 454 + 1000 = 13482 > 0.9 x 14000 = 12600
    assert PR.s4_modes(gs, 1000, 1) == {"opus": "s4-whole", "gemini": "s4-part"}


def test_fit_paper_plan_prints_s4_whole_for_both(env):
    rc, plan, _ = PRT.dry(env)  # the pinned bound 400 (seq 1874) is in the plan text and so its sha
    assert rc == 0, "a fitting paper's dry run must exit 0"
    assert plan["s4"] == {"max_claims": 400, "modes": {"opus": "s4-whole", "gemini": "s4-whole"}}


def test_s4_part_dry_run_nonzero_real_run_refuses_before_runner(env, monkeypatch):
    monkeypatch.setattr(PR, "S4_PLAN_MAX_CLAIMS", 900)  # est >= 12028 + 900,000 > 0.9 x 1,000,000
    buf = io.StringIO()
    rc = PR.main(PRT.argv(env["a"], dry_run=True), out=buf)
    lines = buf.getvalue().splitlines()
    assert rc != 0, "dry run of an s4-part paper must exit non-zero"
    assert "S4 plan-stop: s4-part for gemini, opus" in lines[-1], lines[-1]
    psha = lines[1].split()[1]

    def boom(*a, **k):
        raise AssertionError("a runner was created despite the S4 plan-stop")
    monkeypatch.setattr(PR, "make_runners", boom)
    with pytest.raises(PR.ProbeRefusal, match="S4 plan-stop"):
        PR.main(PRT.argv(env["a"], dry_run_sha256=psha), out=io.StringIO())
    assert not Path(env["a"]["out-dir"]).exists(), "out-dir created before the S4 refusal"


def test_harness_refuses_row_with_test_outside_run_set(tmp_path):
    d = tmp_path / "repo" / "spikes" / "run1"
    d.mkdir(parents=True)
    for f in ("mutate-r61.sh", "mutants-r61-g2.txt", "tests-r63-g4.txt"):
        shutil.copy(HERE / f, d / f)
    (d / "mutants-r63-g4.txt").write_text("Z9|absent.py|pass|fixture|test_outside_set.py::test_x\n")
    p = subprocess.run(["bash", str(d / "mutate-r61.sh"), "Z9"], cwd=tmp_path, capture_output=True,
                       text=True, timeout=120)
    assert p.returncode == 5, f"harness did not refuse to start (rc {p.returncode}): {p.stdout}{p.stderr}"
    assert "Z9:test_outside_set.py" in p.stdout, p.stdout
