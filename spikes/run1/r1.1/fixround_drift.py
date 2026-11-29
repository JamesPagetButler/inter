"""Q-C fix round: token-level drift between the graded (cut) paper text and the re-fetched full text."""
import json, re, difflib, sys
tok = lambda s: re.findall(r"\S+", s)
graded = open(sys.argv[1]).read().split("## Claims")[0].replace("## Paper text", "", 1)
full = open(sys.argv[2]).read()
a, b = tok(graded), tok(full)
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
matched = sum(m.size for m in sm.get_matching_blocks())
diffs = [{"op": o, "graded": " ".join(a[i1:i2]), "refetched": " ".join(b[j1:j2])}
         for o, i1, i2, j1, j2 in sm.get_opcodes() if o != "equal" and i1 < len(a)]
json.dump({"graded_tokens": len(a), "refetched_tokens": len(b), "graded_tokens_matched": matched,
           "match_fraction": round(matched / len(a), 5), "n_diffs": len(diffs), "diffs": diffs},
          sys.stdout, indent=1, ensure_ascii=False)
