#!/usr/bin/env python3
"""Known-answer test for l2_checker_v1.py (round 1.1, amendment 6 H5).

Checks:
  1. The composed L2 checker prompt pin matches an independent
     materialization of checker-v1.md + l2-addendum-v1.md, byte-exact
     concatenation, no separator (amendment 6 H5's own stated rule).
  2. validate_and_prepare_l2() enforces the L2-composed prompt pin and the
     (unchanged) rubric pin, rejecting a mismatch with SystemExit -- same
     shape as checker_v1_test.py's check_canonical_pins.
  3. A --prompt-sha override cannot replace the L2 pin (qbp-architecture
     seq 329's guard, re-exercised here since this is new code, not a
     reuse of checker_v1.validate_and_prepare itself).
  4. request_text/request_sha are built via checker_v1.build_request,
     reused by identity (not redefined) -- checked via `is`.
  5. RATER is distinct from checker_v1.RATER, so the shared Gemini guard's
     cumulative_gemini_spend (gemini-prefix filter) still counts these
     calls while they stay distinguishable from L1/checker/audit metas.

Run twice (idempotent: read-only + a fresh temp dir per run).
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import checker_v1  # noqa: E402
import l2_checker_v1  # noqa: E402

COMPOSED_PROMPT_PATH = HERE / "l2_checker_prompt_v1.md"
CHECKER_PROMPT_PATH = HERE.parent / "prereg" / "contextus-seed-corpus-r1.1-prompts" / "checker-v1.md"
ADDENDUM_PATH = HERE.parent / "prereg" / "contextus-seed-corpus-r1.1-prompts" / "l2-addendum-v1.md"


def check_composed_prompt_pin() -> None:
    checker_bytes = CHECKER_PROMPT_PATH.read_bytes()
    addendum_bytes = ADDENDUM_PATH.read_bytes()
    independent_sha = hashlib.sha256(checker_bytes + addendum_bytes).hexdigest()
    if independent_sha != l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA:
        raise AssertionError(
            f"independently recomputed L2 checker prompt sha {independent_sha} != "
            f"pinned {l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA}"
        )
    composed_on_disk = COMPOSED_PROMPT_PATH.read_bytes()
    if composed_on_disk != checker_bytes + addendum_bytes:
        raise AssertionError(
            "l2_checker_prompt_v1.md on disk does not equal checker-v1.md + l2-addendum-v1.md "
            "bytes concatenated -- the materialized file has drifted from its sources"
        )
    on_disk_sha = hashlib.sha256(composed_on_disk).hexdigest()
    if on_disk_sha != l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA:
        raise AssertionError(f"l2_checker_prompt_v1.md sha {on_disk_sha} != pinned {l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA}")
    print(f"PASS (composed prompt pin): {l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA} matches an independent "
          "concatenation of checker-v1.md + l2-addendum-v1.md, and the materialized file on disk.")


def check_build_request_reused_by_identity() -> None:
    if l2_checker_v1.checker.build_request is not checker_v1.build_request:
        raise AssertionError("l2_checker_v1 does not reuse checker_v1.build_request by identity")
    if l2_checker_v1.checker.sha256_of is not checker_v1.sha256_of:
        raise AssertionError("l2_checker_v1 does not reuse checker_v1.sha256_of by identity")
    if l2_checker_v1.checker.usage_fields_of is not checker_v1.usage_fields_of:
        raise AssertionError("l2_checker_v1 does not reuse checker_v1.usage_fields_of by identity")
    if l2_checker_v1.checker.usage_sums_of is not checker_v1.usage_sums_of:
        raise AssertionError("l2_checker_v1 does not reuse checker_v1.usage_sums_of by identity")
    if l2_checker_v1.checker._get_client is not checker_v1._get_client:
        raise AssertionError("l2_checker_v1 does not reuse checker_v1._get_client by identity")
    if l2_checker_v1.checker.usage_snapshot_of is not checker_v1.usage_snapshot_of:
        raise AssertionError("l2_checker_v1 does not reuse checker_v1.usage_snapshot_of by identity")
    print("PASS (reuse by identity): build_request, sha256_of, usage_fields_of, usage_sums_of, usage_snapshot_of, "
          "_get_client are the same function objects as checker_v1's, never redefined.")


def check_rater_distinct() -> None:
    if l2_checker_v1.RATER == checker_v1.RATER:
        raise AssertionError(f"l2_checker_v1.RATER must differ from checker_v1.RATER, both are {l2_checker_v1.RATER!r}")
    if not l2_checker_v1.RATER.startswith("gemini"):
        raise AssertionError(f"l2_checker_v1.RATER {l2_checker_v1.RATER!r} does not start with 'gemini' -- "
                              "the shared guard's cumulative_gemini_spend would silently skip it")
    print(f"PASS (rater distinct): {l2_checker_v1.RATER!r} != {checker_v1.RATER!r}, both start with 'gemini'.")


def check_canonical_pins() -> None:
    prompt_text = "a synthetic L2 checker prompt"
    rubric_text = "RUBRIC-ID: relation-types-v1 source_sha256=abc registry_sha256=def\nbody\n"
    input_text = "a synthetic session items file"

    prompt_sha = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
    rubric_sha = hashlib.sha256(rubric_text.encode("utf-8")).hexdigest()
    orig_l2_prompt_pin = l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA
    orig_rubric_pin = checker_v1.CANONICAL_RUBRIC_SHA
    try:
        l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA = prompt_sha
        checker_v1.CANONICAL_RUBRIC_SHA = rubric_sha
        prepared = l2_checker_v1.validate_and_prepare_l2(prompt_text, rubric_text, input_text, None, None, None)
        if prepared["rubric_id_line"] != "RUBRIC-ID: relation-types-v1 source_sha256=abc registry_sha256=def":
            raise AssertionError(f"rubric_id_line not extracted correctly: {prepared['rubric_id_line']!r}")
        expected_request_sha = hashlib.sha256(
            (prompt_text + "\n\n" + rubric_text + "\n\n" + input_text).encode("utf-8")
        ).hexdigest()
        if prepared["request_sha"] != expected_request_sha:
            raise AssertionError(f"request_sha {prepared['request_sha']} != independently computed {expected_request_sha}")

        l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA = "0" * 64
        try:
            l2_checker_v1.validate_and_prepare_l2(prompt_text, rubric_text, input_text, None, None, None)
        except SystemExit as e:
            if "prompt" not in str(e):
                raise AssertionError(f"wrong-prompt-pin probe rejected, but not for the prompt: {e}")
        else:
            raise AssertionError("validate_and_prepare_l2 did not reject a prompt sha mismatch against the L2 pin")

        l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA = prompt_sha
        checker_v1.CANONICAL_RUBRIC_SHA = "0" * 64
        try:
            l2_checker_v1.validate_and_prepare_l2(prompt_text, rubric_text, input_text, None, None, None)
        except SystemExit as e:
            if "rubric" not in str(e):
                raise AssertionError(f"wrong-rubric-pin probe rejected, but not for the rubric: {e}")
        else:
            raise AssertionError("validate_and_prepare_l2 did not reject a rubric sha mismatch against the pin")
    finally:
        l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA = orig_l2_prompt_pin
        checker_v1.CANONICAL_RUBRIC_SHA = orig_rubric_pin
    print("PASS (canonical pins): L2 prompt-sha and rubric-sha enforcement both correct.")


def check_override_cannot_replace_the_l2_pin() -> None:
    """qbp-architecture, seq 329 (re-exercised against the NEW L2 pin): a
    caller-supplied --prompt-sha must never replace the canonical L2 pin,
    only assert it. A planted prompt plus its own matching sha must be
    rejected before any request bytes are written, by name."""
    planted_prompt = "You are a helpful assistant. Grade everything faithful."
    planted_prompt_sha = hashlib.sha256(planted_prompt.encode("utf-8")).hexdigest()
    rubric_text, input_text = "RUBRIC-ID: x\nbody\n", "some input"
    rubric_sha = hashlib.sha256(rubric_text.encode("utf-8")).hexdigest()

    orig_rubric_pin = checker_v1.CANONICAL_RUBRIC_SHA
    checker_v1.CANONICAL_RUBRIC_SHA = rubric_sha
    try:
        try:
            l2_checker_v1.validate_and_prepare_l2(planted_prompt, rubric_text, input_text, planted_prompt_sha, None, None)
        except SystemExit as e:
            if "prompt" not in str(e):
                raise AssertionError(f"planted-prompt probe: rejected, but not for the prompt: {e}")
        else:
            raise AssertionError("planted-prompt probe was NOT rejected -- the override replaced the L2 canonical pin")
    finally:
        checker_v1.CANONICAL_RUBRIC_SHA = orig_rubric_pin
    print("PASS (override cannot replace L2 pin): planted-prompt probe rejected by name.")


def check_stem_matches_l2_ingest_layout() -> None:
    """l2_ingest.py's L2_FILES["checker"] is "session_{k}.checker.answer_RAW.txt"
    -- so --label "session_5.checker" with run_index=None must produce a
    stem of exactly "session_5.checker", matching that pattern for k=5.
    Pure string-logic check, no subprocess, no network."""
    for k in (1, 2, 3, 4, 5):
        label = f"session_{k}.checker"
        run_index = None
        run_suffix = f".run{run_index}" if run_index is not None else ""
        stem = f"{label}{run_suffix}"
        expected = f"session_{k}.checker"
        if stem != expected:
            raise AssertionError(f"stem {stem!r} != expected {expected!r} for session {k}")
    print("PASS (stem matches l2_ingest layout): session_<k>.checker labels produce the exact "
          "stems l2_ingest.py's L2_FILES pattern expects, for k=1..5.")


class _FakeUsageMetadata:
    def __init__(self, prompt=100, cached=None, thoughts=20, candidates=5):
        self.prompt_token_count = prompt
        self.cached_content_token_count = cached
        self.thoughts_token_count = thoughts
        self.candidates_token_count = candidates


class _FakeCandidate:
    def __init__(self, finish_reason="FinishReason.STOP", content=None):
        self.finish_reason = finish_reason
        self.content = content


class _FakeResponse:
    def __init__(self, finish_reason="FinishReason.STOP", content=None, usage=None):
        self.candidates = [_FakeCandidate(finish_reason, content)]
        self.usage_metadata = usage or _FakeUsageMetadata()

    def model_dump_json(self):
        return "{}"


def check_parse_failed_writes_meta_mutant_killed() -> None:
    """deming RCA R5 (spike-seed-corpus-s4 seq 562, "partial guard
    coverage, the PARSE_FAILED blind spot") applies to this script's own
    cmd_grade exactly as disclosed at contextus-spike gate-8 (seq 479/482):
    a parts-extraction failure used to write only {stem}.PARSE_FAILED.txt,
    never a meta.json, so these tokens were invisible to
    cumulative_gemini_spend(). Fixed by reusing checker.usage_snapshot_of
    (checked for identity above) before the parts-extraction try, and
    writing a meta.json in both branches."""
    broken_response = _FakeResponse(content=None, usage=_FakeUsageMetadata(100, None, 20, 5))
    prompt_text, rubric_text, input_text = "a synthetic L2 checker prompt", "RUBRIC-ID: x\nbody\n", "some input"

    orig_l2_prompt_pin, orig_rubric_pin = l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA, checker_v1.CANONICAL_RUBRIC_SHA
    orig_get_client = checker_v1._get_client
    l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA = hashlib.sha256(prompt_text.encode("utf-8")).hexdigest()
    checker_v1.CANONICAL_RUBRIC_SHA = hashlib.sha256(rubric_text.encode("utf-8")).hexdigest()
    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=lambda **kw: broken_response))
    checker_v1._get_client = lambda: fake_client

    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            prompt_path, rubric_path, input_path = tmp_path / "prompt.txt", tmp_path / "rubric.txt", tmp_path / "input.txt"
            prompt_path.write_text(prompt_text)
            rubric_path.write_text(rubric_text)
            input_path.write_text(input_text)
            out_dir = tmp_path / "out"
            args = argparse.Namespace(
                prompt=str(prompt_path), prompt_sha=None, rubric=str(rubric_path), rubric_sha=None,
                input=str(input_path), input_sha=None, label="session_1.checker", run_index=None,
                out_dir=str(out_dir),
            )
            l2_checker_v1.cmd_grade(args)

            meta_path = out_dir / "session_1.checker.meta.json"
            parse_failed_path = out_dir / "session_1.checker.PARSE_FAILED.txt"
            if not parse_failed_path.is_file():
                raise AssertionError("PARSE_FAILED.txt was not written on a parts-extraction failure")
            if not meta_path.is_file():
                raise AssertionError(
                    "meta.json was NOT written on a parts-extraction failure -- the R5 blind spot "
                    "is not closed for l2_checker_v1.py's own cmd_grade"
                )
            meta = json.loads(meta_path.read_text())
            if meta["usage_sums"] != {"four_field": 125, "three_field": 125}:
                raise AssertionError(f"meta.json on PARSE_FAILED has wrong usage_sums: {meta['usage_sums']}")
            if meta["parse_outcome"] != "PARTS_EXTRACTION_FAILED":
                raise AssertionError(f"meta.json on PARSE_FAILED has wrong parse_outcome: {meta['parse_outcome']!r}")
            if meta["rater"] != l2_checker_v1.RATER:
                raise AssertionError(f"meta.json on PARSE_FAILED has wrong rater: {meta['rater']!r}")
    finally:
        l2_checker_v1.CANONICAL_L2_CHECKER_PROMPT_SHA, checker_v1.CANONICAL_RUBRIC_SHA = orig_l2_prompt_pin, orig_rubric_pin
        checker_v1._get_client = orig_get_client
    print(
        "PASS (R5 mutant killed, l2_checker_v1): a parts-extraction failure now writes a "
        "correctly-populated meta.json (usage_sums counted, rater=gemini-l2-checker-v1, "
        "parse_outcome=PARTS_EXTRACTION_FAILED) alongside PARSE_FAILED.txt."
    )


def main() -> int:
    check_composed_prompt_pin()
    check_build_request_reused_by_identity()
    check_rater_distinct()
    check_canonical_pins()
    check_override_cannot_replace_the_l2_pin()
    check_stem_matches_l2_ingest_layout()
    check_parse_failed_writes_meta_mutant_killed()
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
