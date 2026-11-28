#!/usr/bin/env python3
"""Round 1.1 L2 plan builder (inter#224; amendment 6 H3/H4). Pure code, no model call.

Input: the committed routed state (items.routed.json, with items.json beside it). Output: an L2 plan
directory with
  ab_assignment.json    [{paper, n, A_source, B_source}] for all scoped items; sources "verifier" | "L1"
  sessions.json         {session id: [[session_n, paper, n], ...]}
  passage_rules.json    one record per L2 item: which passage rules fired, windows, excerpt size
  items.plan.json       per L2 item: ids, session, both positions with sources, passage rules
  no_passage.json       (--matching plus only) scoped items no passage rule matched: not sent to L2,
                        routed to L3 as a "no-passage" impasse
  session_<k>.items.txt the item blocks both L2 raters read (no rater family is named in them)
  manifest.json         sha256 of every file above, input shas, counts; its own sha is SHA-PLAN

Scope (H3): exactly the items routed "pending" at "L2" in the with-W1820708574 results. Asserted equal
to the L1 splits recomputed from items.json (l1 graded and l1 grade != verifier grade), and to the
without-W1820708574 results plus W1820708574's items; the count must be 43.

Positions (H4): verifier = the grade + reason on that claim's line in the verifier output
(<verifier-dir-v2>/<paper>.out; verifier/W1820708574.out for the kept batch-1 run), read through the
frozen verifier L0 check. L1 = the grade + reason from the L1 answer at contextus-spike caf58d2
(s5_r1.1_l1/<paper>.answer_RAW.txt, via git show), parsed by the pinned checker_v1.py parser raw;
only if the raw text is refused is it H7-normalised (l2_ingest.h7_normalise) and parsed again. Both
grades are cross-checked against items.json. A = verifier iff sha256("251117|<paper>|<n>")[0] is even.

Passage, offsets into the whole grader input file (s5_grader_inputs_A2/<paper>.grader_input.txt).
Two matching modes (--matching):
  base (the amendment 6 text as first written):
    (q) every "..." fragment (ASCII double quotes, paired left to right) of >= 20 characters in either
        reason, at every verbatim occurrence anywhere in the file, +-600 characters;
    (l) the claim's "locator" string, at every occurrence before the last "## Claims" line, +-600;
    (c) the claim's own JSON line, always;
    fallback: when neither (q) nor (l) matched, the whole text before the "## Claims" line.
  plus (M+, cartan's gate-8 terms, seq 463):
    (q+) quotes are extracted after mapping curly double quotes to '"'; each fragment is split on
         "..." and "…", and sub-fragments of >= 20 characters (after normalisation) are kept. Both
         the text and each sub-fragment are normalised before matching: whitespace runs collapse to
         one space, curly/straight quotes and apostrophes are equal, and the LaTeX tokens $, \\( \\)
         \\[ \\] and the braces { } are removed. A match maps back to original offsets, so the window
         cuts the original bytes.
    (l+) the locator, plus its parts split on , ; / and the word "and", plus range labels: "(a)-(b)"
         expands to every label (P+a) .. (P+b) when both ends are P + an integer with the same P
         (span <= MAX_RANGE), otherwise to its two endpoints. Each part of >= 3 characters matches
         at word boundaries (an alphanumeric end of the part may not touch an alphanumeric in the
         text: "Remark 1" does not match "Remark 11"), before "## Claims", +-600 characters.
    Under plus, (q+) and (l+) match only in the paper text (before the last "## Claims" line) and
    every window is clipped to it, so no excerpt carries claim lines. There is no (c) window: the
    block shows the claim once, after its header, as the input JSON minus its "n" key (claim_display).
    No fallback: an item with no (q+) and no (l+) match is a no-passage item.
  Windows are clipped to the file, overlapping or touching windows merge, segments are kept in
  document order and joined by a "[…]" line.

Sessions, sorted paper order, papers never interleaved, items numbered 1..m in sorted (paper, n):
  base: first-fit (PACKING) into sessions of <= 12 items; a paper with more than 12 items splits into
        its first ceil(k/2) and last floor(k/2) by sorted n, each its own session.
  plus: the same, plus a measured hard limit of MAX_SESSION_BYTES per session items file. A paper
        (or half) whose own blocks exceed it is split into consecutive parts by sorted n, each its
        own session. A single item block over the limit is an error.
  Sizes are asserted against EXPECTED_SIZES[matching] (measured on the real inputs, 2026-11-28).

CLI: l2_build.py --out PLAN_DIR [--matching base|plus] [--routed R] [--items I] [--verifier-dir-v2 V2]
                 [--verifier-b1-file B1] [--grader-inputs-dir G]
"""
import argparse
import bisect
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import l0_checks  # noqa: E402
import l1_ingest  # noqa: E402
import l2_ingest  # noqa: E402

RUN1 = HERE.parent
DEFAULT_ROUTED = RUN1 / "s5_r1.1_run" / "routed" / "items.routed.json"
DEFAULT_ITEMS = RUN1 / "s5_r1.1_run" / "routed" / "items.json"
DEFAULT_V2 = RUN1 / "s5_r1.1_run" / "verifier_v2"
DEFAULT_B1 = RUN1 / "s5_r1.1_run" / "verifier" / f"{l1_ingest.B1_KEPT_PAPER}.out"
DEFAULT_GRADER_INPUTS = l1_ingest.DEFAULT_GRADER_INPUTS
L1_COMMIT = "caf58d2"
L1_PATH = "spikes/run1/s5_r1.1_l1/{paper}.answer_RAW.txt"

AB_SEED = "251117"
EXPECTED_COUNT = 43
MAX_SESSION_ITEMS = 12
MAX_SESSION_BYTES = 30_000
PACKING = "first-fit"          # amendment 6 H4 wording; "next-fit" is the sequential alternative
EXPECTED_SIZES = {"base": (12, 7, 6, 12, 6), "plus": (12, 7, 6, 12, 4)}   # measured, real inputs
WINDOW = 600
MIN_QUOTE = 20
MIN_PART = 3
MAX_RANGE = 100
GAP_LINE = "[…]"
CLAIMS_HEAD = "## Claims"
B1 = l1_ingest.B1_KEPT_PAPER
RUBRIC_BYTES = l1_ingest.PINNED_RUBRIC_FILE.stat().st_size
MATCHING = ("base", "plus")


class L2BuildError(Exception):
    pass


class ScopeMismatch(L2BuildError):
    pass


class PositionError(L2BuildError):
    pass


class PackingMismatch(L2BuildError):
    pass


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


# ---------------- scope ----------------

def pending_l2(routed):
    return {tuple(r["id"]) for r in routed["results"] if r["status"] == "pending" and r["at"] == "L2"}


def scope(routed_path, items_path):
    routed = json.loads(Path(routed_path).read_text(encoding="utf-8"))
    items = json.loads(Path(items_path).read_text(encoding="utf-8"))
    want = pending_l2(routed["with_" + B1])
    without = pending_l2(routed["without_" + B1])
    if without != {i for i in want if i[0] != B1}:
        raise ScopeMismatch("without-W1820708574 pending-L2 set != with-set minus W1820708574")
    splits = {tuple(i["id"]): i for i in items
              if i["l1"] is not None and i["l1"]["grade"] != i["verifier"]["grade"]}
    if set(splits) != want:
        raise ScopeMismatch(f"routed pending-L2 set != L1 splits in items.json: "
                            f"missing {sorted(set(splits) - want)}, extra {sorted(want - set(splits))}")
    if len(want) != EXPECTED_COUNT:
        raise ScopeMismatch(f"pending-L2 count {len(want)} != {EXPECTED_COUNT}")
    return sorted(want), splits


# ---------------- grader input ----------------

def read_grader_input(gdir, paper):
    p = Path(gdir) / f"{paper}.grader_input.txt"
    text = p.read_text(encoding="utf-8")
    heads = [m.start() for m in re.finditer(r"(?m)^## Claims$", text)]
    if not heads:
        raise PositionError(f"{paper}: grader input has no '## Claims' line")
    claims_at = heads[-1]
    claims = {}
    pos = claims_at
    for ln in text[claims_at:].splitlines(keepends=True):
        body = ln.rstrip("\r\n")
        if body.strip() and body != CLAIMS_HEAD:
            o = json.loads(body)
            claims[o["n"]] = {"obj": o, "line": body, "span": (pos, pos + len(body))}
        pos += len(ln)
    return {"text": text, "claims_at": claims_at, "claims": claims, "sha256": sha256_bytes(p.read_bytes())}


# ---------------- positions ----------------

def verifier_out_path(paper, v2_dir, b1_file):
    return Path(b1_file) if paper == B1 else Path(v2_dir) / f"{paper}.out"


def verifier_positions(paper, ns, v2_dir, b1_file):
    out = verifier_out_path(paper, v2_dir, b1_file)
    meta = json.loads(out.with_suffix(".meta.json").read_text(encoding="utf-8"))
    rid = l1_ingest.PINNED_RUBRIC_FILE.read_text(encoding="utf-8").splitlines()[0]
    r = l0_checks.check_verifier_output(out.read_text(encoding="utf-8"), set(ns), meta.get("rubric_sha"),
                                        l1_ingest.PINNED_RUBRIC_SHA, rid)
    if r["status"] != "ok":
        raise PositionError(f"{paper}: verifier output L0 {r['status']}: {r['errors'] + r['void_reasons']}")
    return {g["n"]: (g["grade"], g["reason"]) for g in r["grades"]}, sha256_bytes(out.read_bytes())


def l1_raw(paper, repo=HERE):
    return subprocess.run(["git", "-C", str(repo), "show", f"{L1_COMMIT}:{L1_PATH.format(paper=paper)}"],
                          check=True, capture_output=True).stdout


def l1_positions(paper, ns, parse, raw_bytes=None):
    """({n: (grade, reason)}, mode "raw" | "h7", sha256 of the committed bytes)."""
    b = l1_raw(paper) if raw_bytes is None else raw_bytes
    text = b.decode("utf-8")
    try:
        grades, _ = l2_ingest.parse_checker_text(text, ns, parse)
        mode = "raw"
    except SystemExit:
        t2, _ = l2_ingest.h7_normalise(text)
        try:
            grades, _ = l2_ingest.parse_checker_text(t2, ns, parse)
        except SystemExit as e:
            raise PositionError(f"{paper}: L1 answer refused raw and after H7: {e}")
        mode = "h7"
    return grades, mode, sha256_bytes(b)


def a_is_verifier(paper, n, seed=AB_SEED):
    return hashlib.sha256(f"{seed}|{paper}|{n}".encode("utf-8")).digest()[0] % 2 == 0


# ---------------- passage: shared ----------------

def quoted_fragments(reason):
    return [f for f in re.findall(r'"([^"]*)"', reason) if len(f) >= MIN_QUOTE]


def occurrences(hay, needle, lo=0, hi=None):
    hi = len(hay) if hi is None else hi
    out, i = [], hay.find(needle, lo, hi)
    while i != -1:
        out.append(i)
        i = hay.find(needle, i + 1, hi)
    return out


def merge(windows):
    out = []
    for s, e in sorted(windows):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


# ---------------- passage: M+ ----------------

QUOTE_EQ = {"“": '"', "”": '"', "„": '"', "‟": '"', "″": '"', "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'"}
LATEX_PAIRS = ("\\(", "\\)", "\\[", "\\]")
LATEX_CHARS = frozenset("${}")
ELLIPSIS = re.compile(r"\.\.\.|…")
LOC_SPLIT = re.compile(r"\s*(?:,|;|/|\band\b)\s*")
RANGE = re.compile(r"\(([^()]+)\)\s*[-–—]\s*\(([^()]+)\)")
PREFIX_INT = re.compile(r"(.*?)(\d+)")


def normalise(s, latex=True):
    """(normalised string, offsets): offsets[j] = index in s of normalised character j."""
    out, offs, i = [], [], 0
    while i < len(s):
        c = s[i]
        if latex:
            if s.startswith(LATEX_PAIRS, i):
                i += 2
                continue
            if c in LATEX_CHARS:
                i += 1
                continue
        c = QUOTE_EQ.get(c, c)
        if c.isspace():
            if out and out[-1] == " ":
                i += 1
                continue
            c = " "
        out.append(c)
        offs.append(i)
        i += 1
    return "".join(out), offs


def plus_subfragments(reason):
    frags = re.findall(r'"([^"]*)"', "".join(QUOTE_EQ.get(c, c) for c in reason))
    subs = []
    for f in frags:
        for sub in ELLIPSIS.split(f):
            ns = normalise(sub)[0].strip()
            if len(ns) >= MIN_QUOTE:
                subs.append(ns)
    return subs


def range_labels(part):
    labels = []
    for m in RANGE.finditer(part):
        a, b = m.group(1).strip(), m.group(2).strip()
        pa, pb = PREFIX_INT.fullmatch(a), PREFIX_INT.fullmatch(b)
        if pa and pb and pa.group(1) == pb.group(1) and 0 <= int(pb.group(2)) - int(pa.group(2)) <= MAX_RANGE:
            labels += [f"({pa.group(1)}{i})" for i in range(int(pa.group(2)), int(pb.group(2)) + 1)]
        else:
            labels += [f"({a})", f"({b})"]
    return labels


def locator_parts(loc):
    parts = [loc] + [p for p in LOC_SPLIT.split(loc)]
    for p in list(parts):
        parts += range_labels(p)
    return [p for p in dict.fromkeys(x.strip() for x in parts) if len(p) >= MIN_PART]


def _bounded(text, i, j, part):
    if part[0].isalnum() and i > 0 and text[i - 1].isalnum():
        return False
    if part[-1].isalnum() and j < len(text) and text[j].isalnum():
        return False
    return True


def _normalised_text(gi):
    if "norm" not in gi:
        gi["norm"] = normalise(gi["text"])
    return gi["norm"]


# ---------------- passage ----------------

def passage(gi, n, reasons, matching="base"):
    text, claims_at = gi["text"], gi["claims_at"]
    claim = gi["claims"][n]
    L = len(text)
    win, q_hits, q_frag_count, q_in_paper = [], 0, 0, False
    rules = {}
    if matching == "base":
        for frag in dict.fromkeys(f for r in reasons for f in quoted_fragments(r)):
            q_frag_count += 1
            for i in occurrences(text, frag):
                q_hits += 1
                q_in_paper |= i < claims_at
                win.append((max(0, i - WINDOW), min(L, i + len(frag) + WINDOW)))
    else:
        # plus: matches and windows live in the paper text only (before the last "## Claims" line)
        L = claims_at
        norm, offs = _normalised_text(gi)
        ncut = bisect.bisect_left(offs, claims_at)   # normalised chars that come from the paper text
        subs = list(dict.fromkeys(s for r in reasons for s in plus_subfragments(r)))
        q_frag_count = len(subs)
        for sub in subs:
            for j in occurrences(norm, sub, 0, ncut):
                s, e = offs[j], offs[j + len(sub) - 1] + 1
                q_hits += 1
                q_in_paper = True
                win.append((max(0, s - WINDOW), min(L, e + WINDOW)))
        rules["q_subfragments"] = subs
    l_hits = 0
    loc = claim["obj"].get("locator")
    if matching == "base":
        if isinstance(loc, str) and loc:
            for i in occurrences(text, loc, 0, claims_at):
                l_hits += 1
                win.append((max(0, i - WINDOW), min(L, i + len(loc) + WINDOW)))
    else:
        parts = locator_parts(loc) if isinstance(loc, str) and loc else []
        for part in parts:
            for i in occurrences(text, part, 0, claims_at):
                if _bounded(text, i, i + len(part), part):
                    l_hits += 1
                    win.append((max(0, i - WINDOW), min(L, i + len(part) + WINDOW)))
        rules["l_parts"] = parts
    fallback = matching == "base" and not q_hits and not l_hits
    if fallback:
        win.append((0, claims_at))
    if matching == "base":   # (c): plus shows the claim once, in the block, never as a window
        win.append(claim["span"])
    m = merge(win)
    excerpt = ("\n" + GAP_LINE + "\n").join(text[s:e] for s, e in m)
    rules.update({"q": bool(q_hits), "l": bool(l_hits), "fallback": fallback, "q_fragments": q_frag_count,
                  "q_occurrences": q_hits, "l_occurrences": l_hits,
                  "q_claims_section_only": bool(q_hits) and not q_in_paper,
                  "windows": m, "excerpt_chars": len(excerpt)})
    if matching == "plus":
        rules["no_passage"] = not q_hits and not l_hits
    return excerpt, rules


def no_passage_reason(paper, n, claim, rules):
    loc = claim["obj"].get("locator")
    subs = rules.get("q_subfragments", [])
    q = (f"{len(subs)} quote sub-fragment(s) of >= {MIN_QUOTE} chars, none found after normalisation"
         + (f" (first: {subs[0][:70]!r})" if subs else "")) if subs else "no quote of >= 20 chars in either reason"
    return f"{paper} n={n}: locator {loc!r} -> parts {rules.get('l_parts', [])} not found word-bounded in the paper text; {q}"


# ---------------- sessions: base (item counts only) ----------------

def pack(counts, cap=MAX_SESSION_ITEMS, mode=PACKING):
    """counts: [(paper, k)] in sorted paper order. Returns sessions as {"parts": [(paper, (a, b))], ...}."""
    sessions = []
    for paper, k in counts:
        if k > cap:
            if k > 2 * cap:
                raise PackingMismatch(f"{paper}: {k} items exceeds the two-session split rule")
            h = (k + 1) // 2
            sessions.append({"parts": [(paper, (0, h))], "size": h, "open": False})
            sessions.append({"parts": [(paper, (h, k))], "size": k - h, "open": False})
            continue
        target = None
        if mode == "first-fit":
            target = next((s for s in sessions if s["open"] and s["size"] + k <= cap), None)
        elif mode == "next-fit":
            last = sessions[-1] if sessions else None
            target = last if last and last["open"] and last["size"] + k <= cap else None
        else:
            raise ValueError(f"unknown packing {mode!r}")
        if target is None:
            target = {"parts": [], "size": 0, "open": True}
            sessions.append(target)
        target["parts"].append((paper, (0, k)))
        target["size"] += k
    return sessions


def make_sessions(ids, cap=MAX_SESSION_ITEMS, mode=PACKING):
    by_paper = {}
    for p, n in ids:
        by_paper.setdefault(p, []).append(n)
    counts = [(p, len(by_paper[p])) for p in sorted(by_paper)]
    out = {}
    for k, s in enumerate(pack(counts, cap, mode), start=1):
        rows = sorted((p, n) for p, (a, b) in s["parts"] for n in sorted(by_paper[p])[a:b])
        out[str(k)] = [[i, p, n] for i, (p, n) in enumerate(rows, start=1)]
    return out


# ---------------- sessions: plus (items and measured bytes) ----------------

def fits(nbytes):
    return nbytes <= MAX_SESSION_BYTES


def render_session(rows, block_of):
    """rows: sorted [(paper, n)]. The session file text, items numbered 1..m."""
    return "\n".join(block_of(i, p, n) for i, (p, n) in enumerate(rows, start=1))


def session_bytes(rows, block_of):
    return len(render_session(rows, block_of).encode("utf-8"))


def _consecutive(paper, ns, block_of, cap):
    parts, cur = [], []
    for n in ns:
        if cur and (len(cur) + 1 > cap or not fits(session_bytes([(paper, x) for x in cur + [n]], block_of))):
            parts.append(cur)
            cur = []
        if not cur and not fits(session_bytes([(paper, n)], block_of)):
            raise PackingMismatch(f"{paper} n={n}: one item block exceeds {MAX_SESSION_BYTES} bytes")
        cur.append(n)
    if cur:
        parts.append(cur)
    return parts


def make_sessions_bytes(ids, block_of, cap=MAX_SESSION_ITEMS):
    """First-fit in sorted paper order under <= cap items and a measured byte limit per session file."""
    by_paper = {}
    for p, n in ids:
        by_paper.setdefault(p, []).append(n)
    sessions = []   # {"rows": [(p, n)], "open": bool}
    for paper in sorted(by_paper):
        ns = sorted(by_paper[paper])
        if len(ns) > cap:
            if len(ns) > 2 * cap:
                raise PackingMismatch(f"{paper}: {len(ns)} items exceeds the two-session split rule")
            h = (len(ns) + 1) // 2
            for half in (ns[:h], ns[h:]):
                for part in _consecutive(paper, half, block_of, cap):
                    sessions.append({"rows": [(paper, n) for n in part], "open": False})
            continue
        own = [(paper, n) for n in ns]
        if not fits(session_bytes(own, block_of)):
            for part in _consecutive(paper, ns, block_of, cap):
                sessions.append({"rows": [(paper, n) for n in part], "open": False})
            continue
        target = next((s for s in sessions if s["open"] and len(s["rows"]) + len(own) <= cap
                       and fits(session_bytes(sorted(s["rows"] + own), block_of))), None)
        if target is None:
            target = {"rows": [], "open": True}
            sessions.append(target)
        target["rows"] = sorted(target["rows"] + own)
    return {str(k): [[i, p, n] for i, (p, n) in enumerate(s["rows"], start=1)]
            for k, s in enumerate(sessions, start=1)}


# ---------------- item blocks ----------------

def claim_display(claim):
    """plus: the claim JSON without its original "n" (the block's item number is the only n), other keys
    in input order, ensure_ascii=False, the input's separators. The input line must round-trip exactly."""
    obj, line = claim["obj"], claim["line"]
    if json.dumps(obj, ensure_ascii=False) != line:
        raise PositionError(f"claim line does not round-trip through json.dumps: {line[:80]!r}")
    return json.dumps({k: v for k, v in obj.items() if k != "n"}, ensure_ascii=False)


def item_block(session_n, paper, claim_line, excerpt, a, b):
    return (f"### Item {session_n} (paper {paper})\n{claim_line}\n\n{excerpt}\n\n"
            f"Grade A: {a[0]} — {a[1]}\nGrade B: {b[0]} — {b[1]}\n")


# ---------------- build ----------------

def build(out_dir, routed=DEFAULT_ROUTED, items_path=DEFAULT_ITEMS, v2_dir=DEFAULT_V2, b1_file=DEFAULT_B1,
          gdir=DEFAULT_GRADER_INPUTS, parse=None, expected_sizes="default", seed=AB_SEED,
          packing=PACKING, matching="base"):
    if matching not in MATCHING:
        raise ValueError(f"unknown matching {matching!r}")
    if expected_sizes == "default":
        expected_sizes = EXPECTED_SIZES[matching]
    ids, splits = scope(routed, items_path)
    parse = parse or l1_ingest.load_pinned_parser()
    papers = sorted({p for p, _ in ids})
    gis, ver, l1, in_shas, l1_modes = {}, {}, {}, {"grader_inputs": {}, "verifier_outs": {}, "l1_answers": {}}, {}
    for p in papers:
        gis[p] = read_grader_input(gdir, p)
        ns = sorted(gis[p]["claims"])
        if ns != sorted(l1_ingest.claim_ns(gdir, p)):
            raise PositionError(f"{p}: claim n-set disagrees with l1_ingest.claim_ns")
        ver[p], in_shas["verifier_outs"][p] = verifier_positions(p, ns, v2_dir, b1_file)
        l1[p], l1_modes[p], in_shas["l1_answers"][p] = l1_positions(p, ns, parse)
        in_shas["grader_inputs"][p] = gis[p]["sha256"]

    per = {}
    ab = []
    for p, n in ids:
        v, c = ver[p][n], l1[p][n]
        it = splits[(p, n)]
        if v[0] != it["verifier"]["grade"] or c[0] != it["l1"]["grade"]:
            raise PositionError(f"{p}/{n}: positions {v[0]}/{c[0]} != items.json "
                                f"{it['verifier']['grade']}/{it['l1']['grade']}")
        a_ver = a_is_verifier(p, n, seed)
        A, B = (v, c) if a_ver else (c, v)
        src = ("verifier", "L1") if a_ver else ("L1", "verifier")
        excerpt, rules = passage(gis[p], n, [v[1], c[1]], matching)
        ab.append({"paper": p, "n": n, "A_source": src[0], "B_source": src[1]})
        per[(p, n)] = {"A": A, "B": B, "src": src, "excerpt": excerpt, "rules": rules}

    no_passage = [{"paper": p, "n": n, "outcome": "impasse", "reason": "no-passage", "route": "L3",
                   "why": no_passage_reason(p, n, gis[p]["claims"][n], per[(p, n)]["rules"])}
                  for p, n in ids if per[(p, n)]["rules"].get("no_passage")]
    npass = {(r["paper"], r["n"]) for r in no_passage}
    l2_ids = [x for x in ids if x not in npass]

    def block_of(sn, p, n):
        d = per[(p, n)]
        cl = gis[p]["claims"][n]
        line = cl["line"] if matching == "base" else claim_display(cl)
        return item_block(sn, p, line, d["excerpt"], d["A"], d["B"])

    if matching == "base":
        sessions = make_sessions(l2_ids, mode=packing)
    else:
        sessions = make_sessions_bytes(l2_ids, block_of)
    sizes = tuple(len(v) for _, v in sorted(sessions.items(), key=lambda kv: int(kv[0])))
    if expected_sizes is not None and sizes != tuple(expected_sizes):
        raise PackingMismatch(f"session sizes {sizes} != expected {tuple(expected_sizes)} ({matching}, "
                              f"{packing}, <= {MAX_SESSION_ITEMS})")
    where = {(p, n): (k, sn) for k, rows in sessions.items() for sn, p, n in rows}
    if set(where) != set(l2_ids):
        raise PackingMismatch("sessions do not cover the L2 items exactly")

    rules_out, plan_items, blocks = [], [], {k: [] for k in sessions}
    for p, n in l2_ids:
        d = per[(p, n)]
        k, sn = where[(p, n)]
        rules_out.append(dict(d["rules"], paper=p, n=n))
        plan_items.append({"paper": p, "n": n, "session": k, "session_n": sn,
                           "A": {"source": d["src"][0], "grade": d["A"][0], "reason": d["A"][1]},
                           "B": {"source": d["src"][1], "grade": d["B"][0], "reason": d["B"][1]},
                           "passage_rules": {x: d["rules"][x] for x in ("q", "l", "fallback")}})
        blocks[k].append((sn, block_of(sn, p, n)))

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    files = {}

    def put(name, data):
        b = data.encode("utf-8")
        (out / name).write_bytes(b)
        files[name] = sha256_bytes(b)

    dump = lambda o: json.dumps(o, sort_keys=True, indent=1, ensure_ascii=False) + "\n"  # noqa: E731
    put("ab_assignment.json", dump(ab))
    put("sessions.json", dump(sessions))
    put("passage_rules.json", dump(rules_out))
    put("items.plan.json", dump(plan_items))
    if matching == "plus":
        put("no_passage.json", dump(no_passage))
    for k in sorted(blocks, key=int):
        put(f"session_{k}.items.txt", "\n".join(b for _, b in sorted(blocks[k])))
    sbytes = {f"session_{k}.items.txt": (out / f"session_{k}.items.txt").stat().st_size
              for k in sorted(blocks, key=int)}
    all_rules = [per[x]["rules"] for x in ids]
    counts = {"items": len(ids), "papers": len(papers), "session_sizes": list(sizes),
              "l2_items": len(l2_ids), "no_passage": len(no_passage),
              "items_without_" + B1: sum(p != B1 for p, _ in ids),
              "passage_rule": {x: sum(r[x] for r in rules_out) for x in ("q", "l", "fallback")},
              "passage_rule_exclusive": {"quote_only": sum(r["q"] and not r["l"] for r in all_rules),
                                         "locator_only": sum(r["l"] and not r["q"] for r in all_rules),
                                         "both": sum(r["q"] and r["l"] for r in all_rules),
                                         "neither": sum(not r["q"] and not r["l"] for r in all_rules)},
              "q_claims_section_only": sum(r["q_claims_section_only"] for r in rules_out),
              "l1_parse_mode": {m: sum(v == m for v in l1_modes.values()) for m in ("raw", "h7")},
              "session_bytes": sbytes,
              "gemini_token_estimate": {k: (b + RUBRIC_BYTES) // 4 for k, b in sbytes.items()}}
    manifest = {"files": files, "counts": counts, "packing": packing, "matching": matching,
                "max_session_items": MAX_SESSION_ITEMS,
                "max_session_bytes": MAX_SESSION_BYTES if matching == "plus" else None,
                "ab_seed": seed, "window": WINDOW, "min_quote": MIN_QUOTE,
                "inputs": dict(in_shas, routed=sha256_bytes(Path(routed).read_bytes()),
                               items=sha256_bytes(Path(items_path).read_bytes()),
                               l1_commit=L1_COMMIT, rubric_bytes=RUBRIC_BYTES,
                               parser={"commit": l1_ingest.PARSER_COMMIT, "sha256": l1_ingest.PARSER_SHA})}
    (out / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--matching", choices=MATCHING, default="plus")  # amendment 6 frozen rule (cartan seq 463)
    ap.add_argument("--routed", default=str(DEFAULT_ROUTED))
    ap.add_argument("--items", default=str(DEFAULT_ITEMS))
    ap.add_argument("--verifier-dir-v2", default=str(DEFAULT_V2))
    ap.add_argument("--verifier-b1-file", default=str(DEFAULT_B1))
    ap.add_argument("--grader-inputs-dir", default=str(DEFAULT_GRADER_INPUTS))
    a = ap.parse_args(argv)
    m = build(a.out, a.routed, a.items, a.verifier_dir_v2, a.verifier_b1_file, a.grader_inputs_dir,
              matching=a.matching)
    print(json.dumps(m["counts"], sort_keys=True))
    print("SHA-PLAN", sha256_bytes((Path(a.out) / "manifest.json").read_bytes()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
