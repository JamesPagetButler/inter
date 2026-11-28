#!/usr/bin/env python3
"""Known-answer and boundary tests for opus_ledger.py."""
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import opus_ledger as L

def meta(dirp, name, t, rater="opus-verifier-v1"):
    dirp.mkdir(parents=True, exist_ok=True)
    s = {"input_tokens": t, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}
    (dirp / name).write_text(json.dumps({"rater": rater, "sum": s}))

with tempfile.TemporaryDirectory() as td:
    r = Path(td)
    meta(r / "s5_r1.1_probe/verifier", "run1.meta.json", 100)
    meta(r / "s5_r1.1_probe/checker", "x.meta.json", 999999, rater="gemini-checker-v1")  # ignored
    meta(r / "s5_r1.1_run/verifier", "p1.meta.json", 200)
    c = L.cumulative(r)
    assert c == {"opus_four_field": 300, "probe": 100, "run": 200, "metas": 2}, c
    # boundary: exactly at the line is OK, one over refuses
    assert L.decide({"opus_four_field": L.OPUS_LINE - L.PER_RUN_STOP})
    assert not L.decide({"opus_four_field": L.OPUS_LINE - L.PER_RUN_STOP + 1})
    # a verifier meta without usage is an error
    (r / "s5_r1.1_run/verifier/bad.meta.json").write_text(json.dumps({"rater": "opus-verifier-v1"}))
    try:
        L.cumulative(r); raise SystemExit("missing usage accepted")
    except SystemExit as e:
        assert "without four-field usage" in str(e), e
# the real committed probe: 5 runs, 408,257 four-field
real = L.cumulative(L.RUN1)
# committed probe spend (amendment 6 H1): gate-0b probe 408,257 + call-count probe 97,873 + kappa re-probe 1 (void) 463,961 + kappa re-probe 2 403,036
assert real["probe"] == 408257 + 97873 + 463961 + 403036 == 1373127, real
assert real["opus_four_field"] == 3687134, real  # the amendment-6 H1 base
print("opus_ledger tests: all passed; real probe", real)
# amendment 5: constants must match the frozen amendment text (deming seq 376)
import re
am5 = (L.RUN1.parent / "prereg" / "contextus-seed-corpus-r1.1-amend-5.md").read_text()
assert "**Per-run stop: 110k**" in am5 and L.PER_RUN_STOP == 110_000, "PER_RUN_STOP differs from amendment 5"
am = (L.RUN1.parent / "prereg" / "contextus-seed-corpus-r1.1-amend-6.md").read_text()
assert "**Opus kill line: 4.65M**" in am and L.OPUS_LINE == 4_650_000, "OPUS_LINE differs from amendment 6"
# amendment 6 boundary from the H1 base (deming seq 437/450): 8 sessions OK, 9 REFUSE
H1 = {"opus_four_field": 3_687_134}
assert L.decide(H1, 8) and not L.decide(H1, 9)
print("opus_ledger amendment-6 binding: passed")
# batch size k (deming seq 382): boundary at k=1 and k=5
for k in (1, 5):
    edge = L.OPUS_LINE - k * L.PER_RUN_STOP
    assert L.decide({"opus_four_field": edge}, k) and not L.decide({"opus_four_field": edge + 1}, k), k
assert not L.decide({"opus_four_field": L.OPUS_LINE - 4 * L.PER_RUN_STOP}, 5)  # k=1 check would pass here
for bad in (0, -1, 2.5):
    try: L.decide({"opus_four_field": 0}, bad); raise SystemExit("bad k accepted")
    except SystemExit as e: assert "positive integer" in str(e), e
print("opus_ledger batch-k boundary: passed")
# CLI honours --k: a batch that cannot fit is refused (exit 3); k=1 on the same state is OK
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    assert L.main(["opus_ledger.py", str(L.RUN1), "--k", "30"]) == 3
    assert L.main(["opus_ledger.py", str(L.RUN1), "--k", "1"]) == 0
    assert L.main(["opus_ledger.py", str(L.RUN1), "--k", "8"]) == 0
    assert L.main(["opus_ledger.py", str(L.RUN1), "--k", "9"]) == 3
print("opus_ledger CLI --k: passed")
