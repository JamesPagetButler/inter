"""Tests for the probe entry point r1.2a_probe_run.py (packet #52). STUB binaries only
(fake_runner_bins.py wrappers): no model call, no network. Run ONLY under boxrun with
--import-mode=importlib; L3_REPO names the git repo holding the pinned blobs and normalise.
The L3 grader/resolution/adjudicator prompts are synthetic blobs whose shas the tests pin by
monkeypatching r1.2a_l3_call.PINS / ASSEMBLED_SHA; the x1 pins are the REAL ones (git show)."""
import hashlib
import importlib.util
import io
import json
import os
from fractions import Fraction
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PR = _load("r1.2a_probe_run.py", "r1_2a_probe_run_t")
F = _load("fake_pilot.py", "fake_pilot_pr_t")
FB = _load("fake_runner_bins.py", "fake_runner_bins_pr_t")
L3, X, TS = PR.L3, PR.X, PR.TS
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
SRC = "Anthropic model documentation (pointer), 2026-12-01"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def named(name, fn, *a, **k):
    try:
        return fn(*a, **k)
    except SystemExit:
        raise
    except Exception as e:
        pytest.fail(f"NAMED {name}: raised {type(e).__name__}: {e}")


def refused(name, match, argv):
    try:
        PR.main(argv, out=io.StringIO())
    except Exception as e:
        assert match in str(e), f"{name}: refused with the wrong message: {e}"
        return
    pytest.fail(f"{name}: not refused")


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_RUNNER_MODE", "clean")
    monkeypatch.delenv("CONTEXTUS_R12A_DATA", raising=False)
    raw = F.html(F.sections())
    raw = raw.encode("utf-8") if isinstance(raw, str) else raw
    text = TS.replay(raw)[0].encode("utf-8")
    snap = tmp_path / "data" / "snapshots-cal"
    for half, papers in (("cal-in-papers", [{"arxiv": "P1", "html_sha256": sha(raw), "text_sha256": sha(text)}]),
                         ("cal-out-papers", [])):
        (snap / half).mkdir(parents=True)
        (snap / half / "manifest.json").write_text(json.dumps({"papers": papers}))
    (snap / "cal-in-papers" / "P1").mkdir()
    (snap / "cal-in-papers" / "P1" / "source.html").write_bytes(raw)
    (snap / "cal-in-papers" / "P1" / "fulltext.txt").write_bytes(text)
    blobs = {"grader": b"GRADER PROMPT (synthetic)\n", "resolution": b"RESOLUTION (synthetic)\n",
             "adjudicator": b"ADJUDICATOR (synthetic)\n"}
    for n, b in blobs.items():
        (tmp_path / f"{n}.md").write_bytes(b)
    rubric = X.git_show(REPO, X.PINS["rubric"]["commit"], X.PINS["rubric"]["path"])
    asm = sha(L3.assemble(blobs["grader"], rubric))
    monkeypatch.setattr(L3, "PINS", dict(L3.PINS, **{n: sha(b) for n, b in blobs.items()}))
    monkeypatch.setattr(L3, "ASSEMBLED_SHA", {"opus": asm, "gemini": asm})
    a = {"paper-id": "P1", "data-dir": str(tmp_path / "data"), "out-dir": str(tmp_path / "out"), "repo": REPO,
         "purpose": "probe", "head": "52fa138", "seed": "test-seed", "claude-bin": FB.wrapper(tmp_path, "claude"),
         "extract-model": "claude-opus-5-5", "grader-opus-model": "claude-opus-5-5",
         "gemini-python": FB.wrapper(tmp_path, "gemini"), "gemini-server-dir": str(tmp_path),
         "gemini-model": "gemini-test", "gemini-temperature": "0.0", "gemini-thinking-budget": "10000",
         "gemini-estimate": "12028,454,1000", "window-tokens": "1000000", "window-source": SRC, "S": "80000",
         "stop": "900000", "max-output-reserve": "30000", "gemini-token-ceiling": "2000000",
         "gemini-price-in": "2", "gemini-price-out": "12", "gemini-max-output": "20000", "max-step": "s2",
         "timeout": "60", "grader-prompt": str(tmp_path / "grader.md"),
         "resolution-prompt": str(tmp_path / "resolution.md"), "adjudicator-prompt": str(tmp_path / "adjudicator.md")}
    return {"a": a, "tmp": tmp_path, "asm": asm}


def argv(a, **kw):
    d = dict(a)
    for k, v in kw.items():
        k = k.replace("_", "-")
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    out = []
    for k, v in d.items():
        out += [f"--{k}"] if v is True else [f"--{k}", v]
    return out


def dry(e, **kw):
    buf = io.StringIO()
    rc = named("dry-run", PR.main, argv(e["a"], dry_run=True, **kw), out=buf)
    lines = [x for x in buf.getvalue().splitlines() if x.strip()]
    return rc, json.loads(lines[0]), lines[1].split()[1]


def test_missing_required_argument_refuses(env):
    for k in ("stop", "S", "head", "gemini-thinking-budget"):
        with pytest.raises(SystemExit):
            named(f"missing-{k}", PR.main, argv(env["a"], dry_run=True, **{k: None}), out=io.StringIO())


def test_purpose_other_than_probe_refuses(env):
    refused("purpose property", "--purpose must be probe", argv(env["a"], dry_run=True, purpose="pilot"))


def test_max_step_other_than_s2_refuses(env):
    refused("max-step property", "--max-step must be s2", argv(env["a"], dry_run=True, max_step="s4"))


def test_window_unknown_refuses(env):
    refused("window property", "--window-tokens must be a stated integer", argv(env["a"], dry_run=True, window_tokens="unknown"))


def test_pin_mismatch_refuses(env, monkeypatch):
    real = X.git_show

    def doctored(repo, commit, path):
        b = real(repo, commit, path)
        return b + b"\n(doctored)\n" if path == X.PINS["prompt"]["path"] else b
    monkeypatch.setattr(X, "git_show", doctored)
    refused("pin property", "pin prompt sha256 mismatch", argv(env["a"], dry_run=True))


def test_assembled_system_sha_logged_and_checked(env, monkeypatch):
    rc, plan, _ = dry(env)
    ins = plan["inputs_sha256"]
    assert ins["assembled_opus"] == ins["assembled_gemini"] == env["asm"], f"assembled property: not logged ({ins})"
    monkeypatch.setattr(L3, "ASSEMBLED_SHA", {"opus": env["asm"], "gemini": "0" * 64})
    refused("assembled property", "assembled system message for gemini", argv(env["a"], dry_run=True))


def test_dry_run_writes_nothing_creates_no_runner(env, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a runner was created by --dry-run")
    monkeypatch.setattr(PR.R, "opus_runner", boom)
    monkeypatch.setattr(PR.R, "gemini_runner", boom)
    before = sorted(p.name for p in env["tmp"].iterdir())
    rc, plan, psha = dry(env)
    assert rc == 0, "dry-run property: exit not 0"
    assert sorted(p.name for p in env["tmp"].iterdir()) == before, "dry-run property: a file was written"
    assert not Path(env["a"]["out-dir"]).exists(), "dry-run property: out-dir created"
    assert plan["stage_A"]["calls"] == plan["k"] == len(plan["stage_A"]["projected"]) >= 1, "dry-run property: plan"
    assert plan["stage_A"]["projected_sum"] == sum(plan["stage_A"]["projected"]) and plan["stage_A"]["stop"] == 900000, \
        "dry-run property: projections vs stop"


def test_gemini_thoughts_priced_at_output_rate(env):
    _, plan, _ = dry(env)
    g = plan["gemini"]
    # oracle: 0 prompt; thoughts 10000 + candidates 20000 at $12/Mtok
    assert Fraction(g["per_call_output_dollars_max"]) == Fraction(12 * 30000, 10 ** 6), \
        f"thoughts property: thoughts not priced at the output rate ({g})"
    assert Fraction(g["ceiling_dollars_upper"]) == 24, f"thoughts property: ceiling dollars wrong ({g})"


def test_real_run_wrong_or_missing_dry_run_sha_refuses(env):
    refused("dry-run-sha property", "--dry-run-sha256", argv(env["a"], dry_run_sha256="0" * 64))
    refused("dry-run-sha property", "--dry-run-sha256", argv(env["a"]))
    assert not Path(env["a"]["out-dir"]).exists(), "dry-run-sha property: out-dir created before refusal"


def test_end_to_end_stub_run_writes_probe_manifest(env):
    _, plan, psha = dry(env)
    buf = io.StringIO()
    rc = named("e2e", PR.main, argv(env["a"], dry_run_sha256=psha), out=buf)
    man = json.loads((Path(env["a"]["out-dir"]) / "manifest.json").read_text())
    assert rc == 0 and man["purpose"] == "probe", f"e2e property: purpose {man.get('purpose')}"
    assert man["stop"] == 900000 and man["reserve"] == 30000 and man["S"] == 80000, "e2e property: stops not recorded"
    assert man["dry_run_sha256"] == psha, "e2e property: the plan sha not recorded"
    assert man["inputs_sha256"]["assembled_opus"] == env["asm"], "e2e property: assembled sha not in manifest"
    assert man["inputs_sha256"]["x1_prompt"] == X.PINS["prompt"]["sha256"], "e2e property: x1 pin not recorded"
    if "grading" in man:
        assert man["grading"]["max_step"] == "s2", "e2e property: max_step"
