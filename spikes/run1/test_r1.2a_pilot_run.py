"""Tests for the real-run entry's safe front r1.2a_pilot_run.py (packet #72, R72 G1). The fixture is the
probe entry's (`env`: stub binaries, synthetic L3 prompts, the REAL x1 pins by git show); no model call,
no network, no runner is created. Run ONLY under boxrun with --import-mode=importlib and L3_REPO set."""
import importlib.util
import io
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RUN = _load("r1.2a_pilot_run.py", "r1_2a_pilot_run_t")
T = _load("test_r1.2a_probe_run.py", "test_r1_2a_probe_run_for_r72")
env = T.env  # the probe entry's fixture, reused; it patches ITS module copies, so the entry uses those
RUN.PR = T.PR
RUN.G, RUN.CK, RUN.L3, RUN.TS = T.PR.G, T.PR.CK, T.PR.L3, T.PR.TS


def args(e, ids=("P1",), raw=None, **kw):
    lst = e["tmp"] / "papers.txt"
    lst.write_text(raw if raw is not None else "".join(f"{i}\n" for i in ids))
    base = dict(e["a"], purpose="pilot", papers=str(lst), **{"run-ceiling": "10000000", "gemini-dollar-cap": "30"})
    base.pop("paper-id")
    return T.argv(base, **kw)


def dry(e, **kw):
    buf = io.StringIO()
    rc = RUN.main(args(e, dry_run=True, **kw), out=buf)
    lines = [x for x in buf.getvalue().splitlines() if x.strip()]
    return rc, json.loads(lines[0]), lines[1].split()[1], lines[2:]


def refused(match, argv):
    with pytest.raises(RUN.RunRefusal) as ei:
        RUN.main(argv, out=io.StringIO())
    assert match in str(ei.value), str(ei.value)


def test_dry_run_plan_totals_and_writes_nothing(env):
    rc, p, s, bad = dry(env)
    assert rc == 0 and bad == [] and p["sentinel"] == "P1" and p["papers"][0]["calls"]["C_opus"] == 2
    t = p["totals"]
    assert t["claude_projected"] == p["papers"][0]["projected_sum"] and t["run_ceiling"] == 10000000 and t["within"]
    assert t["gemini_dollars_upper"] == "24" and t["gemini_dollar_cap"] == "30"  # 2,000,000 x 12 / 1e6
    assert p["papers"][0]["s4_modes"] == {"opus": "s4-whole", "gemini": "s4-whole"}
    assert not (env["tmp"] / "out").exists()


def test_sha_changes_with_head_list_and_step(env):
    s0 = dry(env)[2]
    assert s0 != dry(env, head="other")[2] and s0 != dry(env, max_step="s4")[2]
    assert dry(env, max_step="extract")[1]["papers"][0]["grading_projected"] == []


def test_s4_part_paper_refused(env, monkeypatch):
    monkeypatch.setattr(RUN.PR, "S4_PLAN_MAX_CLAIMS", 900)
    rc, _, _, bad = dry(env)
    assert rc == 3 and any("P1: S4 plan-stop: s4-part" in b for b in bad), bad
    refused("S4 plan-stop", args(env))


def test_projected_total_over_run_ceiling_refused(env):
    rc, p, _, bad = dry(env, run_ceiling="1")
    assert rc == 3 and any("over the run-wide ceiling 1" in b for b in bad), bad


def test_first_extraction_call_over_stop_refused(env):
    rc, p, _, bad = dry(env, stop="1000")
    assert rc == 3 and any("P1: first extraction call" in b for b in bad), bad


def test_duplicate_paper_id_refused(env):
    refused("duplicate paper id(s) in the list: P1", args(env, ids=("P1", "P1"), dry_run=True))


def test_purpose_other_than_pilot_refused(env):
    refused("--purpose must be pilot", args(env, purpose="probe", dry_run=True))


def test_empty_paper_list_refused(env):
    refused("is empty", args(env, raw="\n \n", dry_run=True))


def test_missing_paper_list_refused(env):
    a = args(env, dry_run=True)
    a[a.index("--papers") + 1] = str(env["tmp"] / "nope.txt")
    refused("missing or unreadable", a)


def test_sha_mismatch_refused_and_match_reaches_g2_stop(env):
    s = dry(env)[2]
    refused("--dry-run-sha256", args(env, dry_run_sha256="0" * 64))
    refused("--prediction", args(env, dry_run_sha256=s))  # r75: the run path is built; it needs the pinned prediction


def test_ceiling_gate_boundary():
    assert RUN.ceiling_gate(40, 60, 10) and not RUN.ceiling_gate(41, 60, 10)
