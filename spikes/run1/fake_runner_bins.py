#!/usr/bin/env python3
"""STUB binaries for r1.2a_runners tests (packet #48): never a model call, never the network.
  fake_runner_bins.py claude <argv...>       a stub `claude -p` CLI printing a canned JSON envelope
  fake_runner_bins.py python -I -c PROG mode server_dir model temperature budget
                                             a stub interpreter printing a canned Gemini envelope
FAKE_RUNNER_MODE: clean | nonzero | badusage | timeout (sleeps past the runner's timeout).
FAKE_RUNNER_REC: a file; each call appends {"argv": [...], "stdin_sha256": ...} as one JSON line.
`wrapper(tmp, kind)` writes an executable shell wrapper for either stub and returns its path."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

CLAUDE_USAGE = {"input_tokens": 1200, "cache_creation_input_tokens": 300,
                "cache_read_input_tokens": 4000, "output_tokens": 250}
GEMINI_USAGE = {"prompt_token_count": 5000, "candidates_token_count": 400, "thoughts_token_count": 900,
                "total_token_count": 6300, "cached_content_token_count": 1000}
RESULT = '{"n": 1, "grade": "faithful"}'


def wrapper(tmp, kind):
    p = Path(tmp) / f"stub-{kind}"
    p.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" {kind} "$@"\n')
    p.chmod(0o755)
    return str(p)


def main():
    kind, argv = sys.argv[1], sys.argv[2:]
    data = sys.stdin.buffer.read()
    mode = os.environ.get("FAKE_RUNNER_MODE", "clean")
    rec = os.environ.get("FAKE_RUNNER_REC")
    if rec:
        with open(rec, "a", encoding="utf-8") as f:
            f.write(json.dumps({"kind": kind, "argv": argv, "stdin": data.decode("utf-8")}) + "\n")
    if mode == "timeout":
        time.sleep(5)
    if kind == "claude":
        env = {"type": "result", "is_error": mode == "nonzero", "result": RESULT, "stop_reason": "end_turn",
               "usage": dict(CLAUDE_USAGE)}
        if mode == "badusage":
            env["usage"] = "unreadable"
        print(json.dumps(env))
        return 1 if mode == "nonzero" else 0
    if argv[3] == "count":
        print(json.dumps({"total_tokens": 777}))
        return 0
    env = {"text": RESULT, "finish_reason": "STOP", "usage": dict(GEMINI_USAGE)}
    if mode == "badusage":
        env["usage"] = None
    print(json.dumps(env))
    return 3 if mode == "nonzero" else 0


if __name__ == "__main__":
    sys.exit(main())
