"""Packet #100 (contextus#51 G1): num_turns per call. Every Claude row of cost.jsonl and every row of calls.jsonl
records the envelope's num_turns (the integer, None when the envelope has none). STUB executables only (no model,
no network). Run ONLY under boxrun, L3_REPO set."""
import importlib.util, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

T82 = _load("test_r1.2a_r82.py", "t82_r100")
e2e, go, logl, rows = T82.e2e, T82.go, T82.logl, T82.rows

def _cost_claude(e):
    return [json.loads(ln) for ln in logl(e, "cost.jsonl") if '"provider": "claude"' in ln]

def test_cost_rows_record_num_turns_one(e2e):
    go(e2e, STUB_TURNS_AT="99")  # the envelope reports num_turns 1 on every call
    cr = _cost_claude(e2e)
    assert cr, cr
    assert all(r.get("num_turns") == 1 for r in cr), [(r["key"], r.get("stage"), r.get("num_turns")) for r in cr]  # N2/N3/N4/N5/N6-anchor

def test_cost_row_records_the_count_not_a_flag(e2e):
    go(e2e, STUB_TURNS_AT="1")  # the call halts (r82) but its usage row is still written, with the count
    cr = _cost_claude(e2e)
    assert cr and cr[0]["num_turns"] == 2, cr

def test_calls_rows_record_num_turns(e2e):
    go(e2e, STUB_TURNS_AT="99")
    rs = rows(e2e)
    assert rs
    bad = [(r.get("grader"), r.get("n"), r.get("num_turns")) for r in rs if r.get("provider") == "claude" and r.get("num_turns") != 1]
    assert not bad, bad  # N1-anchor

def test_absent_envelope_field_is_logged_as_none_never_as_one(e2e):
    go(e2e)  # the stub envelope carries no num_turns: the key is there, its value None (not a guessed 1)
    cr, rs = _cost_claude(e2e), [r for r in rows(e2e) if r.get("provider") == "claude"]
    assert cr and rs and all("num_turns" in r and r["num_turns"] is None for r in cr + rs), (cr[:1], rs[:1])  # N2/N1-anchor
