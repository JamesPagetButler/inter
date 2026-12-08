#!/usr/bin/env python3
"""TEST-ONLY fake `claude` for r1.2a_x1_extract.py (L1). Makes NO API call.

Reads stdin (the paper text), appends one JSON line to $X1_FAKE_LOG
recording the marker FAKE_CLAUDE_X1_INVOKED, its own path, argv and the
stdin sha256/length, then emits an envelope with the KEY STRUCTURE of the
real `claude -p --output-format json` result (top-level and `usage` keys
taken from line P's saved probe outputs, keys only; all values synthetic).

Behaviour, selected by $X1_FAKE_MODE:
  normal  -> success; `result` is the bytes of the fixture $X1_FAKE_RESULT
  decline -> is_error: true, exit 1
  refusal -> stop_reason: "refusal", is_error: false, exit 0
  nonzero -> a VALID envelope (is_error false, empty `result`), a stderr line, exit 1
  empty   -> no stdout, a stderr line, exit 1
  garbage -> stdout that is not JSON, exit 0
  badusage-> as normal, but `usage` token fields are non-integers
  maxtokens-> as normal, but stop_reason "max_tokens" (packet #15 G6 over_reserve)
  sleep   -> sleeps $X1_FAKE_SLEEP seconds (default 2), then as normal
  ctxlen  -> is_error: true, a context-length error text, exit 1
  errtext -> is_error: true, `result` = the bytes of $X1_FAKE_RESULT,
             stop_reason = $X1_FAKE_STOP (default end_turn), exit 1
"""
import hashlib
import json
import os
import sys
import time

CTXLEN_TEXT = "Prompt is too long: 1200000 tokens > 1000000 maximum"


def envelope(result, is_error, stop_reason, subtype):
    usage = {
        "cache_creation": {"ephemeral_1h_input_tokens": 0, "ephemeral_5m_input_tokens": 20000},
        "cache_creation_input_tokens": 20000, "cache_read_input_tokens": 50000,
        "fallback_credit": None, "inference_geo": "fake", "input_tokens": 1000, "iterations": [],
        "output_tokens": 3000, "output_tokens_details": {}, "server_tool_use": {},
        "service_tier": "standard", "speed": None,
    }
    return {
        "api_error_status": None, "credential_expires_at": None, "duration_api_ms": 1200,
        "duration_ms": 1234, "fast_mode_disabled_reason": None, "fast_mode_state": None,
        "first_content_frame_ms": 10, "is_error": is_error, "modelUsage": {},
        "num_turns": 1, "permission_denials": [], "queued_turn_count": 0, "result": result,
        "result_index": 0, "safety_stops": [], "session_id": "fake-session",
        "stop_reason": stop_reason, "subagent_stats": {}, "subtype": subtype,
        "terminal_reason": None, "time_to_request_ms": 5, "total_cost_usd": 0.0,
        "ttft_ms": 100, "ttft_stream_ms": 100, "type": "result", "usage": usage,
        "uuid": "00000000-0000-0000-0000-000000000000",
    }


def main():
    stdin_bytes = sys.stdin.buffer.read()
    mode = os.environ.get("X1_FAKE_MODE", "normal")
    log = os.environ.get("X1_FAKE_LOG")
    if log:
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"marker": "FAKE_CLAUDE_X1_INVOKED", "exe": os.path.abspath(sys.argv[0]),
                                "argv": sys.argv[1:], "mode": mode,
                                "stdin_sha256": hashlib.sha256(stdin_bytes).hexdigest(),
                                "stdin_len": len(stdin_bytes)}) + "\n")
    if mode == "sleep":
        time.sleep(float(os.environ.get("X1_FAKE_SLEEP", "2")))
        mode = "normal"
    if mode == "nonzero":
        print(json.dumps(envelope("", False, "end_turn", "success")))
        sys.stderr.write("fake_claude_x1: simulated failure\n")
        return 1
    if mode == "empty":
        sys.stderr.write("fake_claude_x1: simulated failure\n")
        return 1
    if mode == "garbage":
        print("fake_claude_x1: {not json")
        return 0
    if mode == "maxtokens":
        with open(os.environ["X1_FAKE_RESULT"], encoding="utf-8") as f:
            print(json.dumps(envelope(f.read(), False, "max_tokens", "success")))
        return 0
    if mode == "badusage":
        with open(os.environ["X1_FAKE_RESULT"], encoding="utf-8") as f:
            env = envelope(f.read(), False, "end_turn", "success")
        env["usage"]["input_tokens"] = "lots"
        print(json.dumps(env))
        return 0
    if mode == "normal":
        with open(os.environ["X1_FAKE_RESULT"], encoding="utf-8") as f:
            print(json.dumps(envelope(f.read(), False, "end_turn", "success")))
        return 0
    if mode == "decline":
        print(json.dumps(envelope("Fake decline: synthetic error text.", True, "end_turn",
                                  "error_during_execution")))
        return 1
    if mode == "refusal":
        print(json.dumps(envelope("Fake refusal text.", False, "refusal", "success")))
        return 0
    if mode == "ctxlen":
        print(json.dumps(envelope(CTXLEN_TEXT, True, "end_turn", "error_during_execution")))
        return 1
    if mode == "errtext":
        with open(os.environ["X1_FAKE_RESULT"], encoding="utf-8") as f:
            print(json.dumps(envelope(f.read(), True, os.environ.get("X1_FAKE_STOP", "end_turn"),
                                      "error_during_execution")))
        return 1
    sys.stderr.write(f"fake_claude_x1: unknown mode {mode}\n")
    return 2


if __name__ == "__main__":
    sys.exit(main())
