#!/usr/bin/env python3
"""Round 1.2a r61 G1 (packet #61; draft r61 rev2 item 1, cartan seq 1783): the system-file route.

BUILD ONLY: nothing here runs at import. The grader system message goes to `claude -p` with
`--system-prompt-file <path>`; every other harness flag is exactly r1.2a_x1_extract.build_argv's
(that pinned module is not edited: its argv is reused and only the system pair is swapped).
  * system_file(run_dir, data, expected_sha): the file is named by its own sha256 inside a per-run
    directory (an argument, outside the repo), mode 600, written ONCE (O_EXCL, never overwritten).
    An existing path with different bytes, or a mode other than 600, is refused. The bytes must
    hash to expected_sha (for a non-S4 call: the pinned assembled sha), else refused.
  * opus_file_runner: the runner over that argv; each call appends {call_sha256,
    system_file_sha256} to the given log (the system file's sha beside the call's sha).
The old `--system-prompt <string>` route stays in r1.2a_runners.opus_runner, which refuses a
system over 131,072 bytes (E2BIG) with a clear message instead of exec.
"""
import hashlib
import importlib.util
import os
import stat
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


X = _load("r1.2a_x1_extract.py", "r1_2a_x1_extract_sf")
R = _load("r1.2a_runners.py", "r1_2a_runners_sf")
FILE_MODE = 0o600


class Refusal(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def check_run_dir(run_dir):
    d = Path(run_dir).resolve()
    if d == REPO or REPO in d.parents:  # S9-anchor
        raise Refusal("the per-run system-file directory must be outside the repo")
    if not d.is_dir():
        raise Refusal("the per-run system-file directory does not exist")
    return d


def write_once(path, data):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)  # S4-anchor
    except FileExistsError:
        raise Refusal(f"system file {Path(path).name} exists: never overwritten")
    with os.fdopen(fd, "wb") as f:
        f.write(data)


def system_file(run_dir, data, expected_sha):
    """Write `data` once as <run_dir>/<sha256(data)>; returns (path, sha256)."""
    got = sha256(data)
    if got != expected_sha:  # S5-anchor
        raise Refusal(f"system bytes sha256 {got} differ from the expected {expected_sha}")
    path = check_run_dir(run_dir) / got  # S6-anchor
    if path.exists():
        if path.read_bytes() != data:  # S1-anchor
            raise Refusal(f"system file {path.name} exists with different bytes: refused")
    else:
        write_once(path, data)
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode != FILE_MODE:  # S2-anchor
        raise Refusal(f"system file {path.name} has mode {oct(mode)}, not 0o600: refused")
    if sha256(path.read_bytes()) != expected_sha:
        raise Refusal(f"system file {path.name} does not hold the expected bytes")
    return path, got


def build_argv_file(claude_bin, path, model):
    argv = X.build_argv(claude_bin, "", model)
    i = argv.index("--system-prompt")
    argv[i:i + 2] = ["--system-prompt-file", str(path)]  # S7-anchor
    return argv


def opus_file_runner(claude_bin, run_dir, system, expected_sha, model, timeout, log, turns_halt=True):
    """system: the exact system bytes; log: a list each call appends its sha record to."""
    if not system:
        raise Refusal("the system message is required")
    path, sha = system_file(run_dir, system, expected_sha)
    inner = R.claude_argv_runner(build_argv_file(claude_bin, path, model), model, timeout, turns_halt=turns_halt)  # TH2-anchor

    def run(text):
        log.append({"event": "call", "call_sha256": sha256(text),
                    "system_file_sha256": sha})  # S8-anchor
        got = inner(text)
        run.last = getattr(inner, "last", None)  # r75: stop_reason reaches the S4 row
        return got

    run.meta = {"provider": "claude", "model": model, "system_route": "file", "system_file_sha256": sha,
                "system_bytes": len(system), "system_tokens_est": -(-len(system) * 454 // 1000)}  # r76 F1
    return run
