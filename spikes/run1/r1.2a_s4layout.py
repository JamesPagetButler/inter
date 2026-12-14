#!/usr/bin/env python3
"""Round 1.2a r61 G2 (packet #61; draft r61 rev2 items 2-3, cartan seq 1783): the S4 call shape
and the S4 ordering. BUILD ONLY: nothing here runs at import.
  * build_s4: ONE claim per S4 call. system = the pinned assembled grader system + b"\\n\\n---\\n\\n"
    + the paper block (the claim's S4 context bytes, from its OWN record); user message = that
    claim's line (r1.2a_l3_call.claim_line at s4, its `context` moved to the system block, every
    other field unchanged). The paper block must be byte-identical across a paper's S4 calls, else
    refused. The call sha, the system sha and the block sha are logged. The estimate
    (grader_estimate via L3.estimate) counts the paper block ONCE as system plus the one line.
  * s4_order / run_s4: the driver groups S4 calls by paper (first appearance), strictly in
    sequence, one runner (one system file) per system text; each call's cost record carries the
    runner's system file sha256, refused if it is not the call's system sha.
The grade contract and the parser are unchanged; the resolution is not touched here.
"""
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L3 = _load("r1.2a_l3_call.py", "r1_2a_l3_call_s4")
SEP = b"\n\n---\n\n"


class Refusal(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def s4_line(paper, claim, rec):
    """(the claim's line without its context, the context bytes): this claim and its own record."""
    line = json.loads(L3.claim_line(paper, claim, rec, "s4"))
    ctx = line.pop("context").encode("utf-8")
    return json.dumps(line, sort_keys=True, ensure_ascii=False, separators=(",", ":")), ctx


def build_s4(paper_id, paper, claims, recs, g, assembled, ns=None):
    """One paper's S4 calls for grader g -> {calls, over_window, log}."""
    if sha256(assembled) not in L3.ASSEMBLED_SHA.values():
        raise Refusal("the S4 system head is not the pinned assembled grader system")
    if any(r.get("s4_mode") == "s4-part" for r in recs):  # r69 item 3: a known limit, pinned
        raise Refusal(f"paper {paper_id}: S4 mode s4-part is not supported by the cached-paper layout")
    by_id = {r["id"]: r for r in recs}
    order = L3.doc_order(paper, claims, by_id, "s4", ns)
    block, calls, over, log = None, [], [], []
    for c in order:
        ln, ctx = s4_line(paper, c, by_id[c["n"]])  # S16-anchor
        if block is None:
            block = ctx
        elif ctx != block:  # S12-anchor
            raise Refusal(f"paper {paper_id}: the S4 paper block differs for claim {c['n']}")
        text = L3.call_text([ln])
        system = assembled + SEP + block  # S13-anchor
        chars = len(block.decode("utf-8")) + len(text.decode("utf-8"))  # S14-anchor
        est = L3.estimate(g, chars, 1)
        if not L3.fits(g, est):
            over.append(c["n"])
            log.append({"event": "over-window", "step": "s4", "grader": g["name"], "n": c["n"],
                        "estimate": est})
            continue
        call = {"paper_id": paper_id, "grader": g["name"], "ns": [c["n"]], "text": text,
                "sha256": sha256(text), "system": system, "system_sha256": sha256(system),
                "block_sha256": sha256(block), "estimate": est}
        calls.append(call)
        log.append({"event": "s4-call", "paper_id": paper_id, "grader": g["name"], "n": c["n"],
                    "call_sha256": call["sha256"], "system_sha256": call["system_sha256"],
                    "block_sha256": call["block_sha256"], "estimate": est})
    return {"calls": calls, "over_window": over, "log": log}


def s4_order(calls):
    """S4 calls grouped by paper (first appearance), stable inside a paper: strictly sequential."""
    papers = list(dict.fromkeys(c["paper_id"] for c in calls))
    return [c for p in papers for c in calls if c["paper_id"] == p]  # S17-anchor


def run_s4(calls, make_runner, cost_log):
    """make_runner(system, system_sha) -> run(text) -> (rc, out, usage), run.meta carrying
    system_file_sha256. Returns {(paper_id, grader, n): (rc, out)}."""
    outs, runners = {}, {}
    for c in s4_order(calls):
        key = c["system_sha256"]
        if key not in runners:
            runners[key] = make_runner(c["system"], key)
        run = runners[key]
        file_sha = getattr(run, "meta", {}).get("system_file_sha256")
        if file_sha != key:
            raise Refusal(f"runner system file {file_sha} is not the call's system {key}")
        rc, out, usage = run(c["text"])
        rec = {"event": "s4-cost", "paper_id": c["paper_id"], "grader": c["grader"], "ns": c["ns"],
               "call_sha256": c["sha256"], "rc": rc, "usage": usage}
        rec["system_file_sha256"] = file_sha  # S18-anchor
        cost_log.append(rec)
        outs[(c["paper_id"], c["grader"], c["ns"][0])] = (rc, out)
    return outs
