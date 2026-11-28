#!/usr/bin/env python3
"""L1 plan builder for round 1.1 (qbp-architecture seq 403): the verifier
doubts phase. One fresh checker_v1.py `grade` call per paper that has at
least one entry in verifier_doubts_all_r11.json, full grader-input text,
same frozen checker prompt/rubric pins and grader-input shas as the
double-graded dispatch (r1_1_checker_driver.py, 4448e85, unmodified) --
only the doubted claims' grades get read back out of each call's full-input
grade. checker_v1.py's own module docstring already lists "L1 doubt
escalations, full grader-input text, same input form as the 120-item
calls" as one of its three callers (live-test seq 5270), so this is not a
new rater mode -- it's a new SELECTION of papers over the existing `grade`
subcommand.

Reuses r1_1_checker_driver.build_call_cmd / execute_plan unmodified: see
r1_1_l1_plan_test.py for the plan-shape, pin and reuse assertions.

Correction to seq 403's literal spec: run_index stays None here, not the
string "l1". checker_v1.py's `--run-index` is `type=int`
(argparse) -- build_call_cmd's `cmd += ["--run-index", str(call["run_index"])]`
would thread the literal text "l1" straight into that argparse argument,
which argparse rejects before any request is built. kind="l1" already
carries the distinction on its own: it's metadata build_call_cmd/
execute_plan never read (they don't branch on "kind" at all), so leaving
it there and setting run_index=None -- the same convention double_graded
entries use -- costs nothing and keeps execute_plan() genuinely unmodified,
rather than breaking on the first real dispatch the way amendment 5's E1/E3
gaps did. Flagged back to the director at seq 404.
"""
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import r1_1_checker_driver as driver  # noqa: E402

# Same production pins r1_1_checker_driver.py's build_plan() threads through
# for the double-graded calls (CANONICAL_RUBRIC_SHA / CANONICAL_PROMPT_SHA
# in checker_v1.py, which enforces them for real at call time regardless of
# what's passed here -- these are just the plan-builder's own copies, never
# re-derived by trusting the caller).
L1_RUBRIC_SHA = "f950c385c016e8c0b23b6e8e8941d0448fcb049a31eb7fa404f3ed7f1b4eed23"
L1_PROMPT_SHA = "cc4c6c2fd740cac29829921c9d1f0ecbef50b85668137ff9dca021a096ac8803"

L1_OUT_DIR_NAME = "s5_r1.1_l1"


def load_doubted_papers(doubts_path: Path) -> list:
    """Sorted paper_ids with >=1 entry in the doubts file. Structure is
    {paper_id: [claim_n, ...]}, per verifier_doubts_all_r11.json -- a
    paper_id mapped to an empty list emits no plan entry (seq 403's "a
    paper without doubts emits none")."""
    doubts = json.loads(doubts_path.read_text())
    return sorted(p for p, claims in doubts.items() if claims)


def build_l1_plan(
    doubts_path: Path,
    manifest: dict,
    grader_inputs_dir: Path,
    rubric_path: Path,
    rubric_sha: str,
    prompt_path: Path,
    prompt_sha: str,
) -> list:
    doubted_papers = load_doubted_papers(doubts_path)
    missing = [p for p in doubted_papers if p not in manifest]
    if missing:
        raise SystemExit(f"doubted paper(s) not in the grader-input manifest: {missing}")

    plan = []
    for paper_id in doubted_papers:
        relpath, input_sha = manifest[paper_id]
        plan.append(
            {
                "kind": "l1",
                "label": paper_id,
                "run_index": None,
                "prompt": str(prompt_path),
                "prompt_sha": prompt_sha,
                "rubric": str(rubric_path),
                "rubric_sha": rubric_sha,
                "input": str(grader_inputs_dir / Path(relpath).name),
                "input_sha": input_sha,
            }
        )
    return plan


def print_l1_plan(plan: list) -> None:
    print(f"L1 plan: {len(plan)} calls, one per doubted paper.")
    for call in plan:
        print(f"  [{call['kind']}] {call['label']}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--doubts", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--grader-inputs-dir", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--prompt-sha", default=L1_PROMPT_SHA)
    parser.add_argument("--rubric", required=True)
    parser.add_argument("--rubric-sha", default=L1_RUBRIC_SHA)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument(
        "--execute",
        action="store_true",
        help="actually invoke checker_v1.py; default is plan-only (nothing paid runs)",
    )
    parser.add_argument(
        "--gemini-token-budget", type=int, default=driver.GEMINI_TOKEN_BUDGET_DEFAULT
    )
    args = parser.parse_args()

    manifest = driver.load_manifest(Path(args.manifest))
    plan = build_l1_plan(
        Path(args.doubts),
        manifest,
        Path(args.grader_inputs_dir),
        Path(args.rubric),
        args.rubric_sha,
        Path(args.prompt),
        args.prompt_sha,
    )
    print_l1_plan(plan)

    if not args.execute:
        print("Plan-only (pass --execute to actually call checker_v1.py). Nothing paid ran.")
        return 0

    return driver.execute_plan(plan, args.out_dir, args.gemini_token_budget)


if __name__ == "__main__":
    sys.exit(main())
