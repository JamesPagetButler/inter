"""Tests for the two REAL runners (packet #48 item 5, spec L5 rev3 items 5 and 12; packet #49 seat 3):
r1.2a_runners.py driven by STUB binaries only (fake_runner_bins.py): no model call, no network. Oracles
(the canned usage, the canned result text) come from the stub fixture, never from the module under
test. Run ONLY under boxrun, with --import-mode=importlib."""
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


R = _load("r1.2a_runners.py", "r1_2a_runners_t")
B = _load("fake_runner_bins.py", "fake_runner_bins_t")
TEXT = "Claim text: the flurb index of a zorbic lattice is 7.\n"
SYS = "SYSTEM PROMPT (test)"
MODEL = "claude-opus-5-5"


def named(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:  # an exception is reported as a NAMED failure, never a bare error
        pytest.fail(f"NAMED {name}: raised {type(e).__name__}: {e}")


def calls(rec):
    p = Path(rec)
    return [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


@pytest.fixture
def stub(tmp_path, monkeypatch):
    rec = tmp_path / "rec.jsonl"
    monkeypatch.setenv("FAKE_RUNNER_REC", str(rec))
    monkeypatch.setenv("FAKE_RUNNER_MODE", "clean")
    return {"claude": B.wrapper(tmp_path, "claude"), "python": B.wrapper(tmp_path, "python"),
            "rec": rec, "tmp": tmp_path}


def gem(stub, **kw):
    a = dict(python_bin=stub["python"], model=R.GEMINI_MODEL, system_text=SYS, temperature=0.0,
             thinking_budget=10000, timeout=30, server_dir=str(stub["tmp"] / "srv"))
    a.update(kw)
    return R.gemini_runner(**a)


# ---- opus_runner
def test_opus_clean_text_on_stdin_never_argument(stub):
    run = R.opus_runner(stub["claude"], SYS, MODEL, 30)
    rc, out, usage = named("opus-clean", run, TEXT.encode("utf-8"))
    c = calls(stub["rec"])
    assert len(c) == 1, f"R1 property: one stub call per run, got {len(c)}"
    assert c[0]["stdin"] == TEXT, "R1 property: the call text goes on stdin"
    assert all(TEXT.strip() not in a for a in c[0]["argv"]), "R1 property: the call text appears in argv"
    assert c[0]["argv"] == R.X.build_argv(stub["claude"], SYS, MODEL)[1:], "R1 property: argv is build_argv's"
    assert rc == 0 and out == B.RESULT.encode("utf-8"), f"item5 property: clean call rc/out ({rc}, {out!r})"
    assert run.meta == {"provider": "claude", "model": MODEL, "max_output_tokens": 128000}, f"item5 property: opus meta {run.meta}"


def test_opus_usage_is_the_four_anthropic_fields(stub):
    _, _, usage = named("opus-usage", R.opus_runner(stub["claude"], SYS, MODEL, 30), TEXT.encode("utf-8"))
    assert usage == B.CLAUDE_USAGE, f"R2 property: usage {usage} != the stub's four fields {B.CLAUDE_USAGE}"


def test_opus_nonzero_exit_is_a_failed_call(stub, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "nonzero")
    rc, _, _ = named("opus-nonzero", R.opus_runner(stub["claude"], SYS, MODEL, 30), TEXT.encode("utf-8"))
    assert rc != 0, "item5 property: a nonzero stub exit returned rc 0"


def test_opus_unreadable_usage_is_none_not_zero(stub, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "badusage")
    _, _, usage = named("opus-badusage", R.opus_runner(stub["claude"], SYS, MODEL, 30), TEXT.encode("utf-8"))
    assert usage is None, f"item5 property: unreadable usage must be None (a stop), got {usage}"


def test_opus_timeout_is_rc_124(stub, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "timeout")
    rc, _, usage = named("opus-timeout", R.opus_runner(stub["claude"], SYS, MODEL, 1), TEXT.encode("utf-8"))
    assert rc == R.RC_TIMEOUT and usage is None, f"item5 property: timeout gave rc {rc}, usage {usage}"


def test_opus_system_prompt_required(stub):
    with pytest.raises(R.RunnerRefusal):
        R.opus_runner(stub["claude"], "", MODEL, 30)


# ---- gemini_runner
def test_gemini_clean_argv_stdin_and_usage(stub):
    run = named("gemini-build", gem, stub)
    rc, out, usage = named("gemini-clean", run, TEXT.encode("utf-8"))
    c = calls(stub["rec"])
    assert len(c) == 1 and c[0]["kind"] == "python", f"item5 property: one stub interpreter call, got {c}"
    a = c[0]["argv"]
    assert a[0] == "-I" and a[1] == "-c" and a[2] == R.GEMINI_CALL, "item5 property: isolated -c call shape"
    assert a[3:] == ["call", str(stub["tmp"] / "srv"), R.GEMINI_MODEL, "0.0", "10000"], \
        f"item5 property: mode/server/model/temperature/budget are ARGUMENTS, got {a[3:]}"
    assert json.loads(c[0]["stdin"]) == {"system": SYS, "text": TEXT}, "item5 property: system+text on stdin"
    assert all(TEXT.strip() not in x for x in a), "item5 property: the call text appears in argv"
    assert rc == 0 and out == B.RESULT.encode("utf-8"), f"item5 property: clean gemini rc/out ({rc}, {out!r})"
    assert usage == B.GEMINI_USAGE, f"item5 property: usage_metadata as returned, got {usage}"
    assert "weighted" not in usage and "weighted_x10" not in usage, "item5 property: gemini usage converted"


def test_gemini_meta_records_model_temperature_budget(stub):
    run = named("gemini-meta", gem, stub, temperature=0.7, thinking_budget=2048)
    assert run.meta.get("temperature") == "0.7", f"R4 property: temperature not recorded in meta {run.meta}"
    assert run.meta.get("thinking_budget") == 2048, f"R4 property: thinking_budget not recorded {run.meta}"
    assert run.meta.get("model") == R.GEMINI_MODEL and run.meta.get("provider") == "gemini", \
        f"R4 property: model/provider not recorded {run.meta}"


def test_gemini_missing_interpreter_refused_never_fallback(stub):
    missing = stub["tmp"] / "no-such-venv" / "python"
    try:
        gem(stub, python_bin=str(missing))
    except R.RunnerRefusal as e:
        assert "fallback" in str(e), f"R3 property: refusal message {e}"
    except Exception as e:
        pytest.fail(f"R3 property: missing interpreter raised {type(e).__name__}, not RunnerRefusal")
    else:
        pytest.fail("R3 property: a missing gemini interpreter was accepted (a fallback interpreter)")
    assert calls(stub["rec"]) == [], "R3 property: something ran"


def test_gemini_temperature_and_budget_required(stub):
    for kw in ({"temperature": None}, {"thinking_budget": None}, {"server_dir": ""}):
        with pytest.raises(R.RunnerRefusal):
            gem(stub, **kw)


def test_gemini_nonzero_exit(stub, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "nonzero")
    rc, _, _ = named("gemini-nonzero", gem(stub), TEXT.encode("utf-8"))
    assert rc == 3, f"item5 property: the interpreter's exit code is the rc, got {rc}"


def test_gemini_unreadable_usage_is_none(stub, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "badusage")
    rc, _, usage = named("gemini-badusage", gem(stub), TEXT.encode("utf-8"))
    assert usage is None, f"item5 property: unreadable gemini usage must be None, got {usage}"


def test_gemini_timeout_is_rc_124(stub, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "timeout")
    rc, out, usage = named("gemini-timeout", gem(stub, timeout=1), TEXT.encode("utf-8"))
    assert rc == R.RC_TIMEOUT and usage is None and out == b"", f"item5 property: timeout ({rc}, {usage})"


def test_gemini_count_tokens_on_the_same_path(stub):
    n = named("gemini-count", gem(stub).count_tokens, TEXT.encode("utf-8"))
    c = calls(stub["rec"])
    assert n == 777 and c[-1]["argv"][3] == "count", f"item10 property: count_tokens ({n}, {c[-1]['argv'][3:4]})"


def test_r69_e2big_boundary_131071_allowed_131072_refused(monkeypatch):  # packet #69 item 1, mutant F8
    monkeypatch.setattr(R, "claude_argv_runner", lambda argv, model, timeout, turns_halt=True: "string-route")
    monkeypatch.setattr(R.X, "build_argv", lambda *a: ["claude"])
    assert R.opus_runner("claude", "a" * 131071, MODEL, 5) == "string-route"
    with pytest.raises(R.RunnerRefusal, match="131072 bytes"):
        R.opus_runner("claude", "a" * 131072, MODEL, 5)
