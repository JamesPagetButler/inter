"""Packet #79 (binding addition, cartan 1947, contextus-impl 1949): the per-run S4 system-file directory. The REAL
entry, launched as a process on the r77 fixture (stub executables only: no model call, no network), creates
out/s4-system at 0o700; on a resume where it already exists looser than 0o700 it REFUSES before any runner and
never chmods it. Y7's own test is the refusal. Run ONLY under boxrun, L3_REPO set."""
import importlib.util
import os
import stat
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("test_r77_for_r79", HERE / "test_r1.2a_r77.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
e2e = T.e2e


def test_e2e_real_run_creates_sysdir_0700(e2e):
    T.run(e2e)
    assert stat.S_IMODE((e2e["out"] / "s4-system").stat().st_mode) == 0o700


def test_e2e_resume_loose_sysdir_refused_before_any_runner(e2e):
    argv = [sys.executable, str(HERE / "r1.2a_pilot_run.py")] + [x for k, v in e2e["a"].items() for x in (f"--{k}", v)]
    env = dict(os.environ, STUB_DIR=str(e2e["tmp"]), STUB_RUBRIC_ID=e2e["rid"])
    env.pop("CLAUDE_CODE_MAX_OUTPUT_TOKENS", None)
    d = subprocess.run(argv + ["--dry-run"], env=env, capture_output=True, text=True, timeout=300)
    assert d.returncode == 0, d.stdout[-1500:] + d.stderr[-1500:]
    sd = e2e["out"] / "s4-system"
    sd.mkdir(parents=True)
    sd.chmod(0o755)
    r = subprocess.run(argv + ["--dry-run-sha256", d.stdout.splitlines()[-1].split()[1]], env=env,
                       capture_output=True, text=True, timeout=500)
    assert r.returncode == 2 and "s4-system" in r.stderr and "0o755" in r.stderr, r.stdout[-1500:] + r.stderr[-1500:]
    assert not (e2e["tmp"] / "rec.jsonl").exists() and not (e2e["tmp"] / "count").exists(), "a stub was called"
    assert not (e2e["out"] / "calls.jsonl").exists() and not (e2e["out"] / "run.json").exists()
    assert stat.S_IMODE(sd.stat().st_mode) == 0o755, "an existing directory was chmodded"
