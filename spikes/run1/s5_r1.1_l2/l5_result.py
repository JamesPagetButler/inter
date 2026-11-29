"""Round 1.1 L5 result (inter#224): applies the beekeeper's answers (relayed at seq 521)
to the 20 L5 items in l4_compare.json. B13's open fact check was settled by the panel at
seq 522/524 (wrong-modality: Prop. 0.1.2(4) was proved in the cited [Sch19] course)."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
cmp = json.loads((H / "l4_compare.json").read_text())
ANS = {
 "Q-A judge on the equations; gloss = label": {"A3":"faithful","A4":"faithful","A5":"faithful","A6":"faithful","A7":"faithful","A8":"faithful","B5":"faithful",
                                              "B2":"wrong-relation","B3":"wrong-relation","B4":"wrong-relation","B6":"wrong-relation","B7":"wrong-relation"},
 "Q-B both shapes admitted; add example": {"B1":"wrong-modality","B11":"wrong-modality","B12":"wrong-modality","B10":"faithful"},
 "Q-C fix round against the full paper (amend-7; all four readers agree, fix_qc/ at 73ce6e4)": {"B8":"wrong-locator","B9":"faithful"},
 "Q-D wrong-direction; add flip rule": {"A9":"wrong-direction"},
 "Q-E noun phrase counts; then panel fact check seq 522/524": {"B13":"wrong-modality"},
}
by = {r["id"]: r for r in cmp["rows"]}
final = []
for r in cmp["rows"]:
    if r["outcome"].startswith("settled:"):
        final.append({**{k: r[k] for k in ("id", "item")}, "final": r["outcome"][8:], "settled_at": "L4"})
for q, m in ANS.items():
    for i, g in m.items():
        assert by[i]["outcome"] == "L5", i
        final.append({"id": i, "item": by[i]["item"], "final": g, "settled_at": "L5", "answer": q})
assert sorted(x["id"] for x in final) == sorted(by), "every item exactly once"
final.sort(key=lambda x: (x["id"][0], int(x["id"][1:])))
json.dump({"source": "l4_compare.json + beekeeper L5 (seq 521)", "rows": final}, sys.stdout, indent=1, ensure_ascii=False)
