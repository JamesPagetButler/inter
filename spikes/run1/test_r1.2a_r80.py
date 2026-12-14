"""Packet #80 (R76 G2; director ruling, cartan 1956): the Gemini S4 runner has no file route, so its invariant is
"the system text the runner was BUILT with is the call's system". s4_make sets meta system_file_sha256 to the sha256
of the EXACT str handed to gemini_runner (utf-8), computed there, never copied from the key, and system_route
"gemini-text". run_s4 is unchanged. Stub executables only: no model call, no network. Run ONLY under boxrun."""
import hashlib
import importlib.util
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PRUN = _load("r1.2a_pilot_run.py", "r1_2a_pilot_run_t80")
S4L = _load("r1.2a_s4layout.py", "r1_2a_s4layout_t80")
T = _load("test_r1.2a_r77.py", "test_r77_for_r80")
e2e = T.e2e
G = {"name": "gemini"}


def _make(tmp):
    py = tmp / "py"  # a stub path: never executed by these unit tests (the refusal comes first)
    py.write_text("#!/bin/sh\nexit 9\n")
    a = types.SimpleNamespace(gemini_python=str(py), gemini_model="gemini-test", gemini_temperature="0.0",
                              gemini_thinking_budget="10000", timeout=5, gemini_server_dir=str(tmp))
    return PRUN.s4_make(a, None, tmp, [])


def test_gemini_s4_built_with_other_system_refused(tmp_path):
    make, call_sys, other = _make(tmp_path), "SYSTEM A\npaper", "SYSTEM B\npaper"
    key = S4L.sha256(call_sys.encode("utf-8"))
    r = make(G, other, key)
    assert r.meta["system_file_sha256"] == hashlib.sha256(other.encode("utf-8")).hexdigest() != key
    calls = [{"paper_id": "P1", "grader": "gemini", "ns": [1], "sha256": "x", "system": call_sys,
              "system_sha256": key, "text": "claim"}]
    with pytest.raises(S4L.Refusal, match="is not the call's system"):
        S4L.run_s4(calls, lambda s, k: make(G, other, k), [])


def test_gemini_s4_meta_is_sha_of_exact_utf8_str_non_ascii(tmp_path, monkeypatch):
    st, seen, real = "grader system ≤ₚ Ω\npaper", {}, PRUN.PR.R.gemini_runner
    monkeypatch.setattr(PRUN.PR.R, "gemini_runner", lambda *x: seen.setdefault("st", x[2]) and real(*x))
    for system in (st, st.encode("utf-8")):
        seen.clear()
        r = _make(tmp_path)(G, system, "not-the-sha")
        assert seen["st"] == st and isinstance(seen["st"], str)
        assert r.meta["system_file_sha256"] == hashlib.sha256(seen["st"].encode("utf-8")).hexdigest()
        assert r.meta["system_file_sha256"] == S4L.sha256(st.encode("utf-8"))
        assert r.meta["system_route"] == "gemini-text" and r.meta["provider"] == "gemini"  # R4 meta kept


def test_e2e_reaches_gemini_s4_call_with_route(e2e):
    rj = T.run(e2e)
    assert rj["run_halt"] is None, rj
    rw = T.rows(e2e)
    assert any(r["grader"] == "gemini" and r.get("system_route") == "gemini-text" for r in rw), rw
    assert any(r.get("system_route") == "file" for r in rw), rw
