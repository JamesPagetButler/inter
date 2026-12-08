#!/usr/bin/env python3
"""Round 1.2a quote normaliser: round 1.1's pinned `normalise`, loaded, never re-implemented.

Director ruling (b), seq 1236. The pinned file is round 1.1's spikes/run1/r1.1/l2_build.py at
PIN["commit"], sha256 PIN["sha256"]. It uses l1_ingest at module level, so it cannot be imported
under stubs. Instead:
  1. assert the sha256 of the WHOLE file (refuse on mismatch);
  2. with `ast`, take out the exact source segments of QUOTE_EQ, LATEX_PAIRS, LATEX_CHARS and
     normalise, rewriting nothing;
  3. refuse if those segments need any free name other than one another and builtins;
  4. exec them in a fresh namespace. They need no stdlib import, so the namespace holds only the
     builtins. The rest of the module is never executed.
The driver, the grading harness and the chunker all import this one module.
"""
import ast
import builtins
import hashlib

PIN = {"commit": "f9ea0a371699415145fbddace7d85a07d47df5a8",
       "path": "spikes/run1/r1.1/l2_build.py",
       "sha256": "6bfe3e7b29fcaae0150745e66cd1ebbe5e123739a9be8349ad5194c0e3d31fca"}
NAMES = ("QUOTE_EQ", "LATEX_PAIRS", "LATEX_CHARS", "normalise")


class QuoteNormRefusal(Exception):
    pass


def extract_segments(src):
    """{name: exact source segment} for NAMES, from the pinned source text."""
    tree = ast.parse(src)
    segs = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in NAMES:
            segs[node.name] = ast.get_source_segment(src, node)
        elif (isinstance(node, ast.Assign) and len(node.targets) == 1
              and isinstance(node.targets[0], ast.Name) and node.targets[0].id in NAMES):
            segs[node.targets[0].id] = ast.get_source_segment(src, node)
    missing = [n for n in NAMES if n not in segs]
    if missing:  # M58-anchor
        raise QuoteNormRefusal(f"pinned segments missing: {missing}")
    return segs


def free_names(segs):
    """Names the segments load that none of them binds and that are not builtins."""
    loaded, bound = set(), set(NAMES)
    for seg in segs.values():
        for node in ast.walk(ast.parse(seg)):
            if isinstance(node, ast.Name):
                (loaded if isinstance(node.ctx, ast.Load) else bound).add(node.id)
            elif isinstance(node, ast.arg):
                bound.add(node.arg)
    return sorted(n for n in loaded - bound if not hasattr(builtins, n))  # M59-anchor


def load(src_bytes):
    """Return the pinned `normalise`, after the whole-file sha check."""
    got = hashlib.sha256(src_bytes).hexdigest()
    if got != PIN["sha256"]:  # M23-anchor
        raise QuoteNormRefusal(f"pin l2_build.py sha256 mismatch: expected {PIN['sha256']}, got {got}.")
    segs = extract_segments(src_bytes.decode("utf-8"))
    extra = free_names(segs)
    if extra:  # M57-anchor
        raise QuoteNormRefusal(f"pinned segments need other free names: {extra}")
    ns = {"__builtins__": builtins}
    for name in NAMES:  # definition order: the constants before normalise
        exec(compile(segs[name], f"<pinned l2_build.py:{name}>", "exec"), ns)
    return ns["normalise"]
