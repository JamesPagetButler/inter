#!/usr/bin/env python3
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import dispatch_plan as D
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "x.txt"
    f.write_bytes(b"".join((b"a" * 99 + b"\n") for _ in range(1000)))  # 100 KB, 1000 lines
    r = D.ranges(f, 30_000)
    assert sum(n for _, n in r) == 1000 and r[0] == (1, 300) and all(n * 100 <= 30_000 for _, n in r), r
    assert [o for o, _ in r] == [1, 301, 601, 901], r
    f.write_bytes(b"short\n"); assert D.ranges(f) == [(1, 1)]
    f.write_bytes(b"b" * 40_000 + b"\n")
    try: D.ranges(f); raise SystemExit("long line accepted")
    except SystemExit as e: assert "alone exceeds" in str(e)
RUN1 = Path(__file__).resolve().parent.parent
for p in sorted((RUN1 / "s5_grader_inputs_A2").glob("*.grader_input.txt")):
    data = p.read_bytes().splitlines(keepends=True)
    for off, lim in D.ranges(p):
        assert len(b"".join(data[off - 1: off - 1 + lim])) <= D.CHUNK_MAX
print("dispatch_plan tests: all passed")
