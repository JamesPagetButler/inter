#!/usr/bin/env python3
"""Fake grader for line L3 tests (no model call). Reads the call text on STDIN only (any extra
argument is refused, exit 3), one JSON claim line per line, and writes the pinned grader output:
one grade line per claim, the rubric_id echo, GRADES-END, one p4 line.

The grade is a pure function of that claim's own line (sha256 of the line, mod the six grades),
so a change to claim B can move claim A's grade only if B's bytes leak into A's line.
FAKE_L3_RUBRIC_ID sets the echoed rubric line. FAKE_L3_MODE (optional) makes a defective output
for parser tests: dup, missing, badgrade, badline, badrubric, extrakey, extran, noend,
twoend, twop4, nop4.
"""
import hashlib
import json
import os
import sys

GRADES = ("faithful", "wrong-relation", "wrong-direction", "wrong-modality", "wrong-locator",
          "not-in-paper")


def main():
    if len(sys.argv) > 1:
        sys.stderr.write("fake_grader_l3: text must come on stdin, not as an argument\n")
        return 3
    raw = sys.stdin.buffer.read()
    if not raw:
        sys.stderr.write("fake_grader_l3: no call text on stdin\n")
        return 4
    mode = os.environ.get("FAKE_L3_MODE", "")
    out = []
    for s in raw.decode("utf-8").splitlines():
        c = json.loads(s)
        g = GRADES[int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) % len(GRADES)]
        if mode == "badgrade":
            g = "mostly-faithful"
        ctx = c["context"]
        out.append({"n": c["n"], "grade": g, "reason": f"The context says \"{ctx[:40]}\".",
                    "move_up": False, "move_up_reason": ""})
    if mode == "extrakey" and out:
        out[0]["confidence"] = 0.9
    if mode == "extran" and out:
        out.append(dict(out[0], n=max(o["n"] for o in out) + 100))
    if mode == "dup" and out:
        out.append(dict(out[0]))
    if mode == "missing" and out:
        out.pop()
    lines = [json.dumps(o, sort_keys=True) for o in out]
    if mode == "badline":
        lines.append("{not json")
    rid = os.environ.get("FAKE_L3_RUBRIC_ID", "RUBRIC-ID: fake")
    if mode == "badrubric":
        rid = rid + " (edited)"
    lines += [json.dumps({"rubric_id": rid}), "GRADES-END",
              json.dumps({"p4": {"friction": "FAKE-P4-SENTINEL"}})]
    if mode == "noend":
        lines.remove("GRADES-END")
    if mode == "twoend":
        lines.insert(len(lines) - 1, "GRADES-END")
    if mode == "twop4":
        lines.insert(len(lines) - 3, json.dumps({"p4": {"friction": "FAKE-P4-SENTINEL"}}))
    if mode == "nop4":
        lines.pop()
    sys.stdout.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
