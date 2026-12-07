#!/usr/bin/env python3
"""Tests for r1.2a_t4_snapshot_plan.py (T4; build only). Fixtures only: no network, no real draw.

ORACLE PROVENANCE: every expected row, file name, wid, arXiv id, link and out-dir name below is
typed by hand from the fixture text in r1.2a/fixtures/t4/ (the rows of draw_result.json and the
lines of mapping_good.jsonl) and from the T4 spec. Nothing is imported from, computed by, or copied
out of the module under test. The only values computed at test time are input pins (size and
sha256 of the fixture being fed in) and sha256s of files the tool wrote (to check its own claims).
Fixture notes: cal-out rows are stored in REVERSE rank order (ranks must not be renumbered);
W9100000002 and W9200000005 carry status "text-unavailable" (status must be ignored);
W9100000003 has two rows with the same arXiv id (allowed); W9900000001/2 are unrelated rows
(null / conflicting) that must not matter. Bad mappings: null (W9200000004), missing row
(W9100000006), missing arxiv_id key (W9200000006), conflicting (W9200000002).
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
TOOL = os.environ.get("T4_TOOL", str(HERE / "r1.2a_t4_snapshot_plan.py"))
FX = HERE / "r1.2a" / "fixtures" / "t4"
REAL_MAP = HERE / "text_cache_manifest.jsonl"
SF_REF = "contextus-spike/gate0-replay:spikes/run1/r1.2a/snapshot_fetch.py"
SF_SHA = "5b615ded7ddde33987255674ef3b6405d077061c80e509d956e50a9547a1c26e"

EXP_IN = [
    {"rank": 1, "wid": "W9100000001", "arxiv": ["2401.10001"], "half": "cal-in", "draw_rank": 1, "link": "seed"},
    {"rank": 2, "wid": "W9100000002", "arxiv": ["2312.04417"], "half": "cal-in", "draw_rank": 2, "link": "neighbour"},
    {"rank": 3, "wid": "W9100000003", "arxiv": ["2402.11873"], "half": "cal-in", "draw_rank": 3, "link": "neighbour"},
    {"rank": 4, "wid": "W9100000004", "arxiv": ["2310.00562"], "half": "cal-in", "draw_rank": 4, "link": "fallback"},
    {"rank": 5, "wid": "W9100000005", "arxiv": ["2403.20981"], "half": "cal-in", "draw_rank": 5, "link": "fallback"},
    {"rank": 6, "wid": "W9100000006", "arxiv": ["2311.07734"], "half": "cal-in", "draw_rank": 6, "link": "fallback"},
    {"rank": 7, "wid": "W9100000007", "arxiv": ["2404.01215"], "half": "cal-in", "draw_rank": 7, "link": "fallback"},
]
EXP_OUT = [
    {"rank": 1, "wid": "W9200000001", "arxiv": ["2305.12345"], "half": "cal-out", "draw_rank": 1, "link": "seed"},
    {"rank": 2, "wid": "W9200000002", "arxiv": ["2306.54321"], "half": "cal-out", "draw_rank": 2, "link": "neighbour"},
    {"rank": 3, "wid": "W9200000003", "arxiv": ["2307.11111"], "half": "cal-out", "draw_rank": 3, "link": "fallback"},
    {"rank": 4, "wid": "W9200000004", "arxiv": ["2308.22222"], "half": "cal-out", "draw_rank": 4, "link": "fallback"},
    {"rank": 5, "wid": "W9200000005", "arxiv": ["2309.33333"], "half": "cal-out", "draw_rank": 5, "link": "fallback"},
    {"rank": 6, "wid": "W9200000006", "arxiv": ["2310.44444"], "half": "cal-out", "draw_rank": 6, "link": "fallback"},
    {"rank": 7, "wid": "W9200000007", "arxiv": ["math/0501001"], "half": "cal-out", "draw_rank": 7, "link": "fallback"},
]
EXP_FILES = ["fetch_plan.json", "papers-cal-in.json", "papers-cal-out.json", "reserve-cal-in-6.json",
             "reserve-cal-in-7.json", "reserve-cal-out-6.json", "reserve-cal-out-7.json"]
# file -> (half, role, ranks, planned out dir, wids, arxiv, links)
EXP_PLAN = {
    "papers-cal-in.json": ("cal-in", "paper", [1, 2, 3, 4, 5], "snapshots-cal/cal-in-papers",
                           ["W9100000001", "W9100000002", "W9100000003", "W9100000004", "W9100000005"],
                           ["2401.10001", "2312.04417", "2402.11873", "2310.00562", "2403.20981"],
                           ["seed", "neighbour", "neighbour", "fallback", "fallback"]),
    "papers-cal-out.json": ("cal-out", "paper", [1, 2, 3, 4, 5], "snapshots-cal/cal-out-papers",
                            ["W9200000001", "W9200000002", "W9200000003", "W9200000004", "W9200000005"],
                            ["2305.12345", "2306.54321", "2307.11111", "2308.22222", "2309.33333"],
                            ["seed", "neighbour", "fallback", "fallback", "fallback"]),
    "reserve-cal-in-6.json": ("cal-in", "reserve", [6], "snapshots-cal/cal-in-reserve-6", ["W9100000006"], ["2311.07734"], ["fallback"]),
    "reserve-cal-in-7.json": ("cal-in", "reserve", [7], "snapshots-cal/cal-in-reserve-7", ["W9100000007"], ["2404.01215"], ["fallback"]),
    "reserve-cal-out-6.json": ("cal-out", "reserve", [6], "snapshots-cal/cal-out-reserve-6", ["W9200000006"], ["2310.44444"], ["fallback"]),
    "reserve-cal-out-7.json": ("cal-out", "reserve", [7], "snapshots-cal/cal-out-reserve-7", ["W9200000007"], ["math/0501001"], ["fallback"]),
}
EXP_ORDER = {"cal-in": ["reserve-cal-in-6.json", "reserve-cal-in-7.json"],
             "cal-out": ["reserve-cal-out-6.json", "reserve-cal-out-7.json"]}


def sha(b):
    return hashlib.sha256(b).hexdigest()


class T4(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def run_tool(self, draw=None, mapping=None, out=None, draw_size=None, draw_sha=None, map_pins=True,
                 map_size=None, map_sha=None):
        draw = Path(draw or FX / "draw_result.json")
        mapping = Path(mapping or FX / "mapping_good.jsonl")
        out = Path(out or self.tmp / "plan")
        db, mb = draw.read_bytes(), mapping.read_bytes()
        cmd = [sys.executable, TOOL, "--draw", str(draw), "--draw-size", str(draw_size if draw_size is not None else len(db)),
               "--draw-sha256", draw_sha or sha(db), "--out", str(out), "--mapping", str(mapping)]
        if map_pins:
            cmd += ["--mapping-size", str(map_size if map_size is not None else len(mb)), "--mapping-sha256", map_sha or sha(mb)]
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO), timeout=60)
        return p, out

    def load(self, p):
        return json.loads(Path(p).read_text())

    def edited_draw(self, fn):
        dr = self.load(FX / "draw_result.json")
        fn(dr)
        p = self.tmp / "draw_edit.json"
        p.write_text(json.dumps(dr))
        return p

    def assertRefused(self, p, out, word=None):
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("refusing", p.stderr)
        if word:
            self.assertIn(word, p.stderr)
        self.assertFalse(out.exists() and any(out.iterdir()), "refusal must write nothing")

    # --- good path ---
    def test_papers_files(self):
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.load(out / "papers-cal-in.json"), {"vocabulary": EXP_IN[:5], "reserve": []})
        self.assertEqual(self.load(out / "papers-cal-out.json"), {"vocabulary": EXP_OUT[:5], "reserve": []})

    def test_reserve_files(self):
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.load(out / "reserve-cal-in-6.json"), {"vocabulary": [EXP_IN[5]], "reserve": []})
        self.assertEqual(self.load(out / "reserve-cal-in-7.json"), {"vocabulary": [EXP_IN[6]], "reserve": []})
        self.assertEqual(self.load(out / "reserve-cal-out-6.json"), {"vocabulary": [EXP_OUT[5]], "reserve": []})
        self.assertEqual(self.load(out / "reserve-cal-out-7.json"), {"vocabulary": [EXP_OUT[6]], "reserve": []})

    def test_exact_file_set(self):
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sorted(os.listdir(out)), EXP_FILES)

    def test_arxiv_is_one_element_list_of_str(self):
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        for f in EXP_FILES[1:]:
            for r in self.load(out / f)["vocabulary"]:
                self.assertIsInstance(r["arxiv"], list)
                self.assertEqual(len(r["arxiv"]), 1)
                self.assertIsInstance(r["arxiv"][0], str)

    def test_plan(self):
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        pb = (out / "fetch_plan.json").read_bytes()
        plan = json.loads(pb)
        self.assertIn(f"fetch_plan.json sha256 {sha(pb)}", p.stdout)
        self.assertIn("round-1", p.stdout)
        self.assertIn("as-is", p.stdout)
        self.assertIn("round-1", plan["arxiv_source"])
        got = {e["file"]: e for e in plan["files"]}
        self.assertEqual(sorted(got), sorted(EXP_PLAN))
        for f, (half, role, ranks, od, wids, arx, links) in EXP_PLAN.items():
            e = got[f]
            self.assertEqual((e["half"], e["role"], e["ranks"], e["planned_out_dir"], e["wid"], e["arxiv"], e["link"]),
                             (half, role, ranks, od, wids, arx, links), f)
            self.assertEqual(e["sha256"], sha((out / f).read_bytes()), f)
            if role == "reserve":
                self.assertEqual(e["may_replace_paper_of_half"], half, f)
            else:
                self.assertNotIn("may_replace_paper_of_half", e)
        self.assertEqual(plan["replacement_order"], EXP_ORDER)
        self.assertEqual(plan["max_reserves_fetched"], 4)

    def test_status_field_ignored(self):
        lines = [json.loads(l) for l in (FX / "mapping_good.jsonl").read_text().splitlines()]
        for r in lines:
            r["status"] = "definitely-not-ok"
        m = self.tmp / "status_bogus.jsonl"
        m.write_text("".join(json.dumps(r) + "\n" for r in lines))
        p, out = self.run_tool(mapping=m)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.load(out / "papers-cal-in.json")["vocabulary"], EXP_IN[:5])

    def test_duplicate_same_value_ok(self):
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.load(out / "papers-cal-in.json")["vocabulary"][2], EXP_IN[2])

    # --- mapping refusals ---
    def test_null_refused(self):
        p, out = self.run_tool(mapping=FX / "mapping_null.jsonl")
        self.assertRefused(p, out, "W9200000004")

    def test_missing_row_refused(self):
        p, out = self.run_tool(mapping=FX / "mapping_missing.jsonl")
        self.assertRefused(p, out, "W9100000006")

    def test_missing_key_refused(self):
        p, out = self.run_tool(mapping=FX / "mapping_missing_key.jsonl")
        self.assertRefused(p, out, "W9200000006")

    def test_conflict_refused(self):
        p, out = self.run_tool(mapping=FX / "mapping_conflict.jsonl")
        self.assertRefused(p, out, "W9200000002")

    # --- pins ---
    def test_draw_sha_mismatch_refused(self):
        p, out = self.run_tool(draw_sha="0" * 64)
        self.assertRefused(p, out, "sha256")

    def test_draw_size_mismatch_refused(self):
        p, out = self.run_tool(draw_size=1)
        self.assertRefused(p, out)

    def test_mapping_pin_mismatch_refused(self):
        p, out = self.run_tool(map_sha="f" * 64)
        self.assertRefused(p, out, "mapping")
        p, out = self.run_tool(map_size=3, out=self.tmp / "plan2")
        self.assertRefused(p, out, "mapping")

    def test_default_mapping_pins_match_real_round1_file(self):
        b = REAL_MAP.read_bytes()  # hashed only; its content is not used as an oracle
        self.assertEqual((len(b), sha(b)), (37474, "0d98966d972d9d87cc5d6caf4457a70db57aa5886f57feb8f26d2f3cd6d4636f"))
        p, out = self.run_tool(mapping=REAL_MAP, map_pins=False)  # default pins; fixture ids absent there
        self.assertRefused(p, out, "missing")
        self.assertNotIn("does not match its pin", p.stderr)
        p, out = self.run_tool(mapping=FX / "mapping_good.jsonl", map_pins=False, out=self.tmp / "plan2")
        self.assertRefused(p, out, "mapping")

    # --- draw validation / out dir ---
    def test_out_dir_exists_refused(self):
        o = self.tmp / "plan"
        o.mkdir()
        p, out = self.run_tool(out=o)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(os.listdir(o), [])

    def test_half_with_six_rows_refused(self):
        d = self.edited_draw(lambda dr: dr["halves"]["cal-in"].pop())
        p, out = self.run_tool(draw=d)
        self.assertRefused(p, out, "cal-in")

    def test_role_inconsistent_refused(self):
        def swap(dr):
            for r in dr["halves"]["cal-out"]:
                if r["rank"] == 5:
                    r["role"] = "reserve"
                if r["rank"] == 6:
                    r["role"] = "paper"
        p, out = self.run_tool(draw=self.edited_draw(swap))
        self.assertRefused(p, out, "role")

    def test_duplicate_id_across_halves_refused(self):
        def dup(dr):
            dr["halves"]["cal-out"][0]["id"] = "W9100000001"
        p, out = self.run_tool(draw=self.edited_draw(dup))
        self.assertRefused(p, out, "twice")

    def test_docstring_rules(self):
        src = Path(TOOL).read_text()
        for phrase in ("FORMAT key", "NOT section 2.3", "OWN half", "6 then 7", "at most 4", "896/993",
                       "10 papers and 4 reserves", "no other id", "used AS-IS", "NEVER read"):
            self.assertIn(phrase, src)

    # --- seam: the real snapshot_fetch.py run() consumes the adapter's files ---
    def test_seam_snapshot_fetch_run(self):
        src = subprocess.run(["git", "-C", str(REPO), "show", SF_REF], capture_output=True, check=True).stdout
        self.assertEqual(sha(src), SF_SHA)
        d = self.tmp / "seam"
        d.mkdir()
        (d / "snapshot_fetch.py").write_bytes(src)
        spec = importlib.util.spec_from_file_location("t4_seam_snapshot_fetch", d / "snapshot_fetch.py")
        sf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sf)
        p, out = self.run_tool()
        self.assertEqual(p.returncode, 0, p.stderr)
        calls = []

        def fake(arxiv, o):
            calls.append(arxiv)
            return {"arxiv": arxiv, "status": "ok", "http": 200, "retries": 0}

        buf = io.StringIO()
        with mock.patch.object(sf, "snapshot_one", fake), mock.patch.object(sf.time, "sleep", lambda s: None), \
                contextlib.redirect_stdout(buf):
            rc1 = sf.run(out / "papers-cal-out.json", d / "snap-papers")
            rc2 = sf.run(out / "reserve-cal-in-7.json", d / "snap-reserve")
        self.assertEqual((rc1, rc2), (0, 0))
        self.assertEqual(calls, ["2305.12345", "2306.54321", "2307.11111", "2308.22222", "2309.33333", "2404.01215"])
        m1 = json.loads((d / "snap-papers" / "manifest.json").read_text())
        m2 = json.loads((d / "snap-reserve" / "manifest.json").read_text())
        self.assertTrue(m1["complete"] and m2["complete"])
        self.assertEqual([r["wid"] for r in m1["papers"]], ["W9200000001", "W9200000002", "W9200000003", "W9200000004", "W9200000005"])
        self.assertEqual([r["rank"] for r in m1["papers"]], [1, 2, 3, 4, 5])
        self.assertEqual([r["wid"] for r in m2["papers"]], ["W9100000007"])
        self.assertEqual([r["rank"] for r in m2["papers"]], [7])


if __name__ == "__main__":
    unittest.main()
