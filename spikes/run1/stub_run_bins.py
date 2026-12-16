#!/usr/bin/env python3
"""STUB executables for the r77 end-to-end test (packet #77, R76 G2): NEVER a model call, never the network.
  stub_run_bins.py claude <argv...>                    a stub `claude -p` printing a JSON result envelope
  stub_run_bins.py gemini -I -c PROG mode dir model t b a stub Gemini venv python (call | count)
The result text is in the pinned output format, keyed on the call: an extraction call (paper text on stdin)
gets one claim per "This is sentence N of TAG." tag, the rubric echo, CLAIMS-END and a p4 line; a grading
call (JSON claim lines; for Gemini inside the {"system","text"} payload) gets one "faithful" grade line per
claim (a resolution call, lines carrying "own": keeps its own grade), the rubric echo, the END line, p4.
STUB_DIR: each call bumps STUB_DIR/count and appends {kind, n, argv, cap, sysfile_sha256} to rec.jsonl
(cap = the CLAUDE_CODE_MAX_OUTPUT_TOKENS the child saw; sysfile_sha256 = sha256 of --system-prompt-file).
STUB_MAXTOK_AT=N: call N (1-based, both stubs) ends with stop_reason max_tokens.
STUB_HUGE_AT=N: call N reports huge usage (10^9 input tokens). STUB_RUBRIC_ID: the rubric_id echo.
r82: rec also has sys_sha256 (sha of the --system-prompt string / the Gemini "system"); STUB_FAIL_AT=N:
call N writes one error line to stderr and exits 1; STUB_OUT_AT=N: 128,001 output tokens (r93: one over the 128,000 pin); STUB_TURNS_AT=N: num_turns 2.
STUB_UP (default "1,2"): the claim numbers a grade line moves up (with a reason), so they reach S4."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

SENT = re.compile(r"This is sentence \d+ of ([A-Za-z0-9]+)\.")
GEMINI_USAGE = {"prompt_token_count": 5000, "candidates_token_count": 400, "thoughts_token_count": 900,
                "total_token_count": 6300, "cached_content_token_count": 1000}


def wrapper(tmp, kind):
    p = Path(tmp) / f"stub-{kind}"
    p.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" {kind} "$@"\n')
    p.chmod(0o755)
    return str(p)


def _claims(text):
    try:
        first = json.loads(next(s for s in text.splitlines() if s.strip()))
        return isinstance(first, dict) and "n" in first
    except (ValueError, StopIteration):
        return False


def result_text(text):
    rid, tail = json.dumps({"rubric_id": os.environ.get("STUB_RUBRIC_ID", "")}), json.dumps({"p4": {"friction": "STUB"}})
    if not _claims(text):
        tags = list(dict.fromkeys(m.group(1) for m in SENT.finditer(text)))
        quotes = {m.group(1): m.group(0) for m in reversed(list(SENT.finditer(text)))}
        out = [json.dumps({"n": i, "quote": quotes[t], "relation_type": "defines", "subject": t, "object": f"o-{t}",
                           "locator": "Section 1", "modality": "stated"}, sort_keys=True) for i, t in enumerate(tags, 1)]
        return "\n".join(out + [rid, "CLAIMS-END", tail]) + "\n"
    out, end = [], "GRADES-END"
    for s in (x for x in text.splitlines() if x.strip()):
        c = json.loads(s)
        if "own" in c:
            end = "RESOLUTION-END"
            out.append({"n": c["n"], "grade": c["own"]["grade"], "changed": False, "span": "",
                        "reason": "I keep my grade.", "unresolved": False})
        else:
            up = str(c["n"]) in os.environ.get("STUB_UP", "1,2").split(",")  # moves the claim on to S4
            out.append({"n": c["n"], "grade": "faithful", "reason": "The context says so.", "move_up": up,
                        "move_up_reason": "STUB: needs the wider context." if up else ""})
    return "\n".join([json.dumps(o, sort_keys=True) for o in out] + [rid, end, tail]) + "\n"


def _sys_sha(kind, argv, data):
    if kind == "claude":
        return hashlib.sha256(argv[argv.index("--system-prompt") + 1].encode("utf-8")).hexdigest() if "--system-prompt" in argv else None
    try:
        return hashlib.sha256(json.loads(data)["system"].encode("utf-8")).hexdigest()
    except (ValueError, KeyError, TypeError):
        return None


def main():
    kind, argv = sys.argv[1], sys.argv[2:]
    data = sys.stdin.buffer.read().decode("utf-8")
    d = Path(os.environ["STUB_DIR"])
    cp = d / "count"
    n = (int(cp.read_text()) if cp.exists() else 0) + 1
    cp.write_text(str(n))
    sf = argv[argv.index("--system-prompt-file") + 1] if "--system-prompt-file" in argv else None
    rec = {"kind": kind, "n": n, "argv": argv, "cap": os.environ.get("CLAUDE_CODE_MAX_OUTPUT_TOKENS"),
           "sysfile_sha256": hashlib.sha256(Path(sf).read_bytes()).hexdigest() if sf else None,
           "sys_sha256": _sys_sha(kind, argv, data)}
    with (d / "rec.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    if os.environ.get("STUB_FAIL_AT") in (str(n), kind if kind == "claude" or argv[3:4] == ["call"] else None):
        sys.stderr.write(os.environ.get("STUB_ERR", "429 RESOURCE_EXHAUSTED: monthly spending cap (STUB)") + "\n")
        return 1
    huge = str(n) == os.environ.get("STUB_HUGE_AT")
    stop = "max_tokens" if str(n) == os.environ.get("STUB_MAXTOK_AT") else "end_turn"
    if kind == "claude":
        u = {"input_tokens": 10 ** 9 if huge else 1200, "cache_creation_input_tokens": 300,
             "cache_read_input_tokens": 4000, "output_tokens": 128001 if str(n) == os.environ.get("STUB_OUT_AT") else 250}
        e = {"type": "result", "subtype": "success", "is_error": False, "result": result_text(data), "stop_reason": stop, "usage": u}
        if os.environ.get("STUB_TURNS_AT"):
            e["num_turns"] = 2 if str(n) == os.environ["STUB_TURNS_AT"] else 1
        print(json.dumps(e))
        return 0
    req = json.loads(data)
    if argv[3] == "count":
        print(json.dumps({"total_tokens": 777}))
        return 0
    u = dict(GEMINI_USAGE, prompt_token_count=10 ** 9) if huge else dict(GEMINI_USAGE)
    print(json.dumps({"text": result_text(req["text"]), "finish_reason": "MAX_TOKENS" if stop == "max_tokens" else "STOP",
                      "usage": u}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
