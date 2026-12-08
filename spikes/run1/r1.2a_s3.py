"""Round 1.2a, gate 2, line L2c G3: S3 -- the locator map and the S3 segments.

  * Locator map: "Theorem 1.2", "Thm. 1.2", "Theorem 1.2(ii)", "Lemma 3.2 and Proposition 3.3",
    "Definition 2.1", a header with an attribution ("Theorem 0.2.5 ([Sch19, ...])"), "§3" map to a
    result environment (LaTeXML `ltx_theorem`) or a section. Matching is case-insensitive and reads
    the abbreviations Thm./Lem./Prop./Cor./Def. as their long forms. A bracketed citation is struck
    before parsing (it names another paper's result). An unmapped reference is logged
    `locator-unmapped`, never hidden.
  * S3 (result locator) = S2 UNION each mapped result environment UNION the FIRST paragraph unit of
    the proof that follows it (no environment or heading between) UNION the full bodies of the
    results named after "cf." or "see" inside those environments (if the label maps), in document
    order; overlapping or touching ranges MERGED, never repeated. Stored as ordered segments
    (char_start, char_end) in fulltext.txt; S3_SEP is for display only.
  * Non-result locator (a section reference, no reference mapping to an environment, or a paper
    with no environments): S3 = S2 UNION the smallest enclosing section/subsection holding the
    quote, stratum label `s3-section`; none -> `s3-none`; over S3_OVERSIZE of the paper by
    fulltext.txt characters -> `s3-oversize`. In both of the last two S3 goes to S4, the claim's
    stratum becomes that label (counted at S4, kept apart from `s4-direct`).
"""
import re

S3_SEP = "\n[...]\n"  # display only: one fixed line between segments
S3_OVERSIZE = 0.25  # of fulltext.txt characters, never HTML bytes
SECTION_CLASSES = ("ltx_section", "ltx_subsection", "ltx_subsubsection", "ltx_appendix")
ABBREV = {"thm": "theorem", "lem": "lemma", "prop": "proposition", "cor": "corollary", "def": "definition"}  # M39-anchor
SECTION_WORDS = {"§", "section", "sec", "subsection", "appendix", "app"}
NUM = r"(?:\d+|[A-Z])(?:\.(?:\d+|[A-Z]))*"
REF = re.compile(r"(§|[A-Za-z]+)\.?\s*(" + NUM + r")\b")
CITE = re.compile(r"\[[^\]]*\]")
CF = re.compile(r"(?:\bcf\.|\b[Ss]ee)\s+")
TAG_KIND_NUM = re.compile(r"^\s*([A-Za-z/]+)\.?\s+(" + NUM + r")\.?\s*$")
TAG_NUM_KIND = re.compile(r"^\s*(" + NUM + r")\.?\s+([A-Za-z/]+)\.?\s*$")


def kind_key(word):
    w = word.lower()  # M38-anchor
    return ABBREV.get(w, w)


def parse_refs(s):
    """[(kind, number)] in order; kind "section" for § / Section / Appendix."""
    out = []
    for m in REF.finditer(CITE.sub(" ", s)):
        k = kind_key(m.group(1))
        out.append(("section" if k in SECTION_WORDS else k, m.group(2)))
    return out


def _tag_in(tags, lo, hi, prefix):
    """The first tag element (by start) inside [lo, hi) with a class starting with prefix."""
    return next((e for e in tags if lo <= e["start"] < hi
                 and any(c.startswith(prefix) for c in e["cls"])), None)


def structure(paper):
    """Cached on the paper: result environments, proofs, sections (each with start/end/keys)."""
    if getattr(paper, "_s3", None) is not None:
        return paper._s3
    bm, text = paper.bm, paper.text
    envs, proofs, secs = [], [], []
    tags = sorted((e for e in bm["elems"] if e["end"] > e["start"]
                   and any(c.startswith("ltx_tag") for c in e["cls"])), key=lambda e: e["start"])
    for e in bm["elems"]:
        if e["end"] <= e["start"]:
            continue
        if "ltx_theorem" in e["cls"]:
            tg = _tag_in(tags, e["start"], e["end"], "ltx_tag")
            keys = set()
            if tg is not None:
                s = text[tg["start"]:tg["end"]]
                m = TAG_KIND_NUM.match(s)
                kn = (m.group(1), m.group(2)) if m else None
                m = TAG_NUM_KIND.match(s)
                kn = kn or ((m.group(2), m.group(1)) if m else None)
                if kn:
                    keys = {(kind_key(k), kn[1]) for k in kn[0].split("/")}
            envs.append({"start": e["start"], "end": e["end"], "keys": keys})
        elif "ltx_proof" in e["cls"]:
            proofs.append({"start": e["start"], "end": e["end"]})
        elif any(c in SECTION_CLASSES for c in e["cls"]):
            lvl = next(c for c in e["cls"] if c in SECTION_CLASSES)
            tg = _tag_in(tags, e["start"], e["end"], "ltx_tag_")
            num = None
            if tg is not None and "ltx_tag_" + lvl[4:] in tg["cls"]:  # its own level's tag only
                m = re.search(NUM, text[tg["start"]:tg["end"]])
                num = m.group(0) if m else None
            secs.append({"start": e["start"], "end": e["end"], "num": num})
    paper._s3 = {"envs": sorted(envs, key=lambda d: d["start"]),
                 "proofs": sorted(proofs, key=lambda d: d["start"]),
                 "secs": secs}
    return paper._s3


def map_ref(paper, ref):
    """("env", env) | ("section", sec) | None for one parsed (kind, number) reference."""
    st = structure(paper)
    kind, num = ref
    if kind == "section":
        hit = [s for s in st["secs"] if s["num"] == num]
        return ("section", hit[0]) if len(hit) == 1 else None
    hit = [e for e in st["envs"] if (kind, num) in e["keys"]]
    return ("env", hit[0]) if len(hit) == 1 else None


def map_locator(paper, locator, log, source="locator"):
    """Parsed references mapped in order; each unmapped one is logged, never hidden."""
    out = []
    for ref in parse_refs(locator or ""):
        m = map_ref(paper, ref)
        if m is None:
            log.append({"event": "locator-unmapped", "ref": list(ref), "source": source})  # M40-anchor
        else:
            out.append(m)
    return out


def merge(ranges):
    """Document order; overlapping or touching ranges merged, never repeated."""
    out = []
    for s, e in sorted((s, e) for s, e in ranges if e > s):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out


def first_proof_para(paper, env):
    """The first paragraph unit of the proof that follows env (no environment or heading
    between), or None."""
    st = structure(paper)
    pr = next((p for p in st["proofs"] if p["start"] >= env["end"]), None)
    if pr is None:
        return None
    if any(env["end"] <= e["start"] < pr["start"] for e in st["envs"]):
        return None
    if any(env["end"] <= s < pr["start"] for s, _ in paper.heads):
        return None
    u = next((u for u in paper.paras if pr["start"] <= u["start"] and u["end"] <= pr["end"]), None)
    return None if u is None else (u["start"], u["end"])


def cf_targets(paper, env, log):
    """Result environments named after "cf." or "see" inside env, by label."""
    body = paper.text[env["start"]:env["end"]]
    out = []
    for m in CF.finditer(body):
        run = re.match(r"[\s(\[]*((?:(?:§|[A-Za-z]+)\.?\s*" + NUM + r"(?:\s*\([ivx]+\))?"
                       r"(?:\s*(?:,|and|&)\s*)?)+)", body[m.end():])
        if run:
            out += [t for k, t in map_locator(paper, run.group(1), log, "cf") if k == "env"]
    return out


def smallest_section(paper, q):
    secs = [s for s in structure(paper)["secs"] if s["start"] <= q[0] and q[1] <= s["end"]]
    return min(secs, key=lambda s: s["end"] - s["start"], default=None)


def s3_build(paper, rec, locator):
    """Adds s3 (ordered merged segments), s3_stratum and s4 to a ladder record; an s4-direct
    record (no S1/S2) gets none. s3-none / s3-oversize send S3 to S4 and relabel the stratum."""
    n = len(paper.text)
    rec["s4"] = [[0, n]]
    if rec["stratum"] != "ladder":
        rec["s3"], rec["s3_stratum"] = None, None
        return rec
    log, q = rec["log"], rec["quote"][0]
    base = [tuple(x) for x in rec["s2"]] + [tuple(q)]  # M33-anchor
    envs = [t for k, t in map_locator(paper, locator, log) if k == "env"]
    if envs:
        parts = list(base)
        for env in envs:
            parts.append((env["start"], env["end"]))
            fp = first_proof_para(paper, env)  # M36-anchor
            if fp:
                parts.append(fp)
            parts += [(t["start"], t["end"]) for t in cf_targets(paper, env, log)]  # M37-anchor
        rec["s3"], rec["s3_stratum"] = merge(parts), "s3-env"  # M32-anchor
        return rec
    sec = smallest_section(paper, q)
    denom = n  # M35-anchor
    if sec is None:
        label = "s3-none"
    elif sec["end"] - sec["start"] > S3_OVERSIZE * denom:  # M34-anchor
        label = "s3-oversize"
    else:
        rec["s3"], rec["s3_stratum"] = merge(base + [(sec["start"], sec["end"])]), "s3-section"
        return rec
    log.append({"event": label})
    rec["s3"], rec["s3_stratum"] = [[0, n]], label
    rec["stratum"] = label  # M41-anchor
    return rec


# ---- L2c G4 (packet #23): S4 fit ----
EST_FIXED = 12028  # the driver's admission rule: 12,028 + ceil(0.454 x characters), fixed here
EST_MILLI_PER_CHAR = 454
GRADER_OUT_PER_CLAIM = 1000  # M43-anchor director's ruling: an admission reserve, a hypothesis until L3
FIT_NUM, FIT_DEN = 9, 10  # the call fits iff estimate <= 0.9 x W


def grader_estimate(chars, n_claims):
    """The GRADER's batched call (all of a paper's claims at that step), never the extractor's."""
    return EST_FIXED + (EST_MILLI_PER_CHAR * chars + 999) // 1000 + GRADER_OUT_PER_CLAIM * n_claims


def s4_assign(paper, recs, grader_w, parts=None, fixed=(), kept_parts=None):
    """S4 for all of one paper's records. `s4-whole` (the whole text) when the grader's batched
    call fits 0.9 x grader_w (W = the GRADER model's window, always an argument). Otherwise
    `s4-part`: the claim's part, parts[kept_parts[i]] (the part its KEPT copy came from after
    dedup, so a seam claim takes that part, never simply the first part nor the part its quote
    offset falls in), plus the fixed context, plus its own S3 (S2 for s3-none / s3-oversize;
    the quote for s4-direct), merged, so S1 within S2 within S3 within S4 still holds. s3-none / s3-oversize (S3 sent to S4) get S3 = S4. The stratum label is never
    changed: a claim at S4 by rule stays counted at S4, apart (stratum_counts)."""
    n = len(paper.text)
    est = grader_estimate(n, len(recs))  # M42-anchor
    if FIT_DEN * est <= FIT_NUM * grader_w:
        for r in recs:
            r["s4"], r["s4_mode"], r["s4_part"] = [[0, n]], "s4-whole", None
        return recs
    if parts is None or kept_parts is None or len(kept_parts) != len(recs):
        raise ValueError("s4-part needs the parts and one kept part per claim")
    for i, r in enumerate(recs):
        k = kept_parts[i]  # M44-anchor # M45-anchor
        if r.get("s3_stratum") in ("s3-env", "s3-section"):
            own = r["s3"]
        else:  # s3-none / s3-oversize: S2 (holds S1 and the quote); s4-direct: its quote, if placed
            own = (r.get("s2") or []) + (r.get("quote") or [])
        r["s4"] = merge([tuple(parts[k])] + [tuple(x) for x in fixed] + [tuple(x) for x in own])
        r["s4_mode"], r["s4_part"] = "s4-part", k
        r["log"].append({"event": "s4-part", "part": k})
        if r.get("s3_stratum") in ("s3-none", "s3-oversize"):
            r["s3"] = [list(x) for x in r["s4"]]
    return recs
