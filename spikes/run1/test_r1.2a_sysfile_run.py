"""Tests for the r61 runner route (packet #61 G1): r1.2a_sysfile.opus_file_runner over STUB binaries
and the E2BIG guard in r1.2a_runners.opus_runner. No model call, no network. Oracles: hashlib here.
Run ONLY under boxrun, --import-mode=importlib."""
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


S = _load("r1.2a_sysfile.py", "r1_2a_sysfile_rt")
R = _load("r1.2a_runners.py", "r1_2a_runners_rt")
B = _load("fake_runner_bins.py", "fake_runner_bins_rt")
MODEL = "claude-opus-5-5"
A = b"system text A\n---\nrubric\n"


def h(b):
    return hashlib.sha256(b).hexdigest()


@pytest.fixture
def stub(tmp_path, monkeypatch):
    rec = tmp_path / "rec.jsonl"
    monkeypatch.setenv("FAKE_RUNNER_REC", str(rec))
    monkeypatch.setenv("FAKE_RUNNER_MODE", "clean")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    return {"claude": B.wrapper(tmp_path, "claude"), "rec": rec, "run": run_dir}


def test_runner_passes_file_and_logs_both_shas(stub):
    log = []
    run = S.opus_file_runner(stub["claude"], stub["run"], A, h(A), MODEL, 60, log)
    rc, _out, _u = run(b"the one claim\n")
    argv = json.loads(stub["rec"].read_text(encoding="utf-8").splitlines()[0])["argv"]
    i = argv.index("--system-prompt-file")
    assert "--system-prompt" not in argv and argv[i + 1] == str(stub["run"].resolve() / h(A))
    assert log == [{"event": "call", "call_sha256": h(b"the one claim\n"), "system_file_sha256": h(A)}]
    assert run.meta["system_file_sha256"] == h(A) and rc == 0


def test_string_route_refuses_over_131072_bytes(stub):
    # r70 old-shape update: MAX_ARG_STRLEN counts the trailing NUL, so the guard is >= (packet #69 item 1)
    R.opus_runner(stub["claude"], "x" * 131071, MODEL, 60)  # last allowed: built, never run here
    with pytest.raises(R.RunnerRefusal, match="E2BIG"):
        R.opus_runner(stub["claude"], "x" * 131072, MODEL, 60)  # at the limit: refused
    with pytest.raises(R.RunnerRefusal, match="E2BIG"):
        R.opus_runner(stub["claude"], "x" * 131073, MODEL, 60)
    assert not stub["rec"].exists()
