#!/usr/bin/env python3
"""KAT + refusal tests for r1.2a_t2_draw.py (T2). Runs the tool as a subprocess on the fixture set.
T2_TOOL=<path> overrides the tool under test (used by mutate-t2.sh).

The expected 7+7 ids are HARD-CODED literals derived independently with a separate hashlib
one-liner (sha256("7553adf79b678a7a" + tag + id) ascending over the fixture pools), plus the
fixture edge list read by hand. They are never computed from the module under test.
  cal-in  order: W207 W206 W208 W205 W202 W203 W204 W201 W209   (seed W207; W207->W209, W201->W207)
  cal-out order: W103 W111 W101 W107 W109 W102 W108 W105 W104 W106 W110 W112
                 (W111, W112 excluded; seed W103; W103->W110, W106->W103)
B1 (neighbour order): edges_b1.json = edges.json + W202->W207, W207->W205, so the cal-in seed W207 has
4 in-pool neighbours {W201, W202, W205, W209}. Derived by a separate one-off hashlib command
(sha256("7553adf79b678a7a" + "cal-in" + id).hexdigest(), module NOT imported):
  W207 187cf179ca  W206 2b2d08d0af  W208 335163b448  W205 3f4997dec4  W202 4a825fc268
  W203 8d9541ed64  W204 df2a3e3d15  W201 f4adeeed98  W209 fac3d8535a
  neighbour HASH order W205 W202 W201 W209  !=  ID order W201 W202 W205 W209
so an id-ordered neighbour list (reviewer mutant C4 = M7) yields a different ranking.
"""
import importlib.util, json, os, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOL = os.environ.get("T2_TOOL", str(HERE / "r1.2a_t2_draw.py"))
FX = HERE / "r1.2a" / "fixtures" / "t2"
PINS = {  # fixture pins (sha256, bytes)
    "a8.json": ("98a66b7a9cf51465b96276903072f2e2252c5a64b0efa3518e9bccf5e7febc79", 667),
    "calin_bad.txt": ("e6b479913da13c760e0d326555794c87b4254ad77b82963c07ed6e2641066bc8", 45),
    "calin.txt": ("0ffdf61c872c646a72c58744bdebd1e379e6733ca4c56a698ee76a2fd7870e72", 45),
    "edges.json": ("adff64b6ffc903508ef23a1fb7f778410d55982162a56eae5bc8761cb0aa36e4", 467),
    "edges_b1.json": ("0ac37d3b44642a6ad6d0d23cd62005e4d7ae10780789ec492cb1a029b459ddbb", 527),
    "edges_badhost.json": ("054346028e70b6ffa26c32651312f3a67dab940946032c51211bb034fe1c903c", 462),
    "edges_badn.json": ("bd759d62872cb0661e6aef1a85f7e1935f67b9cc3ae3b05ba6e0e6ebf15dad11", 466),
    "excl_draw_out_a1.json": ("9358d1b92c77c6adb8afb05ffb819845c756630fa0e9d5237365a78db3924933", 141),
    "excl_draw_out_a2.json": ("a29c0d5cf5411e2c69592f54c2b376c5974ca1c59d17912f5ce17ed70dfd1e07", 100),
    "excl_draw_out.json": ("fa2f121eb5a5828d6c5152c86914ddb004647179cd886fc3ef634c0513f7430a", 309),
    "excl_snap_manifest.json": ("15ff1fbe5a8a78f7340e4d86c14cc65228e16bcea3942c430e06fd1926cf4785", 150),
    "manifest.json": ("abc803ce0483b32e1705dd0292a4f11bf24985f4463d86dfe2f4022b0475fcc0", 354),
}
EXPECT = {  # (id, role, link)
    "cal-in": [("W207", "paper", "seed"), ("W201", "paper", "neighbour"), ("W209", "paper", "neighbour"),
               ("W206", "paper", "fallback"), ("W208", "paper", "fallback"),
               ("W205", "reserve", "fallback"), ("W202", "reserve", "fallback")],
    "cal-out": [("W103", "paper", "seed"), ("W106", "paper", "neighbour"), ("W110", "paper", "neighbour"),
                ("W101", "paper", "fallback"), ("W107", "paper", "fallback"),
                ("W109", "reserve", "fallback"), ("W102", "reserve", "fallback")],
}
EXPECT_COUNTS = {"cal_in_pool": 9, "manifest_ids": 23, "r11_double_graded_papers": 11, "r11_removed_from_manifest": 11,
                 "exclusion_ids": 6, "exclusion_overlap_with_manifest": 2, "cal_out_pool": 10, "cal_in_cal_out_overlap": 0,
                 "edges": 11, "cal_in_seed_neighbours_in_pool": 2, "cal_out_seed_neighbours_in_pool": 2}
EXPECT_B1_CALIN = [("W207", "paper", "seed"), ("W205", "paper", "neighbour"), ("W202", "paper", "neighbour"),
                   ("W201", "paper", "neighbour"), ("W209", "paper", "neighbour"),
                   ("W206", "reserve", "fallback"), ("W208", "reserve", "fallback")]


def args(out, calin="calin.txt", over=None, expect_overlap=2, edges="edges.json"):
    p = dict(PINS)
    p.update(over or {})
    a = ["--out", str(out), "--expect-overlap", str(expect_overlap)]
    for flag, f in (("calin", calin), ("manifest", "manifest.json"), ("a8", "a8.json")):
        a += [f"--{flag}", str(FX / f), f"--{flag}-sha", p[f][0], f"--{flag}-size", str(p[f][1])]
    for f in ("excl_draw_out.json", "excl_draw_out_a1.json", "excl_draw_out_a2.json", "excl_snap_manifest.json"):
        a += ["--excl", str(FX / f), p[f][0], str(p[f][1])]
    a += ["--edges", str(FX / edges), "--edges-sha", p[edges][0], "--edges-size", str(p[edges][1])]
    return a


def run(a):
    return subprocess.run([sys.executable, TOOL] + a, capture_output=True, text=True)


def ok_run(out, **kw):
    r = run(args(out, **kw))
    assert r.returncode == 0, r.stderr[-300:]
    return json.loads((Path(out) / "draw_result.json").read_text()), r.stdout


def refused(tmp, needle, **kw):
    out = Path(tmp) / "refuse"
    r = run(args(out, **kw))
    assert r.returncode != 0, "expected refusal, got exit 0"
    assert needle in r.stderr, r.stderr[-300:]
    assert not (out / "draw_result.json").exists(), "refusal wrote output"


def t_kat(tmp):
    d, _ = ok_run(Path(tmp) / "a")
    for half, exp in EXPECT.items():
        got = [(x["id"], x["role"], x["link"]) for x in d["halves"][half]]
        assert got == exp, (half, got)
        assert [x["rank"] for x in d["halves"][half]] == list(range(1, 8))
        assert [x["seed"] for x in d["halves"][half]] == [True] + [False] * 6
    assert d["seed"] == "7553adf79b678a7a"


def t_determinism_cartan(tmp):
    d1, s1 = ok_run(Path(tmp) / "r1")
    d2, s2 = ok_run(Path(tmp) / "r2")
    b1 = (Path(tmp) / "r1" / "draw_result.json").read_bytes(); b2 = (Path(tmp) / "r2" / "draw_result.json").read_bytes()
    assert b1 == b2 and s1 == s2, "two runs differ"
    for half, exp in EXPECT.items():
        assert [x["id"] for x in d1["halves"][half]] == [e[0] for e in exp]
        assert [x["id"] for x in d1["halves"][half] if x["role"] == "reserve"] == [e[0] for e in exp[5:]], "reserve order"


def t_counts_a_b_c(tmp):
    d, out = ok_run(Path(tmp) / "c")
    assert d["counts"] == EXPECT_COUNTS, d["counts"]
    assert d["assertions"] == {"a_exclusion_overlap_with_manifest": 2, "a_expected": 2, "b_pools_disjoint": True,
                               "c_pool_counts": {"cal-in": 9, "cal-out": 10}}, d["assertions"]
    assert json.loads(out.splitlines()[0]) == EXPECT_COUNTS and out.splitlines()[1].startswith("draw_result.json sha256 ")
    assert not (set(x["id"] for x in d["halves"]["cal-in"]) & set(x["id"] for x in d["halves"]["cal-out"]))


def t_refuse_a_default_overlap_zero(tmp):
    refused(tmp, "overlap with manifest is 2, expected 0", expect_overlap=0)


def t_refuse_b_not_disjoint(tmp):
    refused(tmp, "not disjoint", calin="calin_bad.txt")


def t_refuse_sha_edges(tmp):
    refused(tmp, "sha256 mismatch", over={"edges.json": ("0" * 64, PINS["edges.json"][1])})


def t_refuse_sha_excl(tmp):
    refused(tmp, "sha256 mismatch", over={"excl_snap_manifest.json": ("f" * 64, PINS["excl_snap_manifest.json"][1])})


def t_refuse_sha_calin(tmp):
    refused(tmp, "sha256 mismatch", over={"calin.txt": ("1" * 64, PINS["calin.txt"][1])})


def t_refuse_size_a8(tmp):
    refused(tmp, "size mismatch", over={"a8.json": (PINS["a8.json"][0], PINS["a8.json"][1] + 1)})


def t_pin_constants(tmp):
    spec = importlib.util.spec_from_file_location("t2tool", TOOL); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    assert m.SEED == "7553adf79b678a7a" and (m.TAG_IN, m.TAG_OUT) == ("cal-in", "cal-out") and (m.K, m.N_PAPER) == (7, 5)
    assert m.PIN_CALIN[1:] == ("996f174bec74731f14841a60a4d879006d5af5fc60028ecc553c21c5da769d8a", None)
    assert m.PIN_MANIFEST[1:] == ("0446031c71dce9cc050473f0d9ef825c9c49c44fb092fd46e06e2d0290c1130e", None)
    assert m.PIN_CALIN[0].endswith("spikes/run1/r1.2a_calin_18_ids.txt") or m.PIN_CALIN[0].endswith("/r1.2a_calin_18_ids.txt")
    assert m.PIN_A8 == ("git:qbp-architecture/r11-components:spikes/run1/s5_r1.1_run/analysis_bundle_a8.json",
                        "b71eca89478949c872e5521360a5e43ca7de5b2607cd34f38a0469c89715a4a0", 34676)
    g = "git:contextus-spike/gate0-replay:spikes/run1/r1.2a/"
    assert m.PIN_EXCL == (
        (g + "draw/out/draw_result.json", "71542af3725112386a06a066ad204316f9cbe4bfb9ba6bb897be55321329b722", 10253),
        (g + "draw/out-a1/draw_result.json", "542711375b877c2df26dfb168e1ba001868c9dd6c18781226f7f5de68ad77e12", 11147),
        (g + "draw/out-a2/draw_result.json", "3e39de35bb25c66bd36df2e64166fe38cef1a2341686d2934e61ee2dcbec6a1f", 11893),
        (g + "snapshots-1/manifest.json", "dfea5b6810e824f10264400d678300e4de37619ecfaa7d1226a20ec8c506b256", 12220),
    ), m.PIN_EXCL


def t_b1_neighbour_hash_order(tmp):
    exp_nb = [e[0] for e in EXPECT_B1_CALIN if e[2] == "neighbour"]
    assert exp_nb != sorted(exp_nb), "fixture does not distinguish hash order from id order"
    d, _ = ok_run(Path(tmp) / "b1", edges="edges_b1.json")
    got = [(x["id"], x["role"], x["link"]) for x in d["halves"]["cal-in"]]
    assert got == EXPECT_B1_CALIN, got
    assert [(x["id"], x["role"], x["link"]) for x in d["halves"]["cal-out"]] == EXPECT["cal-out"]
    assert d["counts"]["cal_in_seed_neighbours_in_pool"] == 4 and d["counts"]["edges"] == 13, d["counts"]


def t_refuse_overwrite(tmp):
    out = Path(tmp) / "ow"; out.mkdir()
    (out / "draw_result.json").write_bytes(b"sentinel\n")
    r = run(args(out))
    assert r.returncode != 0, "expected refusal, got exit 0"
    assert "already exists" in r.stderr, r.stderr[-300:]
    assert (out / "draw_result.json").read_bytes() == b"sentinel\n", "existing draw_result.json was overwritten"


def t_refuse_edges_host(tmp):
    refused(tmp, "host/n_ids", edges="edges_badhost.json")


def t_refuse_edges_n_ids(tmp):
    refused(tmp, "host/n_ids", edges="edges_badn.json")


TESTS = [t_kat, t_determinism_cartan, t_counts_a_b_c, t_refuse_a_default_overlap_zero, t_refuse_b_not_disjoint,
         t_refuse_sha_edges, t_refuse_sha_excl, t_refuse_sha_calin, t_refuse_size_a8, t_pin_constants,
         t_b1_neighbour_hash_order, t_refuse_overwrite, t_refuse_edges_host, t_refuse_edges_n_ids]

if __name__ == "__main__":
    passed = 0
    for t in TESTS:
        with tempfile.TemporaryDirectory() as tmp:
            try:
                t(tmp); passed += 1; print("PASS", t.__name__)
            except AssertionError as e:
                print("FAIL", t.__name__, str(e)[:200])
    print(f"t2 tests: {passed}/{len(TESTS)} passed")
    sys.exit(0 if passed == len(TESTS) else 1)
