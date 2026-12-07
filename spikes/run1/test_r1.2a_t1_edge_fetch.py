"""Offline KAT for r1.2a_t1_edge_fetch.py (T1). No network: urlopen is replaced by a fake opener.

Expected values come from the manifest file read here independently and from the literal fake
reference table below, never from the module under test.
"""

import importlib.util
import io
import json
import shutil
import tempfile
import unittest
import urllib.error
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("t1", HERE / "r1.2a_t1_edge_fetch.py")
t1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t1)

MANIFEST = HERE / "s4_corpus_manifest_100.json"
_m = json.loads(MANIFEST.read_text())
IDS = list(_m["math"]) + list(_m["physics"])
P = "https://openalex.org/"
MAILTO = "contact@helpfulengineering.org"

# fake OpenAlex: citing id -> referenced works (with the https prefix, as OpenAlex returns them)
REFS = {
    IDS[0]: [P + IDS[1], P + IDS[2], P + "W1", P + IDS[1]],  # dup + out-of-pool
    IDS[1]: [P + IDS[0]],
    IDS[30]: [P + IDS[0], P + "W2"],
    IDS[50]: [P + IDS[99]],
    IDS[99]: [],
}
EXPECTED = sorted([[IDS[0], IDS[1]], [IDS[0], IDS[2]], [IDS[1], IDS[0]],
                   [IDS[30], IDS[0]], [IDS[50], IDS[99]]])


class Clock:
    def __init__(self):
        self.t = 0.0

    def clock(self):
        return self.t

    def sleep(self, d):
        assert d >= 0
        self.t += d


class Resp:
    def __init__(self, body):
        self.status, self._b = 200, body

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeOpener:
    """errors: {call_number: http_code}; each listed code is raised once at that call."""

    def __init__(self, clk, errors=None):
        self.clk, self.errors, self.calls = clk, dict(errors or {}), []

    def __call__(self, req, timeout=None):
        self.calls.append((self.clk.t, req.full_url, req.get_header("User-agent")))
        self.clk.t += 0.25  # a fast server
        n = len(self.calls)
        if n in self.errors:
            code = self.errors.pop(n)
            raise urllib.error.HTTPError(req.full_url, code, "err", {}, io.BytesIO(b""))
        q = urllib.parse.parse_qs(urllib.parse.urlparse(req.full_url).query)
        ids = q["filter"][0].split(":", 1)[1].split("|")
        res = [{"id": P + i, "referenced_works": REFS.get(i, [])} for i in ids]
        return Resp(json.dumps({"meta": {"count": len(res)}, "results": res}).encode())


class T1(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.raw, self.outp = self.tmp / "raw", self.tmp / "edges.json"
        self.clk = Clock()
        self.lines = []

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def go(self, *extra, errors=None, manifest=MANIFEST):
        self.op = FakeOpener(self.clk, errors)
        argv = ["--manifest", str(manifest), "--raw-dir", str(self.raw), "--out", str(self.outp), *extra]
        return t1.run(argv, opener=self.op, clock=self.clk.clock, sleep=self.clk.sleep, out=self.lines.append)

    def assert_nothing_written(self):
        self.assertFalse(self.outp.exists())
        self.assertFalse(self.raw.exists() and any(self.raw.iterdir()))

    def test_kat_known_edges(self):
        self.assertEqual(self.go("--continue-after-probe"), 0)
        self.assertEqual(len(self.op.calls), 4)
        art = json.loads(self.outp.read_text())
        self.assertEqual(set(art), {"fetched_utc", "host", "n_ids", "edges"})
        self.assertEqual(art["host"], "https://api.openalex.org/works")
        self.assertEqual(art["n_ids"], 100)
        self.assertEqual(art["edges"], EXPECTED)
        self.assertEqual(len(list(self.raw.iterdir())), 4)
        import hashlib
        sha = hashlib.sha256(self.outp.read_bytes()).hexdigest()
        self.assertTrue(any(sha in l for l in self.lines))

    def test_429_stops_void_no_output(self):
        rc = self.go("--continue-after-probe", errors={2: 429})
        self.assertNotEqual(rc, 0)
        self.assertEqual(len(self.op.calls), 2)  # no retry, no further batch
        self.assert_nothing_written()
        self.assertTrue(any(l.startswith("VOID") and "429" in l for l in self.lines))

    def test_429_on_probe_stops(self):
        rc = self.go("--continue-after-probe", errors={1: 429})
        self.assertNotEqual(rc, 0)
        self.assertEqual(len(self.op.calls), 1)
        self.assert_nothing_written()

    def test_other_http_error_void(self):
        rc = self.go("--continue-after-probe", errors={3: 500})
        self.assertNotEqual(rc, 0)
        self.assertEqual(len(self.op.calls), 3)
        self.assert_nothing_written()

    def test_pacing_at_least_4s(self):
        self.assertEqual(self.go("--continue-after-probe", "--batch-size", "10"), 0)
        ts = [c[0] for c in self.op.calls]
        self.assertEqual(len(ts), 10)
        for a, b in zip(ts, ts[1:]):
            self.assertGreaterEqual(b - a, 4.0)

    def test_probe_then_stop(self):
        self.assertEqual(self.go(), 0)
        self.assertEqual(len(self.op.calls), 1)
        self.assertTrue(any(l.startswith("PROBE (request 1)") and "returned 25" in l for l in self.lines))
        self.assertTrue(any(l.startswith("PROBE-ONLY") for l in self.lines))
        self.assert_nothing_written()

    def test_manifest_sha_refusal(self):
        bad = self.tmp / "m.json"
        bad.write_bytes(MANIFEST.read_bytes() + b" ")
        rc = self.go("--continue-after-probe", manifest=bad)
        self.assertNotEqual(rc, 0)
        self.assertEqual(len(self.op.calls), 0)
        self.assertTrue(any("sha256 mismatch" in l for l in self.lines))

    def test_nonempty_raw_dir_refused(self):
        self.raw.mkdir()
        (self.raw / "x").write_text("x")
        self.assertNotEqual(self.go("--continue-after-probe"), 0)
        self.assertEqual(len(self.op.calls), 0)

    def test_mailto_in_url_and_ua_host_select_batch(self):
        self.assertEqual(self.go("--continue-after-probe"), 0)
        for _, url, ua in self.op.calls:
            u = urllib.parse.urlparse(url)
            self.assertEqual(f"{u.scheme}://{u.netloc}{u.path}", "https://api.openalex.org/works")
            q = urllib.parse.parse_qs(u.query)
            self.assertEqual(q["mailto"], [MAILTO])
            self.assertEqual(q["select"], ["id,referenced_works"])
            n = len(q["filter"][0].split(":", 1)[1].split("|"))
            self.assertLessEqual(n, 25)
            self.assertGreaterEqual(int(q["per-page"][0]), n)
            self.assertIn(MAILTO, ua)


if __name__ == "__main__":
    unittest.main(verbosity=2)
