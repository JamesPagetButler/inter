"""Round 1.2a slice vocabulary/reserve draw (pre-reg r10, sec. 2.3 items 1-5).

Implements the frozen rule exactly:
  1. Fan-out: OpenAlex works citing >= 1 control paper (forward `cites:` filter).
     Control pins resolve to OpenAlex W-ids via DOI or arXiv id; every lookup is logged.
  2. Admission: year 2019-2025; type article or preprint; title does not match
     (?i)survey|review|tutorial|perspective; an arXiv location exists; title or abstract
     matches the PINN regex below.
  3. Exclusions: the control W-ids; every paper the source doc names in sec. 6 or sec. 7;
     the frust:001-004 citation ids. "Named in the doc" is matched by IDENTIFIER (W-id, DOI or
     arXiv id), each pin quoting its sec. 6/7 line (NAMED_PINS; fix round for cartan's B1,
     spike-seed-corpus-s4 seq 794/798/800). The r10 heuristic, (first-author surname, year),
     over-excluded 7 of 8 papers in the first draw; it is kept only as NAMED_RULE
     "surname-year-r10", so the frozen first-pass and amendment-1 outputs stay reproducible.
  4. Ranking: cited_by_count descending, ties by sha256(seed + W-id) ascending, where W-id is
     the FULL OpenAlex id string as returned ("https://openalex.org/W..."), not the bare W-number
     (convention stated per cartan's review; no ties in the drawn top 30, so it had no effect).
     Vocabulary = ranks 1-10, reserve = ranks 11-20.
  5. Seed: the first 16 hex chars of the r10 pre-reg sha. Raw API responses are written
     before ranking.

Fetch strategy (exact, not approximate): each control's citing works are paged in
`cited_by_count` descending order, and a list stops once its last fetched count is strictly
below the K-th admitted candidate's count. Unfetched items in that list then have counts
<= the last fetched one < the K-th, so none of them can reach the top K. Equal counts keep
fetching, so ties are resolved by the frozen tie-break. `select_topk_bruteforce` is the
reference that the known-answer test checks this against.

usage: vocab_draw.py validate FRUST_RAW_JSON FRUST_IDS_JSON   (pre-reg r11 P1)
       vocab_draw.py run SEED FRUST_IDS_JSON OUT_DIR
       vocab_draw.py replay SEED FRUST_IDS_JSON RAW_DIR OUT_DIR [AMENDMENT_MD] [--allow-fetch]
                     [--named-rule pinned|surname-year-r10] [--expect-amendment SHA]
                     [--expect-raw-index SHA] [--expect-frust SHA]
                     (no network unless --allow-fetch; exit 4 = a list fell short;
                      exit 5 = an --expect-* sha does not match its input)

Known limits, recorded from cartan's review (none fired in this round): the two-snapshot rule
takes admission from the first copy of a work seen; the certified prefix does not distinguish
post-freeze papers; raw-a1/ top-up pages are not replayable offline.
       vocab_draw.py selftest
       vocab_draw.py mutants
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

K = 20  # vocabulary = ranks 1-10, reserve = ranks 11-20
PINN_RE = re.compile(
    r"(?i)physics-informed|\bPINNs?\b|hamiltonian neural|lagrangian neural|neural operator"
)
REVIEW_RE = re.compile(r"(?i)survey|review|tutorial|perspective")
YEARS = (2019, 2025)
TYPES = {"article", "preprint"}

# Control pins, copied from the pre-reg r10 sec. 2.3 table (identity pins).
CONTROL_PINS = [
    ("1", "doi", "10.1016/j.jcp.2018.10.045"),
    ("2", "arxiv", "2109.01050"),
    ("3", "doi", "10.1137/20m1318043"),
    ("4", "arxiv", "2007.14527"),
    ("5", "arxiv", "1906.01563"),
    ("6", "arxiv", "2201.10085"),
    ("7", "arxiv", "2003.04630"),
    ("8", "arxiv", "2311.04293"),
    ("9", "arxiv", "2306.15969"),
    ("10", "arxiv", "2010.08895"),
]

# LEGACY (r10, NAMED_RULE "surname-year-r10" only): (first-author surname, year). Over-excluded
# 7 of 8 papers in the first draw (cartan B1, seq 794); kept so frozen outputs stay reproducible.
NAMED_IN_DOC = {
    ("raissi", 2019), ("krishnapriyan", 2021), ("wang", 2021), ("wang", 2022),
    ("greydanus", 2019), ("sosanya", 2022), ("cranmer", 2020), ("akhound-sadegh", 2023),
    ("cho", 2023), ("li", 2021), ("mcsherry", 2013), ("ma", 2024), ("topaz", 2023),
    ("bronstein", 2021), ("chen", 2018), ("rahaman", 2019), ("tancik", 2020),
    ("jacot", 2018), ("desai", 2021), ("baez", 2009), ("abramsky", 2011),
    ("landauer", 1961), ("bennett", 1973), ("gomez", 2017), ("tishby", 2000),
    ("strouse", 2017), ("barron", 1998), ("girard", 1987), ("shannon", 1959),
    ("lin", 2024),
}

# Papers the source doc names in sec. 6 or sec. 7 that the draw's year filter (2019-2025) could
# admit, pinned by identifier. Each quotes the doc line that names it. Identifiers come from
# OpenAlex title/year searches committed with their raw responses (named-pins/, resolve_named.py).
# The ten control papers are named in sec. 6 too; they are excluded as controls (by W-id).
# Works before 2019 (e.g. Jacot 2018, Chen 2018, Shannon 1959) can never pass the year filter.
NAMED_PINS = [
    {"doc": "Bronstein et al. (2021 Geometric Deep Learning)",
     "wids": {"https://openalex.org/W3157286395"}, "dois": {"10.48550/arxiv.2104.13478"}, "arxiv": {"2104.13478"}},
    {"doc": "Rahaman et al. (2019 Spectral Bias)",
     "wids": {"https://openalex.org/W2897097528"}, "dois": {"10.48550/arxiv.1806.08734"}, "arxiv": {"1806.08734"}},
    {"doc": "Tancik et al. (2020 Fourier Features)",
     "wids": {"https://openalex.org/W3103242287"}, "dois": {"10.48550/arxiv.2006.10739"}, "arxiv": {"2006.10739"}},
    {"doc": "Desai et al. (2021 Port-Hamiltonian NNs)",
     "wids": {"https://openalex.org/W3183256646"}, "dois": {"10.1103/physreve.104.034312"}, "arxiv": {"2107.08024"}},
    {"doc": "Ma, S., Wang, H., Wei, L., et al. (2024). The Era of 1-bit LLMs: All Large Language Models are in 1.58 Bits. arXiv:2402.17764.",
     "wids": {"https://openalex.org/W4392271821"}, "dois": {"10.48550/arxiv.2402.17764"}, "arxiv": {"2402.17764"}},
    {"doc": "Lin et al. (2024 AWQ)",
     "wids": {"https://openalex.org/W4379260375", "https://openalex.org/W4406650295"},
     "dois": {"10.48550/arxiv.2306.00978", "10.1145/3714983.3714987"}, "arxiv": {"2306.00978"}},
    # "Topaz, A., et al. (2023). Formalization of Cohomology Theories in Lean." -- UNRESOLVED:
    # the OpenAlex title search returned no record for this title (named-pins/resolved.json).
    # It cannot be matched by id; a Lean-formalisation paper would also fail the PINN filter.
]
NAMED_RULE = "pinned"  # or "surname-year-r10" (legacy, reproduces the frozen first-pass outputs)


def named_in_doc(w: dict, y) -> bool:
    if NAMED_RULE == "surname-year-r10":
        return (first_author_surname(w), y) in NAMED_IN_DOC
    doi = (w.get("doi") or "").lower().removeprefix("https://doi.org/")
    ax = arxiv_ids(w)
    for pin in NAMED_PINS:
        if w["id"] in pin["wids"] or (doi and doi in pin["dois"]) or (ax & pin["arxiv"]):
            return True
    return False

API = "https://api.openalex.org"
UA = "qbp-architecture-spike-r12a/1.0"
SELECT = ("id,doi,display_name,publication_year,type,cited_by_count,authorships,"
          "locations,ids,abstract_inverted_index")


def tie_key(seed: str, wid: str) -> str:
    return hashlib.sha256((seed + wid).encode()).hexdigest()


def rank_key(seed: str, w: dict) -> tuple:
    return (-int(w["cited_by_count"]), tie_key(seed, w["id"]))


def abstract_text(w: dict) -> str:
    inv = w.get("abstract_inverted_index") or {}
    pos = {}
    for word, idxs in inv.items():
        for i in idxs:
            pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))


def arxiv_ids(w: dict) -> set[str]:
    out = set()
    for loc in w.get("locations") or []:
        url = (loc.get("landing_page_url") or "") + " " + (loc.get("pdf_url") or "")
        for m in re.finditer(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})", url):
            out.add(m.group(1))
    doi = (w.get("doi") or "").lower()
    m = re.search(r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5})", doi)
    if m:
        out.add(m.group(1))
    return out


def first_author_surname(w: dict) -> str:
    au = w.get("authorships") or []
    if not au:
        return ""
    name = (au[0].get("author") or {}).get("display_name") or ""
    return name.strip().split()[-1].lower() if name.strip() else ""


def admit(w: dict, control_wids: set[str], frust_ids: set[str]) -> tuple[bool, str]:
    """Return (admitted, reason). Pure function of the work record and the exclusion sets."""
    if w["id"] in control_wids:
        return False, "control"
    y = w.get("publication_year")
    if y is None or not (YEARS[0] <= y <= YEARS[1]):
        return False, "year"
    if w.get("type") not in TYPES:
        return False, "type"
    title = w.get("display_name") or ""
    if REVIEW_RE.search(title):
        return False, "review-title"
    ax = arxiv_ids(w)
    if not ax:
        return False, "no-arxiv"
    if not (PINN_RE.search(title) or PINN_RE.search(abstract_text(w))):
        return False, "not-pinn"
    if named_in_doc(w, y):
        return False, "named-in-doc"
    doi = (w.get("doi") or "").lower().removeprefix("https://doi.org/")
    if doi and doi in frust_ids:
        return False, "frust-cited"
    if ax & frust_ids:
        return False, "frust-cited"
    return True, "admitted"


def select_topk_bruteforce(all_works: list[dict], control_wids, frust_ids, seed, k=K):
    seen, adm = set(), []
    for w in all_works:
        if w["id"] in seen:
            continue
        seen.add(w["id"])
        if admit(w, control_wids, frust_ids)[0]:
            adm.append(w)
    adm.sort(key=lambda w: rank_key(seed, w))
    return [w["id"] for w in adm[:k]]


def select_topk_streaming(fetchers: dict, control_wids, frust_ids, seed, k=K, log=None):
    """fetchers: control_wid -> iterator of pages (lists of works, cited_by_count desc)."""
    admitted, decisions, seen = {}, {}, set()
    active = dict(fetchers)
    last_count = {}
    while active:
        for cw in list(active):
            try:
                page = next(active[cw])
            except StopIteration:
                del active[cw]
                continue
            for w in page:
                last_count[cw] = int(w["cited_by_count"])
                if w["id"] in seen:
                    continue
                seen.add(w["id"])
                ok, why = admit(w, control_wids, frust_ids)
                decisions[w["id"]] = why
                if ok:
                    admitted[w["id"]] = w
            if len(admitted) >= k and cw in active and cw in last_count:
                kth = sorted(admitted.values(), key=lambda w: rank_key(seed, w))[k - 1]
                if last_count[cw] < int(kth["cited_by_count"]):
                    del active[cw]
    ranked = sorted(admitted.values(), key=lambda w: rank_key(seed, w))[:k]
    if log is not None:
        log["decisions"] = decisions
    return [w["id"] for w in ranked]


# ---------------------------------------------------------------- P1 validator (pre-reg r11)

# B2 (cartan seq 794): anchored with \Z (not $, which also matches before a trailing newline);
# the DOI suffix must contain a digit and be <= 100 characters, so hyphenated prose such as
# "10.1000/PINNs-fail-at-high-convection" is refused. Real DOI suffixes carry digits.
DOI_RE = re.compile(r"10\.\d{4,9}/(?=[^\s\"<>]*\d)[^\s\"<>]{1,100}\Z")
ARXIV_RE = re.compile(r"\d{4}\.\d{4,5}(v\d+)?\Z")


def _id_ok(s) -> bool:
    return isinstance(s, str) and bool(DOI_RE.fullmatch(s) or ARXIV_RE.fullmatch(s))


def _no_dup_keys(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate key(s) in sub-agent JSON: {sorted({k for k in keys if keys.count(k) > 1})}")
    return dict(pairs)


def load_frust_json(text: str):
    """Parse the sub-agent's output, refusing duplicate keys (json.loads would silently keep the
    last one, hiding an earlier entry that held free text)."""
    return json.loads(text, object_pairs_hook=_no_dup_keys)
FRUST_KEYS = {"frust:001", "frust:002", "frust:003", "frust:004"}


def validate_frust(obj) -> list[str]:
    """Strict schema: {"entries": {frust:001..004: [DOI | arXiv id, ...]}} and nothing else.
    Returns a list of violations; any violation VOIDS the sub-agent run (pre-reg r11 P1)."""
    v = []
    if not isinstance(obj, dict) or set(obj) != {"entries"}:
        return ["top level must be an object with exactly one key, 'entries'"]
    ent = obj["entries"]
    if not isinstance(ent, dict) or set(ent) != FRUST_KEYS:
        return [f"'entries' must have exactly the keys {sorted(FRUST_KEYS)}"]
    for k, ids in ent.items():
        if not isinstance(ids, list):
            v.append(f"{k}: not a list")
            continue
        for s in ids:
            if not _id_ok(s):
                v.append(f"{k}: not a bare DOI or arXiv id: {s!r}"[:120])
    return v


def validate_cmd(src: Path, dst: Path) -> int:
    try:
        obj = load_frust_json(src.read_text())
    except ValueError as e:
        print(f"VOID: frust sub-agent output fails the P1 schema:\n  {e}")
        return 1
    v = validate_frust(obj)
    if v:
        print("VOID: frust sub-agent output fails the P1 schema:", *v, sep="\n  ")
        return 1
    ids = sorted({re.sub(r"v\d+$", "", s).lower() for l in obj["entries"].values() for s in l})
    dst.write_text(json.dumps({"source_sha256": hashlib.sha256(src.read_bytes()).hexdigest(), "ids": ids}, indent=1) + "\n")
    print(f"VALID: {len(ids)} ids")
    return 0


# ---------------------------------------------------------------- network (run mode)

def get(url: str, raw_dir: Path, n: list) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
            break
        except Exception:  # noqa: BLE001 - retried, then re-raised
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    n[0] += 1
    (raw_dir / f"{n[0]:05d}.json").write_bytes(body)
    with open(raw_dir / "index.jsonl", "a") as f:
        f.write(json.dumps({"n": n[0], "url": url, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "sha256": hashlib.sha256(body).hexdigest()}) + "\n")
    time.sleep(0.15)
    return json.loads(body)


def resolve_control(raw_dir: Path, n: list, log: list) -> dict:
    out = {}
    for num, kind, ident in CONTROL_PINS:
        doi = ident if kind == "doi" else f"10.48550/arXiv.{ident}"
        url = f"{API}/works/doi:{urllib.parse.quote(doi)}?select=id,doi,display_name,publication_year"
        w = get(url, raw_dir, n)
        out[num] = w["id"]
        log.append({"control": num, "pin": f"{kind}:{ident}", "wid": w["id"],
                    "title": w.get("display_name"), "year": w.get("publication_year")})
    return out


def page_iter(cwid: str, raw_dir: Path, n: list):
    short = cwid.rsplit("/", 1)[-1]
    cursor = "*"
    while cursor:
        q = urllib.parse.urlencode({
            "filter": f"cites:{short},publication_year:{YEARS[0]}-{YEARS[1]},type:article|preprint",
            "sort": "cited_by_count:desc", "per-page": "200", "cursor": cursor, "select": SELECT})
        d = get(f"{API}/works?{q}", raw_dir, n)
        res = d.get("results") or []
        if not res:
            return
        yield res
        cursor = (d.get("meta") or {}).get("next_cursor")


def run(seed: str, frust_path: Path, out: Path) -> int:
    assert re.fullmatch(r"[0-9a-f]{16}", seed), "seed must be 16 hex chars"
    if out.exists():
        print(f"refusing: {out} exists", file=sys.stderr)
        return 2
    raw = out / "raw"
    raw.mkdir(parents=True)
    frust_ids = {s.lower() for s in json.loads(frust_path.read_text())["ids"]}
    n, ctl_log = [0], []
    ctl = resolve_control(raw, n, ctl_log)
    control_wids = set(ctl.values())
    fetchers = {w: page_iter(w, raw, n) for w in sorted(control_wids)}  # deterministic order
    log = {}
    top = select_topk_streaming(fetchers, control_wids, frust_ids, seed, K, log)
    # Re-read every fetched work from the raw responses, so the output rests on raw files.
    works = {}
    for p in sorted(raw.glob("[0-9]*.json")):
        for w in json.loads(p.read_text()).get("results") or []:
            works[w["id"]] = w
    def row(r, wid):
        w = works[wid]
        return {"rank": r, "wid": wid, "doi": w.get("doi"), "arxiv": sorted(arxiv_ids(w)),
                "title": w.get("display_name"), "year": w.get("publication_year"),
                "cited_by_count": w["cited_by_count"], "tie_key": tie_key(seed, wid)}
    result = {
        "rule": "pre-reg r10 sec. 2.3 items 1-5", "seed": seed, "k": K,
        "frust_ids_file": str(frust_path), "frust_ids_sha256": hashlib.sha256(frust_path.read_bytes()).hexdigest(),
        "control_resolution": ctl_log, "api_calls": n[0],
        "vocabulary": [row(i + 1, w) for i, w in enumerate(top[:10])],
        "reserve": [row(i + 11, w) for i, w in enumerate(top[10:20])],
        "decision_counts": {r: list(log["decisions"].values()).count(r) for r in set(log["decisions"].values())},
    }
    (out / "draw_result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    (out / "decisions.json").write_text(json.dumps(log["decisions"], indent=0, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in ("api_calls", "decision_counts")}))
    return 0 if len(top) == K else 3


# ---------------------------------------------------------------- replay (amendment 1)
#
# Re-runs the decision step over the COMMITTED raw responses, in the page order the original
# run fetched them (recovered from raw/index.jsonl), with no network by default. "Recorded
# pages ran out while OpenAlex still had more" is recorded as a short list, never treated as
# the end of the list (amendment 1 sec. 3.3). The frozen `run()` path above is unchanged.


def replay_iter(cw: str, recorded: list, n: list, shorts: dict, fetch_more=None):
    """Yield a control's recorded pages; on running out with a live cursor, record a short
    list (or, with fetch_more, continue from that cursor as post-freeze calls)."""
    last = None
    for d in recorded:
        n[0] += 1
        res = d.get("results") or []
        if not res:
            return
        yield res
        last = d
    cursor = ((last or {}).get("meta") or {}).get("next_cursor")
    if not cursor:
        return
    shorts[cw] = {"cursor": cursor, "last_recorded_count": int(last["results"][-1]["cited_by_count"])}
    if fetch_more is not None:
        yield from fetch_more(cw, cursor)


def final_rank(admitted_ids, works, post_freeze: set, seed: str, k=K) -> list:
    """Two-snapshot rule (amendment 1 sec. 3.3): frozen-snapshot papers ranked first; a paper
    first seen on a post-freeze page only fills slots after the last frozen paper."""
    frozen = sorted((works[w] for w in admitted_ids if w not in post_freeze), key=lambda w: rank_key(seed, w))
    post = sorted((works[w] for w in admitted_ids if w in post_freeze), key=lambda w: rank_key(seed, w))
    return [w["id"] for w in (frozen + post)[:k]]


def certified_prefix(top: list, works, shorts: dict, k=K) -> int:
    """Leading frozen ranks no unseen paper can outrank: count strictly above the highest
    last-recorded count among short lists. No short list -> every rank is certified."""
    if not shorts:
        return min(k, len(top))
    L = max(s["last_recorded_count"] for s in shorts.values())
    c = 0
    for wid in top:
        if int(works[wid]["cited_by_count"]) > L:
            c += 1
        else:
            break
    return c


def load_recorded(raw: Path):
    idx = [json.loads(l) for l in (raw / "index.jsonl").read_text().splitlines() if l.strip()]
    def body(e):
        b = (raw / f"{e['n']:05d}.json").read_bytes()
        assert hashlib.sha256(b).hexdigest() == e["sha256"], f"raw {e['n']:05d}.json sha256 differs from index"
        return json.loads(b)
    ctl_log = []
    for (num, kind, ident), e in zip(CONTROL_PINS, idx[:len(CONTROL_PINS)]):
        doi = ident if kind == "doi" else f"10.48550/arXiv.{ident}"
        assert urllib.parse.quote(doi) in e["url"], f"index entry {e['n']} is not control {num}"
        w = body(e)
        ctl_log.append({"control": num, "pin": f"{kind}:{ident}", "wid": w["id"],
                        "title": w.get("display_name"), "year": w.get("publication_year")})
    pages, order = {}, []
    for e in idx[len(CONTROL_PINS):]:
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(e["url"]).query)
        cw = API.replace("api.", "") + "/" + re.match(r"cites:(W\d+),", q["filter"][0]).group(1)
        if cw not in pages:
            pages[cw] = []
            order.append(cw)
        pages[cw].append(body(e))
    return ctl_log, order, pages


def amendment_review_re(path: Path) -> str:
    text = path.read_text()
    m = re.search(r"`REVIEW_RE` becomes:\s*```\s*\n(.+?)\n```", text, re.S)
    assert m, "amendment has no fenced REVIEW_RE pattern"
    return m.group(1).strip()


def replay(seed: str, frust_path: Path, raw_src: Path, out: Path, amendment: Path | None = None,
           allow_fetch: bool = False, named_rule: str = "pinned", expect: dict | None = None) -> int:
    global REVIEW_RE, NAMED_RULE
    assert re.fullmatch(r"[0-9a-f]{16}", seed), "seed must be 16 hex chars"
    assert named_rule in ("pinned", "surname-year-r10"), named_rule
    if out.exists():
        print(f"refusing: {out} exists", file=sys.stderr)
        return 2
    # Pin checks (cartan's minor): refuse if an input is not the one the record names.
    actual = {"amendment": hashlib.sha256(amendment.read_bytes()).hexdigest() if amendment else None,
              "raw-index": hashlib.sha256((raw_src / "index.jsonl").read_bytes()).hexdigest(),
              "frust": hashlib.sha256(frust_path.read_bytes()).hexdigest()}
    for k, want in (expect or {}).items():
        if want and actual[k] != want:
            print(f"refusing: --expect-{k} {want} != actual {actual[k]}", file=sys.stderr)
            return 5
    NAMED_RULE = named_rule
    amend = None
    if amendment is not None:
        pat = amendment_review_re(amendment)
        REVIEW_RE = re.compile(pat)
        amend = {"file": str(amendment), "sha256": hashlib.sha256(amendment.read_bytes()).hexdigest(),
                 "review_re": pat}
    frust_ids = {s.lower() for s in json.loads(frust_path.read_text())["ids"]}
    ctl_log, order, pages = load_recorded(raw_src)
    control_wids = {c["wid"] for c in ctl_log}
    assert set(order) == control_wids, "every control list must have >= 1 recorded call"
    n, shorts, post_freeze, n2 = [len(ctl_log)], {}, {}, [0]
    raw_a1 = out / "raw-a1"
    def fetch_more(cw, cursor):
        raw_a1.mkdir(parents=True, exist_ok=True)
        short = cw.rsplit("/", 1)[-1]
        while cursor:
            q = urllib.parse.urlencode({
                "filter": f"cites:{short},publication_year:{YEARS[0]}-{YEARS[1]},type:article|preprint",
                "sort": "cited_by_count:desc", "per-page": "200", "cursor": cursor, "select": SELECT})
            d = get(f"{API}/works?{q}", raw_a1, n2)
            res = d.get("results") or []
            if not res:
                return
            utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            for w in res:
                post_freeze.setdefault(w["id"], utc)
            yield res
            cursor = (d.get("meta") or {}).get("next_cursor")
    fetchers = {cw: replay_iter(cw, pages[cw], n, shorts, fetch_more if allow_fetch else None) for cw in order}
    log = {}
    streamed = select_topk_streaming(fetchers, control_wids, frust_ids, seed, K, log)
    if shorts and not allow_fetch:
        out.mkdir(parents=True)
        (out / "SHORT.json").write_text(json.dumps(shorts, indent=1) + "\n")
        print(json.dumps({"short_lists": shorts}))
        print("SHORT: recorded pages run out for the lists above; re-run with --allow-fetch (amendment 1 sec. 3.3)")
        return 4
    works = {}
    for lst in pages.values():
        for d in lst:
            for w in d.get("results") or []:
                works.setdefault(w["id"], w)
    if raw_a1.exists():
        for p in sorted(raw_a1.glob("[0-9]*.json")):
            for w in json.loads(p.read_text()).get("results") or []:
                works.setdefault(w["id"], w)
    frozen_ids = {w for lst in pages.values() for d in lst for w in (x["id"] for x in d.get("results") or [])}
    pf = {w: t for w, t in post_freeze.items() if w not in frozen_ids}
    admitted = [w for w, why in log["decisions"].items() if why == "admitted"]
    top = final_rank(admitted, works, set(pf), seed, K)
    if not pf:
        assert top == streamed, "with no post-freeze papers the two-snapshot rank must equal the streaming rank"
    def row(r, wid):
        w = works[wid]
        d = {"rank": r, "wid": wid, "doi": w.get("doi"), "arxiv": sorted(arxiv_ids(w)),
             "title": w.get("display_name"), "year": w.get("publication_year"),
             "cited_by_count": w["cited_by_count"], "tie_key": tie_key(seed, wid)}
        if amend is not None:
            d["snapshot"] = f"post-freeze {pf[wid]}" if wid in pf else "frozen"
        return d
    result = {
        "rule": "pre-reg r10 sec. 2.3 items 1-5" + (" + amendment 1" if amend else ""),
        "seed": seed, "k": K,
        "frust_ids_file": str(frust_path), "frust_ids_sha256": hashlib.sha256(frust_path.read_bytes()).hexdigest(),
        "control_resolution": ctl_log, "api_calls": n[0],
        "vocabulary": [row(i + 1, w) for i, w in enumerate(top[:10])],
        "reserve": [row(i + 11, w) for i, w in enumerate(top[10:20])],
        "decision_counts": {r: list(log["decisions"].values()).count(r) for r in set(log["decisions"].values())},
    }
    if named_rule != "surname-year-r10":  # new key only off the legacy path: frozen outputs stay byte-identical
        result["named_rule"] = {"rule": named_rule, "pins": [p["doc"] for p in NAMED_PINS],
                                "checked_inputs": actual}
    if amend is not None:
        result["decision_counts"] = dict(sorted(result["decision_counts"].items()))
        result.update({"amendment": amend, "replayed_from_index_sha256":
                       hashlib.sha256((raw_src / "index.jsonl").read_bytes()).hexdigest(),
                       "short_lists": shorts, "post_freeze_calls": n2[0],
                       "certified_prefix": certified_prefix(top, works, shorts, K)})
    out.mkdir(parents=True, exist_ok=True)
    (out / "draw_result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    (out / "decisions.json").write_text(json.dumps(log["decisions"], indent=0, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in ("api_calls", "decision_counts")}))
    return 0 if len(top) == K else 3


# ---------------------------------------------------------------- known-answer test

def _w(i, cites, year=2022, typ="article", title="A physics-informed method", arxiv=True,
       surname="Zed", doi=None):
    return {"id": f"https://openalex.org/W{i}", "doi": doi, "display_name": title,
            "publication_year": year, "type": typ, "cited_by_count": cites,
            "authorships": [{"author": {"display_name": f"Ann {surname}"}}],
            "locations": [{"landing_page_url": f"https://arxiv.org/abs/2101.{i:05d}"}] if arxiv else [],
            "abstract_inverted_index": None}


def _replay_checks(seed: str) -> dict:
    """Amendment 1 replay: same result as the reference under the unchanged filter; a short
    list is detected, never treated as exhausted; the two-snapshot rule holds."""
    global REVIEW_RE
    ctl = {"https://openalex.org/W1", "https://openalex.org/W2"}
    A = "https://openalex.org/W1"
    B = "https://openalex.org/W2"
    a1 = [_w(100, 100, title="PINNs: where we are and what’s next"), _w(101, 90), _w(102, 80)]
    a2 = [_w(103, 70), _w(104, 60), _w(105, 50)]
    a3 = [_w(106, 40)]
    b1 = [_w(200, 95), _w(201, 10), _w(202, 5)]
    rec = {A: [{"results": a1, "meta": {"next_cursor": "c2"}}], B: [{"results": b1, "meta": {"next_cursor": None}}]}
    rest = {A: [a2, a3]}
    def more(cw, cursor):
        yield from rest.get(cw, [])
    def go(fetch, k=2):
        shorts, n = {}, [0]
        f = {cw: replay_iter(cw, rec[cw], n, shorts, more if fetch else None) for cw in (A, B)}
        return select_topk_streaming(f, ctl, set(), seed, k), shorts
    frozen = REVIEW_RE
    try:
        r_same, s_same = go(False)
        ref_same = select_topk_bruteforce(a1 + a2 + a3 + b1, ctl, set(), seed, 2)
        REVIEW_RE = re.compile(r"(?i)survey|review|tutorial|perspective|where we are|what.s next|overview|state.of.the.art")
        _, s_amend = go(False)
        r_fetch, _ = go(True)
        ref_amend = select_topk_bruteforce(a1 + a2 + a3 + b1, ctl, set(), seed, 2)
    finally:
        REVIEW_RE = frozen
    works = {w["id"]: w for w in a1 + a2 + a3 + b1 + [_w(999, 999)]}
    two = final_rank(["https://openalex.org/W101", "https://openalex.org/W999"], works,
                     {"https://openalex.org/W999"}, seed, 2)
    return {
        "R1 replay, unchanged filter == reference, no short list": r_same == ref_same and not s_same,
        "R2 amended filter: short list detected, not treated as exhausted": A in s_amend and B not in s_amend,
        "R3 amended filter with top-up == reference": r_fetch == ref_amend == ["https://openalex.org/W200",
                                                                            "https://openalex.org/W101"],
        "R4 two-snapshot: a post-freeze paper ranks after every frozen one": two == [
            "https://openalex.org/W101", "https://openalex.org/W999"],
        "R5 certified prefix counts only ranks above the short list's last count":
            certified_prefix(["https://openalex.org/W200", "https://openalex.org/W101", "https://openalex.org/W102"],
                             works, {A: {"last_recorded_count": 80}}, 3) == 2,
    }


def _named_and_p1_checks() -> dict:
    """B1 (named-in-doc by identifier, both directions) and B2 (P1 validator) checks."""
    global NAMED_PINS, NAMED_RULE
    ctl, frust = set(), set()
    pinned_wid = _w(17, 120, surname="Desai", year=2021)
    same_name = _w(24, 95, surname="Desai", year=2021)            # same surname+year, NOT named
    arxiv_only = {**_w(25, 90), "id": "https://openalex.org/W9025"}  # another version: new W-id, same arXiv id
    saved = (NAMED_PINS, NAMED_RULE)
    try:
        NAMED_PINS = [{"doc": "test: W17", "wids": {"https://openalex.org/W17"}, "dois": set(), "arxiv": set()},
                      {"doc": "test: arXiv 2101.00025", "wids": {"https://openalex.org/W25"}, "dois": set(),
                       "arxiv": {"2101.00025"}}]
        NAMED_RULE = "pinned"
        c = {
            "B1 named paper excluded by its W-id pin": admit(pinned_wid, ctl, frust) == (False, "named-in-doc"),
            "B1 same surname+year, not named, is ADMITTED": admit(same_name, ctl, frust) == (True, "admitted"),
            "B1 named paper excluded by arXiv pin under a different W-id": admit(arxiv_only, ctl, frust) == (False, "named-in-doc"),
        }
        NAMED_RULE = "surname-year-r10"
        c["B1 legacy rule still reproduces r10 (same surname+year excluded)"] = admit(same_name, ctl, frust) == (False, "named-in-doc")
    finally:
        NAMED_PINS, NAMED_RULE = saved
    blank = {k: [] for k in FRUST_KEYS}
    c["B2 P1 voids a prose-shaped DOI"] = validate_frust({"entries": {**blank, "frust:001": ["10.1000/PINNs-fail-at-high-convection"]}}) != []
    c["B2 P1 voids an id with a trailing newline"] = validate_frust({"entries": {**blank, "frust:001": ["2109.01050\n"]}}) != []
    dup = '{"entries": {"frust:001": ["PINNs fail at high convection"], "frust:001": [], "frust:002": [], "frust:003": [], "frust:004": []}}'
    try:
        load_frust_json(dup)
        c["B2 P1 voids duplicate keys"] = False
    except ValueError:
        c["B2 P1 voids duplicate keys"] = True
    c["B2 P1 still accepts real ids"] = validate_frust({"entries": {**blank, "frust:004": ["1703.00810", "10.1103/physreve.104.034312"]}}) == []
    return c


def selftest() -> int:
    seed = "0123456789abcdef"
    ctl = {"https://openalex.org/W1", "https://openalex.org/W2"}
    frust = {"2101.00077"}
    a = [_w(1, 9999), _w(10, 500), _w(11, 400, typ="review"), _w(12, 300, title="A survey of PINNs"),
         _w(13, 300), _w(14, 300), _w(15, 200, arxiv=False), _w(16, 150, title="Graph nets"),
         _w(17, 120, surname="Desai", year=2021), _w(77, 110), _w(18, 100), _w(19, 90)]
    b = [_w(2, 8000), _w(13, 300), _w(20, 300), _w(21, 80), _w(22, 70), _w(23, 60)]
    b += [_w(30 + i, 50 - i) for i in range(20)]
    alln = a + b
    k = 6
    expect = select_topk_bruteforce(alln, ctl, frust, seed, k)
    def pages(lst, size=3):
        lst = sorted(lst, key=lambda w: -w["cited_by_count"])
        return iter([lst[i:i + size] for i in range(0, len(lst), size)])
    global NAMED_PINS
    saved_pins = NAMED_PINS
    NAMED_PINS = [{"doc": "test: W17", "wids": {"https://openalex.org/W17"}, "dois": set(), "arxiv": set()}]
    try:
        expect = select_topk_bruteforce(alln, ctl, frust, seed, k)
        got = select_topk_streaming({"https://openalex.org/W1": pages(a), "https://openalex.org/W2": pages(b)},
                                    ctl, frust, seed, k)
    finally:
        NAMED_PINS = saved_pins
    checks = {
        "streaming == bruteforce": got == expect,
        "control excluded": not ({"https://openalex.org/W1", "https://openalex.org/W2"} & set(got)),
        "review type excluded": "https://openalex.org/W11" not in got,
        "survey title excluded": "https://openalex.org/W12" not in got,
        "no-arxiv excluded": "https://openalex.org/W15" not in got,
        "non-PINN excluded": "https://openalex.org/W16" not in got,
        "named-in-doc excluded": "https://openalex.org/W17" not in got,
        "frust-cited excluded": "https://openalex.org/W77" not in got,
        "dedup across lists": got.count("https://openalex.org/W13") <= 1,
        # independent hash, so a mutated tie_key cannot pass this check trivially
        "tie at 300 broken by sha256(seed+W-id)": [w for w in got if w in {"https://openalex.org/W13",
                                                                         "https://openalex.org/W14", "https://openalex.org/W20"}]
            == sorted(["https://openalex.org/W13", "https://openalex.org/W14", "https://openalex.org/W20"],
                      key=lambda x: hashlib.sha256((seed + x).encode()).hexdigest()),
        "P1 accepts ids only": validate_frust({"entries": {k: ["10.1016/j.jcp.2018.10.045", "2109.01050v2"]
                                                            for k in FRUST_KEYS}}) == [],
        "P1 voids free text": validate_frust({"entries": {**{k: [] for k in FRUST_KEYS},
                                                          "frust:001": ["PINNs fail at high convection"]}}) != [],
        "P1 voids extra keys": validate_frust({"entries": {k: [] for k in FRUST_KEYS}, "note": "x"}) != [],
        "expected first is W10": got[:1] == ["https://openalex.org/W10"],
    }
    checks.update(_replay_checks(seed))
    checks.update(_named_and_p1_checks())
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    return 0 if all(checks.values()) else 1


def mutants() -> int:
    """Each mutant must make selftest() FAIL (KILLED). A mutant that still passes SURVIVED."""
    global tie_key, admit, validate_frust, replay_iter, final_rank, named_in_doc, _id_ok, load_frust_json
    orig = (tie_key, admit, validate_frust, replay_iter, final_rank, named_in_doc, _id_ok, load_frust_json)
    def pins_ignore_arxiv(w, y):
        doi = (w.get("doi") or "").lower().removeprefix("https://doi.org/")
        return any(w["id"] in p["wids"] or (doi and doi in p["dois"]) for p in NAMED_PINS)
    def legacy_in_pinned(w, y):
        return (first_author_surname(w), y) in NAMED_IN_DOC
    def no_digit_rule(x):
        return isinstance(x, str) and bool(re.fullmatch(r"10\.\d{4,9}/[^\s\"<>]{1,100}\Z", x) or ARXIV_RE.fullmatch(x))
    def dollar_anchor(x):
        return isinstance(x, str) and bool(re.match(r"^10\.\d{4,9}/(?=[^\s\"<>]*\d)[^\s\"<>]+$", x)
                                           or re.match(r"^\d{4}\.\d{4,5}(v\d+)?$", x))
    def short_as_end(cw, recorded, n, shorts, fetch_more=None):
        for d in recorded:
            n[0] += 1
            if not d.get("results"):
                return
            yield d["results"]
    def one_snapshot(ids, works, post, seed, k=K):
        return [w["id"] for w in sorted((works[i] for i in ids), key=lambda w: rank_key(seed, w))[:k]]
    def no_type(w, c, f):
        return orig[1]({**w, "type": "article"}, c, f)
    def no_control(w, c, f):
        return orig[1](w, set(), f)
    muts = {
        "M1 tie-break off (constant)": ("tie_key", lambda s, w: "0"),
        "M2 review type not excluded": ("admit", no_type),
        "M3 control not excluded": ("admit", no_control),
        "M4 P1 validator accepts anything": ("validate_frust", lambda o: []),
        "M5 replay treats a short list as exhausted": ("replay_iter", short_as_end),
        "M6 two-snapshot rule off": ("final_rank", one_snapshot),
        "M7 named pins ignore arXiv ids": ("named_in_doc", pins_ignore_arxiv),
        "M8 legacy surname+year rule used in pinned mode": ("named_in_doc", legacy_in_pinned),
        "M9 DOI suffix digit requirement off": ("_id_ok", no_digit_rule),
        "M10 $ anchor (matches before a trailing newline)": ("_id_ok", dollar_anchor),
        "M11 duplicate-key check off": ("load_frust_json", lambda t: json.loads(t)),
    }
    results = {}
    for name, (attr, fn) in muts.items():
        globals()[attr] = fn
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = selftest()
        tie_key, admit, validate_frust, replay_iter, final_rank, named_in_doc, _id_ok, load_frust_json = orig
        killed_by = [l[6:] for l in buf.getvalue().splitlines() if l.startswith("FAIL")]
        results[name] = ("KILLED by: " + "; ".join(killed_by)) if rc else "SURVIVED"
        print(f"{name}: {results[name]}")
    return 0 if all(r.startswith("KILLED") for r in results.values()) else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["mutants"]:
        sys.exit(mutants())
    if sys.argv[1:2] == ["validate"] and len(sys.argv) == 4:
        sys.exit(validate_cmd(Path(sys.argv[2]), Path(sys.argv[3])))
    if sys.argv[1:2] == ["run"] and len(sys.argv) == 5:
        sys.exit(run(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])))
    if sys.argv[1:2] == ["replay"]:
        a, opts, fetch = [], {}, False
        it = iter(sys.argv[2:])
        for x in it:
            if x == "--allow-fetch":
                fetch = True
            elif x in ("--named-rule", "--expect-amendment", "--expect-raw-index", "--expect-frust"):
                opts[x] = next(it)
            else:
                a.append(x)
        if len(a) in (4, 5):
            sys.exit(replay(a[0], Path(a[1]), Path(a[2]), Path(a[3]), Path(a[4]) if len(a) == 5 else None, fetch,
                            opts.get("--named-rule", "pinned"),
                            {"amendment": opts.get("--expect-amendment"), "raw-index": opts.get("--expect-raw-index"),
                             "frust": opts.get("--expect-frust")}))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
