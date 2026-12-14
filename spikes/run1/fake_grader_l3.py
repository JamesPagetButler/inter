#!/usr/bin/env python3
"""Fake grader for line L3 tests (no model call). Reads the call text on STDIN only (any extra
argument is refused, exit 3), one JSON claim line per line, and writes the pinned grader output:
one grade line per claim, the rubric_id echo, GRADES-END, one p4 line.

The grade is a pure function of that claim's own line (sha256 of the line, mod the six grades),
so a change to claim B can move claim A's grade only if B's bytes leak into A's line.
FAKE_L3_RUBRIC_ID sets the echoed rubric line. FAKE_L3_MODE (optional) makes a defective output
for parser tests: dup, missing, badgrade, badline, badrubric, extrakey, extran, noend,
twoend, twop4, nop4.
Seat 3b (packet #33): FAKE_L3_GRADE (JSON {"n": grade}) overrides a grade; FAKE_L3_MOVEUP (JSON
{"n": reason}) sets move_up true with that reason (may be empty). A call whose lines carry "own"
is a resolution call: per claim {"n", "grade" (own sealed grade), "changed": false, "span": "",
"reason", "unresolved": false}, updated from FAKE_L3_RES (JSON {"n": {...}}, merged verbatim),
then the rubric_id echo, RESOLUTION-END, one p4 line.
"""
import hashlib
import json
import os
import sys

GRADES = ("faithful", "wrong-relation", "wrong-direction", "wrong-modality", "wrong-locator",
          "not-in-paper")


def _env_json(k):
    return json.loads(os.environ.get(k) or "{}")


def main():
    if len(sys.argv) > 1:
        sys.stderr.write("fake_grader_l3: text must come on stdin, not as an argument\n")
        return 3
    raw = sys.stdin.buffer.read()
    if not raw:
        sys.stderr.write("fake_grader_l3: no call text on stdin\n")
        return 4
    mode = os.environ.get("FAKE_L3_MODE", "")
    over, moveup, res = _env_json("FAKE_L3_GRADE"), _env_json("FAKE_L3_MOVEUP"), _env_json("FAKE_L3_RES")
    src = raw.decode("utf-8").splitlines()
    resolution = bool(src) and "own" in json.loads(src[0])
    out = []
    for s in src:
        c = json.loads(s)
        k = str(c["n"])
        if resolution:
            o = {"n": c["n"], "grade": c["own"]["grade"], "changed": False, "span": "",
                 "reason": "I keep my grade.", "unresolved": False}
            o.update(res.get(k, {}))
            out.append(o)
            continue
        g = GRADES[int(hashlib.sha256(s.encode("utf-8")).hexdigest(), 16) % len(GRADES)]
        g = over.get(k, g)
        if mode == "badgrade":
            g = "mostly-faithful"
        ctx = c.get("context", "")  # r61 G4: an S4 line carries no context (it is in the system file)
        out.append({"n": c["n"], "grade": g, "reason": f"The context says \"{ctx[:40]}\".",
                    "move_up": k in moveup, "move_up_reason": moveup.get(k, "")})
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
    end = "RESOLUTION-END" if resolution else "GRADES-END"
    lines += [json.dumps({"rubric_id": rid}), end,
              json.dumps({"p4": {"friction": "FAKE-P4-SENTINEL"}})]
    if mode == "noend":
        lines.remove(end)
    if mode == "twoend":
        lines.insert(len(lines) - 1, end)
    if mode == "twop4":
        lines.insert(len(lines) - 3, json.dumps({"p4": {"friction": "FAKE-P4-SENTINEL"}}))
    if mode == "nop4":
        lines.pop()
    sys.stdout.write("\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
