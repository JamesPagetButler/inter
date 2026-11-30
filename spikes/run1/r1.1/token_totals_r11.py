"""Round 1.1 token totals of record (cartan seq 550 item 4).
Opus: opus_ledger.py's own output. Gemini: the pinned shared guard's own
cumulative_gemini_spend(), run on an export of the state-of-record ref, plus the
PARSE_FAILED addendum (the guard can't see those calls; amend-6 H1). No re-implementation.
Usage: token_totals_r11.py <repo> <ref>"""
import io, json, subprocess, sys, tarfile, tempfile
from pathlib import Path
repo, ref = sys.argv[1], sys.argv[2]
git = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True).stdout
opus = json.loads(subprocess.run([sys.executable, str(Path(__file__).with_name("opus_ledger.py"))],
                                 check=True, capture_output=True, text=True).stdout.strip().splitlines()[-1])
d = Path(tempfile.mkdtemp())
tarfile.open(fileobj=io.BytesIO(git("archive", ref, "spikes/run1"))).extractall(d)
run1 = d / "spikes" / "run1"
sys.path.insert(0, str(run1))
import r1_1_checker_driver as guard  # noqa: E402  (the pinned guard at <ref>)
g = guard.cumulative_gemini_spend(run1)
add = json.loads((run1 / "s5_r1.1_run" / "parse_failed_token_addendum_r11.json").read_text())["total_three_field"]
print(json.dumps({"ref": git("rev-parse", "--short", ref).decode().strip(),
                  "opus_four_field": opus, "opus_line": 4_650_000,
                  "gemini": {"guard": g, "parse_failed_addendum_three_field": add,
                             "three_field_total": g["three_field"] + add, "line": 2_100_000}}, indent=1, sort_keys=True))
