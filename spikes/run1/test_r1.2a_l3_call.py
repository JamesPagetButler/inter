#!/usr/bin/env python3
"""Tests for r1.2a_l3_call.py (line L3 seat 1, G1: spec items 1-3). Fake grader only.

Run only under boxrun, with --import-mode=importlib. L3_REPO names the git repo holding the
pinned prompt and rubric blobs (default: this checkout).
"""
import importlib.util
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = os.environ.get("L3_REPO", str(HERE.parent.parent))
FAKE = [sys.executable, str(HERE / "fake_grader_l3.py")]
BLOBS = {"grader": "5ab2c3803b575aacb8a48bfe98d8c44f3263f3ae",
         "resolution": "a57b4071e92263ff4cd853135848d481cd14edcc",
         "adjudicator": "24027b81d8909fee67ef03a2832732e700f632fa",
         "rubric": "876de00e6e335dd2b1837468872a2a66dddcbaac"}


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L3 = _load("r1.2a_l3_call.py", "r1_2a_l3_call_t")

P0 = "Let X be a zorbic lattice. See [Smi99] for the flurb index. "
P1 = "Theorem 2. Every zorbic lattice is finite, due to [Jon01]. "
P2 = "Lemma 3. A flurb index is an integer. "
P3 = "The proof follows by induction on the rank. "
TEXT = P0 + P1 + P2 + P3


class Paper:
    def __init__(self, text):
        self.text = text


def span(s):
    a = TEXT.index(s)
    return [a, a + len(s)]


def recs():
    n = len(TEXT)
    p0, p1, p2 = span(P0), span(P1), span(P2)
    return [
        {"id": 1, "span_check": "ok", "stratum": "ladder", "quote": [span("zorbic lattice")],
         "s1": [p0], "s2": [[p0[0], p1[1]]], "s4": [[0, n]]},
        {"id": 2, "span_check": "ok", "stratum": "ladder", "quote": [span("Every zorbic")],
         "s1": [p1], "s2": [[p1[0], p2[1]]], "s4": [[0, n]]},
        {"id": 3, "span_check": "ok", "stratum": "ladder", "quote": [span("A flurb index")],
         "s1": [p2], "s2": [[p1[0], p2[1]]], "s4": [[0, n]]},
        {"id": 4, "span_check": "fail", "stratum": "s4-direct", "reason": "unplaced", "quote": None,
         "s1": None, "s2": None, "s4": [[0, n]]},
    ]


def claims():
    out = []
    for n in (1, 2, 3, 4):
        out.append({"n": n, "subject": f"s{n}", "relation_type": "defines", "object": f"o{n}",
                    "modality": "stated", "locator": "Theorem 2", "quote": f"q{n}",
                    "attribution": {"statement_quote": f"q{n}", "no_citation_note": "none"},
                    "doubt": True, "doubt_reason": "evidence-missing: DOUBT-SENTINEL",
                    "p4": {"friction": "P4-SENTINEL"}})
    return out


def opus(w=10 ** 7):
    return L3.grader("opus", "claude-opus-5-5", w)


def build(step="s1", g=None, rs=None, ns=None):
    return L3.build_step(Paper(TEXT), claims(), rs or recs(), step, g or opus(), ns)


def lines_of(call):
    return [json.loads(s) for s in call["text"].decode("utf-8").splitlines()]


def grades(stdout):
    out = {}
    for s in stdout.decode("utf-8").splitlines():
        if s == "GRADES-END":
            break
        o = json.loads(s)
        if "n" in o:
            out[o["n"]] = o["grade"]
    return out


# ---- inputs, pins and assembly (r48 item 1) ----
def _blobs(tmp_path):
    paths = {}
    for name, blob in BLOBS.items():
        data = subprocess.run(["git", "-C", REPO, "cat-file", "blob", blob], check=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout
        p = tmp_path / f"{name}.bin"
        p.write_bytes(data)
        paths[name] = str(p)
    return paths


def test_g1_real_inputs_assemble_to_pin(tmp_path):
    sysm = L3.load_system(_blobs(tmp_path), "temperature=default")
    assert sysm["assembled_sha256"] == L3.ASSEMBLED_SHA
    assert L3.sha256(sysm["system"]) == L3.ASSEMBLED_SHA["opus"]
    assert sysm["input_sha256"] == L3.PINS
    assert sysm["rubric_id"].startswith("RUBRIC-ID: ")
    assert b"\n---\n" in sysm["system"]


@pytest.mark.parametrize("name", sorted(BLOBS))
def test_g1_doctored_input_refused(tmp_path, name):
    paths = _blobs(tmp_path)
    Path(paths[name]).write_bytes(Path(paths[name]).read_bytes() + b" ")
    with pytest.raises(L3.Refusal, match=f"pin {name}"):
        L3.load_system(paths, "temperature=default")


def test_g1_unpinned_assembly_refused(tmp_path, monkeypatch):
    paths = _blobs(tmp_path)
    doctored = Path(paths["grader"]).read_bytes() + b"extra\n"
    Path(paths["grader"]).write_bytes(doctored)
    monkeypatch.setitem(L3.PINS, "grader", L3.sha256(doctored))
    with pytest.raises(L3.Refusal, match="assembled"):
        L3.load_system(paths, "temperature=default")


def test_g1_sampling_and_data_dir(tmp_path, monkeypatch):
    sysm = L3.load_system(_blobs(tmp_path), "topP=0.95")
    assert sysm["sampling"] == {"opus": "not settable", "gemini": "topP=0.95"}
    with pytest.raises(L3.Refusal):
        L3.load_system(_blobs(tmp_path), "")
    monkeypatch.delenv("CONTEXTUS_R12A_DATA", raising=False)
    with pytest.raises(L3.Refusal):
        L3.data_dir()
    assert L3.data_dir("d1") == "d1"
    monkeypatch.setenv("CONTEXTUS_R12A_DATA", "d2")
    assert L3.data_dir() == "d2"
    with pytest.raises(L3.Refusal):
        L3.grader("gemini", "gemini-x", 10 ** 6)  # no constants of its own: refused


# ---- item 1: call builder ----
def test_g1_one_call_all_claims_deterministic():
    a, b = build("s1"), build("s1")
    assert len(a["calls"]) == 1 and a["calls"][0]["ns"] == [1, 2, 3]
    assert a["calls"][0]["text"] == b["calls"][0]["text"]
    c = a["calls"][0]
    assert c["sha256"] == L3.sha256(c["text"])
    bounds = [e for e in a["log"] if e["event"] == "group-boundary"]
    assert [e["call_sha256"] for e in bounds] == [c["sha256"]]
    assert build("s4")["calls"][0]["ns"] == [1, 2, 3, 4]  # unplaced quote last
    assert build("s2", ns={2, 3})["calls"][0]["ns"] == [2, 3]


def test_g1_estimate_is_grader_estimate():
    g = opus()
    for chars, n in ((0, 0), (1, 1), (12345, 7)):
        assert L3.estimate(g, chars, n) == L3.s3.grader_estimate(chars, n)
    c = build("s1")["calls"][0]
    assert c["chars"] == len(c["text"].decode("utf-8"))
    assert c["estimate"] == L3.estimate(g, c["chars"], 3)


def _line_est(step, ns):
    g = opus()
    r = {x["id"]: x for x in recs()}
    cl = {c["n"]: c for c in claims()}
    lines = [L3.claim_line(Paper(TEXT), cl[n], r[n], step) for n in ns]
    t = L3.call_text(lines).decode("utf-8")
    return L3.estimate(g, len(t), len(lines))


def test_g1_bound_is_nine_tenths():
    est = _line_est("s1", [1])
    out = build("s1", g=opus(est), ns={1})  # est > 0.9 x W: over the bound
    assert out["over_window"] == [1] and out["calls"] == []
    w = math.ceil(10 * est / 9)  # est <= 0.9 x W
    out = build("s1", g=opus(w), ns={1})
    assert out["over_window"] == [] and out["calls"][0]["ns"] == [1]


def test_g1_split_greedy_logged_nothing_dropped():
    w = math.ceil(10 * _line_est("s1", [1, 2]) / 9)
    g = opus(w)
    out = build("s1", g=g)
    assert [c["ns"] for c in out["calls"]] == [[1, 2], [3]]
    for c in out["calls"]:
        assert L3.fits(g, c["estimate"])
    bounds = [e for e in out["log"] if e["event"] == "group-boundary"]
    assert [(e["ns"], e["call_sha256"]) for e in bounds] == [(c["ns"], c["sha256"]) for c in out["calls"]]
    got = sorted(n for c in out["calls"] for n in c["ns"]) + out["over_window"]
    assert sorted(got) == [1, 2, 3]


def test_g1_over_window_kept_never_dropped():
    out = build("s2", g=opus(1000))
    assert out["calls"] == [] and out["over_window"] == [1, 2, 3]
    assert [e["n"] for e in out["log"] if e["event"] == "over-window"] == [1, 2, 3]


def test_g1_nothing_truncated():
    r = {x["id"]: x for x in recs()}
    for step in ("s1", "s2", "s4"):
        for ln in lines_of(build(step)["calls"][0]):
            assert ln["context"] == L3.step_context(Paper(TEXT), r[ln["n"]][step])
    assert TEXT.encode("utf-8") in build("s4")["calls"][0]["text"]


def test_g1_text_on_stdin_never_argv():
    c = build("s1")["calls"][0]
    rc, out = L3.run_grader(FAKE, c["text"])
    assert rc == 0 and sorted(grades(out)) == [1, 2, 3]
    rc, out = L3.run_grader(FAKE, None)
    assert rc == 4 and out == b""


# ---- item 2: no cross-claim leakage ----
def test_g1_no_cross_claim_leak():
    base = build("s1")["calls"][0]
    rs = recs()
    rs[0]["s1"] = [span(P3)]  # claim B (n=1, first in order) gets a different context
    moved = build("s1", rs=rs)["calls"][0]
    a0 = [x for x in lines_of(base) if x["n"] == 2]
    a1 = [x for x in lines_of(moved) if x["n"] == 2]
    assert a0 == a1
    b0 = [x for x in lines_of(base) if x["n"] == 1]
    b1 = [x for x in lines_of(moved) if x["n"] == 1]
    assert b0 != b1
    g0 = grades(L3.run_grader(FAKE, base["text"])[1])
    g1 = grades(L3.run_grader(FAKE, moved["text"])[1])
    assert g0[2] == g1[2] and g0[3] == g1[3]


def test_g1_split_does_not_change_a_claims_line():
    whole = {x["n"]: x for x in lines_of(build("s1")["calls"][0])}
    w = math.ceil(10 * max(_line_est("s1", [n]) for n in (1, 2, 3)) / 9)
    parts = build("s1", g=opus(w))
    assert len(parts["calls"]) == 3
    split = {x["n"]: x for c in parts["calls"] for x in lines_of(c)}
    assert split == whole


# ---- item 3: markers and evidence ----
def test_g1_markers_from_the_step_bytes_only():
    r = {x["id"]: x for x in recs()}
    for step in ("s1", "s2", "s4"):
        for ln in lines_of(build(step)["calls"][0]):
            want = L3.markers.scan(Paper(TEXT), r[ln["n"]][step])
            assert ln.get("citation_markers", []) == want
    one = {x["n"]: x for x in lines_of(build("s1")["calls"][0])}
    texts = [m["text"] for m in one[1]["citation_markers"]]
    assert texts == ["See [Smi99]"]  # [Jon01] lies outside claim 1's S1


def test_g1_no_doubt_or_p4_in_call():
    allowed = set(L3.CLAIM_FIELDS) | {"span_check", "context", "citation_markers"}
    for step in ("s1", "s2", "s4"):
        c = build(step)["calls"][0]
        for bad in (b"doubt", b"DOUBT-SENTINEL", b"P4-SENTINEL", b"\"p4\""):
            assert bad not in c["text"]
        for ln in lines_of(c):
            assert set(ln) <= allowed


def test_g1_span_check_shown_not_evidence():
    lines = {x["n"]: x for x in lines_of(build("s4")["calls"][0])}
    assert lines[4]["span_check"] == "fail" and lines[1]["span_check"] == "ok"
    row = L3.attach({"n": 4, "grade": "not-in-paper"}, lines[4])
    assert set(row["evidence"]) == {"citation_markers"}
    assert row["span_check"] == "fail"


def test_g1_marker_never_a_grade():
    lines = {x["n"]: x for x in lines_of(build("s1")["calls"][0])}
    assert lines[1]["citation_markers"]
    for g in ("not-in-paper", "wrong-locator", "faithful"):
        row = L3.attach({"n": 1, "grade": g}, lines[1])
        assert row["grade"] == g
        assert row["evidence"]["citation_markers"] == lines[1]["citation_markers"]


# packet #56 (r60): each of the three pinned L3 prompts shows the `RUBRIC-ID: ` label INSIDE the
# JSON string of its worked echo example. L72 reverts the blobs to the r48 prompts: this must fail.
OLD_PROMPT_BLOBS = {'grader': '19e18fe7c9225af1363f2ab262243c0b4c47b5f9', 'resolution': 'fbdd097c6f9607902d54468fcc687ca2a07bd82a', 'adjudicator': '1ac16ec05bf9632631a99e7a4de80a5a6709c8ee'}


def test_echo_example_carries_label():
    blobs = BLOBS  # L72-anchor
    for name in ("grader", "resolution", "adjudicator"):
        text = subprocess.run(["git", "-C", REPO, "cat-file", "blob", blobs[name]], check=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout.decode("utf-8")
        at = [i for i in range(len(text)) if text.startswith('{"rubric_id": "', i)]
        assert at, f"{name}: no worked echo example"
        for i in at:
            assert text.startswith('{"rubric_id": "RUBRIC-ID: ', i), f"{name}: example lacks the label"
