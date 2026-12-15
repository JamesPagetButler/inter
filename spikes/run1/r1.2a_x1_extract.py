#!/usr/bin/env python3
"""Contextus spike r1.2a, line L1: the extraction driver (packet #9 + #9a).

Sends ONE paper's text to the extractor (`claude -p`, model default
`claude-opus-5-5`) ONCE, and records everything the pre-reg (r44/r45)
requires. Build-only in L1: it is tested with a fake `claude`
(`fake_claude_x1.py`) on synthetic fixtures; no model call was made.

Contract (packet #9 items 1-8, #9a items 1-9):
  * Arguments: --paper-id, --text-file, --text-sha256 (required; checked
    against the text bytes before any call), --out-dir (refused if it
    exists), --model, --window-tokens and --window-source (both
    required), --claude-bin (default `claude`), --lock-file, --repo,
    --timeout.
  * Pins are read at runtime with `git show <commit>:<path>` and their
    sha256 asserted before use (prompt, rubric, registry, validator).
    The validator is loaded into a temp dir and imported; it is never
    copied into the repo. The registry is passed to `validate_claim`
    explicitly from the pinned JSON (the validator's own
    `relation_registry_gen` import is stubbed, never executed).
  * System prompt = prompt bytes, then a line `---`, then rubric bytes;
    its sha256 is recorded.
  * The paper text goes on STDIN, never in argv (one argv string is
    capped at 131,072 bytes on this box). A call with no text gets
    stdin=/dev/null (`invoke(..., None, ...)`). UNVERIFIED: that the real
    `claude -p` reads its prompt from stdin; the pilot's first call
    verifies it.
  * Lock: one run at a time. The lock file is created with O_EXCL; a
    second run is refused. A STALE lock (a run that died) stays and
    refuses every later run: that is the safe side. Removing it is a
    manual, logged act by a human/foreman, never automatic.
  * Estimate = 12,028 + ceil(0.454 x characters) + 30,000 output reserve
    (integer arithmetic); refused before any call if it exceeds 0.9 x W.
  * ONE `outcome` per call (packet #13 G1): ok | declined | over-window |
    error | timeout | unparseable. A decline is `stop_reason == "refusal"`
    ONLY; it is never rerouted. Any other `is_error: true` is
    `over-window` if its text contains "context" or "too long" (case-
    insensitive), else `error`. Every non-ok outcome stops the run: no
    retry, no truncation (an over-window would trigger the chunker line;
    no chunker is built here). The whole error text goes to error.txt
    (never cut) and its sha256 into the telemetry line.
  * --lock-file is REQUIRED (no default, no host path in this file).
  * Quote rule (#9a item 2), for `quote`, `source_span` and
    `statement_quote`: after round 1.1's pinned `normalise(s, latex=True)`
    (director ruling (b), seq 1236; loaded by r1.2a_quote_norm.py from the
    pinned l2_build.py, never re-implemented) is applied to BOTH span and
    text, the span, `.strip()`ped, is an exact substring of the text.
    `normalise` collapses whitespace runs (Unicode isspace), maps curly
    quotes to straight ones and drops LaTeX `$ { }` and `\\( \\) \\[ \\]`;
    nothing else (no Unicode normalisation, no case folding).
  * Outputs under --out-dir: envelope.json (raw stdout) and calls.jsonl
    (one telemetry line per call), BOTH written immediately after the call
    returns, before any check (packet #13 G2); then error.txt (non-ok
    outcome only), result.txt (raw `.result`), claims.jsonl (claim lines
    only, never truncated; lines after CLAIMS-END other than p4 are
    counted as `post_end_lines`, never claims), meta.json (telemetry +
    checks). Telemetry never carries paper text, claim text or error text.
Exit codes: 0 outcome ok (checks are recorded, not gates);
2 refused before any call; 3 any other outcome.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import types


def _load_quote_norm():
    """The one shared loader module, imported from this file's own directory."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "r1.2a_quote_norm.py")
    spec = importlib.util.spec_from_file_location("r1_2a_quote_norm", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


quote_norm = _load_quote_norm()
QUOTE_LATEX = True  # M21-anchor

PINS = {
    "prompt": {"commit": "c9a31969fe7a97bb1d385544d2288008e8d05485",
               "path": "spikes/contextus-seed-corpus/r1.2a/prompts/extraction-v1.2a.md",
               "sha256": "b461e9e9a6127c9947f2c99a1a066e1e19c15794c1a095e55060bc468a2530af"},
    "rubric": {"commit": "13d9a9ef35c291e19add5cf699cba59800c0a992",
               "path": "ontology/relation-vocabulary/v3/relation-rubric-v3.txt",
               "sha256": "8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd"},
    "registry": {"commit": "13d9a9ef35c291e19add5cf699cba59800c0a992",
                 "path": "ontology/relation-vocabulary/v3/relation-types-v3.json",
                 "sha256": "ccaa5f2a1d7d9255fc75936d4bb72538370e4c1a30645a2f62d0caaa47253144"},
    "validator": {"commit": "b70f490945e36c01b651010bfaaf9df5e9826520",
                  "path": "spikes/run1/r1.1/relation_validator.py",
                  "sha256": "de691ceb24131663cda0c37592a7e41fe5d5ac2a76388caeed6e37651a9c1247"},
}
DEFAULT_MODEL = "claude-opus-5-5"
EST_FIXED = 12028
EST_MILLI_PER_CHAR = 454
OUTPUT_RESERVE = 30000
CAP = 40
OVER_WINDOW_WORDS = ("context", "too long")  # matched case-insensitively, nothing broader


class Refusal(Exception):
    def __init__(self, msg, over_window=False):
        super().__init__(msg)
        self.over_window = over_window


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def git_show(repo, commit, path):
    return subprocess.run(["git", "-C", repo, "show", f"{commit}:{path}"], check=True,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout


def check_pin(name, data):
    expected = PINS[name]["sha256"]
    got = sha256(data)
    if got != expected:  # M2-anchor
        raise Refusal(f"pin {name} sha256 mismatch: expected {expected}, got {got}.")
    return got


def load_validator(src):
    """Import the pinned validator from a temp dir (never copied into the repo)."""
    if "relation_registry_gen" not in sys.modules:
        stub = types.ModuleType("relation_registry_gen")

        def _no_registry():
            raise RuntimeError("x1: the registry is passed explicitly from the pinned JSON")
        stub.load_registry = _no_registry
        sys.modules["relation_registry_gen"] = stub
    tmp = tempfile.mkdtemp(prefix="x1-validator-")
    try:
        path = os.path.join(tmp, "relation_validator.py")
        with open(path, "wb") as f:
            f.write(src)
        spec = importlib.util.spec_from_file_location("x1_pinned_relation_validator", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def estimate(chars):
    return EST_FIXED + (EST_MILLI_PER_CHAR * chars + 999) // 1000 + OUTPUT_RESERVE


def norm_quote(s, normalise):
    """The pinned round 1.1 normalise (string part); applied to the span AND the text."""
    return normalise(s, latex=QUOTE_LATEX)[0]  # M20-anchor


def verbatim(span, norm_text, normalise):
    if not isinstance(span, str) or not span:
        return False
    span_n = norm_quote(span, normalise).strip()  # M22-anchor
    if not span_n:
        return False
    return span_n in norm_text  # M3-anchor


def attribution_problem(claim, norm_text, normalise):
    a = claim.get("attribution")
    m = claim.get("modality")
    if not isinstance(a, dict):
        return "attribution missing"
    if m == "cited":
        if not a.get("source_span"):
            return "cited without source_span"
        if not verbatim(a["source_span"], norm_text, normalise):
            return "source_span not verbatim"
    elif m == "stated":
        if not a.get("statement_quote") or not a.get("no_citation_note"):  # M13-anchor
            return "stated without statement_quote and no_citation_note"
        if not verbatim(a["statement_quote"], norm_text, normalise):
            return "statement_quote not verbatim"
    else:
        return "modality neither stated nor cited"
    return None


def check_output(result_text, text, rubric_first_line, validator, registry, normalise):
    """Mechanical checks; returns (checks, claim_lines). Counts only, no text."""
    norm_text = norm_quote(text, normalise)
    claims, claim_lines = [], []
    json_failures = 0
    claims_end = False
    p4_present = False
    rubric_echo = None
    post_end = 0
    for raw in result_text.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s == "CLAIMS-END":
            claims_end = True
            continue
        if claims_end:  # after CLAIMS-END only the p4 line belongs; anything else is counted
            try:
                obj = json.loads(s)
            except ValueError:
                obj = None
            if isinstance(obj, dict) and set(obj) == {"p4"}:
                p4_present = True
            else:
                post_end += 1
            continue
        try:
            obj = json.loads(s)
        except ValueError:
            json_failures += 1
            continue
        if not isinstance(obj, dict):
            json_failures += 1
        elif set(obj) == {"p4"}:
            p4_present = p4_present or claims_end  # M14-anchor (a p4 before CLAIMS-END is not p4)
        elif set(obj) == {"rubric_id"}:
            rubric_echo = obj["rubric_id"]
        else:
            claims.append(obj)
            claim_lines.append(s)
    n_claims = len(claims)
    capped = n_claims == CAP  # M4-anchor
    over_cap = n_claims > CAP
    validator_failing = violations = quote_bad = attr_bad_n = 0
    has_prop = doubt_true = ev_missing = dep_premises = dep_no_tail = 0
    for c in claims:
        try:
            viol = validator.validate_claim(c, registry)  # M10-anchor
        except Exception as e:  # a malformed claim must not crash the run
            viol = [f"validator raised {type(e).__name__}"]
        if viol:
            validator_failing += 1
            violations += len(viol)
        if not verbatim(c.get("quote"), norm_text, normalise):
            quote_bad += 1
        attr_bad = attribution_problem(c, norm_text, normalise)  # M11-anchor
        if attr_bad:
            attr_bad_n += 1
        if c.get("relation_type") == "has-property":
            has_prop += 1
        if c.get("doubt") is True:
            doubt_true += 1
        if str(c.get("doubt_reason") or "").startswith("evidence-missing:"):
            ev_missing += 1
        if c.get("relation_type") == "depends-on":
            tail = c.get("tail")  # premises from tail[].ref, never by splitting `object`
            if isinstance(tail, list):
                dep_premises += sum(1 for t in tail if isinstance(t, dict) and t.get("ref"))
            else:
                dep_no_tail += 1
    checks = {
        "n_claims": n_claims, "json_parse_failures": json_failures,
        "validator_failing_claims": validator_failing, "validator_violations": violations,
        "quote_not_verbatim": quote_bad, "attribution_bad": attr_bad_n,
        "rubric_echo_ok": rubric_echo == rubric_first_line, "claims_end_present": claims_end,  # M12-anchor
        "p4_present": p4_present, "post_end_lines": post_end, "capped": capped, "over_cap": over_cap,
        "has_property_share": round(has_prop / n_claims, 4) if n_claims else 0.0,
        "doubt_true": doubt_true, "evidence_missing": ev_missing,
        "depends_on_premises_from_tail": dep_premises, "depends_on_without_tail": dep_no_tail,
    }
    return checks, claim_lines


def extraction_system(prompt, rubric):
    """r82: the extractor's system text: prompt bytes, a line `---`, rubric bytes. ONE builder: the x1 entry
    and r1.2a_probe_run.runner_systems both call it (pilot 1 ran the extractor without the rubric)."""
    sep = b"" if prompt.endswith(b"\n") else b"\n"
    return prompt + sep + b"---\n" + rubric  # B1-anchor


def build_argv(claude_bin, system_prompt, model):
    return [claude_bin, "-p", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
            "--disable-slash-commands", "--no-session-persistence",
            "--system-prompt", system_prompt, "--model", model, "--output-format", "json"]


def invoke(argv, stdin_payload, timeout):
    t0 = time.monotonic()
    try:
        if stdin_payload is None:
            r = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
        else:
            r = subprocess.run(argv, input=stdin_payload, capture_output=True, timeout=timeout)
        res = {"returncode": r.returncode, "stdout": r.stdout, "stderr": r.stderr, "timeout": False}
    except subprocess.TimeoutExpired as e:
        res = {"returncode": None, "stdout": e.stdout or b"", "stderr": e.stderr or b"",
               "timeout": True}
    return res, round(time.monotonic() - t0, 3)


def parse_envelope(stdout):
    try:
        env = json.loads(stdout.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    return env if isinstance(env, dict) else None


def _declined(env, text):
    return "declined" if env.get("stop_reason") == "refusal" else None


def _errored(env, text):
    if env.get("is_error") is not True:
        return None
    low = text.lower()
    return "over-window" if any(w in low for w in OVER_WINDOW_WORDS) else "error"


def classify(proc, env, result_text):
    """Return (outcome, error_text). The decline rule runs BEFORE the is_error rule."""
    stderr_text = proc["stderr"].decode("utf-8", "replace")
    if proc["timeout"]:
        return "timeout", stderr_text  # M26-anchor
    if env is None:
        return "unparseable", stderr_text
    text = result_text or stderr_text  # M25-anchor
    for rule in (_declined, _errored):  # M16-anchor
        outcome = rule(env, text)
        if outcome:
            return outcome, text
    if proc["returncode"] != 0:  # M24-anchor
        return "error", text
    return "ok", None


def after_call(proc, dur):
    """Guarded parse + telemetry fields (packet #14 G2e: two separate guards).

    A JSON parse failure is `unparseable` with usage zeroed (parse_envelope returns None and
    classify says so). A bad `usage` zeroes the token fields and sets usage_parse_failed, but
    KEEPS env and the outcome, so result.txt and claims.jsonl are still written."""
    env = parse_envelope(proc["stdout"])
    result_text = env.get("result") if env and isinstance(env.get("result"), str) else ""
    outcome, error_text = classify(proc, env, result_text)
    keys = sorted(env) if env else None
    usage_parse_failed = False
    try:
        usage = (env or {}).get("usage") or {}
        inp = int(usage.get("input_tokens") or 0)
        cc = int(usage.get("cache_creation_input_tokens") or 0)
        cr = int(usage.get("cache_read_input_tokens") or 0)
        out = int(usage.get("output_tokens") or 0)
    except (AttributeError, TypeError, ValueError):  # M27-anchor
        inp = cc = cr = out = 0
        usage_parse_failed = True
    weighted = inp + cc + out + 0.1 * cr  # M9-anchor
    fields = {
        "input_tokens": inp, "cache_creation_input_tokens": cc, "cache_read_input_tokens": cr,
        "output_tokens": out, "weighted": round(weighted, 1), "duration_s": dur,
        "duration_ms": (env or {}).get("duration_ms"), "total_cost_usd": (env or {}).get("total_cost_usd"),
        "exit_status": "timeout" if proc["timeout"] else proc["returncode"],
        "is_error": (env or {}).get("is_error"), "stop_reason": (env or {}).get("stop_reason"),
        "envelope_parsed": env is not None, "envelope_keys": keys,
        "usage_parse_failed": usage_parse_failed,
        "envelope_sha256": sha256(proc["stdout"]),
        "stderr_sha256": sha256(proc["stderr"]), "result_sha256": sha256(result_text.encode("utf-8")),
        "outcome": outcome,
        "error_text_sha256": None if error_text is None else sha256(error_text.encode("utf-8")),
        "error_text_chars": None if error_text is None else len(error_text),
    }
    return env, result_text, outcome, error_text, fields


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")


def acquire_lock(lock_file):
    lock_path = os.path.abspath(lock_file)
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    try:
        fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)  # M7-anchor
    except FileExistsError:
        raise Refusal(f"lock file {lock_path} exists; another run is active or a run died "
                      f"(a stale lock is removed only by hand, and logged).")
    os.write(fd, f"pid={os.getpid()} started={time.time():.0f}\n".encode())
    os.close(fd)
    return lock_path


def run_locked(args, out_dir):
    with open(args.text_file, "rb") as f:
        text_bytes = f.read()
    text_sha = sha256(text_bytes)
    if text_sha != args.text_sha256:  # M8-anchor
        raise Refusal(f"text sha256 mismatch: expected {args.text_sha256}, got {text_sha}.")
    text = text_bytes.decode("utf-8")
    raw = {n: git_show(args.repo, p["commit"], p["path"]) for n, p in PINS.items()}
    pin_shas = {n: check_pin(n, b) for n, b in raw.items()}
    qp = quote_norm.PIN
    try:
        normalise = quote_norm.load(git_show(args.repo, qp["commit"], qp["path"]))
    except quote_norm.QuoteNormRefusal as e:
        raise Refusal(str(e))  # M60-anchor
    validator = load_validator(raw["validator"])
    registry = json.loads(raw["registry"].decode("utf-8"))
    rubric_first_line = raw["rubric"].decode("utf-8").split("\n", 1)[0]
    system_prompt = extraction_system(raw["prompt"], raw["rubric"])
    chars = len(text)
    est = estimate(chars)
    if args.window_tokens == "unknown":
        if not args.allow_unknown_window:
            raise Refusal("window unknown and --allow-unknown-window not given.")
        window = None
    else:
        try:
            window = int(args.window_tokens)
        except ValueError:
            raise Refusal("--window-tokens must be an integer or 'unknown'.")
        over = est * 10 > 9 * window  # M15-anchor (strictly over 0.9 x W; equal is sent)
        if over:  # M5-anchor
            raise Refusal(f"over-window: estimate {est} tokens exceeds 0.9 x W "
                          f"(W={window}, source: {args.window_source}).", over_window=True)
    tel = {
        "paper_id": args.paper_id, "model": args.model, "pins_sha256": pin_shas,
        "quote_norm_pin_sha256": qp["sha256"],
        "system_prompt_sha256": sha256(system_prompt), "text_sha256": text_sha,
        "text_chars": chars, "estimate_tokens": est, "window_tokens": window,
        "window_source": args.window_source, "allow_unknown_window": bool(args.allow_unknown_window),
        "chunked": False,
    }

    stdin_payload, extra_args = text_bytes, []  # M1-anchor
    argv = build_argv(args.claude_bin, system_prompt.decode("utf-8"), args.model) + extra_args
    if args.rate is not None and (args.band_lo is None or args.band_hi is None):
        raise Refusal("--rate needs both --band-lo and --band-hi.")
    proc, dur = invoke(argv, stdin_payload, args.timeout)
    # G2: raw envelope, guarded parse and the telemetry line, ALL before any check.
    with open(os.path.join(out_dir, "envelope.json"), "wb") as f:
        f.write(proc["stdout"])
    env, result_text, outcome, error_text, fields = after_call(proc, dur)
    tel.update(fields)
    with open(os.path.join(out_dir, "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(tel, sort_keys=True) + "\n")
    if outcome != "ok":
        pass  # M6-anchor (never retry: a call that may have spent tokens is not repeated)

    failed = outcome != "ok"
    tel = dict(tel, capped=False, over_cap=False)  # meta.json only; set by the checks below
    # packet #15 G6: informational FLAGS only; they never change the outcome and never truncate.
    hit_max = (env or {}).get("stop_reason") == "max_tokens"  # M28-anchor
    tel["over_reserve"] = hit_max  # OR'd with a missing CLAIMS-END once the checks have run
    tel["over_band"] = None  # null unless --rate was given AND the checks ran
    if error_text is not None:
        with open(os.path.join(out_dir, "error.txt"), "w", encoding="utf-8") as f:
            f.write(error_text)
    if env is not None:
        with open(os.path.join(out_dir, "result.txt"), "w", encoding="utf-8") as f:
            f.write(result_text)
    checks = None
    if not failed:
        checks, claim_lines = check_output(result_text, text, rubric_first_line, validator, registry,
                                             normalise)
        tel["capped"], tel["over_cap"] = checks["capped"], checks["over_cap"]
        tel["over_reserve"] = hit_max or not checks["claims_end_present"]
        if args.rate is not None:
            n, expect = checks["n_claims"], args.rate * len(text)
            tel["over_band"] = n < args.band_lo * expect or n > args.band_hi * expect  # M29-anchor
        with open(os.path.join(out_dir, "claims.jsonl"), "w", encoding="utf-8") as f:
            for line in claim_lines:
                f.write(line + "\n")
    write_json(os.path.join(out_dir, "meta.json"), {"telemetry": tel, "checks": checks, "refused": None})
    return 3 if failed else 0


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--paper-id", required=True)
    p.add_argument("--text-file", required=True)
    p.add_argument("--text-sha256", required=True,
                   help="sha256 of the text file (pilot: from the calibration snapshot manifests)")
    p.add_argument("--out-dir", required=True, help="must not exist")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--window-tokens", required=True, help="integer W, or 'unknown'")
    p.add_argument("--window-source", required=True, help="where W came from, with its date")
    p.add_argument("--allow-unknown-window", action="store_true",
                   help="TEST-ONLY. Never used in the pilot: when no API read of W is available the "
                        "pilot runs with --window-tokens 1000000 --window-source 'Anthropic model "
                        "documentation (pointer), <date>'; a smaller real window then shows up as a "
                        "context-length error, logged over-window with its text, which triggers the "
                        "chunker line (#9a item 8).")
    p.add_argument("--rate", type=float, default=None,
                   help="claims per character, for the informational over_band flag (G6)")
    p.add_argument("--band-lo", type=float, default=None, help="factor; required with --rate")
    p.add_argument("--band-hi", type=float, default=None, help="factor; required with --rate")
    p.add_argument("--claude-bin", default="claude")
    p.add_argument("--lock-file", required=True, help="no default: the runner names it")
    p.add_argument("--repo", default=os.path.dirname(os.path.abspath(__file__)),
                   help="git repo holding the pin commits")
    p.add_argument("--timeout", type=float, default=3600.0)
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    out_dir = os.path.abspath(args.out_dir)
    try:
        if os.path.exists(out_dir):
            raise Refusal(f"out dir {out_dir} already exists.")
        os.makedirs(out_dir)
        lock_path = None
        try:
            lock_path = acquire_lock(args.lock_file)
            return run_locked(args, out_dir)
        except Refusal as e:
            write_json(os.path.join(out_dir, "meta.json"),
                       {"paper_id": args.paper_id, "refused": f"REFUSED: {e}",
                        "outcome": "over-window" if e.over_window else None,
                        "telemetry": None, "checks": None})
            raise
        finally:
            if lock_path is not None:
                try:
                    os.unlink(lock_path)
                except FileNotFoundError:
                    pass
    except Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
