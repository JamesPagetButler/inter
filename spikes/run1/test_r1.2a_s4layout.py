"""Tests for r61 G2 (packet #61; draft r61 rev2 items 2-3): r1.2a_s4layout.py, plus the r61 runner
route (r1.2a_sysfile.opus_file_runner, the E2BIG guard). STUB binaries only: no model call, no
network. Oracles are literals or hashlib here. Run ONLY under boxrun, --import-mode=importlib."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


S4 = _load("r1.2a_s4layout.py", "r1_2a_s4layout_t")
S = _load("r1.2a_sysfile.py", "r1_2a_sysfile_s4t")
B = _load("fake_runner_bins.py", "fake_runner_bins_s4t")
T = _load("test_r1.2a_l3_call.py", "test_r1_2a_l3_call_s4t")  # paper, records, claims, blobs
MODEL = "claude-opus-5-5"


def h(b):
    return hashlib.sha256(b).hexdigest()


@pytest.fixture(scope="module")
def asm(tmp_path_factory):
    return T.L3.load_system(T._blobs(tmp_path_factory.mktemp("b")), "temperature=default")["system"]


@pytest.fixture
def stub(tmp_path, monkeypatch):
    rec = tmp_path / "rec.jsonl"
    monkeypatch.setenv("FAKE_RUNNER_REC", str(rec))
    monkeypatch.setenv("FAKE_RUNNER_MODE", "clean")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    return {"claude": B.wrapper(tmp_path, "claude"), "rec": rec, "run": run_dir}


def build(asm, rs=None, pid="p1"):
    return S4.build_s4(pid, T.Paper(T.TEXT), T.claims(), rs or T.recs(), T.opus(), asm)


def test_s4_shape_one_claim_paper_in_system(asm):
    calls = build(asm)["calls"]
    want = asm + b"\n\n---\n\n" + T.TEXT.encode("utf-8")
    assert sorted(n for c in calls for n in c["ns"]) == [1, 2, 3, 4]
    for c in calls:
        line = c["text"].decode("utf-8")
        assert line.count("\n") == 1 and "context" not in json.loads(line)
        assert c["system"] == want and c["system_sha256"] == h(want)
        assert c["block_sha256"] == h(T.TEXT.encode("utf-8")) and c["sha256"] == h(c["text"])
        assert c["text"].strip() not in c["system"]  # the claim never leaks into the system block
        for s in (b"DOUBT-SENTINEL", b"P4-SENTINEL"):
            assert s not in c["text"] and s not in c["system"]


def test_paper_block_differing_between_claims_refused(asm):
    rs = T.recs()
    rs[1]["s4"] = [[0, 10]]
    with pytest.raises(S4.Refusal, match="paper block differs"):
        build(asm, rs)


def test_no_leak_each_line_from_its_own_record(asm):  # r45 item 1c at the new layout
    rs = T.recs()
    for r in rs:
        r["span_check"] = f"SC-{r['id']}"
    calls = build(asm, rs)["calls"]
    assert all(json.loads(c["text"])["span_check"] == f"SC-{c['ns'][0]}" for c in calls)
    rs2 = [dict(r) for r in rs]
    rs2[0]["span_check"], rs2[0]["quote"] = "MOVED", None
    after = {c["ns"][0]: c for c in build(asm, rs2)["calls"]}
    for c in calls:
        if c["ns"][0] != 1:
            assert after[c["ns"][0]]["text"] == c["text"] and after[c["ns"][0]]["system"] == c["system"]


def test_estimate_counts_paper_block_once(asm):
    for c in build(asm)["calls"]:
        chars = len(T.TEXT) + len(c["text"].decode("utf-8"))
        assert c["estimate"] == 12028 + (454 * chars + 999) // 1000 + 1000


def test_unpinned_head_refused():
    with pytest.raises(S4.Refusal, match="not the pinned"):
        build(b"some other system")


def test_driver_groups_by_paper_strictly(asm):
    a, b = build(asm, pid="A")["calls"], build(asm, pid="B")["calls"]
    mixed = [x for pair in zip(a, b) for x in pair]
    seen, made = [], []

    def make(system, sha):
        made.append(sha)
        def run(text):
            seen.append(text)
            return 0, b"", {}
        run.meta = {"system_file_sha256": sha}
        return run
    S4.run_s4(mixed, make, [])
    assert seen == [c["text"] for c in a] + [c["text"] for c in b] and len(made) == 1


def test_cost_log_carries_system_file_sha_via_file_route(asm, stub):
    calls, cost = build(asm)["calls"], []
    want = h(asm + b"\n\n---\n\n" + T.TEXT.encode("utf-8"))
    S4.run_s4(calls, lambda s, k: S.opus_file_runner(stub["claude"], stub["run"], s, k, MODEL, 60, []), cost)
    assert [r["system_file_sha256"] for r in cost] == [want] * 4
    assert [p.name for p in stub["run"].iterdir()] == [want]
    recs = [json.loads(x) for x in stub["rec"].read_text(encoding="utf-8").splitlines()]
    assert all("--system-prompt-file" in r["argv"] and T.P1 not in r["stdin"] for r in recs)


S3 = _load("r1.2a_s3.py", "r1_2a_s3_r69")


def _r69_assign(w):
    rs, n = T.recs(), len(T.TEXT)
    for r in rs:
        r.setdefault("log", [])
    parts = [[0, n // 3], [n // 3, 2 * n // 3], [2 * n // 3, n]]  # a chunked paper: three parts
    return S3.s4_assign(T.Paper(T.TEXT), rs, w, parts=parts, kept_parts=[i % 3 for i in range(len(rs))]), n


def test_r69_chunked_paper_fitting_grader_window_is_whole(asm):  # packet #69 item 3a
    rs, n = _r69_assign(1_000_000)
    assert rs and all(r["s4"] == [[0, n]] and r["s4_mode"] == "s4-whole" for r in rs)
    assert S4.build_s4("p69", T.Paper(T.TEXT), T.claims(), rs, T.opus(), asm)


def test_r69_s4_part_refused_naming_the_mode(asm):  # packet #69 item 3b: the known limit, pinned
    rs, _ = _r69_assign(10)
    assert all(r["s4_mode"] == "s4-part" for r in rs)
    with pytest.raises(S4.Refusal, match="s4-part"):
        S4.build_s4("p69", T.Paper(T.TEXT), T.claims(), rs, T.opus(), asm)
