"""Packet #82 (R82 G1): the pilot-1 fixes. ONE extractor system builder (pinned to the old x1 output sha from
e2b46c3), the system text each runner receives (stub e2e, sha-checked), the plan prints those shas, the rubric
echo is a stage-A halt, the inner-continuation halt, the bounded stderr tail. STUB executables only (no model,
no network). Run ONLY under boxrun, L3_REPO set."""
import hashlib, importlib.util, json, os, re, subprocess, sys  # noqa: E401
from pathlib import Path

HERE = Path(__file__).resolve().parent
def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod); return mod  # noqa: E702

T77 = _load("test_r1.2a_r77.py", "t77_r82")
PR, SB, REPO = T77.PR, T77.SB, T77.REPO
X, R, G = PR.X, PR.R, PR.G
e2e = T77.e2e
recs, rows, count = T77.recs, T77.rows, T77.count
# sha256 of the x1 entry's system text at e2b46c3 (prompt + sep + "---\n" + rubric on the pinned blobs),
# computed from the OLD expression before the builder existed (cartan 2002: a test, not a prose claim).
OLD_X1_SHA = "0dc2a793a90f7544e1467eda5383d8dd9caa881ded860f2f5f322dc2d63dfd0d"
def sha(b): return hashlib.sha256(b).hexdigest()  # noqa: E704
def blob(n): return X.git_show(REPO, X.PINS[n]["commit"], X.PINS[n]["path"])  # noqa: E704
def ext_sha(): return sha(X.extraction_system(blob("prompt"), blob("rubric")))  # noqa: E704
def asm_sha():
    g = X.git_show(REPO, T77.PROMPTS[0], T77.PROMPTS[1].format("grader"))
    return sha(PR.L3.assemble(g, blob("rubric")))

def go(e, dry=False, **stub_env):
    argv = [sys.executable, str(HERE / "r1.2a_pilot_run.py")] + [x for k, v in e["a"].items() for x in (f"--{k}", v)]
    env = dict(os.environ, STUB_DIR=str(e["tmp"]), STUB_RUBRIC_ID=e["rid"]); env.update(stub_env)  # noqa: E702
    env.pop("CLAUDE_CODE_MAX_OUTPUT_TOKENS", None)
    d = subprocess.run(argv + ["--dry-run"], env=env, capture_output=True, text=True, timeout=300)
    assert d.returncode == 0, d.stdout[-1500:] + d.stderr[-1500:]
    if dry: return d.stdout
    psha = d.stdout.splitlines()[-1].split()[1]
    r = subprocess.run(argv + ["--dry-run-sha256", psha], env=env, capture_output=True, text=True, timeout=500)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    return json.loads((e["out"] / "run.json").read_text())
def shas(e, kind):
    return {r["sys_sha256"] for r in recs(e) if r["kind"] == kind and r.get("sys_sha256")
            and (kind == "claude" or r["argv"][3:4] == ["call"])}

def halts(o):
    if isinstance(o, dict):
        return ([o["halted"]] if isinstance(o.get("halted"), dict) else []) + [h for v in o.values() for h in halts(v)]
    return [h for v in o for h in halts(v)] if isinstance(o, list) else []
def htxt(rj):  # PH1: a paper halt no longer sets the run halt; its reason is on the paper
    return " | ".join(h.get("reason", "") for h in halts(rj))
def p1(e): return [r for r in rows(e) if r.get("paper") == "P1"]  # noqa: E704
def logl(e, *names):
    fs = [f for n in (names or ("calls.jsonl", "cost.jsonl")) for f in e["out"].rglob(n)]
    assert fs, names
    return [ln for f in fs for ln in f.read_text().splitlines()]
def test_builder_pins_old_x1_output():
    assert sha(X.extraction_system(blob("prompt"), blob("rubric"))) == OLD_X1_SHA
def test_builder_keeps_whole_rubric_after_separator():
    out = X.extraction_system(blob("prompt"), blob("rubric"))
    assert out.endswith(b"---\n" + blob("rubric")) and out.startswith(blob("prompt"))
def test_e2e_extract_runner_receives_builder_text(e2e):
    rj = go(e2e)
    assert rj["run_halt"] is None, rj
    cl = shas(e2e, "claude")
    assert ext_sha() in cl and cl <= {ext_sha(), asm_sha()}, (cl, ext_sha(), asm_sha())
def test_e2e_extract_text_is_pinned_old_x1(e2e):
    go(e2e)
    assert OLD_X1_SHA in shas(e2e, "claude")
def test_e2e_graders_receive_assembled_not_extract(e2e):
    go(e2e)
    gem, cl = shas(e2e, "gemini"), shas(e2e, "claude")
    assert asm_sha() in gem and ext_sha() not in gem and asm_sha() in cl, (gem, cl)
def test_dry_run_plan_prints_system_shas(e2e):
    txt = go(e2e, dry=True)
    m = re.search(r'"system_sha256":\s*(\{[^}]*\})', txt)
    assert m, txt[:800]
    got = json.loads(m.group(1))
    assert got == {"extract": ext_sha(), "gemini": asm_sha(), "opus": asm_sha()}, got
def test_plan_sha_moves_with_one_system_byte(e2e):
    txt = go(e2e, dry=True)
    lines = txt.splitlines()
    plan, psha = json.loads("\n".join(lines[:-1])), lines[-1].split()[1]
    assert G.canonical(plan)[1] == psha
    b = bytearray(X.extraction_system(blob("prompt"), blob("rubric"))); b[-1] ^= 1  # noqa: E702
    p2 = dict(plan, system_sha256=dict(plan["system_sha256"], extract=sha(bytes(b))))
    assert G.canonical(p2)[1] != psha
def test_e2e_missing_echo_halts_stage_a(e2e):
    rj = go(e2e, STUB_RUBRIC_ID="not-the-pinned-rubric-id")
    hs = halts(rj)  # r83: a PAPER halt at stage A (rec["halted"]), not the run-level halt
    assert any(h.get("stage") == "A" and "rubric_echo_ok" in h.get("reason", "") for h in hs), rj
    assert count(e2e) == 2 and [r["kind"] for r in recs(e2e)] == ["claude", "claude"]  # PH1: one stage-A call per paper, both sealed
    assert rj["run_halt"] is None and len(hs) == 2
    assert not [ln for ln in logl(e2e) if re.search(r'"s[1-4]/', ln)], logl(e2e)  # zero s1-s4 rows
def test_e2e_output_over_cap_halts_and_logs_usage(e2e):
    rj = go(e2e, STUB_OUT_AT="1")
    assert "inner continuation: output_tokens 128001" in htxt(rj) and rj["run_halt"] is None, rj
    assert len(p1(e2e)) == 1 and any("128001" in ln for ln in logl(e2e, "cost.jsonl")), logl(e2e)  # r83: usage in cost.jsonl; PH1: P1 stops, P2 goes on
def test_e2e_num_turns_halts(e2e):
    rj = go(e2e, STUB_TURNS_AT="1")
    assert "num_turns 2" in htxt(rj) and len(p1(e2e)) == 1, rj  # B11 stays on EXTRACTION
def test_e2e_claude_failure_tail_and_class(e2e):
    rj = go(e2e, STUB_FAIL_AT="1")
    assert "429 RESOURCE_EXHAUSTED" in htxt(rj), rj
    t = [r["err_tail"] for r in rows(e2e) if r.get("err_tail")]
    assert t and "429" in t[0] and "This is sentence" not in t[0], rows(e2e)
def test_e2e_gemini_failure_tail_in_calls_row(e2e):
    rj = go(e2e, STUB_FAIL_AT="gemini")
    assert halts(rj), rj
    t = [r["err_tail"] for r in rows(e2e) if r.get("provider") == "gemini" and r.get("err_tail")]
    assert t and "429" in t[0], rows(e2e)
def test_err_tail_capped():
    big = R.err_tail((("y" * 300) + "\n").encode() * 50)
    assert len(big.encode("utf-8")) <= 2048 and len(big.splitlines()) <= 20
    small = R.err_tail("\n".join(f"l{i}" for i in range(25)).encode())
    assert small.splitlines() == [f"l{i}" for i in range(5, 25)]
def test_gemini_child_failure_keeps_tail(tmp_path, monkeypatch):
    monkeypatch.setenv("STUB_DIR", str(tmp_path)); monkeypatch.setenv("STUB_FAIL_AT", "1")  # noqa: E702
    run = R.gemini_runner(SB.wrapper(tmp_path, "gemini"), "gemini-test", "SYS", "0.0", 100, 60, str(tmp_path))
    rc, out, u = run(b"hello")
    assert rc != 0 and "429" in run.last["err_tail"] and "429" in run.last["halt"], run.last
