#!/usr/bin/env python3
"""Amendment 5 verifier dispatch: the frozen verifier-v1 prompt, unchanged, plus a fixed
"Files for this dispatch" section with a read plan. Every file is split into line ranges
whose byte size stays under CHUNK_MAX, and all Read calls are to be issued in the first turn,
so no file comes back truncated and no continuation read is needed."""
import sys
from pathlib import Path

CHUNK_MAX = 30_000  # bytes per Read; the tool truncates around 40 KB


def ranges(path, chunk_max=CHUNK_MAX):
    lines = Path(path).read_bytes().splitlines(keepends=True)
    out, start, size = [], 1, 0
    for i, ln in enumerate(lines, 1):
        if len(ln) > chunk_max:
            raise SystemExit(f"{path}: line {i} alone exceeds {chunk_max} bytes")
        if size + len(ln) > chunk_max and i > start:
            out.append((start, i - start))
            start, size = i, 0
        size += len(ln)
    out.append((start, len(lines) - start + 1))
    assert sum(n for _, n in out) == len(lines)
    return out


def build(prompt_path, rubric_path, input_path):
    text = Path(prompt_path).read_text()
    plan = ["", "", "## Files for this dispatch",
            f"1. Rubric: {rubric_path}", f"2. Grader input: {input_path}", "",
            "**Read plan.** Issue all of these Read calls together in your first turn, then grade. Together they cover each file completely:"]
    for label, p in (("Rubric", rubric_path), ("Grader input", input_path)):
        for off, lim in ranges(p):
            plan.append(f"- {label}: Read `{p}` with offset {off} and limit {lim}")
    return text + "\n".join(plan) + "\n"


if __name__ == "__main__":
    sys.stdout.write(build(*sys.argv[1:4]))
