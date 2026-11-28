#!/usr/bin/env python3
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_draw as A
items = [("P%02d" % i, j, "faithful") for i in range(10) for j in range(1, 7)]  # 60 items
d1, d2 = A.draw(items), A.draw(items)
assert d1 == d2 and len(d1) == 20 and len(set(d1)) == 20, "not reproducible / not 20 distinct"
assert A.draw(items, seed=1) != d1, "seed has no effect"
assert A.draw(list(reversed(items))) == d1, "draw depends on input order (must sort)"
try: A.draw(items[:19]); raise SystemExit("drew from < 20")
except SystemExit as e: assert "< 20" in str(e), e
ver = {"P": {1: "faithful", 2: "wrong-relation", 3: "not-in-paper"}}; chk = {"P": {1: "faithful", 2: "faithful", 3: "not-in-paper"}}
assert A.agreed_items([("P", 1), ("P", 2), ("P", 3), ("Q", 1)], ver, chk) == [("P", 1, "faithful"), ("P", 3, "not-in-paper")]
print("audit_draw tests: all passed")
# pinned seed (cartan seq 415): a changed SEED constant must fail this known answer
assert A.SEED == 251117
known = A.draw([("P%02d" % i, j, "faithful") for i in range(10) for j in range(1, 7)])
assert known[:3] == [("P00", 5, "faithful"), ("P01", 1, "faithful"), ("P03", 1, "faithful")], known[:3]
print("audit_draw seed pin: passed")
