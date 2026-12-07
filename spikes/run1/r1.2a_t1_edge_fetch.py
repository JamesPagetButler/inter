"""Round 1.2a line B, T1: OpenAlex within-pool citation edges for the 100-paper S4 corpus.

Spec: deming's go, seq 906. Build only; this file was written and tested offline.

  * host https://api.openalex.org/works only; no key, no account;
  * mailto=contact@helpfulengineering.org in the query string AND in the User-Agent;
  * ids = exactly the 100 in s4_corpus_manifest_100.json, whose sha256 must equal MANIFEST_SHA256
    (refused on a mismatch, before any request);
  * select=id,referenced_works; batches of at most 25 ids (filter openalex:W1|W2|...,
    per-page >= batch size), or --batch-size 1 for one request per id;
  * single thread, >= 4.0 s between calls on a monotonic clock;
  * the FIRST request is the batch-limit probe (request 1). Without --continue-after-probe the
    script prints the probe result and stops, writing nothing;
  * STOP at the first HTTP 429: no output, exit non-zero, run VOID, no retry. Any other HTTP,
    network or parse error also stops the run as VOID;
  * raw JSON responses go to a fresh dir outside git, named by the REQUIRED --raw-dir (no default;
    refused if non-empty; total capped under 20 MB). Nothing is written to disk until every
    request has succeeded;
  * every requested id must come back under its own W-id: an id that is omitted, or returned under
    a different W-id, VOIDs the run (exit 3, nothing written);
  * redirects are refused: the production opener carries NoRedirect, which raises VOID on ANY 3xx,
    so no request can be followed off the pinned host;
  * the committed artifact is the within-pool id-pair list
    {"fetched_utc", "host", "n_ids", "edges": [[citing, cited], ...]}, W-ids only, both ends in
    the 100, sorted and deduplicated. Its sha256 is printed.

Record notes:
  (a) KNOWN UNDER-COUNT. A referenced work is matched to the pool by exact W-id. A citation to a
      pool paper under an alternate (merged) W-id does not match the pool and is silently not
      counted. The edge list is therefore a lower bound, not exact; a missing edge (or a paper with
      no within-pool citations) is not evidence that the citation does not exist.
  (b) The per-request timeout is 60 s; a timeout is a network error and VOIDs the run.

usage: r1.2a_t1_edge_fetch.py --raw-dir D [--manifest P] [--out P] [--batch-size N]
                              [--continue-after-probe]
exit: 0 ok (or probe-only stop), 3 VOID, 4 manifest refused, 5 output location refused.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOST = "https://api.openalex.org/works"
MAILTO = "contact@helpfulengineering.org"
UA = f"contextus-seed-corpus-spike/1.2a-T1 (Helpful Engineering federation research; mailto:{MAILTO})"
MANIFEST_SHA256 = "0446031c71dce9cc050473f0d9ef825c9c49c44fb092fd46e06e2d0290c1130e"
MIN_INTERVAL = 4.0
MAX_BATCH = 25
MAX_RAW_BYTES = 20 * 1024 * 1024
PREFIX = "https://openalex.org/"
HERE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = HERE / "s4_corpus_manifest_100.json"
DEFAULT_OUT = HERE / "r1.2a" / "openalex_edges_within_pool.json"
WID = re.compile(r"^W\d+$")

EXIT_OK, EXIT_VOID, EXIT_MANIFEST, EXIT_OUTPUT = 0, 3, 4, 5


class RunVoid(Exception):
    pass


class Refused(Exception):
    def __init__(self, msg, code):
        super().__init__(msg)
        self.code = code


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse EVERY 3xx: a followed redirect could leave the pinned host. Raises RunVoid."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RunVoid(f"HTTP {code} redirect to {newurl!r} refused (redirects are never followed)")

    def _refuse(self, req, fp, code, msg, headers):
        loc = headers.get("Location") if headers is not None else None
        raise RunVoid(f"HTTP {code} redirect to {loc!r} refused (redirects are never followed)")

    http_error_300 = http_error_301 = http_error_302 = http_error_303 = _refuse
    http_error_304 = http_error_305 = http_error_306 = http_error_307 = http_error_308 = _refuse


def make_opener() -> urllib.request.OpenerDirector:
    """The production opener: urllib's default handlers with the redirect handler replaced."""
    return urllib.request.build_opener(NoRedirect())  # M4-anchor


def load_ids(path: Path) -> list[str]:
    raw = path.read_bytes()
    got = hashlib.sha256(raw).hexdigest()
    if got != MANIFEST_SHA256:
        raise Refused(f"manifest sha256 mismatch: got {got}, want {MANIFEST_SHA256}", EXIT_MANIFEST)
    d = json.loads(raw)
    ids = list(d["math"]) + list(d["physics"])
    if len(ids) != 100 or len(set(ids)) != 100 or not all(WID.match(i) for i in ids):
        raise Refused("manifest does not hold exactly 100 distinct W-ids", EXIT_MANIFEST)
    return ids


def strip(wid: str) -> str:
    return wid[len(PREFIX):] if wid.startswith(PREFIX) else wid


def build_url(batch: list[str]) -> str:
    q = urllib.parse.urlencode(
        {"filter": "openalex:" + "|".join(batch), "select": "id,referenced_works",
         "per-page": str(max(len(batch), MAX_BATCH)), "mailto": MAILTO},
        safe=":|,")
    return f"{HOST}?{q}"


class Pacer:
    """Single-thread pacing: at least MIN_INTERVAL s between the starts of consecutive calls."""

    def __init__(self, clock, sleep):
        self.clock, self.sleep, self.last = clock, sleep, None

    def wait(self):
        if self.last is not None:
            wait = self.last + MIN_INTERVAL - self.clock()
            if wait > 0:
                self.sleep(wait)  # M2-anchor
        self.last = self.clock()


def get(url: str, opener, pacer: Pacer) -> bytes:
    pacer.wait()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    try:
        with opener(req, timeout=60) as r:
            status = getattr(r, "status", 200)
            body = r.read()
    except RunVoid:
        raise
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RunVoid("HTTP 429 (rate limited): STOP, no retry")  # M1-anchor
        raise RunVoid(f"HTTP {e.code}")
    except Exception as e:  # noqa: BLE001 - any network failure voids the run
        raise RunVoid(f"network error: {type(e).__name__}: {e}")
    if status != 200:
        raise RunVoid(f"HTTP {status}")
    return body


def parse(body: bytes) -> dict:
    try:
        d = json.loads(body)
        assert isinstance(d.get("results"), list)
        return d
    except Exception as e:  # noqa: BLE001
        raise RunVoid(f"unparseable response: {type(e).__name__}")


def run(argv=None, opener=None, clock=time.monotonic, sleep=time.sleep,
        out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    ap.add_argument("--raw-dir", type=Path, required=True,
                    help="fresh dir outside git for the raw responses (required, no default)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--batch-size", type=int, default=MAX_BATCH)
    ap.add_argument("--continue-after-probe", action="store_true")
    a = ap.parse_args(argv)
    try:
        if not 1 <= a.batch_size <= MAX_BATCH:
            raise Refused(f"--batch-size must be 1..{MAX_BATCH}", EXIT_OUTPUT)
        ids = load_ids(a.manifest)
        if a.raw_dir.exists() and (not a.raw_dir.is_dir() or any(a.raw_dir.iterdir())):
            raise Refused(f"raw dir not fresh (exists, non-empty): {a.raw_dir}", EXIT_OUTPUT)
        if a.out.exists():
            raise Refused(f"output exists, refusing to overwrite: {a.out}", EXIT_OUTPUT)
    except Refused as e:
        out(f"REFUSED: {e}")
        return e.code

    if opener is None:
        opener = make_opener().open
    pool = set(ids)
    batches = [ids[i:i + a.batch_size] for i in range(0, len(ids), a.batch_size)]
    pacer = Pacer(clock, sleep)
    fetched_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    bodies, edges, total, n = [], set(), 0, 0
    try:
        for n, batch in enumerate(batches, 1):
            body = get(build_url(batch), opener, pacer)
            total += len(body)
            if total > MAX_RAW_BYTES:
                raise RunVoid(f"raw responses exceed {MAX_RAW_BYTES} bytes")
            d = parse(body)
            got = {strip(w.get("id", "")) for w in d["results"]}
            missing = sorted(set(batch) - got)
            if n == 1:
                out(f"PROBE (request 1): requested {len(batch)}, returned {len(d['results'])}, "
                    f"meta.count {d.get('meta', {}).get('count')}, missing {len(missing)}, "
                    f"bytes {len(body)}, sha256 {hashlib.sha256(body).hexdigest()}")
                if not a.continue_after_probe:
                    out("PROBE-ONLY: stopping before request 2 (pass --continue-after-probe); nothing written")
                    return EXIT_OK
            if missing:
                raise RunVoid(f"request {n}: {len(missing)} requested ids not returned: {missing}")
            bodies.append(body)
            for w in d["results"]:
                citing = strip(w.get("id", ""))
                for r in w.get("referenced_works") or []:
                    cited = strip(r)
                    if citing in pool and cited in pool:
                        edges.add((citing, cited))
    except RunVoid as e:
        out(f"VOID: {e}; stopped at request {n}; nothing written")
        return EXIT_VOID

    a.raw_dir.mkdir(parents=True, exist_ok=True)
    for n, body in enumerate(bodies, 1):
        (a.raw_dir / f"batch-{n:03d}.json").write_bytes(body)
    art = {"fetched_utc": fetched_utc, "host": HOST, "n_ids": len(ids),
           "edges": [list(e) for e in sorted(edges)]}
    data = (json.dumps(art, indent=1) + "\n").encode()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_bytes(data)
    out(f"OK: {len(bodies)} requests, raw {total} bytes in {a.raw_dir}")
    out(f"edges {len(edges)} -> {a.out} sha256 {hashlib.sha256(data).hexdigest()}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(run())
