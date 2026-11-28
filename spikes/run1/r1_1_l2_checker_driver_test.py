#!/usr/bin/env python3
"""Known-answer test for r1_1_l2_checker_driver.py's build_plan() against
the real, frozen plan directory (amendment 6, s5_r1.1_l2/plan/), plus
reuse-by-identity and mutation checks. Pure logic, no subprocess, no
network.
"""
import inspect
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import r1_1_checker_driver as checker_driver  # noqa: E402
import r1_1_l2_checker_driver as l2driver  # noqa: E402

REAL_PLAN_DIR = HERE / "s5_r1.1_l2" / "plan"


def check_reused_by_identity() -> None:
    if l2driver.driver.execute_plan is not checker_driver.execute_plan:
        raise AssertionError("r1_1_l2_checker_driver does not reuse r1_1_checker_driver.execute_plan by identity")
    if l2driver.driver.build_call_cmd is not checker_driver.build_call_cmd:
        raise AssertionError("r1_1_l2_checker_driver does not reuse r1_1_checker_driver.build_call_cmd by identity")
    src = inspect.getsource(l2driver)
    if "def execute_plan" in src or "def build_call_cmd" in src:
        raise AssertionError("r1_1_l2_checker_driver redefines execute_plan or build_call_cmd instead of reusing them")
    print("PASS (reused by identity): execute_plan and build_call_cmd are the same function objects as "
          "r1_1_checker_driver's, and are never redefined in this module's source.")


def check_real_plan_happy_path() -> None:
    plan = l2driver.build_plan(REAL_PLAN_DIR)
    if len(plan) != 5:
        raise AssertionError(f"expected 5 L2 checker sessions, got {len(plan)}: {[c['label'] for c in plan]}")

    expected_labels = [f"session_{k}.checker" for k in (1, 2, 3, 4, 5)]
    got_labels = [c["label"] for c in plan]
    if got_labels != expected_labels:
        raise AssertionError(f"session labels wrong or out of order: {got_labels} != {expected_labels}")

    for call in plan:
        if call["kind"] != "l2_checker":
            raise AssertionError(f"wrong kind: {call}")
        if call["run_index"] is not None:
            raise AssertionError(f"L2 checker calls must have run_index=None: {call}")
        if call["prompt_sha"] != l2driver.L2_COMPOSED_PROMPT_SHA:
            raise AssertionError(f"wrong prompt_sha: {call}")
        if call["rubric_sha"] != l2driver.RUBRIC_SHA:
            raise AssertionError(f"wrong rubric_sha: {call}")
        if call["script"] != str(l2driver.L2_CHECKER):
            raise AssertionError(f"wrong script: {call}")
        if not Path(call["input"]).is_file():
            raise AssertionError(f"input file does not exist: {call['input']}")
        actual_input_sha = l2driver.sha256_of_file(Path(call["input"]))
        if actual_input_sha != call["input_sha"]:
            raise AssertionError(f"input sha mismatch for {call['label']}: {actual_input_sha} != {call['input_sha']}")

    print(f"PASS (real plan happy path): 5 L2 checker sessions built from the real plan dir, "
          f"labels {got_labels}, every input sha independently verified.")


def check_build_call_cmd_points_at_l2_checker() -> None:
    plan = l2driver.build_plan(REAL_PLAN_DIR)
    cmd = checker_driver.build_call_cmd(plan[0], "some_out_dir")
    if cmd[2] != str(l2driver.L2_CHECKER):
        raise AssertionError(f"build_call_cmd (reused) did not dispatch l2_checker_v1.py for an L2 plan entry: {cmd}")
    if "--run-index" in cmd:
        raise AssertionError(f"--run-index should not appear for an L2 checker call (run_index=None): {cmd}")
    print("PASS (build_call_cmd points at l2_checker_v1.py): the reused build_call_cmd correctly dispatches "
          "l2_checker_v1.py, not checker_v1.py, for an L2 plan entry via the 'script' override.")


def check_plan_manifest_integrity_mutant_killed() -> None:
    """A tampered plan file (one byte flipped) must be caught by
    load_plan_manifest's independent sha check before any call is built --
    demonstrated by showing the real check rejects it."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_plan = Path(tmp) / "plan"
        tmp_plan.mkdir()
        real_manifest = json.loads((REAL_PLAN_DIR / "manifest.json").read_text())
        (tmp_plan / "manifest.json").write_bytes((REAL_PLAN_DIR / "manifest.json").read_bytes())
        for name in real_manifest["files"]:
            (tmp_plan / name).write_bytes((REAL_PLAN_DIR / name).read_bytes())
        # Tamper one byte of session_1.items.txt -- its sha no longer
        # matches manifest.json's pinned value for that file.
        tampered = (tmp_plan / "session_1.items.txt").read_bytes()
        tampered = tampered[:-1] + bytes([tampered[-1] ^ 0xFF])
        (tmp_plan / "session_1.items.txt").write_bytes(tampered)

        try:
            l2driver.load_plan_manifest(tmp_plan)
        except SystemExit as e:
            if "session_1.items.txt" not in str(e):
                raise AssertionError(f"rejected, but not naming the tampered file: {e}")
        else:
            raise AssertionError("load_plan_manifest did NOT reject a tampered plan file -- integrity check is dead")
    print("PASS (plan manifest integrity mutant killed): a tampered plan file is caught by name before any "
          "call is built.")


def check_dropped_session_mutant_killed() -> None:
    """A sessions.json missing one session key must produce fewer plan
    entries, never silently 5 -- demonstrated with a 2-session synthetic
    plan dir built from real session file bytes."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_plan = Path(tmp) / "plan"
        tmp_plan.mkdir()
        real_sessions = json.loads((REAL_PLAN_DIR / "sessions.json").read_text())
        two_session_fixture = {"1": real_sessions["1"], "2": real_sessions["2"]}
        (tmp_plan / "sessions.json").write_text(json.dumps(two_session_fixture))
        for name in ("session_1.items.txt", "session_2.items.txt"):
            (tmp_plan / name).write_bytes((REAL_PLAN_DIR / name).read_bytes())
        import hashlib
        manifest = {
            "files": {
                name: hashlib.sha256((tmp_plan / name).read_bytes()).hexdigest()
                for name in ("session_1.items.txt", "session_2.items.txt")
            }
        }
        (tmp_plan / "manifest.json").write_text(json.dumps(manifest))

        real_plan = l2driver.build_plan(tmp_plan)
        if len(real_plan) != 2:
            raise AssertionError(f"expected 2 sessions from the 2-session fixture, got {len(real_plan)}")

        mutant_sessions = dict(two_session_fixture)
        del mutant_sessions["2"]  # BUG: dropped session 2
        (tmp_plan / "sessions.json").write_text(json.dumps(mutant_sessions))
        mutant_plan = l2driver.build_plan(tmp_plan)
        if len(mutant_plan) == len(real_plan):
            raise AssertionError("dropped-session mutant was not actually different -- rewrite this probe")
        if len(mutant_plan) != 1:
            raise AssertionError(f"mutant should have produced exactly 1 session after dropping session 2, got {len(mutant_plan)}")
    print("PASS (dropped session mutant killed): a sessions.json missing a session key correctly shrinks the "
          "plan, confirmed against a real 2-session fixture.")


def main() -> int:
    check_reused_by_identity()
    check_real_plan_happy_path()
    check_build_call_cmd_points_at_l2_checker()
    check_plan_manifest_integrity_mutant_killed()
    check_dropped_session_mutant_killed()
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
