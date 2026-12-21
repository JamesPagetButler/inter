#!/usr/bin/env python3
"""Round 1.2a chunker (packet #42, line L1 chunk; the pre-reg r51 item 3, "The window and chunking").

PLAN (pure; build only, no model call):
  * estimate: 12,028 + 0.454 x characters input tokens = `r1.2a_x1_extract.estimate` minus its
    output reserve (`est_in`); the over-window check uses the FULL x1 estimate (with the output
    reserve), exactly as x1 does: a part whose call estimate exceeds 0.9 x W is refused
    `over-window` with no output.
  * S (default S_DEFAULT = 80,000, the pre-reg's candidate, a hypothesis) and W (+ its source)
    are arguments. A paper with est_in(chars) <= S is ONE part, whole (the call text is the paper
    text). A longer paper is k >= 2 contiguous parts, each call (prefix + fixed context + part)
    at most S.
  * cuts: at the last section heading that fits, unless the section starting there is itself
    larger than the part budget; then at the last paragraph (or environment) start that fits;
    never strictly inside an environment (ltx_theorem*, ltx_proof, ltx_equation*, ltx_itemize,
    ltx_enumerate, ltx_description). Nothing fits -> `over-window` refusal (an environment larger
    than the budget is named), never a forced cut.
  * overlap: the last paragraph unit ending at or before the cut is also the first of the next
    part (counted in both estimates).
  * fixed context per part: abstract, section map (all headings), statement index of EARLIER parts
    (theorem/lemma/proposition/corollary/definition environments ending at or before the previous
    cut: label + statement); over 10% of S it is cut to label + first sentence (logged).
  * call text: PREFIX line, the fixed context, the part text.
  * log: canonical JSON (sorted keys), sha256 recorded; two runs are byte-identical.
MERGE (pure): quotes located by character offset in the ORIGINAL text with the pinned normalise()
(loaded through r1.2a_quote_norm.load, never re-implemented); overlap confirmations, seam
disagreements, unlocated / ambiguous-offset counts, exact-duplicate drop, seam recall counts.
The data directory is an argument or CONTEXTUS_R12A_DATA; no host path is written here.
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TS = _load("r1.2a_textstruct.py", "r1_2a_textstruct_ck")
X = _load("r1.2a_x1_extract.py", "r1_2a_x1_extract_ck")
QN = _load("r1.2a_quote_norm.py", "r1_2a_quote_norm_ck")

S_DEFAULT = 80000  # pre-reg r51: the registered candidate S, a hypothesis to be measured
F2_CAP = 12000  # F2 (spec-r1.2a-chunker-F2): characters of capped statement index, newest entries kept
PREFIX = "[Part {i} of {k} of the paper's text. Extract claims only from this part.]"  # C8-anchor
PLACEHOLDER = PREFIX.format(i=99, k=99)  # prefix width reserved while k is unknown (k < 100)
ENV_PREFIXES = ("ltx_theorem", "ltx_equation")
ENV_EXACT = frozenset({"ltx_proof", "ltx_itemize", "ltx_enumerate", "ltx_description"})
STMT_KINDS = frozenset({"ltx_theorem_theorem", "ltx_theorem_lemma", "ltx_theorem_proposition",
                        "ltx_theorem_corollary", "ltx_theorem_definition"})
EST_RULE = ("est_in = 12028 + ceil(0.454 x chars) (r1.2a_x1_extract.estimate minus OUTPUT_RESERVE), "
            "compared with S; over-window: r1.2a_x1_extract.estimate(chars) > 0.9 x W")


class ChunkRefusal(Exception):
    def __init__(self, msg, over_window=False):
        super().__init__(msg)
        self.over_window = over_window


def sha256(s):
    return hashlib.sha256(s.encode("utf-8") if isinstance(s, str) else s).hexdigest()


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def est_in(chars):
    return X.estimate(chars) - X.OUTPUT_RESERVE


def is_env(e):
    return any(c.startswith(ENV_PREFIXES) or c in ENV_EXACT for c in e["cls"])


def inside_env(envs, c):
    return any(a < c < b for a, b in envs)  # C3-anchor


def _flat(s):
    return " ".join(s.split())


def structure(bm):
    """Paragraph units, headings, environments, abstract and statements from a textstruct block map."""
    text = bm["text"]
    live = [e for e in bm["elems"] if e["end"] > e["start"]]
    envs = sorted({(e["start"], e["end"]) for e in live if is_env(e)})
    paras = [(e["start"], e["end"]) for e in TS.paragraphs(bm)]
    heads = TS.headings(bm)
    ab = [e for e in live if "ltx_abstract" in e["cls"]]
    titles = [e for e in live if "ltx_title_theorem" in e["cls"]]
    stmts = []
    for e in sorted(live, key=lambda e: (e["start"], -e["end"])):
        kind = sorted(STMT_KINDS.intersection(e["cls"]))
        if not kind:
            continue
        t = next((x for x in titles if e["start"] <= x["start"] and x["end"] <= e["end"]), None)
        label = _flat(text[t["start"]:t["end"]]) if t else (e["id"] or kind[0])
        bs = t["end"] if t else e["start"]
        while bs < e["end"] and text[bs].isspace():
            bs += 1
        sents = TS.sentences(text, bs, e["end"])
        stmts.append({"start": e["start"], "end": e["end"], "label": label,
                      "statement": _flat(text[bs:e["end"]]),
                      "first": _flat(text[sents[0][0]:sents[0][1]]) if sents else ""})
    return {"text": text, "envs": envs, "paras": paras, "heads": heads,
            "abstract": _flat(text[ab[0]["start"]:ab[0]["end"]]) if ab else "",
            "head_texts": [_flat(text[a:b]) for a, b in heads], "stmts": stmts}


def _wrap(st, earlier_text):
    return ("[Abstract]\n" + st["abstract"] + "\n[Section map]\n" + "\n".join(st["head_texts"])
            + "\n[Statement index of earlier parts]\n" + (earlier_text or "(none)") + "\n[Part text]\n")


def context(st, prev_end, S):
    """(fixed context text, index cut?, entries) for a part whose previous part ended at prev_end."""
    earlier = [x for x in st["stmts"] if x["end"] <= prev_end]  # C7-anchor
    full = "\n".join(f'{x["label"]} {x["statement"]}' for x in earlier)
    cut = False
    if (454 * len(full) + 999) // 1000 * 10 > S:  # C6-anchor
        full = "\n".join(f'{x["label"]} {x["first"]}' for x in earlier)
        cut = True
    return _wrap(st, full), cut, len(earlier)


def context_f2(st, prev_end):
    """F2 (spec-r1.2a-chunker-F2): (context text, entries kept, entries dropped). First sentences only; the NEWEST
    entries kept while the joined text stays within F2_CAP; a first line names the dropped count."""
    lines = [f'{x["label"]} {x["first"]}' for x in st["stmts"] if x["end"] <= prev_end]  # F2a-anchor
    kept, total = [], 0
    for ln in reversed(lines):  # F2b-anchor
        add = len(ln) + (1 if kept else 0)
        if total + add > F2_CAP: break  # F2c-anchor
        kept.append(ln)
        total += add
    kept.reverse()
    dropped = len(lines) - len(kept)
    body = "\n".join(([f"({dropped} earlier entries omitted)"] if dropped else []) + kept)  # F2d-anchor
    return _wrap(st, body), len(kept), dropped


def _part(text, s, e, rule, ov, f2=None):
    p = {"start": s, "end": e, "sha256": sha256(text[s:e]), "overlap_in": list(ov) if ov else None,
         "cut_rule": rule}
    if f2: p["f2"] = f2  # F2e-anchor: the key exists only where F2 fired, so every other plan keeps its sha
    return p


def _cut(st, S):
    text = st["text"]
    n = len(text)
    room = (1000 * (S - X.EST_FIXED)) // X.EST_MILLI_PER_CHAR  # chars with est_in <= S
    parts, s, prev_end, ov = [], 0, 0, None
    while True:
        for f2 in (0, 1, 2):  # F2f-anchor: 0 the registered rule; 1 capped index; 2 capped index and the overlap dropped
            if f2 == 2:
                s, ov = prev_end, None  # F2i-anchor: the part starts at the previous cut, no carried paragraph
            if f2:
                ctx, kept, dropped = context_f2(st, prev_end)
                f2i = {"cap": F2_CAP, "kept": kept, "dropped": dropped}
                if f2 == 2: f2i["overlap_dropped"] = True  # F2j-anchor
            else:
                ctx, f2i = context(st, prev_end, S)[0], None
            fixed = len(PLACEHOLDER) + 1 + len(ctx)  # C16-anchor
            budget = room - fixed
            try:
                if budget <= 0:
                    raise ChunkRefusal(f"over-window: the fixed context alone exceeds S={S}", over_window=True)
                if n - s <= budget:
                    parts.append(_part(text, s, n, "end-of-text", ov, f2i))  # C12-anchor
                    return parts
                limit = s + budget

                def last_para(c, s=s):
                    cand = [p for p in st["paras"] if p[1] <= c and p[0] >= s]
                    o = cand[-1] if cand else None  # C5-anchor
                    return o

                def ok(c, s=s, limit=limit):
                    o = last_para(c)
                    return s < c <= limit and not inside_env(st["envs"], c) and o is not None and o[0] > s

                hs = [h for h, _ in st["heads"] if ok(h)]  # C2-anchor
                c = rule = None
                if hs:
                    h = max(hs)
                    nxt = min([a for a, _ in st["heads"] if a > h] + [n])
                    if nxt - h <= budget:  # C15-anchor
                        c, rule = h, "section-heading"
                if c is None:
                    ps = [x for x in sorted({p[0] for p in st["paras"]} | {a for a, _ in st["envs"]}) if ok(x)]
                    if ps:
                        c, rule = max(ps), "paragraph"
                if c is None and hs:
                    c, rule = max(hs), "section-heading"
                if c is None:
                    env = next(((a, b) for a, b in st["envs"] if a < limit < b), None)
                    why = (f"over-window: environment [{env[0]}, {env[1]}) is larger than the part budget and is never cut"
                           if env else f"over-window: no cut fits in part {len(parts) + 1}")
                    raise ChunkRefusal(why, over_window=True)  # C14-anchor
            except ChunkRefusal:
                if f2 == 2: raise  # F2g-anchor: a retry that also refuses stands, with the retry's own message
                continue
            break
        o = last_para(c)
        if o is None or o[0] <= s:
            raise RuntimeError(f"chunker made no progress at {s}")
        parts.append(_part(text, s, c, rule, ov, f2i))
        ov = o
        s, prev_end = o[0], c  # C4-anchor


def plan(bm, W, W_source, S=S_DEFAULT):
    """One paper -> {log, log_bytes, log_sha256, calls}; ChunkRefusal (over_window) and no output
    if any call exceeds 0.9 x W or no cut fits."""
    S = int(S)  # C13-anchor
    if not W_source:
        raise ValueError("W_source required (where W was read)")
    text = bm["text"]
    n = len(text)
    st = structure(bm)
    if est_in(n) <= S:  # C1-anchor
        parts = [_part(text, 0, n, "whole", None)]
        calls, idx = [text], [(False, 0)]
    else:
        parts = _cut(st, S)
        k = len(parts)
        calls, idx, prev = [], [], 0
        for i, p in enumerate(parts, 1):
            ctx, cut, ne = context(st, prev, S)
            if p.get("f2"):  # F2h-anchor: the part's call carries the context its cut was chosen with
                ctx, cut = context_f2(st, prev)[0], True
            calls.append(PREFIX.format(i=i, k=k) + "\n" + ctx + text[p["start"]:p["end"]])
            idx.append((cut, ne))
            prev = p["end"]
    for i, (p, call, (cut, ne)) in enumerate(zip(parts, calls, idx), 1):
        e_call = X.estimate(len(call))
        if e_call * 10 > 9 * W:  # C11-anchor
            raise ChunkRefusal(f"over-window: part {i} call estimate {e_call} > 0.9 x W ({W})", over_window=True)
        p.update(i=i, est_in_tokens=est_in(len(call)), est_call_tokens=e_call, index_cut=cut,
                 index_entries=ne, call_sha256=sha256(call))
    log = {"chunked": len(parts) > 1, "k": len(parts), "S": S, "W": W, "W_source": W_source,
           "text_chars": n, "text_sha256": sha256(text), "parts": parts,
           "overlaps": [p["overlap_in"] for p in parts[1:]],
           "index_cut_parts": [p["i"] for p in parts if p["index_cut"]]}
    log["cuts"] = [{"at": p["end"], "rule": p["cut_rule"]} for p in parts[:-1]]  # C9-anchor
    log["estimate_rule"] = EST_RULE  # C10-anchor
    b = canonical(log)
    return {"log": log, "log_bytes": b, "log_sha256": sha256(b), "calls": calls}


# ---------------------------------------------------------------- merge and dedup (G7, G8)
def load_normalise(repo):
    """The pinned round 1.1 normalise, via `git show` of the pin and the shared loader."""
    qp = QN.PIN
    src = subprocess.run(["git", "-C", repo, "show", f"{qp['commit']}:{qp['path']}"], check=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout
    return QN.load(src)


def locate(nt, offs, normalise, quote, span):
    """-> ("ok", (a, b)) in ORIGINAL-text offsets | ("unlocated", None) | ("ambiguous", None)."""
    if not isinstance(quote, str):
        return "unlocated", None
    q = normalise(quote, latex=True)[0].strip()
    if not q:
        return "unlocated", None
    hits, j = [], nt.find(q)
    while j >= 0:
        hits.append((offs[j], offs[j + len(q) - 1] + 1))  # D13-anchor
        j = nt.find(q, j + 1)
    if not hits:
        return "unlocated", None
    if len(hits) > 1:
        hits = [h for h in hits if span[0] <= h[0] and h[1] <= span[1]]  # D5-anchor
    if len(hits) != 1:
        return "ambiguous", None
    return "ok", hits[0]


def _inside(r, ov):
    return r["status"] == "ok" and ov[0] <= r["off"][0] and r["off"][1] <= ov[1]  # D9-anchor


def _cross(x, y):
    return x["off"][0] < y["off"][1] and y["off"][0] < x["off"][1]


def _pairlog(i, x, y):
    cx, cy = x["c"], y["c"]
    return {"seam": i, "first": [x["part"] + 1, cx.get("n")], "second": [y["part"] + 1, cy.get("n")],
            "offsets": [list(x["off"]), list(y["off"])], "locators": [cx.get("locator"), cy.get("locator")],
            "locator_equal": cx.get("locator") == cy.get("locator"),
            "relation_types": [cx.get("relation_type"), cy.get("relation_type")],
            "objects": [cx.get("object"), cy.get("object")]}


def merge(text, parts, claim_lists, normalise):
    """parts: the plan's part records (start, end, overlap_in); claim_lists[i]: part i+1's claims.
    -> {claims (merged, renumbered), confirmations, seam_disagreements, counts, seam_recall}."""
    if len(parts) != len(claim_lists):
        raise ValueError("one claim list per part")
    nt, offs = normalise(text, latex=True)
    counts = {"unlocated": 0, "ambiguous_offset": 0, "overlap_confirmations": 0, "seam_disagreements": 0,
              "exact_duplicates_dropped": 0, "seam_both": 0, "seam_miss": 0}
    recs = []
    for i, (p, cl) in enumerate(zip(parts, claim_lists)):
        for c in cl:
            status, off = locate(nt, offs, normalise, c.get("quote"), (p["start"], p["end"]))
            if status == "unlocated": counts["unlocated"] += 1  # D4-anchor
            if status == "ambiguous": counts["ambiguous_offset"] += 1  # D6-anchor
            recs.append({"part": i, "c": c, "status": status, "off": off, "drop": False})
    confirmations, disagreements, in_ov, paired = [], [], set(), set()
    for i in range(1, len(parts)):
        ov = parts[i]["overlap_in"]
        if not ov:
            continue
        L = [r for r in recs if r["part"] == i - 1 and _inside(r, ov)]
        R = [r for r in recs if r["part"] == i and _inside(r, ov)]
        in_ov |= {id(r) for r in L + R}
        for x in L:
            for y in R:
                if id(x) in paired or id(y) in paired or not _cross(x, y):
                    continue
                same = x["c"].get("relation_type") == y["c"].get("relation_type") and x["c"].get("object") == y["c"].get("object")  # D2-anchor
                if same:
                    paired |= {id(x), id(y)}
                    y["drop"] = True  # D1-anchor
                    confirmations.append(_pairlog(i, x, y))
        for x in L:
            for y in R:
                if id(x) in paired or id(y) in paired or not _cross(x, y):
                    continue
                paired |= {id(x), id(y)}
                disagreements.append(_pairlog(i, x, y))  # D3-anchor
    seen = set()
    for r in recs:
        if r["drop"] or r["status"] != "ok":
            continue
        c = r["c"]
        key = (c.get("relation_type"), c.get("subject"), c.get("object"), c.get("locator"))  # D8-anchor
        if key in seen:
            r["drop"] = True; counts["exact_duplicates_dropped"] += 1  # D7-anchor
        else:
            seen.add(key)
    for r in recs:
        if id(r) in in_ov and id(r) not in paired:
            counts["seam_miss"] += 1  # D11-anchor
    counts["overlap_confirmations"] = len(confirmations)
    counts["seam_disagreements"] = len(disagreements)
    counts["seam_both"] = len(confirmations) + len(disagreements)
    out = []
    for r in recs:
        if r["drop"]:
            continue
        if True:  # D10-anchor
            c = dict(r["c"])
            c["orig_n"], c["part"] = c.get("n"), r["part"] + 1
            c["offset"], c["locate"] = (list(r["off"]) if r["off"] else None), r["status"]
            c["n"] = len(out) + 1  # D12-anchor
            out.append(c)
    return {"claims": out, "confirmations": confirmations, "seam_disagreements": disagreements,
            "counts": counts, "seam_recall": {"both": counts["seam_both"], "miss": counts["seam_miss"],
                                              "n": counts["seam_both"] + counts["seam_miss"]}}


# ---------------------------------------------------------------- the ten papers' plans (not a test)
def plans(data_dir, W, W_source, S=S_DEFAULT):
    """k per paper from the manifests (zero-cost pre-pass); one record per paper."""
    out = []
    for pdir, ent in TS.manifest_entries(data_dir):
        try:
            bm = TS.load_paper(pdir, ent)
            r = plan(bm, W, W_source, S)
            out.append({"arxiv": ent["arxiv"], "chars": len(bm["text"]), "est_in": est_in(len(bm["text"])),
                        "k": r["log"]["k"], "cuts": r["log"]["cuts"], "log_sha256": r["log_sha256"]})
        except (TS.TextStructRefusal, ChunkRefusal) as e:
            out.append({"arxiv": ent["arxiv"], "refused": str(e)})
    return out


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="round 1.2a chunk plans per paper (no model call)")
    ap.add_argument("cmd", choices=["plans"])
    ap.add_argument("data_dir", nargs="?", default=None)
    ap.add_argument("--W", type=int, required=True)
    ap.add_argument("--W-source", required=True)
    ap.add_argument("--S", type=int, default=S_DEFAULT)
    a = ap.parse_args(argv)
    d = a.data_dir or os.environ.get("CONTEXTUS_R12A_DATA")
    if not d:
        sys.exit("data directory: an argument or CONTEXTUS_R12A_DATA")
    for rec in plans(d, a.W, a.W_source, a.S):
        print(json.dumps(rec, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
