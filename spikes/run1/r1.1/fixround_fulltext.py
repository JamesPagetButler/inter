"""Q-C fix round (inter#224, beekeeper L5 via seq 521): rebuild one paper's
text with arxiv_text_cache.py's own fetch + parse functions, WITHOUT the
MAX_CHARS cut. The committed run log is never touched (its handle is
swapped for a fix-round log). Usage: fixround_fulltext.py <openalex Wid> <out_dir>"""
import json, os, sys, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import arxiv_text_cache as atc
wid, out = sys.argv[1], sys.argv[2]
atc._logf.close()
atc._logf = open(os.path.join(out, "fetch_log.jsonl"), "a")
work = atc.fetch_openalex_work(f"https://openalex.org/{wid}", wid)
assert work is not None, "openalex fetch failed"
abstract = atc.invert_abstract(work.get("abstract_inverted_index"))
aid = atc.extract_arxiv_id(work)
assert aid, "no arxiv id"
body = atc.fetch_ar5iv(aid)
assert body is not None, "ar5iv fetch failed"
intro, supp = atc.find_introduction(body), atc.find_results_discussion(body)
stmts = atc.parse_theorem_blocks(body) + atc.parse_equation_blocks(body)
atc.MAX_CHARS = 10**12  # the fix: no cut
text = atc.build_cached_text(abstract, intro, stmts, supp)
cut = text[:40_000]
p = os.path.join(out, f"{wid}.fulltext.txt")
open(p, "w").write(text)
meta = {"openalex_id": wid, "arxiv_id": aid, "n_statements": len(stmts), "chars": len(text),
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "first_40000_sha256": hashlib.sha256(cut.encode()).hexdigest()}
json.dump(meta, open(os.path.join(out, f"{wid}.fulltext.meta.json"), "w"), indent=1)
print(json.dumps(meta))
