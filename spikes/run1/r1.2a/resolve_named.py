"""Resolve the source doc's §6/§7 named works (2019-2025 only) to OpenAlex records (B1 fix).

usage: resolve_named.py OUT_DIR

For each work below, searches OpenAlex by title within its year, saves every raw response
(with a sha index) under OUT_DIR/raw/, and writes OUT_DIR/resolved.json: the top hit's W-id,
DOI, arXiv id, title, year and first author, next to the doc line that names the work.
Nothing is decided here: a reviewer compares each hit's title/author/year with the doc line.
Works before 2019 are listed as unreachable (the draw's year filter is 2019-2025).
"""
import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = "qbp-architecture-spike-r12a/1.0"
API = "https://api.openalex.org/works"

# (label, year, search title, doc line quoted verbatim from §6/§7)
REACHABLE = [
    ("Bronstein 2021", 2021, "Geometric Deep Learning: Grids, Groups, Graphs, Geodesics, and Gauges",
     "Bronstein et al. (2021 Geometric Deep Learning)"),
    ("Rahaman 2019", 2019, "On the Spectral Bias of Neural Networks",
     "Rahaman et al. (2019 Spectral Bias)"),
    ("Tancik 2020", 2020, "Fourier Features Let Networks Learn High Frequency Functions in Low Dimensional Domains",
     "Tancik et al. (2020 Fourier Features)"),
    ("Desai 2021", 2021, "Port-Hamiltonian neural networks for learning explicit time-dependent dynamical systems",
     "Desai et al. (2021 Port-Hamiltonian NNs)"),
    ("Topaz 2023", 2023, "Formalization of Cohomology Theories in Lean",
     "Topaz, A., et al. (2023). Formalization of Cohomology Theories in Lean."),
    ("Ma 2024", 2024, "The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits",
     "Ma, S., Wang, H., Wei, L., et al. (2024). The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits. arXiv:2402.17764."),
    ("Lin 2024", 2024, "AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration",
     "Lin et al. (2024 AWQ)"),
]
UNREACHABLE = [  # before 2019: the draw's year filter (2019-2025) can never admit them
    "Jacot et al. (2018 NTK)", "Chen et al. (2018 Neural ODEs)", "Baez and Stay (2009 Rosetta Stone)",
    "Abramsky and Brandenburger (2011 Sheaf Contextuality)", "Landauer (1961)", "Bennett (1973)",
    "Gomez et al. (2017 RevNet)", "Tishby et al. (2000)", "Strouse and Schwab (2017 DIB)",
    "Barron, Rissanen, and Yu (1998 MDL)", "Girard (1987 Linear Logic)", "Shannon (1959)",
    "McSherry, F., Murray, D. G., Isaacs, R., & Isard, M. (2013). Differential Dataflow.",
]


def arxiv_of(w):
    out = set()
    for loc in w.get("locations") or []:
        u = (loc.get("landing_page_url") or "") + " " + (loc.get("pdf_url") or "")
        out.update(re.findall(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})", u))
    m = re.search(r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5})", (w.get("doi") or "").lower())
    if m:
        out.add(m.group(1))
    return sorted(out)


def main(out: Path) -> int:
    if out.exists():
        print(f"refusing: {out} exists", file=sys.stderr)
        return 2
    raw = out / "raw"
    raw.mkdir(parents=True)
    rows, n = [], 0
    for label, year, title, quote in REACHABLE:
        q = urllib.parse.urlencode({"search": title, "filter": f"publication_year:{year - 1}-{year + 1}",
                                    "per-page": "3",
                                    "select": "id,doi,display_name,publication_year,authorships,locations"})
        req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
        n += 1
        (raw / f"{n:03d}.json").write_bytes(body)
        with open(raw / "index.jsonl", "a") as f:
            f.write(json.dumps({"n": n, "label": label, "url": req.full_url,
                                "sha256": hashlib.sha256(body).hexdigest()}) + "\n")
        hits = json.loads(body).get("results") or []
        cand = [{"wid": h["id"], "doi": h.get("doi"), "arxiv": arxiv_of(h), "title": h.get("display_name"),
                 "year": h.get("publication_year"),
                 "first_author": ((h.get("authorships") or [{}])[0].get("author") or {}).get("display_name")}
                for h in hits]
        rows.append({"label": label, "doc_line": quote, "search_title": title, "candidates": cand})
        time.sleep(1.0)
    (out / "resolved.json").write_text(json.dumps({"reachable": rows, "unreachable_pre_2019": UNREACHABLE},
                                                  indent=1, ensure_ascii=False) + "\n")
    for r in rows:
        top = r["candidates"][0] if r["candidates"] else {}
        print(f'{r["label"]:<16} -> {top.get("wid", "NONE")} | {top.get("year")} | {top.get("first_author")} | {str(top.get("title"))[:70]}')
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
