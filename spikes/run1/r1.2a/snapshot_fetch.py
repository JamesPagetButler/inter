"""Round 1.2a full-text snapshots (inter#327 AC1 + AC4; pre-reg r12 sec. 2.3 / gate 0).

For each paper in a draw result (vocabulary ranks 1-10 + reserve ranks 11-20), in one pass:
  1. fetch ar5iv's LaTeXML HTML (https://ar5iv.labs.arxiv.org/html/<arxiv id>) and store the
     raw bytes unchanged as the source snapshot, with its sha256 (AC4);
  2. derive the full text from that snapshot by a deterministic parse, with NO length cap,
     and store it with its sha256 (AC1). Math keeps its LaTeX via LaTeXML's `alttext`.
A page that is not a LaTeXML render (e.g. a redirect to the arXiv abstract page) is recorded
as `unavailable` and never stored as if it were the paper.

Paper text is never committed (inter is public; same rule as the round-1 text cache). The
snapshots live in a local OUT_DIR; only `manifest.json` (ids, sizes, shas, times: no text)
is committed. This tool never prints paper text.

The manifest is rewritten after every paper with `complete: false`, and set `complete: true`
only at the end. A run that stops early (e.g. boxrun's timeout) therefore leaves a defined,
incomplete record; it is VOID, and the whole fetch is re-run into a fresh OUT_DIR, logged.

usage: snapshot_fetch.py run DRAW_RESULT_JSON OUT_DIR
       snapshot_fetch.py reparse OUT_DIR          (re-derive every fulltext from its snapshot, no network)
       snapshot_fetch.py selftest
       snapshot_fetch.py mutants
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

UA = "contextus-seed-corpus-spike/1.2a (Helpful Engineering federation research; mailto:contact@helpfulengineering.org)"
AR5IV = "https://ar5iv.labs.arxiv.org/html/"
MIN_INTERVAL = 4.0  # seconds between ar5iv calls (same conservative pacing as round 1)

SKIP = {"script", "style", "head", "noscript", "svg"}
BLOCK = {"p", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr",
         "table", "figure", "figcaption", "blockquote", "br", "hr", "dt", "dd", "pre",
         "header", "footer", "nav", "ul", "ol"}


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.math = [], 0, 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
            return
        if tag == "math":
            if not self.skip and not self.math:
                alt = dict(attrs).get("alttext")
                if alt:
                    self.out.append(f" ${alt}$ ")
            self.math += 1
            return
        if tag in BLOCK and not self.skip and not self.math:
            self.out.append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag in BLOCK and not self.skip and not self.math:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if tag == "math":
            self.math = max(0, self.math - 1)
            return
        if tag in BLOCK and not self.skip and not self.math:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip and not self.math:
            self.out.append(data)


def extract_text(raw: bytes) -> str:
    """Deterministic, uncapped: the same bytes always give the same text."""
    p = _Text()
    p.feed(raw.decode("utf-8", errors="replace"))
    p.close()
    lines = []
    for line in "".join(p.out).split("\n"):
        line = " ".join(html.unescape(line).split())
        if line:
            lines.append(line)
    return "\n".join(lines) + "\n"


def is_latexml(raw: bytes, final_url: str) -> bool:
    return final_url.startswith(AR5IV) and b"ltx_document" in raw


def arxiv_version(arxiv: str, raw: bytes, final_url: str):
    """The arXiv version the render corresponds to (cartan seq 685): from the final URL if it
    names one, else the first `<id>vN` in the page, else None."""
    pat = re.compile(re.escape(arxiv) + r"v(\d+)")
    m = pat.search(final_url) or pat.search(raw.decode("utf-8", errors="replace"))
    return f"v{m.group(1)}" if m else None


RETRIES = {}  # url -> retries used by the last fetch of it (recorded in the manifest)


def fetch(url: str) -> tuple[bytes, str, int]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    backoff = 4.0
    for attempt in range(5):
        RETRIES[url] = attempt
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read(), r.geturl(), r.status
        except urllib.error.HTTPError as e:
            if e.code == 429 or 500 <= e.code < 600:
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                continue
            return b"", url, e.code
        except Exception:  # noqa: BLE001 - retried, then reported as status 0
            time.sleep(backoff)
            backoff = min(backoff * 2, 60)
    return b"", url, 0


FETCH = fetch  # module-level hook so the self-test can stub the network


def snapshot_one(arxiv: str, out: Path) -> dict:
    url = AR5IV + arxiv
    raw, final, status = FETCH(url)
    rec = {"arxiv": arxiv, "url": url, "final_url": final, "http": status, "retries": RETRIES.get(url, 0),
           "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    if status != 200 or not is_latexml(raw, final):
        rec["status"] = "unavailable"
        rec["html_bytes"] = len(raw)
        return rec
    d = out / arxiv
    d.mkdir(parents=True, exist_ok=True)
    (d / "source.html").write_bytes(raw)
    text = extract_text(raw).encode()
    (d / "fulltext.txt").write_bytes(text)
    rec.update({"status": "ok", "arxiv_version": arxiv_version(arxiv, raw, final),
                "html_sha256": sha256(raw), "html_bytes": len(raw),
                "text_sha256": sha256(text), "text_chars": len(text.decode()),
                "ltx_error_count": raw.count(b"ltx_ERROR")})
    return rec


def reparse(d: Path) -> bytes:
    """AC4: the full text is re-derived from the stored snapshot only, never re-fetched."""
    return extract_text((d / "source.html").read_bytes()).encode()


def run(draw_result: Path, out: Path) -> int:
    if out.exists() and any(out.iterdir()):
        print(f"refusing: {out} is not empty", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    dr = json.loads(draw_result.read_bytes())
    rows = [("vocabulary", r) for r in dr["vocabulary"]] + [("reserve", r) for r in dr["reserve"]]
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    recs = []
    def write_manifest(complete: bool):
        man = {"tool": "snapshot_fetch.py", "draw_result": draw_result.name,
               "draw_result_sha256": sha256(draw_result.read_bytes()), "complete": complete,
               "started_utc": started, "finished_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) if complete else None,
               "papers": recs}
        (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    for i, (s, r) in enumerate(rows):
        if i:
            time.sleep(MIN_INTERVAL)
        rec = snapshot_one(r["arxiv"][0], out)
        rec.update({"set": s, "rank": r["rank"], "wid": r["wid"]})
        recs.append(rec)
        write_manifest(False)  # per paper: a timeout leaves a defined, incomplete (void) record
        print(f'{r["rank"]:>2} {s:<10} {rec["arxiv"]:<11} {rec["status"]:<11} http={rec["http"]} retries={rec["retries"]} '
              f'html={rec.get("html_bytes")} text_chars={rec.get("text_chars")} ltx_err={rec.get("ltx_error_count")} ver={rec.get("arxiv_version")} '
              f'html_sha256={rec.get("html_sha256")}')
    write_manifest(True)
    bad = [r["arxiv"] for r in recs if r["status"] != "ok"]
    print(json.dumps({"ok": len(recs) - len(bad), "unavailable": bad}))
    return 0 if not bad else 3


def reparse_cmd(out: Path) -> int:
    man = json.loads((out / "manifest.json").read_text())
    bad = []
    for r in man["papers"]:
        if r["status"] != "ok":
            continue
        d = out / r["arxiv"]
        if sha256((d / "source.html").read_bytes()) != r["html_sha256"] or sha256(reparse(d)) != r["text_sha256"]:
            bad.append(r["arxiv"])
    print(f"reparse from snapshots: {'IDENTICAL' if not bad else 'DIFFERS: ' + ', '.join(bad)}")
    return 0 if not bad else 1


# ---------------------------------------------------------------- known-answer test

def _page(body: str) -> bytes:
    return (f'<html><head><title>t</title><script>var x="SCRIPT";</script></head>'
            f'<body><article class="ltx_document">{body}</article></body></html>').encode()


def selftest() -> int:
    import tempfile
    global FETCH
    long_body = "".join(f"<p>para {i} " + "x" * 200 + "</p>" for i in range(800)) + "<p>FINAL-MARKER</p>"
    page = _page('<h1>T</h1><p>A &amp; B <math alttext="\\alpha+1"><mi>α</mi></math> end.</p>' + long_body)
    calls = []
    def stub_ok(url):
        calls.append(url)
        return page, url, 200
    def stub_redirect(url):
        return b"<html><body>abstract page</body></html>", "https://arxiv.org/abs/2101.00001", 200
    def stub_network_forbidden(url):
        raise AssertionError("network used during reparse")
    orig = FETCH
    checks = {}
    try:
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            FETCH = stub_ok
            rec = snapshot_one("2101.00001", out)
            text = (out / "2101.00001" / "fulltext.txt").read_text()
            checks["test_full_text_cached_uncut: a paper > 40,000 chars round-trips whole"] = (
                rec["status"] == "ok" and rec["text_chars"] > 150_000 and text.rstrip().endswith("FINAL-MARKER"))
            checks["snapshot stored byte-identical to the fetched page"] = (
                (out / "2101.00001" / "source.html").read_bytes() == page and rec["html_sha256"] == sha256(page))
            FETCH = stub_network_forbidden
            checks["test_reparse_from_snapshot_identical: reparse twice, identical bytes, no network"] = (
                reparse(out / "2101.00001") == reparse(out / "2101.00001")
                == (out / "2101.00001" / "fulltext.txt").read_bytes())
            checks["math kept as LaTeX alttext"] = "$\\alpha+1$" in text and "α" not in text.split("FINAL")[0][:200]
            checks["script and head dropped, entities decoded"] = "SCRIPT" not in text and "A & B" in text
            checks["arXiv version recorded from the page, None when absent"] = (
                arxiv_version("2101.00001", b"see arXiv:2101.00001v3 here", AR5IV + "2101.00001") == "v3"
                and arxiv_version("2101.00001", b"no version", AR5IV + "2101.00001") is None
                and arxiv_version("2101.00001", b"2101.00001v9", AR5IV + "2101.00001v2") == "v2")
            FETCH = stub_redirect
            rec2 = snapshot_one("2101.00002", out)
            checks["non-LaTeXML page recorded unavailable, nothing stored"] = (
                rec2["status"] == "unavailable" and not (out / "2101.00002").exists())
    finally:
        FETCH = orig
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    return 0 if all(checks.values()) else 1


def mutants() -> int:
    """Each mutant must make selftest() FAIL (KILLED)."""
    global extract_text, reparse, is_latexml
    orig = (extract_text, reparse, is_latexml)
    def cut(raw):
        return orig[0](raw)[:40_000]
    def refetch(d):
        raw, _, _ = FETCH(AR5IV + d.name)
        return orig[0](raw).encode()
    muts = {
        "MA reintroduce the 40,000-char cut": ("extract_text", cut),
        "MB reparse re-fetches instead of reading the snapshot": ("reparse", refetch),
        "MC accept any page as the paper": ("is_latexml", lambda raw, final: True),
    }
    import contextlib
    import io
    res = {}
    for name, (attr, fn) in muts.items():
        globals()[attr] = fn
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = selftest()
        except Exception as e:  # noqa: BLE001 - a crash under the mutant also counts as caught
            rc = 1
            buf.write(f"FAIL  crashed: {type(e).__name__}\n")
        extract_text, reparse, is_latexml = orig
        killed = [l[6:] for l in buf.getvalue().splitlines() if l.startswith("FAIL")]
        res[name] = ("KILLED by: " + "; ".join(killed)) if rc else "SURVIVED"
        print(f"{name}: {res[name]}")
    return 0 if all(v.startswith("KILLED") for v in res.values()) else 1


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["selftest"]:
        sys.exit(selftest())
    if a == ["mutants"]:
        sys.exit(mutants())
    if a[:1] == ["run"] and len(a) == 3:
        sys.exit(run(Path(a[1]), Path(a[2])))
    if a[:1] == ["reparse"] and len(a) == 2:
        sys.exit(reparse_cmd(Path(a[1])))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
