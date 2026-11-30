#!/usr/bin/env python3
"""L2 checker call script (round 1.1, amendment 6 H4/H5; inter#224).

Sibling of checker_v1.py, reusing its request/call/usage plumbing by
import -- never redefined (build_request, _get_client, MODEL,
usage_fields_of, usage_sums_of, sha256_of, rubric_id_line_of). Only the
canonical prompt pin differs: checker_v1.py's own validate_and_prepare()
hardcodes CANONICAL_PROMPT_SHA to the bare checker-v1.md pin and explicitly
refuses a --prompt-sha override that disagrees with it (qbp-architecture
seq 329) -- by design, not an oversight, so passing the L2-composed prompt
through checker_v1.py's own `grade` subcommand is structurally impossible
without weakening that guard. This script exists instead, with its own
canonical pin for the L2-composed prompt (amendment 6 H5):

  checker-v1.md bytes + l2-addendum-v1.md bytes, concatenated with no
  separator -- the frozen H5 composition rule.

No grade-line parsing happens here, by design, same as checker_v1.py's own
cmd_grade: parse_grade_lines is never called at call time. H7's repair
(fence + backslash) and the frozen parser run later, offline, inside
l2_ingest.py (amendment 6 H8, director's frozen component) directly
against the answer_RAW.txt this script writes. This mirrors checker_v1.py's
own call/parse separation, so meta.json is written whenever this script's
OWN call outcome is known, regardless of what l2_ingest later makes of the
answer text -- including a parts-extraction failure (deming RCA R5, seq
562: fixed by reusing checker.usage_snapshot_of, which never touches
candidates[0].content.parts, so a meta.json is written on every outcome,
not only on success).

Output naming: --label must be exactly "session_<k>.checker" so the
written session_<k>.checker.answer_RAW.txt matches l2_ingest.py's L2_FILES
layout exactly (L2_FILES["checker"] = "session_{k}.checker.answer_RAW.txt").

CLI mirrors checker_v1.py's `grade` subcommand exactly (same flag names),
so r1_1_checker_driver.build_call_cmd's "script" override (seq 471 build)
can point at either script interchangeably.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import checker_v1 as checker  # noqa: E402

# L2 checker composed-prompt pin (amendment 6 H5): sha256(checker-v1.md
# bytes + l2-addendum-v1.md bytes), no separator. Independently verified
# against the materialized files in l2_checker_v1_test.py.
CANONICAL_L2_CHECKER_PROMPT_SHA = (
    "063d63161646733c42f6d42de200edd6922c24514fd95ce29b0253adaf43aa68"
)

# Distinct rater tag from "gemini-checker-v1" (checker_v1.RATER), so the
# shared token guard's cumulative_gemini_spend() (which only filters on a
# "gemini" prefix, qbp-architecture seq 357) still counts these calls, and
# so an L2 checker meta is never confused with an L1/checker/audit one when
# reading s5_r1.1_* dirs by hand.
RATER = "gemini-l2-checker-v1"


def validate_and_prepare_l2(
    prompt_text: str,
    rubric_text: str,
    input_text: str,
    prompt_sha_expected: str | None,
    rubric_sha_expected: str | None,
    input_sha_expected: str | None,
) -> dict:
    """Same shape and the same no-override-replaces-the-pin discipline as
    checker_v1.validate_and_prepare (qbp-architecture seq 329), pinned to
    the L2-composed checker prompt instead of the bare checker-v1.md pin.
    The rubric pin is checker_v1.CANONICAL_RUBRIC_SHA, unchanged -- L2 uses
    the same rubric as every earlier round-1.1 stage (amendment 6 H4)."""
    if prompt_sha_expected is not None and prompt_sha_expected != CANONICAL_L2_CHECKER_PROMPT_SHA:
        raise SystemExit(
            f"--prompt-sha override does not match the canonical L2 checker pin: got "
            f"{prompt_sha_expected}, canonical {CANONICAL_L2_CHECKER_PROMPT_SHA}"
        )
    prompt_sha = checker.sha256_of(prompt_text)
    if prompt_sha != CANONICAL_L2_CHECKER_PROMPT_SHA:
        raise SystemExit(f"prompt sha mismatch: got {prompt_sha}, expected {CANONICAL_L2_CHECKER_PROMPT_SHA}")

    if rubric_sha_expected is not None and rubric_sha_expected != checker.CANONICAL_RUBRIC_SHA:
        raise SystemExit(
            f"--rubric-sha override does not match the canonical pin: got "
            f"{rubric_sha_expected}, canonical {checker.CANONICAL_RUBRIC_SHA}"
        )
    rubric_sha = checker.sha256_of(rubric_text)
    if rubric_sha != checker.CANONICAL_RUBRIC_SHA:
        raise SystemExit(f"rubric sha mismatch: got {rubric_sha}, expected {checker.CANONICAL_RUBRIC_SHA}")

    input_sha = checker.sha256_of(input_text)
    if input_sha_expected and input_sha != input_sha_expected:
        raise SystemExit(f"input sha mismatch: got {input_sha}, expected {input_sha_expected}")

    request_text = checker.build_request(prompt_text, rubric_text, input_text)
    return {
        "prompt_sha": prompt_sha,
        "rubric_sha": rubric_sha,
        "input_sha": input_sha,
        "request_text": request_text,
        "request_sha": checker.sha256_of(request_text),
        "rubric_id_line": checker.rubric_id_line_of(rubric_text),
    }


def cmd_grade(args) -> int:
    prompt_path = Path(args.prompt)
    rubric_path = Path(args.rubric)
    input_path = Path(args.input)
    prompt_text = prompt_path.read_text()
    rubric_text = rubric_path.read_text()
    input_text = input_path.read_text()

    prepared = validate_and_prepare_l2(
        prompt_text, rubric_text, input_text, args.prompt_sha, args.rubric_sha, args.input_sha
    )
    prompt_sha = prepared["prompt_sha"]
    rubric_sha = prepared["rubric_sha"]
    input_sha = prepared["input_sha"]
    request_text = prepared["request_text"]
    request_sha = prepared["request_sha"]
    rubric_id_line = prepared["rubric_id_line"]

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    run_suffix = f".run{args.run_index}" if args.run_index is not None else ""
    stem = f"{args.label}{run_suffix}"

    existing = sorted(out_dir.glob(f"{stem}.*"))
    if existing:
        raise SystemExit(
            f"refusing to overwrite existing output for {stem}: {existing}"
        )

    (out_dir / f"{stem}.request_SENT.txt").write_text(request_text)
    (out_dir / f"{stem}.request_SENT.sha256.txt").write_text(request_sha + "\n")

    client = checker._get_client()
    from google.genai.types import GenerateContentConfig, ThinkingConfig  # type: ignore

    try:
        response = client.models.generate_content(
            model=checker.MODEL,
            contents=request_text,
            config=GenerateContentConfig(
                thinking_config=ThinkingConfig(thinking_budget=10000, include_thoughts=True)
            ),
        )
    except Exception as e:
        (out_dir / f"{stem}.CALL_FAILED.txt").write_text(f"{type(e).__name__}: {e}")
        return 1

    try:
        raw_dump = response.model_dump_json()
    except Exception as e:
        raw_dump = f"<model_dump_json failed: {type(e).__name__}: {e}>"
    (out_dir / f"{stem}.response_RAW.json").write_text(raw_dump)

    snapshot = checker.usage_snapshot_of(response)
    finish_reason = snapshot["finish_reason"]

    def meta_dict(parse_outcome: str) -> dict:
        return {
            "label": args.label,
            "run_index": args.run_index,
            "model": checker.MODEL,
            "thinking_budget": 10000,
            "prompt_sha": prompt_sha,
            "rubric_sha": rubric_sha,
            "input_sha": input_sha,
            "request_sha": request_sha,
            "rubric_id_line": rubric_id_line,
            "finish_reason": snapshot["finish_reason"],
            "thought_tokens": snapshot["thought_tokens"],
            "usage": snapshot["usage"],
            "usage_sums": snapshot["usage_sums"],
            "rater": RATER,
            "parse_outcome": parse_outcome,
        }

    try:
        answer_parts, thought_parts = [], []
        for part in response.candidates[0].content.parts:
            text = getattr(part, "text", None) or ""
            (thought_parts if getattr(part, "thought", False) else answer_parts).append(text)
        answer_text = "\n".join(answer_parts)
        thought_text = "\n".join(thought_parts)
    except Exception as e:
        (out_dir / f"{stem}.PARSE_FAILED.txt").write_text(
            f"{type(e).__name__}: {e} -- see {stem}.response_RAW.json"
        )
        # R5 fix (deming RCA, seq 562): still write a meta.json, from the
        # usage snapshot taken above, so these tokens are visible to
        # cumulative_gemini_spend() without a hand-maintained addendum.
        (out_dir / f"{stem}.meta.json").write_text(
            json.dumps(meta_dict("PARTS_EXTRACTION_FAILED"), indent=2)
        )
        return 0

    (out_dir / f"{stem}.answer_RAW.txt").write_text(answer_text)
    (out_dir / f"{stem}.thoughts_RAW.txt").write_text(thought_text)
    (out_dir / f"{stem}.meta.json").write_text(json.dumps(meta_dict("OK"), indent=2))
    print(f"OK: {stem} finish_reason={finish_reason}")
    return 0


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)

    p_grade = sub.add_parser("grade")
    p_grade.add_argument("--prompt", required=True)
    p_grade.add_argument("--prompt-sha")
    p_grade.add_argument("--rubric", required=True)
    p_grade.add_argument("--rubric-sha")
    p_grade.add_argument("--input", required=True)
    p_grade.add_argument("--input-sha")
    p_grade.add_argument("--label", required=True)
    p_grade.add_argument("--run-index", type=int, default=None)
    p_grade.add_argument("--out-dir", required=True)
    p_grade.set_defaults(func=cmd_grade)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
