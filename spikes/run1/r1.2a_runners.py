#!/usr/bin/env python3
"""Round 1.2a line L5 seat 2 (packet #48; spec L5 rev3 items 5 and 12): the two REAL runners.

BUILD ONLY: nothing here runs at import; tests drive STUB binaries (fake_runner_bins.py). Each
runner is f(text_bytes) -> (rc, out_bytes, usage); the call text goes on STDIN, never as an argument.
  * opus_runner: argv = r1.2a_x1_extract.build_argv, run by its invoke, read by its after_call.
    usage = the four Anthropic fields, or None when they cannot be read (no envelope, no usage
    object, a parse failure, or input/output tokens absent): a stop, never a zero. A timeout is
    rc 124; an envelope whose outcome is not "ok" with exit 0 is rc 1 (a failed call).
  * gemini_runner: the round-1.1 call shape (checker_v1: the Gemini MCP server's own venv python,
    its server._get_client, google.genai generate_content with ThinkingConfig). The model,
    temperature and thinking_budget are ARGUMENTS and recorded in .meta (item 12); the server
    directory is an argument (never written into a file). usage = the API's usage_metadata as
    returned (prompt, candidates, thoughts, total, cached), never converted into Claude weighted.
    The interpreter is refused loudly if it does not exist: never a fallback.
    .count_tokens(text) runs the API's count_tokens on the same path (item 10's projection).
"""
import importlib.util
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


X = _load("r1.2a_x1_extract.py", "r1_2a_x1_extract_rn")
CLAUDE_USAGE = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")
GEMINI_USAGE = ("prompt_token_count", "candidates_token_count", "thoughts_token_count",
                "total_token_count", "cached_content_token_count")
GEMINI_MODEL = "gemini-3.1-pro-preview"
RC_TIMEOUT = 124
ARG_MAX_SYSTEM = 131072  # r61: one argv string over this fails with E2BIG (MAX_ARG_STRLEN)
# r62/r73 (cartan 1897 addition 1): the output cap is SET, not assumed: this env var, at the documented
# default, in the environment of every Claude child; pinned in the plan; any other value is refused.
MAX_OUTPUT_ENV = "CLAUDE_CODE_MAX_OUTPUT_TOKENS"
MAX_OUTPUT_TOKENS = 128000  # r93 (cartan 2111): claude-opus-5-5's max output; the CLI lowers a higher value to the cap  # OP93-anchor
ERR_TAIL_LINES, ERR_TAIL_BYTES = 20, 2048


def err_tail(stderr):
    """r82: the last 20 stderr lines, at most 2,048 bytes, of a failed child (never the request text)."""
    t = "\n".join(stderr.decode("utf-8", "replace").splitlines()[-ERR_TAIL_LINES:])
    return t.encode("utf-8")[-ERR_TAIL_BYTES:].decode("utf-8", "ignore")  # B10-anchor


def err_class(tail):
    lines = [s for s in (tail or "").splitlines() if s.strip()]
    return lines[-1].strip() if lines else "(no stderr)"


def continuation(fields, env, turns_halt=True):
    """r82 (cartan 1992 item 6): a CLI-internal continuation is a HARD HALT: output_tokens over the pinned
    cap, or num_turns > 1 when the envelope reports it."""
    out, nt = fields.get("output_tokens") or 0, (env or {}).get("num_turns")
    if out > MAX_OUTPUT_TOKENS:
        return f"inner continuation: output_tokens {out} > {MAX_OUTPUT_ENV} {MAX_OUTPUT_TOKENS} in one call"
    if turns_halt and isinstance(nt, int) and not isinstance(nt, bool) and nt > 1:  # B11-anchor
        return f"inner continuation: num_turns {nt} > 1 in one call"
    return None

# The child program run by the Gemini venv python: argv = mode server_dir model temperature budget;
# stdin = JSON {"system", "text"}. It prints ONE JSON envelope and never retries.
GEMINI_CALL = r'''
import json, sys
mode, server_dir, model, temperature, budget = sys.argv[1:6]
req = json.loads(sys.stdin.buffer.read().decode("utf-8"))
sys.path.insert(0, server_dir)
from server import _get_client
from google.genai.types import GenerateContentConfig, ThinkingConfig
client = _get_client()
if mode == "count":
    r = client.models.count_tokens(model=model, contents=req["text"])
    print(json.dumps({"total_tokens": getattr(r, "total_tokens", None)}))
    sys.exit(0)
r = client.models.generate_content(model=model, contents=req["text"], config=GenerateContentConfig(
    system_instruction=req["system"], temperature=float(temperature),
    thinking_config=ThinkingConfig(thinking_budget=int(budget), include_thoughts=True)))
um = getattr(r, "usage_metadata", None)
F = ("prompt_token_count", "candidates_token_count", "thoughts_token_count", "total_token_count",
     "cached_content_token_count")
usage = None if um is None else {f: getattr(um, f, None) for f in F}
env = {"usage": usage, "text": None, "finish_reason": None}
try:
    env["finish_reason"] = str(getattr(r.candidates[0], "finish_reason", None))
    env["text"] = "\n".join((p.text or "") for p in r.candidates[0].content.parts if not getattr(p, "thought", False))
except Exception as e:
    env["parse_error"] = type(e).__name__
print(json.dumps(env))
sys.exit(0 if env["text"] is not None else 2)
'''


class RunnerRefusal(Exception):
    pass


def claude_usage(fields, env):
    """The four fields from after_call, or None when the envelope's usage cannot be read."""
    u = (env or {}).get("usage")
    if env is None or not isinstance(u, dict) or fields["usage_parse_failed"]:
        return None
    if u.get("input_tokens") is None or u.get("output_tokens") is None:
        return None
    return {k: fields[k] for k in CLAUDE_USAGE}  # R2-anchor


def opus_runner(claude_bin, system_prompt, model, timeout, turns_halt=True):
    if not system_prompt:
        raise RunnerRefusal("the system prompt is required")
    n = len(system_prompt.encode("utf-8"))
    # r69: MAX_ARG_STRLEN counts the trailing NUL, so a string of ARG_MAX_SYSTEM bytes already fails
    over = n >= ARG_MAX_SYSTEM  # F8-anchor
    if over:  # S10-anchor
        raise RunnerRefusal(f"system prompt is {n} bytes, over {ARG_MAX_SYSTEM}: --system-prompt "
                            "<string> fails with E2BIG; use the system-file route (r1.2a_sysfile.py)")
    return claude_argv_runner(X.build_argv(claude_bin, system_prompt, model), model, timeout, turns_halt=turns_halt)  # TH1-anchor


def check_max_output(value):
    if value != MAX_OUTPUT_TOKENS: raise RunnerRefusal(f"{MAX_OUTPUT_ENV} must be {MAX_OUTPUT_TOKENS} (pinned), got {value!r}")  # U3-anchor
    return str(value)


def claude_argv_runner(argv, model, timeout, max_output=MAX_OUTPUT_TOKENS, turns_halt=True):
    """The `claude -p` runner for a built argv (string route or the r61 system-file route). The child
    inherits os.environ with MAX_OUTPUT_ENV set to the pinned value for the call (restored after);
    run.last holds the last call's envelope stop_reason (r73: logged per call)."""
    val = check_max_output(max_output)

    def run(text):
        old = os.environ.get(MAX_OUTPUT_ENV)  # Y2-anchor
        os.environ[MAX_OUTPUT_ENV] = val  # U4-anchor
        try:
            proc, dur = X.invoke(argv, text, timeout)  # R1-anchor
        finally:
            os.environ.pop(MAX_OUTPUT_ENV, None) if old is None else os.environ.__setitem__(MAX_OUTPUT_ENV, old)
        env, result_text, outcome, _err, fields = X.after_call(proc, dur)
        rc = RC_TIMEOUT if proc["timeout"] else proc["returncode"]
        if rc == 0 and outcome != "ok":
            rc = 1
        cont = continuation(fields, env, turns_halt)  # B8-anchor
        tail = err_tail(proc["stderr"]) if proc["returncode"] not in (0, None) else None  # B9-anchor
        halt = cont or (None if tail is None else f"exit {rc}: {err_class(tail)}")
        if cont and rc == 0:
            rc = 1
        run.last = {"stop_reason": fields.get("stop_reason"), "output_tokens": fields.get("output_tokens"), "num_turns": (env or {}).get("num_turns"), "err_tail": tail, "halt": halt}  # Y5-anchor
        return rc, (result_text or "").encode("utf-8"), claude_usage(fields, env)

    run.last = {"stop_reason": None}
    run.meta = {"provider": "claude", "model": model, "max_output_tokens": int(val)}
    return run


def gemini_usage(env):
    u = (env or {}).get("usage")
    if not isinstance(u, dict):
        return None
    if not isinstance(u.get("prompt_token_count"), int) or not isinstance(u.get("candidates_token_count"), int):
        return None
    return {k: u.get(k) for k in GEMINI_USAGE}


def gemini_runner(python_bin, model, system_text, temperature, thinking_budget, timeout, server_dir):
    py = Path(python_bin)
    if not py.is_file(): raise RunnerRefusal(f"gemini venv python not found ({py.name}): refusing any fallback interpreter")  # R3-anchor
    if temperature is None or thinking_budget is None:
        raise RunnerRefusal("temperature and thinking_budget are required, recorded arguments")
    if not system_text or not model or not server_dir:
        raise RunnerRefusal("model, system text and server directory are required")

    def child(mode, text):
        argv = [str(py), "-I", "-c", GEMINI_CALL, mode, str(server_dir), model, str(temperature),
                str(int(thinking_budget))]
        payload = json.dumps({"system": system_text, "text": text.decode("utf-8")}).encode("utf-8")
        try:
            p = subprocess.run(argv, input=payload, capture_output=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            child.err = None
            return RC_TIMEOUT, None
        child.err = err_tail(p.stderr) if p.returncode != 0 else None  # B12-anchor
        try:
            env = json.loads(p.stdout.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            env = None
        return p.returncode, env if isinstance(env, dict) else None

    def run(text):
        rc, env = child("call", text)
        run.last = {"stop_reason": None, "err_tail": child.err, "halt": None if child.err is None else f"exit {rc}: {err_class(child.err)}"}
        if rc == 0 and (env is None or not isinstance(env.get("text"), str)):
            rc = 2
        out = env["text"].encode("utf-8") if env and isinstance(env.get("text"), str) else b""
        return rc, out, gemini_usage(env)

    def count_tokens(text):
        rc, env = child("count", text)
        n = (env or {}).get("total_tokens")
        return n if rc == 0 and isinstance(n, int) and not isinstance(n, bool) else None

    run.count_tokens = count_tokens
    run.meta = {"provider": "gemini", "model": model, "temperature": str(temperature), "thinking_budget": int(thinking_budget)}  # R4-anchor
    return run
