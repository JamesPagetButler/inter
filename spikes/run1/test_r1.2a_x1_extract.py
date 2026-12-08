"""Known-answer tests for r1.2a_x1_extract.py (L1), synthetic fixtures + fake claude only.

No test may exec the real claude (resolved only at run time, `shutil.which("claude")` on
the caller's PATH; no host path is written in this file): every run passes
--claude-bin <fake_claude_x1.py> AND puts a dir whose `claude` is the fake first on PATH;
test_fake_is_the_binary_invoked asserts the fake's own log marker and path.

ORACLE (independent of the module; how each literal was derived):
  PAPER_SHA256      `sha256sum r1.2a/fixtures/x1/paper.txt`
  PAPER_CHARS       python3 -c "print(len(open('paper.txt',encoding='utf-8').read()))" -> 623
  PAPER_ESTIMATE    hand: 0.454 x 623 = 282.842 -> ceil 283; 12028 + 283 + 30000 = 42311
  SYSTEM_PROMPT_SHA (git show <prompt pin>; printf -- '---\\n'; git show <rubric pin>) | sha256sum
                    (the prompt's last byte is 0x0a, checked with xxd)
  PIN_SHAS          the brief's foreman-verified pins (packet #9 / foreman brief); prompt moved to rev4 (packet #15 G6 iii), commit c9a31969 = the rev4 commit on the prereg branch
  WEIGHTED 29000.0  hand: fake usage 1000 + 20000 + 3000 + 0.1 x 50000
  boundary          1000 'x' chars: 12028 + 454 + 30000 = 42482; 0.9 x 47202 = 42481.8 < 42482
                    (refuse); 0.9 x 47203 = 42482.7 >= 42482 (send)
  mixed counts      read by hand from result-mixed.txt: 7 claims; 1 non-JSON line; claim 2's
                    quote differs by one char ('Finite') -> 1 quote failure; claim 3's quote
                    differs from the text only by a line break -> passes; claim 4 has no
                    attribution and claim 6 is `cited` with a stated-shape attribution -> 2;
                    claim 5 is typed `cites` -> 1 validator failure; claim 7 doubt + evidence-missing.
  normal counts     result-normal.txt: 4 claims, 1 has-property -> 0.25; the depends-on claim's
                    tail has 2 refs while its `object` has 3 '; '-separated parts.
  40/41 claims      built in the test from claim-template.json (n = 1..40 / 1..41).
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODULE = os.environ.get("X1_MODULE", str(HERE / "r1.2a_x1_extract.py"))
FAKE = str(HERE / "fake_claude_x1.py")
FIX = HERE / "r1.2a" / "fixtures" / "x1"
REAL_CLAUDE = shutil.which("claude")  # run time, before any test prepends the fake dir

PAPER_SHA256 = "f6f6b1416d46c3be3ab03ecd792bb8134485aa058a4b7e389bb2242d9bd0ecaf"
PAPER_CHARS = 623
PAPER_ESTIMATE = 42311
SYSTEM_PROMPT_SHA = "0dc2a793a90f7544e1467eda5383d8dd9caa881ded860f2f5f322dc2d63dfd0d"
PIN_SHAS = {
    "prompt": "b461e9e9a6127c9947f2c99a1a066e1e19c15794c1a095e55060bc468a2530af",
    "rubric": "8f9f25b6da7af4c02c268c7844ceaedebc40313a25c387c8a38866ded6a293cd",
    "registry": "ccaa5f2a1d7d9255fc75936d4bb72538370e4c1a30645a2f62d0caaa47253144",
    "validator": "de691ceb24131663cda0c37592a7e41fe5d5ac2a76388caeed6e37651a9c1247",
}
PIN_REFS = {
    "prompt": "c9a31969fe7a97bb1d385544d2288008e8d05485:spikes/contextus-seed-corpus/r1.2a/prompts/extraction-v1.2a.md",
    "rubric": "13d9a9ef35c291e19add5cf699cba59800c0a992:ontology/relation-vocabulary/v3/relation-rubric-v3.txt",
    "registry": "13d9a9ef35c291e19add5cf699cba59800c0a992:ontology/relation-vocabulary/v3/relation-types-v3.json",
    "validator": "b70f490945e36c01b651010bfaaf9df5e9826520:spikes/run1/r1.1/relation_validator.py",
}
CTXLEN_TEXT = "Prompt is too long: 1200000 tokens > 1000000 maximum"


def load_module():
    spec = importlib.util.spec_from_file_location("x1_under_test", MODULE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def ns(tmp_path):
    fakebin = tmp_path / "fakebin"
    fakebin.mkdir()
    (fakebin / "claude").symlink_to(FAKE)
    env = dict(os.environ)
    env["PATH"] = f"{fakebin}:{env.get('PATH', '')}"
    env["X1_FAKE_LOG"] = str(tmp_path / "fake.log")
    env["X1_FAKE_MODE"] = "normal"
    env["X1_FAKE_RESULT"] = str(FIX / "result-normal.txt")
    return types.SimpleNamespace(tmp=tmp_path, env=env, log=tmp_path / "fake.log",
                                 lock=tmp_path / "x1.lock", fakebin=fakebin)


def cli(ns, out="out", text=None, text_sha=PAPER_SHA256, window="1000000", extra=()):
    return ["--paper-id", "synthetic-x1", "--text-file", str(text or FIX / "paper.txt"),
            "--text-sha256", text_sha, "--out-dir", str(ns.tmp / out),
            "--window-tokens", window, "--window-source", "test fixture",
            "--claude-bin", FAKE, "--lock-file", str(ns.lock), "--repo", str(REPO), *extra]


def run(ns, argv, **envover):
    env = dict(ns.env, **envover)
    return subprocess.run([sys.executable, MODULE, *argv], env=env, capture_output=True,
                          text=True, timeout=120)


def calls(ns):
    if not ns.log.exists():
        return []
    return [json.loads(x) for x in ns.log.read_text().splitlines() if x.strip()]


def meta(ns, out="out"):
    return json.loads((ns.tmp / out / "meta.json").read_text())


def dcalls(ns, out="out"):
    """The DRIVER's calls.jsonl lines (calls() reads the fake's own invocation log)."""
    return [json.loads(x) for x in (ns.tmp / out / "calls.jsonl").read_text().splitlines()]


def test_fake_is_the_binary_invoked(ns):
    assert shutil.which("claude", path=ns.env["PATH"]) == str(ns.fakebin / "claude")
    r = run(ns, cli(ns))
    assert r.returncode == 0, r.stderr
    c = calls(ns)
    assert len(c) == 1
    assert c[0]["marker"] == "FAKE_CLAUDE_X1_INVOKED"
    assert c[0]["exe"] == FAKE and c[0]["exe"] != REAL_CLAUDE


def test_text_on_stdin_not_in_argv(ns):
    r = run(ns, cli(ns))
    assert r.returncode == 0, r.stderr
    (c,) = calls(ns)
    assert c["stdin_sha256"] == PAPER_SHA256
    argv = c["argv"]
    # 'zorbic'/'flurb' are invented words found only in the fixture paper ('Smi99' is NOT
    # usable: the pinned prompt itself carries 'due to [Smi99]' as an example).
    paper = (FIX / "paper.txt").read_text(encoding="utf-8")
    assert not any("zorbic" in a or "flurb" in a or paper in a for a in argv)
    assert argv[:9] == ["-p", "--tools", "", "--strict-mcp-config", "--setting-sources", "",
                        "--disable-slash-commands", "--no-session-persistence", "--system-prompt"]
    assert argv[10:] == ["--model", "claude-opus-5-5", "--output-format", "json"]
    assert hashlib.sha256(argv[9].encode()).hexdigest() == SYSTEM_PROMPT_SHA


def test_normal_telemetry_and_checks(ns):
    r = run(ns, cli(ns))
    assert r.returncode == 0, r.stderr
    m = meta(ns)
    t, k = m["telemetry"], m["checks"]
    assert t["pins_sha256"] == PIN_SHAS
    assert t["quote_norm_pin_sha256"] == "6bfe3e7b29fcaae0150745e66cd1ebbe5e123739a9be8349ad5194c0e3d31fca"
    assert t["system_prompt_sha256"] == SYSTEM_PROMPT_SHA
    assert t["text_sha256"] == PAPER_SHA256 and t["text_chars"] == PAPER_CHARS
    assert t["estimate_tokens"] == PAPER_ESTIMATE
    assert (t["input_tokens"], t["cache_creation_input_tokens"], t["cache_read_input_tokens"],
            t["output_tokens"]) == (1000, 20000, 50000, 3000)
    assert t["weighted"] == 29000.0
    assert (t["outcome"], t["capped"], t["over_cap"], t["chunked"]) == ("ok", False, False, False)
    assert "declined" not in t and "over_window" not in t
    assert t["error_text_sha256"] is None and not (ns.tmp / "out" / "error.txt").exists()
    assert t["window_tokens"] == 1000000 and t["window_source"] == "test fixture"
    assert t["exit_status"] == 0
    assert k == {"n_claims": 4, "json_parse_failures": 0, "validator_failing_claims": 0,
                 "validator_violations": 0, "quote_not_verbatim": 0, "attribution_bad": 0,
                 "rubric_echo_ok": True, "claims_end_present": True, "p4_present": True,
                 "post_end_lines": 0, "capped": False, "over_cap": False, "has_property_share": 0.25,
                 "doubt_true": 0, "evidence_missing": 0, "depends_on_premises_from_tail": 2,
                 "depends_on_without_tail": 0}
    assert (ns.tmp / "out" / "result.txt").read_bytes() == (FIX / "result-normal.txt").read_bytes()
    assert len((ns.tmp / "out" / "claims.jsonl").read_text().splitlines()) == 4
    calls_lines = (ns.tmp / "out" / "calls.jsonl").read_text().splitlines()
    assert len(calls_lines) == 1
    for blob in (json.dumps(m), calls_lines[0]):
        assert "zorbic" not in blob and "flurb" not in blob
    assert not ns.lock.exists()


def test_mixed_fixture_checks(ns):
    r = run(ns, cli(ns), X1_FAKE_RESULT=str(FIX / "result-mixed.txt"))
    assert r.returncode == 0, r.stderr
    k = meta(ns)["checks"]
    assert k["n_claims"] == 7
    assert k["json_parse_failures"] == 1
    assert k["quote_not_verbatim"] == 1
    assert k["attribution_bad"] == 2
    assert k["validator_failing_claims"] == 1
    assert k["doubt_true"] == 1 and k["evidence_missing"] == 1
    assert k["rubric_echo_ok"] is True and k["claims_end_present"] is True


# G3 (ruling (b), seq 1236). ORACLE: the pinned l2_build.py is read with `git show`, and its
# sha256 6bfe3e7b..1fca was checked by hand. Lines 238-240 hold QUOTE_EQ / LATEX_PAIRS /
# LATEX_CHARS and lines 247-268 hold normalise (`sed -n` by hand; those lines' sha256 is 93b0cd4a..a273).
QN_REF = "f9ea0a371699415145fbddace7d85a07d47df5a8:spikes/run1/r1.1/l2_build.py"
QN_SHA = "6bfe3e7b29fcaae0150745e66cd1ebbe5e123739a9be8349ad5194c0e3d31fca"
QN_LINES = {"QUOTE_EQ": (238, 238), "LATEX_PAIRS": (239, 239), "LATEX_CHARS": (240, 240),
            "normalise": (247, 268)}


def _pinned_src():
    return subprocess.run(["git", "-C", str(REPO), "show", QN_REF], check=True,
                          capture_output=True).stdout


def _verbatim(mod, span, text):
    norm = mod.quote_norm.load(_pinned_src())
    return mod.verbatim(span, mod.norm_quote(text, norm), norm)


def test_quote_norm_segments_byte_equal_pinned_slice():
    mod = load_module()
    src = _pinned_src()
    assert hashlib.sha256(src).hexdigest() == QN_SHA
    lines = src.decode("utf-8").split("\n")
    segs = mod.quote_norm.extract_segments(src.decode("utf-8"))
    for name, (a, b) in QN_LINES.items():
        assert segs[name] == "\n".join(lines[a - 1:b]), name
    assert mod.quote_norm.free_names(segs) == []


def test_quote_norm_no_l0_l1_l2_reference_or_import():
    import ast
    mod = load_module()
    segs = mod.quote_norm.extract_segments(_pinned_src().decode("utf-8"))
    banned = {"l0_checks", "l1_ingest", "l2_ingest"}
    for seg in segs.values():
        names = {n.id for n in ast.walk(ast.parse(seg)) if isinstance(n, ast.Name)}
        names |= {n.attr for n in ast.walk(ast.parse(seg)) if isinstance(n, ast.Attribute)}
        assert not (names & banned)
    mod.quote_norm.load(_pinned_src())
    assert not (banned & set(sys.modules))


def test_quote_norm_refuses_whole_file_sha_mismatch():
    mod = load_module()
    with pytest.raises(mod.quote_norm.QuoteNormRefusal, match="sha256 mismatch"):
        mod.quote_norm.load(_pinned_src() + b"# one more line\n")


@pytest.mark.parametrize("span,text,ok", [
    ("admits a flurb decomposition.", "Every lattice admits a flurb decomposition.", True),
    ("the \"zorbic\" bound holds", "the “zorbic” bound holds here", True),
    ("for every x in the set", "for every $x$ in the set", True),
    (" Every quasi-tame lattice", "Every quasi-tame lattice admits it.", True),
    ("Every quasi-tame lattice admits a\nflurb decomposition.",
     "Every quasi-tame lattice admits a flurb decomposition.", True),
    ("Every quasi-tame lattice admits a flurb Decomposition.",
     "Every quasi-tame lattice admits a flurb decomposition.", False),
], ids=["nbsp", "curly-quote", "latex-dollar", "leading-space", "linebreak", "one-char-fails"])
def test_quote_rule_fixtures(span, text, ok):
    assert _verbatim(load_module(), span, text) is ok


def test_quote_rule_round_1_1_own_cases():
    # Copied verbatim from round 1.1's test_l2_build.py at f9ea0a37 (sha256 0cc2d16e..bbe9):
    # test_q_plus_latex_whitespace_quotes_cut_original_bytes and test_q_plus_ellipsis_split.
    # r1.1 matched normalise(fragment)[0].strip() inside normalise(text); same call here.
    mod = load_module()
    orig = "We have $\\alpha_{1}$ \n   equal to ‘one’ in every case shown"
    assert _verbatim(mod, "We have \\alpha_1 equal to 'one' in every case shown", orig) is True
    body = "z" * 1500 + " first part of the long quote here. " + "y" * 2000 + " second part of that same quote."
    assert _verbatim(mod, "first part of the long quote here ", body) is True
    assert _verbatim(mod, " second part of that same quote", body) is True


def _many(ns, n):
    tmpl = json.loads((FIX / "claim-template.json").read_text())
    tail = (FIX / "result-normal.txt").read_text().splitlines()[-3:]
    lines = [json.dumps(dict(tmpl, n=i)) for i in range(1, n + 1)] + tail
    p = ns.tmp / f"result-{n}.txt"
    p.write_text("\n".join(lines) + "\n")
    return str(p)


def test_exactly_40_sets_capped(ns):
    r = run(ns, cli(ns), X1_FAKE_RESULT=_many(ns, 40))
    assert r.returncode == 0, r.stderr
    m = meta(ns)
    assert m["checks"]["n_claims"] == 40
    assert m["checks"]["capped"] is True and m["checks"]["over_cap"] is False
    assert m["telemetry"]["capped"] is True


def test_41_sets_over_cap_never_truncates(ns):
    r = run(ns, cli(ns), X1_FAKE_RESULT=_many(ns, 41))
    assert r.returncode == 0, r.stderr
    m = meta(ns)
    assert m["checks"]["n_claims"] == 41
    assert m["checks"]["capped"] is False and m["checks"]["over_cap"] is True
    assert len((ns.tmp / "out" / "claims.jsonl").read_text().splitlines()) == 41
    (line,) = dcalls(ns)
    assert line["outcome"] == "ok"  # G6 (b): the cap is informational, never an outcome


def _xtext(ns):
    p = ns.tmp / "x1000.txt"
    p.write_bytes(b"x" * 1000)
    return p, hashlib.sha256(b"x" * 1000).hexdigest()


def test_over_window_refused_before_call(ns):
    p, s = _xtext(ns)
    r = run(ns, cli(ns, text=p, text_sha=s, window="47202"))
    assert r.returncode == 2
    assert r.stderr == ("REFUSED: over-window: estimate 42482 tokens exceeds 0.9 x W "
                        "(W=47202, source: test fixture).\n")
    assert calls(ns) == []
    assert meta(ns)["outcome"] == "over-window"


def test_estimate_at_boundary_is_sent(ns):
    p, s = _xtext(ns)
    r = run(ns, cli(ns, text=p, text_sha=s, window="47203"))
    assert r.returncode == 0, r.stderr
    assert meta(ns)["telemetry"]["estimate_tokens"] == 42482
    assert len(calls(ns)) == 1


def test_unknown_window_refused_without_flag(ns):
    r = run(ns, cli(ns, window="unknown"))
    assert r.returncode == 2
    assert r.stderr == "REFUSED: window unknown and --allow-unknown-window not given.\n"
    assert calls(ns) == []


def test_unknown_window_with_test_flag_is_logged(ns):
    r = run(ns, cli(ns, window="unknown", extra=("--allow-unknown-window",)))
    assert r.returncode == 0, r.stderr
    t = meta(ns)["telemetry"]
    assert t["window_tokens"] is None and t["allow_unknown_window"] is True


# outcome oracle, by hand from fake_claude_x1.py: decline mode = is_error true, text
# "Fake decline: synthetic error text." (neither word) -> error; refusal mode = stop_reason
# refusal -> declined; empty stdout -> unparseable; non-JSON stdout -> unparseable (exit 0);
# nonzero = a VALID envelope, is_error false, exit 1 -> error (cartan G1d, seq 1244).
@pytest.mark.parametrize("mode,outcome,exit_status", [
    ("decline", "error", 1), ("refusal", "declined", 0), ("empty", "unparseable", 1),
    ("garbage", "unparseable", 0), ("nonzero", "error", 1)])
def test_failure_recorded_without_retry(ns, mode, outcome, exit_status):
    r = run(ns, cli(ns), X1_FAKE_MODE=mode)
    assert r.returncode == 3
    assert len(calls(ns)) == 1
    m = meta(ns)
    assert m["telemetry"]["outcome"] == outcome
    assert m["telemetry"]["exit_status"] == exit_status
    assert m["checks"] is None
    assert not (ns.tmp / "out" / "claims.jsonl").exists()
    assert len((ns.tmp / "out" / "calls.jsonl").read_text().splitlines()) == 1


def test_context_length_error_logged_over_window(ns):
    r = run(ns, cli(ns), X1_FAKE_MODE="ctxlen")
    assert r.returncode == 3
    assert len(calls(ns)) == 1
    t = meta(ns)["telemetry"]
    assert t["outcome"] == "over-window"
    assert (ns.tmp / "out" / "error.txt").read_text(encoding="utf-8") == CTXLEN_TEXT
    assert t["error_text_sha256"] == hashlib.sha256(CTXLEN_TEXT.encode()).hexdigest()


# One fixture per label (oracle: the fixture words, read by hand). err-refusal carries
# is_error true AND stop_reason refusal, so the decline rule must run first.
@pytest.mark.parametrize("fixture,stop,outcome", [
    ("err-refusal.txt", "refusal", "declined"),
    ("err-context.txt", "end_turn", "over-window"),
    ("err-plain.txt", "end_turn", "error")])
def test_outcome_one_fixture_per_label(ns, fixture, stop, outcome):
    r = run(ns, cli(ns), X1_FAKE_MODE="errtext", X1_FAKE_STOP=stop,
            X1_FAKE_RESULT=str(FIX / fixture))
    assert r.returncode == 3
    assert len(calls(ns)) == 1
    t = meta(ns)["telemetry"]
    assert t["outcome"] == outcome
    assert "declined" not in t and "over_window" not in t
    out = ns.tmp / "out"
    assert (out / "error.txt").read_bytes() == (FIX / fixture).read_bytes()
    assert not (out / "claims.jsonl").exists()


def test_error_text_over_2000_chars_kept_whole(ns):
    # err-long.txt: 2,570 bytes (wc -c), ASCII; "Too Long" only in its last line, past char 2000.
    blob = (FIX / "err-long.txt").read_bytes()
    assert len(blob) == 2570
    r = run(ns, cli(ns), X1_FAKE_MODE="errtext", X1_FAKE_RESULT=str(FIX / "err-long.txt"))
    assert r.returncode == 3
    t = meta(ns)["telemetry"]
    assert (ns.tmp / "out" / "error.txt").read_bytes() == blob
    assert t["error_text_sha256"] == hashlib.sha256(blob).hexdigest()
    assert t["error_text_chars"] == 2570
    assert t["outcome"] == "over-window"
    line = json.loads((ns.tmp / "out" / "calls.jsonl").read_text())
    assert line["error_text_sha256"] == hashlib.sha256(blob).hexdigest()
    assert "synthetic long error" not in json.dumps(line)


def test_post_end_lines_counted_not_claims(ns):
    # result-postend.txt = result-normal.txt + a claim-shaped line + a prose line after p4.
    r = run(ns, cli(ns), X1_FAKE_RESULT=str(FIX / "result-postend.txt"))
    assert r.returncode == 0, r.stderr
    k = meta(ns)["checks"]
    assert (k["n_claims"], k["post_end_lines"], k["p4_present"]) == (4, 2, True)
    assert k["json_parse_failures"] == 0
    claims = (ns.tmp / "out" / "claims.jsonl").read_text().splitlines()
    assert len(claims) == 4 and not any("late claim" in c for c in claims)


def test_envelope_and_calls_written_before_checks(ns, monkeypatch):
    mod = load_module()
    for k in ("PATH", "X1_FAKE_LOG", "X1_FAKE_MODE", "X1_FAKE_RESULT"):
        monkeypatch.setenv(k, ns.env[k])

    def boom(*a, **kw):
        raise RuntimeError("injected after invoke")
    monkeypatch.setattr(mod, "check_output", boom)
    with pytest.raises(RuntimeError, match="injected after invoke"):
        mod.main(cli(ns))
    out = ns.tmp / "out"
    (fake_call,) = calls(ns)
    env = json.loads((out / "envelope.json").read_text())
    assert env["result"] == (FIX / "result-normal.txt").read_text(encoding="utf-8")
    (line,) = [json.loads(x) for x in (out / "calls.jsonl").read_text().splitlines()]
    assert line["outcome"] == "ok" and line["input_tokens"] == 1000
    assert line["envelope_sha256"] == hashlib.sha256((out / "envelope.json").read_bytes()).hexdigest()
    assert not (out / "meta.json").exists() and not ns.lock.exists()


def test_unparseable_envelope_zeroes_usage(ns):
    r = run(ns, cli(ns), X1_FAKE_MODE="empty")
    assert r.returncode == 3
    out = ns.tmp / "out"
    assert (out / "envelope.json").read_bytes() == b""
    (line,) = [json.loads(x) for x in (out / "calls.jsonl").read_text().splitlines()]
    assert line["outcome"] == "unparseable" and line["envelope_parsed"] is False
    assert (line["input_tokens"], line["output_tokens"], line["weighted"]) == (0, 0, 0.0)


# ---- packet #14 G4: cartan's survivors S1-S4 (M12-M15), G1d-f (M24-M26), G2e (M27) ----
# ORACLE: result-bad-rubric / -stated-no-note / -p4-first are result-normal.txt with ONE edit each
# (rubric id "v3" -> "v2"; claim 1's no_citation_note deleted; the p4 line moved before the rubric
# line and CLAIMS-END), checked by `diff` by hand.

def test_s1_wrong_rubric_echo_not_ok(ns):
    r = run(ns, cli(ns), X1_FAKE_RESULT=str(FIX / "result-bad-rubric.txt"))
    assert r.returncode == 0, r.stderr
    assert meta(ns)["checks"]["rubric_echo_ok"] is False


def test_s2_stated_without_no_citation_note_is_bad(ns):
    r = run(ns, cli(ns), X1_FAKE_RESULT=str(FIX / "result-stated-no-note.txt"))
    assert r.returncode == 0, r.stderr
    assert meta(ns)["checks"]["attribution_bad"] == 1


def test_s3_p4_before_claims_end_is_not_p4(ns):
    r = run(ns, cli(ns), X1_FAKE_RESULT=str(FIX / "result-p4-first.txt"))
    assert r.returncode == 0, r.stderr
    k = meta(ns)["checks"]
    assert (k["p4_present"], k["claims_end_present"], k["post_end_lines"]) == (False, True, 0)


def test_s4_estimate_equal_to_0_9_w_is_sent(ns):
    # ORACLE (hand): 994 'x': ceil(0.454 x 994 = 451.276) = 452; 12028 + 452 + 30000 = 42480;
    # 0.9 x 47200 = 42480 exactly (est x 10 = 424800 = 9 x 47200). Packet #14's 991 gives 42478 (<, not =).
    p = ns.tmp / "x994.txt"
    p.write_bytes(b"x" * 994)
    r = run(ns, cli(ns, text=p, text_sha=hashlib.sha256(b"x" * 994).hexdigest(), window="47200"))
    assert r.returncode == 0, r.stderr
    assert meta(ns)["telemetry"]["estimate_tokens"] == 42480
    assert len(calls(ns)) == 1


def test_g1d_g1e_valid_envelope_nonzero_exit_is_error_with_stderr_text(ns):
    r = run(ns, cli(ns), X1_FAKE_MODE="nonzero")
    assert r.returncode == 3
    (line,) = dcalls(ns)
    assert (line["outcome"], line["is_error"], line["envelope_parsed"], line["exit_status"]) == (
        "error", False, True, 1)
    # G1e: `result` is empty, so error.txt is the stderr text, whole.
    assert (ns.tmp / "out" / "error.txt").read_text() == "fake_claude_x1: simulated failure\n"


def test_g1f_timeout_is_the_outcome(ns):
    r = run(ns, cli(ns, extra=("--timeout", "1")), X1_FAKE_MODE="sleep", X1_FAKE_SLEEP="3")
    assert r.returncode == 3
    (line,) = dcalls(ns)
    assert (line["outcome"], line["exit_status"]) == ("timeout", "timeout")


def test_g2e_bad_usage_keeps_envelope_and_outcome(ns):
    r = run(ns, cli(ns), X1_FAKE_MODE="badusage")
    assert r.returncode == 0, r.stderr
    (line,) = dcalls(ns)
    assert (line["outcome"], line["envelope_parsed"], line["usage_parse_failed"]) == ("ok", True, True)
    assert (line["input_tokens"], line["output_tokens"], line["weighted"]) == (0, 0, 0.0)
    out = ns.tmp / "out"
    assert (out / "result.txt").read_bytes() == (FIX / "result-normal.txt").read_bytes()
    assert len((out / "claims.jsonl").read_text().splitlines()) == 4


def test_g2e_unparseable_stdout_is_unparseable_not_bad_usage(ns):
    r = run(ns, cli(ns), X1_FAKE_MODE="garbage")
    assert r.returncode == 3
    (line,) = dcalls(ns)
    assert (line["outcome"], line["envelope_parsed"], line["usage_parse_failed"]) == (
        "unparseable", False, False)
    assert (line["input_tokens"], line["weighted"]) == (0, 0.0)


# ---- packet #15 G6: informational flags over_reserve (M28) and over_band (M29) ----
# ORACLE (hand): result-normal.txt has 4 claims and a CLAIMS-END line; paper.txt is 623 chars.
# rate 0.01 -> expect 6.23; band [0.8, 1.5] -> [4.984, 9.345]: 4 is BELOW -> over_band true;
# band [0.5, 1.5] -> [3.115, 9.345]: 4 is inside -> false. Flags never change the outcome.

def test_g6_flags_default_off_and_null(ns):
    assert run(ns, cli(ns)).returncode == 0
    t = meta(ns)["telemetry"]
    assert (t["over_reserve"], t["over_band"]) == (False, None)


def test_g6_max_tokens_is_over_reserve_not_an_outcome(ns):
    r = run(ns, cli(ns), X1_FAKE_MODE="maxtokens")
    assert r.returncode == 0, r.stderr
    assert meta(ns)["telemetry"]["over_reserve"] is True
    (line,) = dcalls(ns)
    assert (line["outcome"], line["stop_reason"]) == ("ok", "max_tokens")
    assert len((ns.tmp / "out" / "claims.jsonl").read_text().splitlines()) == 4


def test_g6_missing_claims_end_is_over_reserve(ns):
    src = (FIX / "result-normal.txt").read_text().splitlines(keepends=True)
    kept = [x for x in src if x.strip() != "CLAIMS-END"]
    assert len(kept) == len(src) - 1
    p = ns.tmp / "result-no-end.txt"
    p.write_text("".join(kept))
    r = run(ns, cli(ns), X1_FAKE_RESULT=str(p))
    assert r.returncode == 0, r.stderr
    m = meta(ns)
    assert (m["checks"]["claims_end_present"], m["telemetry"]["over_reserve"]) == (False, True)


@pytest.mark.parametrize("lo,hi,want", [("0.8", "1.5", True), ("0.5", "1.5", False),
                                        ("0.5", "0.6", True)])
def test_g6_over_band(ns, lo, hi, want):
    r = run(ns, cli(ns, extra=("--rate", "0.01", "--band-lo", lo, "--band-hi", hi)))
    assert r.returncode == 0, r.stderr
    assert meta(ns)["telemetry"]["over_band"] is want


def test_g6_rate_without_band_is_refused_before_any_call(ns):
    r = run(ns, cli(ns, extra=("--rate", "0.01")))
    assert r.returncode == 2, r.stderr
    assert calls(ns) == []


def test_lock_file_is_required(ns):
    argv = cli(ns)
    i = argv.index("--lock-file")
    r = run(ns, argv[:i] + argv[i + 2:])
    assert r.returncode == 2 and "--lock-file" in r.stderr
    assert calls(ns) == []


def test_no_host_path_in_files():
    needles = ("/" + "home/", "spike" + "-data")
    files = [Path(MODULE), Path(__file__), HERE / "mutate-x1.sh", HERE / "testlog-x1.txt",
             HERE / "fake_claude_x1.py", *sorted(p for p in FIX.rglob("*") if p.is_file())]
    qn = Path(MODULE).parent / "r1.2a_quote_norm.py"
    if qn.exists():
        files.append(qn)
    hits = [(f.name, n) for f in files for n in needles
            if n in f.read_text(encoding="utf-8", errors="replace")]
    assert hits == []


def test_text_sha_mismatch_refused(ns):
    r = run(ns, cli(ns, text_sha="0" * 64))
    assert r.returncode == 2
    assert r.stderr == f"REFUSED: text sha256 mismatch: expected {'0' * 64}, got {PAPER_SHA256}.\n"
    assert calls(ns) == []


@pytest.mark.parametrize("name", sorted(PIN_SHAS))
def test_pin_refuses_changed_byte(name):
    mod = load_module()
    data = subprocess.run(["git", "-C", str(REPO), "show", PIN_REFS[name]], check=True,
                          capture_output=True).stdout
    assert mod.check_pin(name, data) == PIN_SHAS[name]
    changed = data[:-1] + bytes([data[-1] ^ 1])
    with pytest.raises(mod.Refusal) as e:
        mod.check_pin(name, changed)
    assert str(e.value) == (f"pin {name} sha256 mismatch: expected {PIN_SHAS[name]}, "
                            f"got {hashlib.sha256(changed).hexdigest()}.")


@pytest.mark.parametrize("name", sorted(PIN_SHAS))
def test_pin_refusal_end_to_end(ns, name, monkeypatch, capsys):
    mod = load_module()
    for k in ("PATH", "X1_FAKE_LOG", "X1_FAKE_MODE", "X1_FAKE_RESULT"):
        monkeypatch.setenv(k, ns.env[k])
    monkeypatch.setitem(mod.PINS[name], "sha256", "f" * 64)
    rc = mod.main(cli(ns))
    assert rc == 2
    assert capsys.readouterr().err == (f"REFUSED: pin {name} sha256 mismatch: expected {'f' * 64}, "
                                       f"got {PIN_SHAS[name]}.\n")
    assert calls(ns) == []


def test_g6_old_rev3_prompt_commit_refused(ns, monkeypatch, capsys):
    # G6 (a): the pre-rev4 prompt (commit 48d3feda, sha 1bb1e2c5, the brief's old pin) is refused.
    mod = load_module()
    for k in ("PATH", "X1_FAKE_LOG", "X1_FAKE_MODE", "X1_FAKE_RESULT"):
        monkeypatch.setenv(k, ns.env[k])
    monkeypatch.setitem(mod.PINS["prompt"], "commit", "48d3feda5ec91d1795eb921306b6e3d6e58fa179")
    rc = mod.main(cli(ns))
    assert rc == 2
    assert capsys.readouterr().err == (
        f"REFUSED: pin prompt sha256 mismatch: expected {PIN_SHAS['prompt']}, "
        "got 1bb1e2c55f6309269f394fe6eaefa9270c9dbfe658b2282be88a5267852ac56f.\n")
    assert calls(ns) == []


# ---- packet #27 (L1h) loader survivors, cartan seq 1269 (M57-M60) ----
# ORACLE (hand): synthetic sources, not the pinned file. QN_FULL binds the four NAMES and loads only
# builtins (len, str) and its own arg s -> free_names []. QN_MISSING lacks normalise. QN_FREE_RE loads
# `re`, bound nowhere and not a builtin -> free_names ['re'].
QN_HEAD = "QUOTE_EQ = 1\nLATEX_PAIRS = 2\nLATEX_CHARS = 3\n"
QN_FULL = QN_HEAD + "def normalise(s, latex=True):\n    return len(s), str(latex)\n"
QN_MISSING = QN_HEAD
QN_FREE_RE = QN_HEAD + "def normalise(s, latex=True):\n    return re.sub('a', 'b', s), latex\n"


def test_qn_extract_segments_refuses_missing_name():  # G3d, M58
    mod = load_module()
    assert sorted(mod.quote_norm.extract_segments(QN_FULL)) == sorted(
        ["QUOTE_EQ", "LATEX_PAIRS", "LATEX_CHARS", "normalise"])
    with pytest.raises(mod.quote_norm.QuoteNormRefusal) as e:
        mod.quote_norm.extract_segments(QN_MISSING)
    assert str(e.value) == "pinned segments missing: ['normalise']"


def test_qn_free_names_filters_builtins_and_reports_free_re():  # G3h, M59
    qn = load_module().quote_norm
    assert qn.free_names(qn.extract_segments(QN_FULL)) == []
    assert qn.free_names(qn.extract_segments(QN_FREE_RE)) == ["re"]


def test_qn_load_refuses_free_name(monkeypatch):  # G3a, M57
    qn = load_module().quote_norm
    src = QN_FREE_RE.encode("utf-8")
    monkeypatch.setitem(qn.PIN, "sha256", hashlib.sha256(src).hexdigest())
    with pytest.raises(qn.QuoteNormRefusal) as e:
        qn.load(src)
    assert str(e.value) == "pinned segments need other free names: ['re']"


def test_g3g_doctored_loader_file_refused_end_to_end(ns, monkeypatch, capsys):  # G3g, M60
    mod = load_module()
    for k in ("PATH", "X1_FAKE_LOG", "X1_FAKE_MODE", "X1_FAKE_RESULT"):
        monkeypatch.setenv(k, ns.env[k])
    real, qpath = mod.git_show, mod.quote_norm.PIN["path"]
    got = {}

    def doctored(repo, commit, path):
        data = real(repo, commit, path)
        if path == qpath:
            data = data[:-1] + bytes([data[-1] ^ 1])
            got["sha"] = hashlib.sha256(data).hexdigest()
        return data
    monkeypatch.setattr(mod, "git_show", doctored)
    rc = mod.main(cli(ns))
    assert rc == 2
    assert capsys.readouterr().err == (f"REFUSED: pin l2_build.py sha256 mismatch: expected {QN_SHA}, "
                                       f"got {got['sha']}.\n")
    assert calls(ns) == []


def test_existing_out_dir_refused(ns):
    (ns.tmp / "out").mkdir()
    r = run(ns, cli(ns))
    assert r.returncode == 2
    assert r.stderr == f"REFUSED: out dir {ns.tmp / 'out'} already exists.\n"
    assert calls(ns) == []


def test_second_concurrent_run_refused(ns):
    env = dict(ns.env, X1_FAKE_MODE="sleep", X1_FAKE_SLEEP="3")
    first = subprocess.Popen([sys.executable, MODULE, *cli(ns, out="out1")], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 30
        while not ns.log.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert ns.log.exists(), "first run never reached the fake"
        r = run(ns, cli(ns, out="out2"), X1_FAKE_MODE="sleep", X1_FAKE_SLEEP="3")
        assert r.returncode == 2
        assert r.stderr == (f"REFUSED: lock file {ns.lock} exists; another run is active or a run "
                            f"died (a stale lock is removed only by hand, and logged).\n")
    finally:
        assert first.wait(timeout=60) == 0
    assert len(calls(ns)) == 1
    assert not ns.lock.exists()


def test_stale_lock_refuses_and_stays(ns):
    ns.lock.write_text("pid=999999 (a run that died)\n")
    r = run(ns, cli(ns))
    assert r.returncode == 2
    assert r.stderr == (f"REFUSED: lock file {ns.lock} exists; another run is active or a run "
                        f"died (a stale lock is removed only by hand, and logged).\n")
    assert ns.lock.exists()
    assert calls(ns) == []
