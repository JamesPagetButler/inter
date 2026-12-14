"""Tests for the dual-provider per-call cost log and the Gemini ceiling (packet #48 items 9 and 10;
packet #49 seat 3): r1.2a_pilot_cost.py. No model call. Oracles are written here from the fixture's
numbers, never read back from the module under test. Run ONLY under boxrun, --import-mode=importlib."""
import importlib.util
import json
import math
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


C = _load("r1.2a_pilot_cost.py", "r1_2a_pilot_cost_t")
G = C.G
PROV = {"extractor": "claude", "opus": "claude", "gemini": "gemini"}
CU = {"input_tokens": 1200, "cache_creation_input_tokens": 300, "cache_read_input_tokens": 4000, "output_tokens": 250}
CU_W10 = 10 * (1200 + 300 + 250) + 4000  # oracle: input + cache_creation + output + 0.1 x cache_read, x10
GU = {"prompt_token_count": 5000, "candidates_token_count": 400, "thoughts_token_count": 900,
      "total_token_count": 6300, "cached_content_token_count": 1000}
GU_UNITS = 5000 + 900 + 400  # oracle: prompt + thoughts + candidates; cached is a SUBSET of prompt


def named(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        pytest.fail(f"NAMED {name}: raised {type(e).__name__}: {e}")


def rec(key, grader, usage, step="s1", stage="grade", rc=0):
    return {"key": key, "grader": grader, "model": f"m-{grader}", "step": step, "stage": stage,
            "call_sha256": "a" * 64, "rc": rc, "usage": usage, "wall": 0.5}


def lines(p):
    return [json.loads(s) for s in Path(p).read_text(encoding="utf-8").splitlines()] if Path(p).exists() else []


def pc(tmp, stop=10 ** 9):
    return C.PilotCost(Path(tmp) / "cost.jsonl", stop, PROV, clock=lambda: 0.0)


# ---- item 9
def test_one_record_per_call_both_providers_written_before_next_call(tmp_path):
    c = pc(tmp_path)
    seq = [rec("A/part-1", "extractor", CU, step="extract", stage="extract"), rec("C/opus/1", "opus", CU),
           rec("C/gemini/2", "gemini", GU), rec("C/opus/3", "opus", CU, step="s2")]
    for i, r in enumerate(seq, 1):
        named("write", c.after, "P1", r)
        got = lines(tmp_path / "cost.jsonl")
        assert len(got) == i, f"C6 property: {len(got)} records on disk after call {i} (written before the next call)"
        assert got[-1]["key"] == r["key"], f"C1 property: record for {r['key']} missing (got {got[-1]['key']})"
    want = {"paper", "stage", "step", "grader", "model", "call_sha256", "rc", "wall", "usage", "provider", "key"}
    for x in lines(tmp_path / "cost.jsonl"):
        assert want <= set(x), f"item9 property: record fields missing {want - set(x)}"
    assert [x["provider"] for x in lines(tmp_path / "cost.jsonl")] == ["claude", "claude", "gemini", "claude"]


def test_claude_weighted_exact_all_four_terms(tmp_path):
    c = pc(tmp_path)
    x = named("claude-write", c.write, "P1", rec("C/opus/1", "opus", CU))
    assert x["weighted_x10"] == CU_W10, f"C2 C3 property: weighted_x10 {x['weighted_x10']} != {CU_W10}"
    assert x["weighted"] == CU_W10 / 10 and x["usage"] == CU, f"item9 property: weighted/usage {x}"
    assert c.spent["P1"] == CU_W10, f"item9 property: spent {c.spent}"


def test_claude_weighted_each_term_counts(tmp_path):
    c = pc(tmp_path)
    for k, w in (("cache_creation_input_tokens", 10), ("output_tokens", 10), ("input_tokens", 10),
                 ("cache_read_input_tokens", 1)):
        u = {f: 0 for f in CU}
        u[k] = 7
        x = named("term", c.write, "P1", rec(f"C/opus/{k}", "opus", u))
        assert x["weighted_x10"] == 7 * w, f"C2 C3 property: {k} term weighs {x['weighted_x10']}, want {7 * w}"


def test_gemini_usage_as_returned_never_folded_into_weighted(tmp_path):
    c = pc(tmp_path)
    x = named("gemini-write", c.write, "P1", rec("C/gemini/1", "gemini", GU))
    assert x["usage"] == GU, f"item9 property: gemini usage not as returned {x['usage']}"
    assert "weighted" not in x and "weighted_x10" not in x, f"C4 property: gemini usage folded into weighted {x}"
    assert c.spent.get("P1", 0) == 0, f"C4 property: gemini spend entered the Claude ledger {c.spent}"
    assert x["gemini_units"] == GU_UNITS and c.gemini_spent == GU_UNITS, f"C7 property: units {x['gemini_units']}"


def test_gemini_units_rule(tmp_path):
    assert C.gemini_units(GU) == GU_UNITS, f"C7 property: gemini_units {C.gemini_units(GU)} != {GU_UNITS}"
    assert C.gemini_units({"prompt_token_count": 3, "candidates_token_count": 0, "thoughts_token_count": 11}) == 14, \
        "C7 property: thoughts not counted"
    assert C.gemini_units({"prompt_token_count": 3, "candidates_token_count": 5, "cached_content_token_count": 2}) == 8, \
        "C7 property: cached count added (it is a subset of the prompt)"


def test_usage_null_logged_then_halts(tmp_path):
    c = pc(tmp_path)
    for g in ("opus", "gemini"):
        try:
            c.after("P1", rec(f"C/{g}/1", g, None))
        except C.UsageNull as e:
            assert getattr(e, "is_halt", False), "C5 property: UsageNull is not a halt"
        except Exception as e:
            pytest.fail(f"C5 property: usage null raised {type(e).__name__}, not UsageNull")
        else:
            pytest.fail(f"C5 property: a usage-null {g} call did not halt")
        last = lines(tmp_path / "cost.jsonl")[-1]
        assert last["usage"] is None and last["grader"] == g, f"C5 property: usage-null record not logged {last}"


def test_refusals_stop_and_providers(tmp_path):
    for stop in (None, 0, -1):
        with pytest.raises(C.LOG.Refusal):
            C.PilotCost(tmp_path / "x.jsonl", stop, PROV)
    with pytest.raises(C.LOG.Refusal):
        C.PilotCost(tmp_path / "x.jsonl", 10, {"opus": "openai"})
    with pytest.raises(C.LOG.Refusal):
        pc(tmp_path).write("P1", rec("k", "nobody", CU))


def test_resume_recounts_both_ledgers(tmp_path):
    c = pc(tmp_path)
    c.write("P1", rec("C/opus/1", "opus", CU))
    c.write("P1", rec("C/gemini/2", "gemini", GU))
    d = pc(tmp_path)
    assert d.spent == {"P1": CU_W10} and d.gemini_spent == GU_UNITS and d.n == 2, \
        f"item9 property: resume recount ({d.spent}, {d.gemini_spent}, {d.n})"
    assert (d.gemini_in, d.gemini_out) == (5000, 1300), f"item10 property: in/out split {(d.gemini_in, d.gemini_out)}"


# ---- item 10
def gate(tmp, ceiling=10 ** 6, pin="2", pout="12", max_output=1000, count_tokens=None, cost=None):
    return C.GeminiGate(cost or pc(tmp), ceiling, pin, pout, max_output, "0.454", count_tokens)


def test_required_arguments_refused(tmp_path):
    for i in range(4):
        a = [10 ** 6, "2", "12", 1000]
        for bad in (None, 0):
            a[i] = bad
            try:
                C.GeminiGate(pc(tmp_path), *a)
            except G.PilotRefusal:
                continue
            except Exception as e:
                pytest.fail(f"D4 property: missing argument {i} raised {type(e).__name__}, not PilotRefusal")
            pytest.fail(f"D4 property: missing required argument {i} ({bad!r}) accepted")


def test_projection_chars_x_rate_plus_max_output(tmp_path):
    g = gate(tmp_path)
    text = b"x" * 1001
    proj, src = g.projected(text)
    want = math.ceil(454 * 1001 / 1000) + 1000  # 455 + 1000, written here
    assert (proj, src) == (want, "chars_x_rate"), f"D2 property: projection {proj} ({src}) != {want}"


def test_projection_uses_count_tokens_when_present(tmp_path):
    g = gate(tmp_path, count_tokens=lambda t: 777)
    assert g.projected(b"x" * 50) == (777 + 1000, "count_tokens"), f"D2 property: {g.projected(b'x' * 50)}"


def test_ceiling_checked_before_the_call_with_projection(tmp_path):
    c = pc(tmp_path)
    c.write("P1", rec("C/gemini/1", "gemini", GU))
    text = b"y" * 1000  # projected 454 + 1000 = 1454
    ok = gate(tmp_path, ceiling=GU_UNITS + 1454, cost=c)
    assert named("at-ceiling", ok.check, "C/gemini/2", text) == 1454, "D1 property: a call landing on the ceiling refused"
    over = gate(tmp_path, ceiling=GU_UNITS + 1453, cost=c)
    try:
        over.check("C/gemini/3", text)
    except C.Halt as e:
        assert getattr(e, "is_halt", False), "D1 property: the ceiling stop is not a halt"
    else:
        pytest.fail("D1 property: a call whose projected spend passes the ceiling was not stopped")
    ck = over.checks[-1]
    assert (ck["spent"], ck["projected"]) == (GU_UNITS, 1454), f"D1 D2 property: check record {ck}"


def test_projection_alone_stops_on_empty_log(tmp_path):
    g = gate(tmp_path, ceiling=1453)
    with pytest.raises(C.Halt):
        g.check("C/gemini/1", b"y" * 1000)


def test_dollars_use_both_prices(tmp_path):
    g = gate(tmp_path)
    assert g.dollars(10 ** 6, 10 ** 6) == "14", f"D3 property: 1M in at $2 + 1M out at $12 gave {g.dollars(10 ** 6, 10 ** 6)}"
    assert g.dollars(500000, 250000) == "4", f"D3 property: 0.5M in + 0.25M out gave {g.dollars(500000, 250000)}"


def test_summary_dollars_from_the_log(tmp_path):
    c = pc(tmp_path)
    c.write("P1", rec("C/gemini/1", "gemini", GU))
    s = gate(tmp_path, cost=c).summary()
    want = str(round((5000 * 2 + 1300 * 12) / __import__("fractions").Fraction(10 ** 6), 6))
    assert s["spent_usd"] == want and s["spent_units"] == GU_UNITS, f"D3 property: summary {s}"
    assert s["gemini_price_per_mtok_in"] == "2" and s["gemini_price_per_mtok_out"] == "12" and s["gemini_token_ceiling"] == 10 ** 6
