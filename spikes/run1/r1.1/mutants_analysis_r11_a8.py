import shutil, subprocess, sys, tempfile
from pathlib import Path
src = Path(sys.argv[1]); r11 = src.parent
M = [
 ("a: kappa on all dg incl. missing", 'both = [c for c in dg if c in ver and c in chk_all]', 'both = [c for c in dg if c in chk_all]'),
 ("b: verifier gap check removed", 'must(miss_v == sorted(c for c in rows if c[0] in excl_v), f"verifier gaps != named exclusions: {miss_v[:5]}")', 'pass'),
 ("c: named-exclusion presence ignored", 'miss_v == sorted(c for c in rows if c[0] in excl_v)', 'set(miss_v) <= set(c for c in rows if c[0] in excl_v)'),
 ("d: void not propagated", '        g2 = "void"\n', '        pass\n'),
 ("e: partial audit counted as gate", 'g2 = (conf >= 17) if len(usable) == 20 else None', 'g2 = (conf >= 17)'),
]
for name, a, b in M:
    d = Path(tempfile.mkdtemp()); run1 = d / "run1"; shutil.copytree(r11.parent, run1, ignore=shutil.ignore_patterns('.git', 's5_*', '__pycache__'))
    for x in r11.parent.glob('s5_*'):
        (run1 / x.name).symlink_to(x)
    f = run1 / "r1.1" / "analysis_r11_a8.py"; s = f.read_text(); assert s.count(a) == 1, name; f.write_text(s.replace(a, b))
    p = subprocess.run([sys.executable, "test_analysis_r11_a8.py"], cwd=run1 / "r1.1", capture_output=True, text=True)
    print("KILLED" if p.returncode else "SURVIVED", "|", name)
