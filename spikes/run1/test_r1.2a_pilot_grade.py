"""Tests for the pilot driver's stage C and cartan's seat-1 review (packet #48 item D and seq 1665;
packet #49 seat 3): run_probe end to end on the synthetic paper with STUB runners (the L3 fake grader
behind a runner wrapper); no model call. Oracles come from the fixture. Run ONLY under boxrun, with
--import-mode=importlib; L3_REPO names the git repo holding the pinned blobs and normalise."""
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("r1.2a_pilot.py", "r1_2a_pilot_gr")
F = _load("fake_pilot.py", "fake_pilot_gr")
PT = _load("test_r1.2a_l3_parse.py", "test_r1_2a_l3_parse_gr")
G, CK, L3 = P.G, P.CK, P.FLOW.L3
RID = PT.RID
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
NORM = CK.load_normalise(REPO)
W, WSRC = 1_000_000, "test: synthetic W"
S_SMALL = 12028 + 700
FAKE = [sys.executable, str(HERE / "fake_grader_l3.py")]
CU = {"input_tokens": 900, "cache_creation_input_tokens": 100, "cache_read_input_tokens": 40, "output_tokens": 120}
GU = {"prompt_token_count": 800, "candidates_token_count": 60, "thoughts_token_count": 90,
      "total_token_count": 950, "cached_content_token_count": 0}
MOVE = {"2": "The proof is outside this paragraph."}


def named(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception as e:
        pytest.fail(f"NAMED {name}: raised {type(e).__name__}: {e}")


class Grader:
    """A stub runner f(text_bytes) -> (rc, out, usage) around the L3 fake grader; records texts."""

    def __init__(self, usage, env=None, usage_none_at=None):
        self.usage, self.env, self.usage_none_at, self.calls = usage, env or {}, usage_none_at, []

    def __call__(self, b):
        self.calls.append(b)
        argv = ["env"] + [f"{k}={json.dumps(v)}" for k, v in sorted(self.env.items())] + FAKE
        rc, out = L3.run_grader(argv, b)
        return rc, out, (None if len(self.calls) == self.usage_none_at else dict(self.usage))


def grading(**kw):
    g = {"graders": [L3.grader("opus", "claude-opus-5-5", 10 ** 7),
                     L3.grader("gemini", "gemini-test", 10 ** 7, fixed=12028, milli_per_char=454, out_per_claim=1000)],
         "rid": RID, "max_step": "s2", "gemini_token_ceiling": 10 ** 7, "gemini_price_per_mtok_in": "2",
         "gemini_price_per_mtok_out": "12", "gemini_max_output": 10000, "sampling": "temperature=0.0",
         "thinking_budget": 10000}
    g.update(kw)
    return g


def probe(tmp, monkeypatch, S=CK.S_DEFAULT, stages=("A", "B", "C"), opus=None, gemini=None, ext=None,
          check=None, **gkw):
    monkeypatch.setenv("FAKE_L3_RUBRIC_ID", RID)
    monkeypatch.delenv("FAKE_L3_MODE", raising=False)
    ext, check = ext or F.FakeRunner(), check or F.FakeCheck()
    opus, gemini = opus or Grader(CU), gemini or Grader(GU, {"FAKE_L3_MOVEUP": MOVE})
    bm = F.bm_of(CK.TS, F.sections())
    man = P.run_probe("P1", bm, out_dir=tmp, runners={"extract": ext, "opus": opus, "gemini": gemini},
                      stop=10_000_000, purpose="probe", normalise=NORM, check=check, W=W, W_source=WSRC,
                      head="412b8df", inputs_sha256={"prompt": "0" * 64}, seed="test-seed", S=S,
                      stages=stages, clock=F.Clock(), grading=grading(**gkw))
    return man, ext, opus, gemini, check, bm


def jl(tmp, name):
    return [json.loads(s) for s in (Path(tmp) / name).read_text(encoding="utf-8").splitlines()]


def rd(tmp, name):
    return json.loads((Path(tmp) / name).read_text(encoding="utf-8"))


# ---- cartan (i) / P10: stage A logs the usage-null record BEFORE it halts
def test_stage_a_usage_null_logged_before_halt(tmp_path, monkeypatch):
    man, ext, _, _, _, _ = named("a-usage-null", probe, tmp_path, monkeypatch, S=S_SMALL,
                                 ext=F.FakeRunner(usage_none_at=2))
    log = jl(tmp_path, "cost.jsonl")
    assert len(log) == 2 == len(ext.calls), f"P10 property: {len(log)} records for {len(ext.calls)} extraction calls"
    assert log[-1]["usage"] is None and log[-1]["stage"] == "extract" and log[-1]["key"] == "A/part-2", \
        f"P10 property: the usage-null extraction call was not logged {log[-1]}"
    assert man["halted"]["stage"] == "A" and man["stages_run"] == ["A"], f"P10 property: halt {man['halted']}"


# ---- cartan (iii): a quote in a part's leading overlap is checked against the part that extracted it
def test_overlap_quote_checked_against_its_own_part(tmp_path, monkeypatch):
    bm = F.bm_of(CK.TS, F.sections())
    pl = CK.plan(bm, W, WSRC, S_SMALL)
    parts = pl["log"]["parts"]
    i = next(j for j, p in enumerate(parts) if p.get("overlap_in"))
    p = parts[i]
    assert p["start"] == p["overlap_in"][0], "cartan-iii property: a part's start is its overlap's start"
    ov = bm["text"][p["overlap_in"][0]:p["overlap_in"][1]]
    q = F.SENT.search(ov).group(0)
    man, ext, _, _, check, _ = named("overlap-run", probe, tmp_path, monkeypatch, S=S_SMALL, stages=("A",))
    seen = check.seen[i]
    assert seen == bm["text"][p["start"]:p["end"]], "cartan-iii property: part text is not text[start:end]"
    assert q in ext.calls[i].decode("utf-8"), "fixture: the overlap quote is in the part's call"
    assert q in seen, f"cartan-iii property: overlap quote {q!r} not in the text its part was checked against"
    e = rd(tmp_path, "extraction.json")
    assert e["parts"][i]["checks"]["quote_not_verbatim"] == 0, f"cartan-iii property: {e['parts'][i]['checks']}"


# ---- cartan (ii) / P11: part_span never reaches a grader's text
def test_part_span_absent_from_built_grader_text(tmp_path, monkeypatch):
    named("chunked-ab", probe, tmp_path, monkeypatch, S=S_SMALL, stages=("A", "B"))
    e, lad = rd(tmp_path, "extraction.json"), rd(tmp_path, "ladder.json")
    assert any("part_span" in c for c in e["claims"]), "fixture: chunked claims carry part_span"
    bm = F.bm_of(CK.TS, F.sections())
    g = L3.grader("opus", "claude-opus-5-5", 10 ** 7)
    for step in ("s1", "s2"):
        b = named("build", L3.build_step, P.L.Paper(bm, NORM), e["claims"], lad["records"], step, g)
        for c in b["calls"]:
            assert b"part_span" not in c["text"], f"P11 property: part_span in the {step} grader text"


def test_part_span_absent_from_stage_c_calls(tmp_path, monkeypatch):
    man, _, opus, gemini, _, _ = named("chunked-c", probe, tmp_path, monkeypatch, S=S_SMALL)
    assert opus.calls and gemini.calls, "fixture: stage C made grader calls"
    for t in opus.calls + gemini.calls:
        assert b"part_span" not in t, "cartan-ii property: part_span reached a grader's text in stage C"


# ---- item D: the end to end probe
def test_end_to_end_s2_probe(tmp_path, monkeypatch):
    man, ext, opus, gemini, _, _ = named("e2e", probe, tmp_path, monkeypatch)
    assert len(ext.calls) == 1, "itemD property: an unchunked paper is one extraction call"
    assert man["stages_run"] == ["A", "B", "C"] and man["halted"] is None, f"itemD property: {man['stages_run']} {man['halted']}"
    r = rd(tmp_path, "l3-result.json")
    assert sorted(r["rows"]) == ["s1", "s2"] and r["max_step"] == "s2", f"itemD property: steps {sorted(r['rows'])}"
    st = {c["n"]: c["status"] for c in r["census"]}
    assert st[2] == "stage-not-run", f"itemD property: moved claim 2 status {st[2]}"
    assert "incomplete" not in st.values(), f"itemD property: incomplete without a halt {st}"
    log = jl(tmp_path, "cost.jsonl")
    assert len(log) == 1 + len(opus.calls) + len(gemini.calls), f"itemD property: {len(log)} records for the calls"
    grade = log[1:]
    assert {(x["grader"], x["step"]) for x in grade} == {("opus", "s1"), ("opus", "s2"), ("gemini", "s1"), ("gemini", "s2")}, \
        f"itemD property: graded steps {sorted({(x['grader'], x['step']) for x in grade})}"
    assert all(x["stage"] == "grade" for x in grade), "itemD property: grade calls logged with another stage"
    for x in grade:
        if x["grader"] == "opus":
            assert x["weighted_x10"] == 10 * (900 + 100 + 120) + 40, f"item9 property: opus weighted {x}"
        else:
            assert "weighted_x10" not in x and x["gemini_units"] == 800 + 90 + 60, f"item9 property: gemini {x}"
    gm = man["grading"]
    assert gm["max_step"] == "s2" and gm["sampling"] == "temperature=0.0" and gm["thinking_budget"] == 10000
    assert gm["gemini"]["gemini_token_ceiling"] == 10 ** 7 and len(gm["gemini"]["checks"]) == len(gemini.calls), \
        "item10 property: a gemini call without its ceiling check"
    assert gm["stage_not_run"] == r["stage_not_run"] and 2 in gm["stage_not_run"]
    assert (tmp_path / "audit-preselection.json").exists(), "item7 property: no preselection"


def test_two_runs_byte_identical(tmp_path, monkeypatch):
    a, b = tmp_path / "a", tmp_path / "b"
    named("run-a", probe, a, monkeypatch)
    named("run-b", probe, b, monkeypatch)
    fa = {p.name: p.read_bytes() for p in sorted(a.iterdir())}
    fb = {p.name: p.read_bytes() for p in sorted(b.iterdir())}
    assert sorted(fa) == sorted(fb) and "l3-result.json" in fa, f"item6 property: files {sorted(fa)} vs {sorted(fb)}"
    for k in fa:
        assert fa[k] == fb[k], f"item6 property: {k} differs between two identical runs"


def test_stage_c_usage_null_logged_and_halts(tmp_path, monkeypatch):
    gem = Grader(GU, {"FAKE_L3_MOVEUP": MOVE}, usage_none_at=1)
    man, _, opus, gemini, _, _ = named("c-usage-null", probe, tmp_path, monkeypatch, gemini=gem)
    log = jl(tmp_path, "cost.jsonl")
    assert len(log) == 1 + len(opus.calls) + len(gemini.calls), "itemD property: a call not logged"
    assert log[-1]["usage"] is None and log[-1]["grader"] == "gemini", f"item9 property: last record {log[-1]}"
    assert len(gemini.calls) == 1, f"item9 property: {len(gemini.calls)} gemini calls after a usage-null call"
    r = rd(tmp_path, "l3-result.json")
    assert r["halted"] is True and man["halted"]["stage"] == "C", f"item9 property: no halt {man['halted']}"
    assert {c["status"] for c in r["census"]} <= {"incomplete", "over-window"}, "item9 property: census after a halt"


def test_gemini_ceiling_stops_before_the_first_gemini_call(tmp_path, monkeypatch):
    man, _, opus, gemini, _, _ = named("c-ceiling", probe, tmp_path, monkeypatch, gemini_token_ceiling=1)
    assert gemini.calls == [], f"item10 property: {len(gemini.calls)} gemini calls past the ceiling"
    assert man["halted"]["stage"] == "C", f"item10 property: {man['halted']}"
    ck = man["grading"]["gemini"]["checks"]
    assert len(ck) == 1 and ck[0]["projected"] > 1, f"item10 property: checks {ck}"
    assert all(x["grader"] != "gemini" for x in jl(tmp_path, "cost.jsonl"))


def test_stage_c_refuses_missing_grading_arguments(tmp_path, monkeypatch):
    for k in ("gemini_token_ceiling", "max_step", "sampling", "thinking_budget"):
        try:
            probe(tmp_path / k, monkeypatch, **{k: None})
        except G.PilotRefusal as e:
            assert k in str(e), f"item10 property: refusal does not name {k}: {e}"
        except Exception as e:
            pytest.fail(f"item10 property: missing {k} raised {type(e).__name__}: {e}")
        else:
            pytest.fail(f"item10 property: missing {k} accepted")
