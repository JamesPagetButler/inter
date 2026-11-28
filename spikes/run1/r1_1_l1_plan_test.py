#!/usr/bin/env python3
"""Known-answer + mutation tests for r1_1_l1_plan.py's build_l1_plan(), per
cartan's gate-8 criteria at seq 401 (adapted at seq 404 for the director's
seq-403 per-paper, not per-claim, L1 shape):
  1. the L1 prompt/rubric are byte-unchanged from frozen, sha-matched;
  2. the plan covers exactly the doubted papers, no more and no fewer;
  3. no cross-paper leakage (each call carries only its own paper's input);
  4. execute_plan()/build_call_cmd() are reused unmodified;
  5. a dropped-paper mutant, a wrong-paper-input mutant and a
     dropped-single-doubt mutant are all KILLED.
Pure logic -- no subprocess, no network.
"""
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import r1_1_checker_driver as driver  # noqa: E402
import r1_1_l1_plan as l1plan  # noqa: E402

FIXTURE_DOUBTS = {"PA": [1, 2], "PB": [], "PC": [3, 7]}
FIXTURE_MANIFEST = {
    "PA": ("s5_grader_inputs_A2/PA.grader_input.txt", "sha-PA"),
    "PB": ("s5_grader_inputs_A2/PB.grader_input.txt", "sha-PB"),
    "PC": ("s5_grader_inputs_A2/PC.grader_input.txt", "sha-PC"),
}

CHECKER_PROMPT_PATH = HERE.parent / "prereg" / "contextus-seed-corpus-r1.1-prompts" / "checker-v1.md"
RUBRIC_PATH = HERE / "vocab" / "relation-rubric-v1.txt"
REAL_DOUBTS_PATH = HERE / "s5_r1.1_run" / "verifier_doubts_all_r11.json"
REAL_MANIFEST_PATH = HERE / "s5_grader_inputs_A2_sha256_manifest.txt"


def expect_system_exit(fn, expected_substring: str, label: str) -> None:
    try:
        fn()
    except SystemExit as e:
        msg = str(e)
        if expected_substring not in msg:
            raise AssertionError(f"{label}: SystemExit message {msg!r} does not contain {expected_substring!r}")
    except Exception as e:
        raise AssertionError(
            f"{label}: expected SystemExit containing {expected_substring!r}, "
            f"got {type(e).__name__}: {e} -- this is killed-by-crash, not killed-by-guard"
        )
    else:
        raise AssertionError(f"{label}: expected SystemExit containing {expected_substring!r}, build_l1_plan succeeded")
    print(f"PASS ({label}): rejected with the guard's own SystemExit, containing {expected_substring!r}.")


def _write_doubts(tmp: Path, doubts: dict) -> Path:
    p = tmp / "doubts.json"
    p.write_text(json.dumps(doubts))
    return p


def check_happy_path_and_paper_without_doubts_emits_none() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), FIXTURE_DOUBTS)
        plan = l1plan.build_l1_plan(
            doubts_path, FIXTURE_MANIFEST, Path("grader_inputs"),
            Path("rubric.txt"), "rubric-sha", Path("prompt.txt"), "prompt-sha",
        )
        # PB has zero doubts -- criterion 2: exactly the doubted papers, no more/fewer.
        labels = sorted(c["label"] for c in plan)
        if labels != ["PA", "PC"]:
            raise AssertionError(f"expected exactly [PA, PC] (PB has no doubts), got {labels}")
        if len(plan) != 2:
            raise AssertionError(f"expected 2 plan entries, got {len(plan)}: {plan}")
        if any(c["kind"] != "l1" for c in plan):
            raise AssertionError(f"every entry must be kind=l1: {plan}")
    print("PASS (happy path + paper-without-doubts): PA and PC only, PB (zero doubts) emits nothing.")


def check_run_index_stays_none_not_the_string_l1() -> None:
    """Correction to seq 403's literal run_index="l1" (module docstring):
    checker_v1.py's --run-index is type=int, so the literal string would
    break build_call_cmd's real dispatch. run_index must be None, and
    build_call_cmd must therefore never emit --run-index for an L1 call."""
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), FIXTURE_DOUBTS)
        plan = l1plan.build_l1_plan(
            doubts_path, FIXTURE_MANIFEST, Path("grader_inputs"),
            Path("rubric.txt"), "rubric-sha", Path("prompt.txt"), "prompt-sha",
        )
        for call in plan:
            if call["run_index"] is not None:
                raise AssertionError(f"run_index must be None, not {call['run_index']!r}: {call}")
            cmd = driver.build_call_cmd(call, "out")
            if "--run-index" in cmd:
                raise AssertionError(f"build_call_cmd must not emit --run-index for an L1 call: {cmd}")
    print("PASS (run_index stays None): no literal 'l1' reaches checker_v1.py's type=int --run-index.")


def _cross_paper_leakage_ok(plan: list, manifest: dict) -> bool:
    """Criterion 3: every call's input path/sha must match ITS OWN paper's
    manifest entry, never another paper's."""
    for call in plan:
        relpath, input_sha = manifest[call["label"]]
        if call["input_sha"] != input_sha:
            return False
        if Path(call["input"]).name != Path(relpath).name:
            return False
    return True


def check_no_cross_paper_leakage() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), FIXTURE_DOUBTS)
        plan = l1plan.build_l1_plan(
            doubts_path, FIXTURE_MANIFEST, Path("grader_inputs"),
            Path("rubric.txt"), "rubric-sha", Path("prompt.txt"), "prompt-sha",
        )
        if not _cross_paper_leakage_ok(plan, FIXTURE_MANIFEST):
            raise AssertionError(f"real build_l1_plan output failed its own leakage check: {plan}")
    print("PASS (no cross-paper leakage): every call's input/input_sha matches its own paper's manifest entry.")


def check_dropped_paper_mutant_killed() -> None:
    """Mutation check: a build that silently drops one doubted paper (a
    coverage gap, the kind of thing E4's budget-incomplete reporting was
    written against) must be caught by the exact-coverage assertion."""
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), FIXTURE_DOUBTS)
        plan = l1plan.build_l1_plan(
            doubts_path, FIXTURE_MANIFEST, Path("grader_inputs"),
            Path("rubric.txt"), "rubric-sha", Path("prompt.txt"), "prompt-sha",
        )
        mutant_plan = plan[:-1]  # BUG: drops the last doubted paper
        expected = set(l1plan.load_doubted_papers(doubts_path))
        got = {c["label"] for c in mutant_plan}
        if got == expected:
            raise AssertionError("dropped-paper mutant was not actually different -- rewrite this probe")
    print("PASS (dropped-paper mutant demonstrated killed): a plan missing a doubted paper fails exact-coverage.")


def check_wrong_paper_input_mutant_killed() -> None:
    """Mutation check: a build that mixes up which paper's input/sha a call
    carries (cross-contamination) must be caught by the leakage check."""
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), FIXTURE_DOUBTS)
        plan = l1plan.build_l1_plan(
            doubts_path, FIXTURE_MANIFEST, Path("grader_inputs"),
            Path("rubric.txt"), "rubric-sha", Path("prompt.txt"), "prompt-sha",
        )
        if len(plan) < 2:
            raise AssertionError("fixture must produce at least 2 calls to demonstrate a swap")
        mutant_plan = [dict(c) for c in plan]
        # BUG: swap the two calls' input/input_sha fields (wrong-paper input).
        mutant_plan[0]["input"], mutant_plan[1]["input"] = mutant_plan[1]["input"], mutant_plan[0]["input"]
        mutant_plan[0]["input_sha"], mutant_plan[1]["input_sha"] = mutant_plan[1]["input_sha"], mutant_plan[0]["input_sha"]
        if _cross_paper_leakage_ok(mutant_plan, FIXTURE_MANIFEST):
            raise AssertionError("wrong-paper-input mutant was not caught -- leakage check is not load-bearing")
    print("PASS (wrong-paper-input mutant demonstrated killed): a swapped input/input_sha fails the leakage check.")


def check_dropped_single_doubt_mutant_killed() -> None:
    """Mutation check (cartan seq 404, point 5): a mutant that drops one
    doubt (claim number) from a paper's list can flip that paper from
    "has doubts" to "zero doubts" when it only had one to begin with --
    load_doubted_papers() must be sensitive at single-doubt resolution,
    not just at the whole-paper level."""
    single_doubt_fixture = {"PA": [1, 2], "PB": [5], "PC": [3, 7]}  # PB: exactly one doubt
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), single_doubt_fixture)
        real_papers = set(l1plan.load_doubted_papers(doubts_path))
        if "PB" not in real_papers:
            raise AssertionError("PB has one doubt and must be included")

        mutant_doubts = dict(single_doubt_fixture)
        mutant_doubts["PB"] = []  # BUG: dropped PB's one and only doubt
        mutant_path = _write_doubts(Path(tmp), mutant_doubts)
        mutant_papers = set(l1plan.load_doubted_papers(mutant_path))
        if mutant_papers == real_papers:
            raise AssertionError("dropped-single-doubt mutant was not actually different -- rewrite this probe")
        if "PB" in mutant_papers:
            raise AssertionError("mutant should have dropped PB after its one doubt was removed")
    print("PASS (dropped-single-doubt mutant demonstrated killed): removing a paper's only doubt flips its inclusion, caught by comparing against the real doubts file.")


def check_missing_manifest_paper_refused() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        doubts_path = _write_doubts(Path(tmp), {"PA": [1], "NOT-IN-MANIFEST": [2]})
        expect_system_exit(
            lambda: l1plan.build_l1_plan(
                doubts_path, FIXTURE_MANIFEST, Path("grader_inputs"),
                Path("rubric.txt"), "rubric-sha", Path("prompt.txt"), "prompt-sha",
            ),
            "not in the grader-input manifest",
            "doubted paper missing from manifest",
        )


def check_prompt_rubric_pins_match_canonical() -> None:
    """Criterion 1: the L1 prompt and rubric are byte-unchanged from
    frozen -- their actual on-disk sha256 must equal the hardcoded pins.
    A one-character change to either frozen file flips its sha256, which
    this test would then catch (checker_v1.py's own CANONICAL_PROMPT_SHA/
    CANONICAL_RUBRIC_SHA enforce the same pins again, independently, at
    real-call time)."""
    prompt_sha = hashlib.sha256(CHECKER_PROMPT_PATH.read_bytes()).hexdigest()
    if prompt_sha != l1plan.L1_PROMPT_SHA:
        raise AssertionError(f"checker-v1.md sha {prompt_sha} != pinned {l1plan.L1_PROMPT_SHA}")
    rubric_sha = hashlib.sha256(RUBRIC_PATH.read_bytes()).hexdigest()
    if rubric_sha != l1plan.L1_RUBRIC_SHA:
        raise AssertionError(f"relation-rubric-v1.txt sha {rubric_sha} != pinned {l1plan.L1_RUBRIC_SHA}")
    print("PASS (prompt/rubric pins match canonical): on-disk shas match the hardcoded pins exactly.")


def check_real_doubts_file_builds_expected_plan() -> None:
    """Realism check against the actually-materialized verifier_doubts_all_r11.json
    and the real 20-paper grader-input manifest (qbp-architecture seq 403:
    78 of 367 doubts, across 19 papers)."""
    doubts = json.loads(REAL_DOUBTS_PATH.read_text())
    if len(doubts) != 19:
        raise AssertionError(f"expected 19 doubted papers in the real file, got {len(doubts)}")
    total = sum(len(v) for v in doubts.values())
    if total != 78:
        raise AssertionError(f"expected 78 total doubts in the real file, got {total}")

    manifest = driver.load_manifest(REAL_MANIFEST_PATH)
    plan = l1plan.build_l1_plan(
        REAL_DOUBTS_PATH, manifest, HERE / "s5_grader_inputs_A2",
        RUBRIC_PATH, l1plan.L1_RUBRIC_SHA, CHECKER_PROMPT_PATH, l1plan.L1_PROMPT_SHA,
    )
    if len(plan) != 19:
        raise AssertionError(f"expected 19 L1 plan entries, got {len(plan)}")
    if sorted(c["label"] for c in plan) != sorted(doubts):
        raise AssertionError("L1 plan paper labels don't match the real doubts file's paper set")
    if not _cross_paper_leakage_ok(plan, manifest):
        raise AssertionError("real L1 plan failed cross-paper leakage check")
    for call in plan:
        cmd = driver.build_call_cmd(call, str(HERE / l1plan.L1_OUT_DIR_NAME))
        if "--run-index" in cmd:
            raise AssertionError(f"real plan entry unexpectedly emits --run-index: {cmd}")
    print("PASS (real doubts file): 19 papers / 78 doubts, plan matches exactly, no leakage, build_call_cmd compatible.")


def check_execute_plan_reused_unmodified() -> None:
    """Criterion 4: execute_plan()/build_call_cmd() are the SAME functions
    r1_1_checker_driver.py's own tests exercise for double_graded entries --
    this module imports them, never redefines or monkeypatches them."""
    import inspect

    if l1plan.driver.execute_plan is not driver.execute_plan:
        raise AssertionError("r1_1_l1_plan.py must reuse driver.execute_plan unmodified")
    if l1plan.driver.build_call_cmd is not driver.build_call_cmd:
        raise AssertionError("r1_1_l1_plan.py must reuse driver.build_call_cmd unmodified")
    src = inspect.getsource(l1plan)
    if "def execute_plan" in src or "def build_call_cmd" in src:
        raise AssertionError("r1_1_l1_plan.py must not redefine execute_plan/build_call_cmd")
    print("PASS (execute_plan reused unmodified): r1_1_l1_plan.py imports, never redefines, the shared functions.")


def check_out_dir_name_is_under_round_1_1_guard_root() -> None:
    """L1_OUT_DIR_NAME must satisfy require_round_1_1_out_dir's s5_r1.1_*
    pattern, same shared Gemini token-budget root as checker/probe."""
    out_dir = HERE / l1plan.L1_OUT_DIR_NAME
    checked = driver.require_round_1_1_out_dir(out_dir, HERE)
    if checked != out_dir:
        raise AssertionError(f"L1 out dir {out_dir} not accepted by the round-1.1 guard: got {checked}")
    print(f"PASS (out dir under guard root): {l1plan.L1_OUT_DIR_NAME} matches s5_r1.1_* and shares the token budget.")


def main() -> int:
    check_happy_path_and_paper_without_doubts_emits_none()
    check_run_index_stays_none_not_the_string_l1()
    check_no_cross_paper_leakage()
    check_dropped_paper_mutant_killed()
    check_wrong_paper_input_mutant_killed()
    check_dropped_single_doubt_mutant_killed()
    check_missing_manifest_paper_refused()
    check_prompt_rubric_pins_match_canonical()
    check_real_doubts_file_builds_expected_plan()
    check_execute_plan_reused_unmodified()
    check_out_dir_name_is_under_round_1_1_guard_root()
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
