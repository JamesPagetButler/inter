"""Amendment 2 sec. 3.5 prediction: brute-force rank of every work in draw/out/raw under both named rules.
usage: python3 -I predict_a2.py R12A_DIR  (independent of the streaming/replay code path)"""
import sys, json, re
sys.path.insert(0, sys.argv[1])
import vocab_draw as v
from pathlib import Path
base = Path(sys.argv[1])
v.REVIEW_RE = re.compile(v.amendment_review_re(base / "amendment-1-review-filter.md"))
frust = {s.lower() for s in json.loads((base / "draw/frust_ids.json").read_text())["ids"]}
ctl_log, order, pages = v.load_recorded(base / "draw/out/raw")
ctl = {c["wid"] for c in ctl_log}
works = {}
for cw in order:
    for d in pages[cw]:
        for w in d.get("results") or []:
            works.setdefault(w["id"], w)
def top(rule):
    v.NAMED_RULE = rule
    adm = [w for w in works.values() if v.admit(w, ctl, frust)[0]]
    named = sorted((w["id"], v.first_author_surname(w), w.get("publication_year")) for w in works.values()
                   if v.admit(w, ctl, frust)[1] == "named-in-doc")
    return [w for w in sorted(adm, key=lambda w: v.rank_key("7553adf79b678a7a", w))[:20]], named
old, oldn = top("surname-year-r10"); new, newn = top("pinned")
print("named-in-doc legacy:", oldn); print("named-in-doc pinned:", newn)
oi = {w["id"]: i + 1 for i, w in enumerate(old)}
for i, w in enumerate(new, 1):
    ax = sorted(v.arxiv_ids(w))
    print(f"{i}\t{oi.get(w['id'], '-')}\t{','.join(ax)}\t{w['cited_by_count']}\t{w['id'].rsplit('/',1)[-1]}\t{(w.get('display_name') or '')[:70]}")
print("leaving top 20:", [(oi[w], w.rsplit('/',1)[-1]) for w in oi if w not in {x['id'] for x in new}])
