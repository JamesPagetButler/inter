"""Tests for the r61 system-file route (packet #61 G1; draft r61 rev2 item 1, cartan seq 1783):
r1.2a_sysfile.py and the E2BIG guard in r1.2a_runners.opus_runner. STUB binaries only
(fake_runner_bins.py): no model call, no network. Oracles are literals or hashlib in this file,
never values taken from the module under test. Run ONLY under boxrun, --import-mode=importlib."""
import hashlib
import importlib.util
import os
import stat
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S = _load("r1.2a_sysfile.py", "r1_2a_sysfile_t")
R = _load("r1.2a_runners.py", "r1_2a_runners_sft")
TL3 = _load("test_r1.2a_l3_call.py", "test_r1_2a_l3_call_sft")  # its pinned-blob helper only
PINNED = "8cc1c9b5aaeeaa358311374746bf4fd1770ae59bb60ba8a435d194232106a56d"  # packet #56 re-pin
MODEL = "claude-opus-5-5"
A, BB = b"system text A\n---\nrubric\n", b"system text B\n---\nrubric\n"


def h(b):
    return hashlib.sha256(b).hexdigest()


def mode(p):
    return stat.S_IMODE(Path(p).stat().st_mode)


def test_argv_file_route_other_flags_unchanged():
    assert S.build_argv_file("CL", Path("/x/abc"), MODEL) == [
        "CL", "-p", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
        "--disable-slash-commands", "--no-session-persistence",
        "--system-prompt-file", "/x/abc", "--model", MODEL, "--output-format", "json"]


def test_file_holds_pinned_assembly_named_by_sha_mode_600(tmp_path):
    sysm = TL3.L3.load_system(TL3._blobs(tmp_path), "temperature=default")
    run = tmp_path / "run"
    run.mkdir()
    path, sha = S.system_file(run, sysm["system"], PINNED)
    assert sha == PINNED and path.name == PINNED and h(path.read_bytes()) == PINNED
    assert path.read_bytes() == sysm["system"] and mode(path) == 0o600


def test_file_differing_from_pinned_assembly_refused(tmp_path):
    with pytest.raises(S.Refusal, match="differ from the expected"):
        S.system_file(tmp_path, A, PINNED)
    assert list(tmp_path.iterdir()) == []


def test_two_texts_get_two_files_each_its_own_bytes(tmp_path):
    pa, sa = S.system_file(tmp_path, A, h(A))
    pb, sb = S.system_file(tmp_path, BB, h(BB))
    assert pa != pb and pa.name == h(A) and pb.name == h(BB)
    assert pa.read_bytes() == A and pb.read_bytes() == BB


def test_existing_path_with_different_bytes_refused(tmp_path):
    p = tmp_path / h(A)
    p.write_bytes(BB)
    os.chmod(p, 0o600)
    with pytest.raises(S.Refusal, match="exists with different bytes"):
        S.system_file(tmp_path, A, h(A))
    assert p.read_bytes() == BB


def test_mode_wider_than_600_refused(tmp_path):
    p = tmp_path / h(A)
    p.write_bytes(A)
    os.chmod(p, 0o644)
    with pytest.raises(S.Refusal, match="mode"):
        S.system_file(tmp_path, A, h(A))


def test_write_once_never_overwrites(tmp_path):
    p = tmp_path / "f"
    S.write_once(p, A)
    with pytest.raises(S.Refusal, match="never overwritten"):
        S.write_once(p, BB)
    assert p.read_bytes() == A and mode(p) == 0o600


def test_same_bytes_reuse_the_one_file(tmp_path):
    p1, _ = S.system_file(tmp_path, A, h(A))
    ino = p1.stat().st_ino
    p2, _ = S.system_file(tmp_path, A, h(A))
    assert p2 == p1 and p2.stat().st_ino == ino and len(list(tmp_path.iterdir())) == 1


def test_run_dir_inside_repo_refused():
    with pytest.raises(S.Refusal, match="outside the repo"):
        S.check_run_dir(HERE)
