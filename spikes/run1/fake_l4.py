"""Fixtures for line L4 (packet #41): an L3-shaped run_paper result on seat 1's test paper
(test_r1.2a_l3_call.py: TEXT, claims, recs) and a fake dispatch-log writer. No model call.

Claim 1 agreed at S1; claim 2 unresolved at S2 (sealed = revised: faithful / wrong-relation);
claim 3 unresolved at S1 with revised grades differing from the sealed ones (opus faithful ->
wrong-locator, gemini wrong-locator -> not-in-paper); claim 4 (s4-direct) agreed at S4."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


H = _load("test_r1.2a_l3_call.py", "test_r1_2a_l3_call_l4fx")
GRADERS = ["opus", "gemini"]
DROP = object()


def row(n, grade, reason, move_up=False):
    return {"n": n, "grade": grade, "reason": reason, "move_up": move_up,
            "move_up_reason": "needs the next paragraph" if move_up else "", "status": "graded"}


def result():
    rows = {
        "s1": {"opus": [row(1, "faithful", "matches the sentence"), row(2, "faithful", "as stated", True),
                        row(3, "faithful", "defined there")],
               "gemini": [row(1, "faithful", "matches"), row(2, "wrong-relation", "not a definition", True),
                          row(3, "wrong-locator", "wrong theorem number")]},
        "s2": {"opus": [row(2, "faithful", "as stated at S2")],
               "gemini": [row(2, "wrong-relation", "still not a definition")]},
        "s4": {"opus": [row(4, "faithful", "whole paper supports it")],
               "gemini": [row(4, "faithful", "supported")]},
    }
    final = [
        {"n": 1, "step": "s1", "stratum": "ladder", "grade": "faithful", "outcome": "agreed"},
        {"n": 2, "step": "s2", "stratum": "ladder", "grade": None, "outcome": "unresolved",
         "revised": {"opus": "faithful", "gemini": "wrong-relation"}},
        {"n": 3, "step": "s1", "stratum": "ladder", "grade": None, "outcome": "unresolved",
         "revised": {"opus": "wrong-locator", "gemini": "not-in-paper"}},
        {"n": 4, "step": "s4", "stratum": "s4-direct", "grade": "faithful", "outcome": "agreed"},
    ]
    return {"paper": None, "halted": False, "graders": list(GRADERS), "rows": rows, "final": final,
            "provisional": [], "tiebreak": [2, 3], "census": [], "strata": {}, "seals": {}, "log": [],
            "p4": {}}


def papers(ids=("pA", "pB")):
    out = {}
    for pid in ids:
        r = result()
        r["paper"] = pid
        r["census"] = census((pid,))
        out[pid] = {"paper": H.Paper(H.TEXT), "claims": H.claims(), "recs": H.recs(), "result": r}
    return out


def census(ids=("pA", "pB")):
    strat = {1: "ladder", 2: "ladder", 3: "ladder", 4: "s4-direct"}
    return [{"paper": p, "n": n, "stratum": strat[n], "status": "graded"} for p in ids for n in (1, 2, 3, 4)]


def record(iid, packet_sha, **over):
    r = {"id": iid, "packet_sha256": packet_sha, "dispatch_sha256": "d" * 64,
         "model": "adjudicator-test", "settings": {"temperature": 0}, "grade": "wrong-modality",
         "reason": "the modality differs from the sentence", "rule_question": False,
         "rule_question_text": "", "evidence_missing": ""}
    for k, v in over.items():
        if v is DROP:
            r.pop(k, None)
        else:
            r[k] = v
    return r


def write_log(path, recs):
    Path(path).write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in recs), encoding="utf-8")
