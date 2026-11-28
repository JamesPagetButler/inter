#!/usr/bin/env python3
"""L2 checker plan+execute driver (round 1.1, amendment 6 H4/H5; inter#224).

Builds the 5 L2 checker calls (one per paper-group session, amendment 6
H4) from the frozen plan directory (sessions.json + manifest.json, written
by the director's l2_build.py and gate-8-checked at cartan seq 451/463/469)
and the composed L2 checker prompt (l2_checker_prompt_v1.md, amendment 6
H5), then either prints the plan (default) or executes it.

Reuses r1_1_checker_driver.execute_plan and .build_call_cmd BY IDENTITY,
never redefined (contextus-spike seq 471) -- the only extension needed was
build_call_cmd's additive call["script"] override added in the same
module, which every plan entry here sets to l2_checker_v1.py so execute_plan
dispatches the L2-pinned call script instead of checker_v1.py, with zero
change to execute_plan's own code or to any existing (L1/checker) caller.

Output lands in --out-dir, which should be the L2 plan's sibling output
directory (s5_r1.1_l2/, not s5_r1.1_l2/plan/) so l2_ingest.py's fixed
layout finds session_<k>.checker.answer_RAW.txt alongside the director's
own session_<k>.verifier.out files for the same session.

Plan-only by default. Nothing paid has run for L2 as of this build: gate
7 (deming, seq 437/441/450/464) and gate 8 (cartan, seq 451/463/469) are
both signed for the frozen amendment, but no Gemini L2 call has been
dispatched yet. Per deming's seq 428 interim ruling, a hand check (guard +
parse_failed_token_addendum_r11.json total + k x per-call max <= the
amendment 6 H2 line) must be posted on the bus before this plan is ever
executed for real.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import r1_1_checker_driver as driver  # noqa: E402

L2_CHECKER = HERE / "l2_checker_v1.py"
L2_COMPOSED_PROMPT = HERE / "l2_checker_prompt_v1.md"
L2_COMPOSED_PROMPT_SHA = "063d63161646733c42f6d42de200edd6922c24514fd95ce29b0253adaf43aa68"
RUBRIC_PATH = HERE / "vocab" / "relation-rubric-v1.txt"
RUBRIC_SHA = "f950c385c016e8c0b23b6e8e8941d0448fcb049a31eb7fa404f3ed7f1b4eed23"


def sha256_of_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_plan_manifest(plan_dir: Path) -> dict:
    """Verifies every plan file's sha against manifest.json -- the
    director's own gate-8 integrity property, re-checked here
    independently before any call is built, never trusted blindly."""
    manifest = json.loads((plan_dir / "manifest.json").read_text())
    for name, expected_sha in manifest["files"].items():
        actual = sha256_of_file(plan_dir / name)
        if actual != expected_sha:
            raise SystemExit(f"plan file {name}: sha {actual} != manifest {expected_sha}")
    return manifest


def build_plan(
    plan_dir: Path,
    prompt_path: Path = L2_COMPOSED_PROMPT,
    prompt_sha: str = L2_COMPOSED_PROMPT_SHA,
    rubric_path: Path = RUBRIC_PATH,
    rubric_sha: str = RUBRIC_SHA,
    script: Path = L2_CHECKER,
) -> list:
    manifest = load_plan_manifest(plan_dir)
    sessions = json.loads((plan_dir / "sessions.json").read_text())
    session_keys = sorted(sessions, key=int)

    plan = []
    for k in session_keys:
        items_filename = f"session_{k}.items.txt"
        if items_filename not in manifest["files"]:
            raise SystemExit(f"session {k}'s items file {items_filename} is not in the plan manifest")
        input_sha = manifest["files"][items_filename]
        plan.append(
            {
                "kind": "l2_checker",
                "label": f"session_{k}.checker",
                "run_index": None,
                "prompt": str(prompt_path),
                "prompt_sha": prompt_sha,
                "rubric": str(rubric_path),
                "rubric_sha": rubric_sha,
                "input": str(plan_dir / items_filename),
                "input_sha": input_sha,
                "script": str(script),
            }
        )
    return plan


def print_plan(plan: list) -> None:
    print(f"Plan: {len(plan)} L2 checker calls.")
    for call in plan:
        print(f"  [{call['kind']}] {call['label']} input={call['input']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument(
        "--execute",
        action="store_true",
        help="actually invoke l2_checker_v1.py; default is plan-only (nothing paid runs)",
    )
    parser.add_argument(
        "--gemini-token-budget",
        type=int,
        default=driver.GEMINI_TOKEN_BUDGET_DEFAULT,
        help="cumulative three-field Gemini token budget (amendment 6 H2: 2,100,000)",
    )
    args = parser.parse_args()

    plan = build_plan(Path(args.plan_dir))
    print_plan(plan)

    if not args.execute:
        print("Plan-only (pass --execute to actually call l2_checker_v1.py). Nothing paid ran.")
        return 0

    return driver.execute_plan(plan, args.out_dir, args.gemini_token_budget)


if __name__ == "__main__":
    sys.exit(main())
