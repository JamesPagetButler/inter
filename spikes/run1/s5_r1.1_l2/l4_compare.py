"""Round 1.1 L4 reveal comparison (inter#224). Rule (director seq 507):
an item is settled iff the panel (qbp-oppenheimer + qbp-architecture) agrees
AND cth-implementor (the unexposed alternate) agrees; every other item goes to L5.
cartan's reading is reported as the confirmer column. Reads only committed files."""
import json, re, sys
from pathlib import Path
H = Path(__file__).parent
G = r"(faithful|not-in-paper|wrong-relation|wrong-direction|wrong-modality|wrong-locator)"
def norm(p, n): return f"{p} n{int(n)}"
items = [norm(m[0], m[1]) for m in re.findall(r"^### (W\d+) n (\d+)", (H/"l4_packet_v2.md").read_text(), re.M)]
assert len(items) == 26 and len(set(items)) == 26
opp = {norm(r["paper"], r["n"]): r["grade"] for r in json.loads((H/"l4_reveal/l4_rulings_qbp-oppenheimer.json").read_text())["rulings"]}
def table(path):
    out = {}
    for m in re.finditer(r"^\| \d+ \| (W\d+) n ?(\d+)[^|]*\| \**" + G, path.read_text(), re.M):
        out[norm(m[1], m[2])] = m[3]
    return out
arch = {**table(H/"l4_rulings_qbp-architecture.md"), **table(H/"l4_rulings_qbp-architecture_part2.md")}
cartan = {**json.loads((H/"l4_reveal/cartan_partA_seq500.json").read_text())["grades"], **table(H/"l4_reveal/l4_cartan_readings_B.md")}
cth = {norm(m[1], m[2]): m[3] for m in re.finditer(r"^\| [AB]\d+ \| (W\d+) n(\d+) \| " + G, (H/"l4_reveal/l4_cth-implementor.md").read_text(), re.M)}
for name, d in [("opp", opp), ("arch", arch), ("cartan", cartan), ("cth", cth)]:
    assert set(d) == set(items), (name, set(items) ^ set(d))
rows, settled = [], 0
for i, it in enumerate(items):
    sec = "A" if i < 13 else "B"
    panel = opp[it] if opp[it] == arch[it] else None
    ok = panel is not None and cth[it] == panel
    settled += ok
    rows.append({"id": f"{sec}{i % 13 + 1}", "item": it, "qbp-oppenheimer": opp[it], "qbp-architecture": arch[it],
                 "cartan": cartan[it], "cth-implementor": cth[it], "panel_agrees": panel is not None,
                 "outcome": f"settled:{panel}" if ok else "L5"})
json.dump({"rule": "settled iff panel agrees and cth-implementor agrees (seq 507)", "settled": settled,
           "to_L5": 26 - settled, "rows": rows}, sys.stdout, indent=1, ensure_ascii=False)
