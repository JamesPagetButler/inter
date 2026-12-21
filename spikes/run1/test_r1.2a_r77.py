"""Packet #77 (R76 G2): the STUB-BINARY end-to-end test. The REAL entry r1.2a_pilot_run.py is launched as a
PROCESS (dry run, then the real run with --dry-run-sha256) on two synthetic papers to s4, with the REAL pinned
prompts and rubric (git show from L3_REPO). Every external program is a STUB executable (stub_run_bins.py) in
tmp: no real claude, no Gemini, no network, no corpus text. Run ONLY under boxrun, L3_REPO set."""
import hashlib, importlib.util, json, os, subprocess, sys  # noqa: E401
from pathlib import Path
import pytest

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

PR = _load("r1.2a_probe_run.py", "r1_2a_probe_run_t77")
F = _load("fake_pilot.py", "fake_pilot_t77")
SB = _load("stub_run_bins.py", "stub_run_bins_t77")
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
PROMPTS = ("41c00765983aeeb185f7efa7c03712c901578c30", "spikes/contextus-seed-corpus/r1.2a/prompts/{}-v1.2a.md")
PRED = ("- **Extraction:** x = **0.1k** (low 0.05k, high 0.1k).\n- **S1 [M]:** central **200k** (107k to 297k).\n"
        "- **TOTAL Claude weighted: central 1k; low 1k; high 2k. Upper bound (the pass line): 1,000.**\n")
def sha(b): return hashlib.sha256(b).hexdigest()  # noqa: E704

@pytest.fixture
def e2e(tmp_path):
    snap, ents = tmp_path / "data" / "snapshots-cal", []
    for pid, nsec, npar in (("P1", 3, 3), ("P2", 8, 5)):  # about 8,000 and 40,000 chars (packet #78)
        raw = F.html(F.sections(n_sec=nsec, n_para=npar, chars=900 if pid == "P1" else 1000)); raw = raw.encode("utf-8") if isinstance(raw, str) else raw  # noqa: E702
        text = PR.TS.replay(raw)[0].encode("utf-8")
        d = snap / "cal-in-papers" / pid; d.mkdir(parents=True)  # noqa: E702
        (d / "source.html").write_bytes(raw); (d / "fulltext.txt").write_bytes(text)  # noqa: E702
        ents.append({"arxiv": pid, "html_sha256": sha(raw), "text_sha256": sha(text)})
    (snap / "cal-in-papers" / "manifest.json").write_text(json.dumps({"papers": ents}))
    (snap / "cal-out-papers").mkdir(); (snap / "cal-out-papers" / "manifest.json").write_text('{"papers": []}')  # noqa: E702
    for n in ("grader", "resolution", "adjudicator"):
        (tmp_path / f"{n}.md").write_bytes(PR.X.git_show(REPO, PROMPTS[0], PROMPTS[1].format(n)))
    rub = PR.X.git_show(REPO, PR.X.PINS["rubric"]["commit"], PR.X.PINS["rubric"]["path"]).decode("utf-8")
    (tmp_path / "pred.md").write_text(PRED); (tmp_path / "papers.txt").write_text("P1\nP2\n")  # noqa: E702
    a = {"papers": str(tmp_path / "papers.txt"), "data-dir": str(tmp_path / "data"), "out-dir": str(tmp_path / "out"),
         "repo": REPO, "purpose": "pilot", "head": "73f4b38", "seed": "test-seed", "claude-bin": SB.wrapper(tmp_path, "claude"),
         "extract-model": "claude-opus-5-5", "grader-opus-model": "claude-opus-5-5",
         "gemini-python": SB.wrapper(tmp_path, "gemini"), "gemini-server-dir": str(tmp_path), "gemini-model": "gemini-test",
         "gemini-temperature": "0.0", "gemini-thinking-budget": "10000", "gemini-estimate": "12028,454,1000",
         "window-tokens": "1000000", "window-source": "Anthropic model documentation (pointer), 2026-12-01", "S": "20000", "stop": "1000000000000",
         "max-output-reserve": "30000", "gemini-token-ceiling": "2000000", "gemini-price-in": "2", "gemini-price-out": "12",
         "gemini-max-output": "20000", "max-step": "s4", "timeout": "60", "run-ceiling": "10000000", "gemini-dollar-cap": "30",
         "grader-prompt": str(tmp_path / "grader.md"), "resolution-prompt": str(tmp_path / "resolution.md"),
         "adjudicator-prompt": str(tmp_path / "adjudicator.md"), "prediction": str(tmp_path / "pred.md"),
         "prediction-sha256": sha(PRED.encode("utf-8"))}
    return {"a": a, "tmp": tmp_path, "out": tmp_path / "out", "rid": rub.split("\n", 1)[0]}
def run(e, **stub_env):
    argv = [sys.executable, str(HERE / "r1.2a_pilot_run.py")] + [x for k, v in e["a"].items() for x in (f"--{k}", v)]
    env = dict(os.environ, STUB_DIR=str(e["tmp"]), STUB_RUBRIC_ID=e["rid"], **stub_env)
    env.pop("CLAUDE_CODE_MAX_OUTPUT_TOKENS", None)
    d = subprocess.run(argv + ["--dry-run"], env=env, capture_output=True, text=True, timeout=300)
    assert d.returncode == 0, d.stdout[-1500:] + d.stderr[-1500:]
    psha = d.stdout.splitlines()[-1].split()[1]
    r = subprocess.run(argv + ["--dry-run-sha256", psha], env=env, capture_output=True, text=True, timeout=500)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return json.loads((e["out"] / "run.json").read_text())
def recs(e): return [json.loads(s) for s in (e["tmp"] / "rec.jsonl").read_text().splitlines()]  # noqa: E704
def count(e): return int((e["tmp"] / "count").read_text())  # noqa: E704
def rows(e): return [json.loads(s) for s in (e["out"] / "calls.jsonl").read_text().splitlines()]  # noqa: E704
def test_e2e_s4_file_route_reaches_stub_with_logged_sha(e2e):
    rj = run(e2e)
    assert rj["run_halt"] is None and [p["paper"] for p in rj["papers"]] == ["P1", "P2"], rj
    s4 = [r for r in recs(e2e) if "--system-prompt-file" in r["argv"]]
    assert s4 and all("--system-prompt" not in r["argv"] for r in s4), [r["argv"] for r in recs(e2e)]
    blob = "".join(p.read_text(errors="replace") for p in e2e["out"].rglob("*.json*"))
    for r in s4:
        assert Path(r["argv"][r["argv"].index("--system-prompt-file") + 1]).name == r["sysfile_sha256"]
        assert r["sysfile_sha256"] in blob, "the S4 system file's sha is not logged"
    rw = rows(e2e)
    assert all("stop_reason" in r and "gap_s" in r for r in rw) and any(r["gap_s"] is not None for r in rw)
    assert any(r["cache_read"] == 4000 and r["cache_created"] == 300 for r in rw if r["provider"] == "claude")
def test_e2e_child_env_carries_32000(e2e):
    run(e2e)
    cl = [r for r in recs(e2e) if r["kind"] == "claude"]
    assert cl and all(r["cap"] == "128000" for r in cl), {r["cap"] for r in cl}
def test_e2e_report_has_gemini_rows_and_prediction(e2e):
    run(e2e)
    rep = json.loads((e2e["out"] / "P1" / "report.json").read_text())
    assert any(isinstance(v, dict) and v.get("units") for v in rep["gemini"].values()), rep["gemini"]
    t = json.dumps(rep)
    assert '"above_high": true' in t and '"central": 100' in t, t[:1500]
def test_e2e_resume_recalls_nothing(e2e):
    run(e2e)
    n = count(e2e)
    rj = run(e2e)
    assert count(e2e) == n and all(p.get("sealed_before") for p in rj["papers"]), rj
def test_e2e_ceiling_halt_fires_before_stub(e2e):
    rj = run(e2e, STUB_HUGE_AT="1")
    assert [r["n"] for r in recs(e2e) if r["kind"] == "claude"] == [1] and "run ceiling" in rj["run_halt"], rj
    assert rj["papers"][1] == {"paper": "P2", "not_run": rj["run_halt"]}
def test_e2e_max_tokens_seals_p1_and_p2_goes_on(e2e):
    rj = run(e2e, STUB_MAXTOK_AT="1")
    assert rj["run_halt"] is None and "max_tokens" in rj["papers"][0]["paper_halt"], rj  # PH1
    assert len([r for r in rows(e2e) if r.get("paper") == "P1"]) == 1 and count(e2e) > 1, rows(e2e)
    sealed = [json.loads(s) for s in (e2e["out"] / "sealed.jsonl").read_text().splitlines()]
    assert [s["paper"] for s in sealed] == ["P1", "P2"] and sealed[0]["halted"] and not sealed[1]["halted"], sealed
