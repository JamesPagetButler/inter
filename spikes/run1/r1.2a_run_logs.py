#!/usr/bin/env python3
"""Round 1.2a packet #75 (R73 G3, Commit 2): THE LOGS THE BEEKEEPER ASKED FOR (deming 1888), written by
the run in plain JSON, one report.json per paper:
  * the PREDICTION, read from a pinned file whose sha256 is an argument and is CHECKED (a mismatch
    refuses), against the ACTUAL: each stage's actual against its CENTRAL figure, flagged when above
    its own HIGH (cartan 1891). The figures are parsed from the prediction's stage lines
    ("- **S1 ...** ... **200k** (107k to 297k)"); a stage the file does not state is absent, not zero.
  * Claude weighted per stage (extraction, s1, s2, resolution, s3, s4) and per call, with stop_reason;
  * Gemini tokens and dollars per stage, thoughts counted at the OUTPUT rate (PilotCost's gemini_units);
  * the calls.jsonl rows of the paper: S4 cache reads and created, the gap, stop_reason (cartan 1879);
  * the merge's dedup count and every claim whose quote crosses its part boundary (cartan 1897).
Build-versus-run spend is NOT computed here. BUILD ONLY: no model call, no network."""
import hashlib
import json
import re
from fractions import Fraction
from pathlib import Path

STAGES = ("extraction", "s1", "s2", "resolution", "s3", "s4")
PRED_RE = re.compile(r"^- \*\*(Extraction|S1|S2|Resolution|S3|S4)\b.*?\*\*([\d,.]+)k\*\* \((?:low [\d,.]+k, high |[\d,.]+k to )([\d,.]+)k\)")


class PredictionRefusal(Exception):
    pass


def _k(s):
    return int(Fraction(s.replace(",", "")) * 1000)


TOTAL_RE = re.compile(r"TOTAL Claude weighted: central ([\d,.]+)k; low [\d,.]+k; high ([\d,.]+)k\. "
                      r"Upper bound \(the pass line\): ([\d,]+)")


def read_prediction(path, sha):
    b = Path(path).read_bytes()
    got = hashlib.sha256(b).hexdigest()
    if got != sha: raise PredictionRefusal(f"prediction {path}: sha256 {got} != the pinned {sha}")  # V4-anchor
    stages = {}
    for line in b.decode("utf-8").splitlines():
        m = PRED_RE.match(line)
        if m:
            stages[m[1].lower()] = {"central": _k(m[2]), "high": _k(m[3])}
    m = TOTAL_RE.search(b.decode("utf-8"))  # r76 F2: the TOTAL line's central, high and pass line
    total = {"central": _k(m[1]), "high": _k(m[2]), "pass_line": int(m[3].replace(",", ""))} if m else None
    return {"sha256": got, "stages": stages, "total": total}


def _jsonl(path):
    p = Path(path)
    return [json.loads(s) for s in p.read_text(encoding="utf-8").splitlines() if s.strip()] if p.exists() else []


def _bucket(r):
    return "extraction" if r.get("stage") == "extract" else str(r.get("step"))


def crossing(ext):
    """Claims whose located quote [start, end) reaches outside its own part's span."""
    out = []
    for c in (ext or {}).get("claims") or []:
        off, ps = c.get("offset"), c.get("part_span")
        if off and ps and (off[0] < ps[0] or off[1] > ps[1]):
            out.append({"n": c.get("n"), "part": c.get("part"), "offset": list(off), "part_span": list(ps)})
    return out


def paper_report(pid, pdir, *, cost_path, calls_path, pred, price_in, price_out):
    claude, gem, multi = {}, {}, []
    for r in _jsonl(cost_path):
        if r.get("paper") != pid:
            continue
        b = _bucket(r)
        nt = r.get("num_turns")
        if r.get("provider") == "claude" and r.get("stage") != "extract" and isinstance(nt, int) and nt > 1:  # NT1-anchor (cartan 2323)
            multi.append({"key": r["key"], "num_turns": nt, "usage": r.get("usage"), "stop_reason": r.get("stop_reason")})
        if r.get("provider") == "claude":
            s = claude.setdefault(b, {"weighted_x10": 0, "calls": []})
            s["weighted_x10"] += r.get("weighted_x10") or 0
            s["calls"].append({"key": r["key"], "weighted_x10": r.get("weighted_x10"), "stop_reason": r.get("stop_reason")})
        elif r.get("gemini_units") is not None:  # Y3-anchor
            s = gem.setdefault(b, {"units": 0, "in": 0, "out": 0})
            pin = int(r["usage"].get("prompt_token_count") or 0)
            s["units"] += r["gemini_units"]; s["in"] += pin; s["out"] += r["gemini_units"] - pin
    for s in gem.values():
        s["usd"] = str(round((s["in"] * Fraction(str(price_in)) + s["out"] * Fraction(str(price_out))) / 10 ** 6, 6))
    vs = {}
    for st, p in sorted(pred["stages"].items()):
        act = Fraction(claude.get(st, {}).get("weighted_x10", 0), 10)
        vs[st] = {"actual": float(act), "central": p["central"], "high": p["high"],
                  "vs_central": float(act - p["central"]), "above_high": act > p["high"]}
    mp = Path(pdir) / "manifest.json"
    halted = (json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}).get("halted")  # PH10-anchor
    ep = Path(pdir) / "extraction.json"
    ext = json.loads(ep.read_text(encoding="utf-8")) if ep.exists() else None
    merge = (ext or {}).get("merge") or {}
    rep = {"paper": pid, "prediction_sha256": pred["sha256"], "vs_prediction": vs,
           "claude": claude, "gemini": gem, "multi_turn_grading_calls": multi, "halted": halted, "measured": halted is None, "calls": [r for r in _jsonl(calls_path) if r.get("paper") == pid],
           "merge_dedup": (merge.get("counts") or {}).get("exact_duplicates_dropped"),
           "quotes_crossing_part_boundary": crossing(ext)}
    rep["stage_a"] = {"echo_per_part": [(p.get("checks") or {}).get("rubric_echo_ok") if isinstance(p.get("checks"), dict) else None
                                        for p in (ext or {}).get("parts") or []]}  # r84 (cartan 2020): the echo result per part
    data = (json.dumps(rep, sort_keys=True, indent=1) + "\n").encode("utf-8")
    Path(pdir).mkdir(parents=True, exist_ok=True)
    (Path(pdir) / "report.json").write_bytes(data)
    return hashlib.sha256(data).hexdigest()
