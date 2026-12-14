#!/usr/bin/env python3
"""Round 1.2a report statistics, part 2: the assembly (packet #45; spec L4 item 6). VALUES ONLY
(R8): nothing returns a pass, a fail or an exit code derived from a statistic; every function
returns values. `assemble(inputs)` returns one dict; `write_output(result, path)` writes canonical
JSON (sorted keys, fixed separators) and a `.sha256` beside it (the r1.2a_l3_log pattern).

inputs (all arguments; no path is written into any output):
  papers          [{"paper", "half", "chunked", "result" (L3 run_paper), "claims" (extraction)}]
  data_dir        holds verdicts.json, verdicts.sha256, audit-preselection.json
                  (default: env CONTEXTUS_R12A_DATA)
  audit           the joined audit list (the r1.2a_rs_tables contract)
  ingest_counts   {"evidence_missing", "span_check_none", "span_check_fail"}; default: the
                  "counts" key of verdicts.json; neither present is refused
  cost_lines      the parsed cost log lines, or cost_logs: the JSONL paths
  claims_carried  {call_sha256: claims that call carried}
  build_cost_weighted  deming's transcript tally, copied through labelled (optional)
  B, seed         bootstrap overrides (default: the pinned constants)
THE ORDER IS THE CONTRACT (condition 5): the verdict hash is checked FIRST, and the analysis
refuses before computing any kappa; then the audit-preselection record; then the paper checks.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


C = _load("r1.2a_rs_cost.py", "r1_2a_rs_cost_for_main")
T = C.T
K = T.K
IN = _load("r1.2a_l4_ingest.py", "r1_2a_l4_ingest_for_main")
RSRefusal = K.RSRefusal
TABLES = (("agreement", T.post_resolution_agreement), ("changes", T.change_rate), ("move_up", T.move_up),
          ("tiebreak_rate", T.tiebreak_rate), ("audit_error_rate", T.audit_error_rate),
          ("relation_split", T.relation_split), ("disagreement_matrix", T.disagreement_matrix))
NOTE = "values only (R8): no pass/fail, verdict or exit code is derived from any figure here"


def data_dir(inputs):
    d = inputs.get("data_dir") or os.environ.get("CONTEXTUS_R12A_DATA")
    if not d:
        raise RSRefusal("no data directory: pass data_dir or set CONTEXTUS_R12A_DATA")
    return Path(d)


def _check_verdicts(d):
    if not IN.verdicts_committed(d): raise RSRefusal("verdicts.json has no verdicts.sha256 beside it, or its sha256 differs from the file's bytes")  # RM1-anchor
    p = d / "verdicts.json"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def _check_preselection(d):
    p = d / "audit-preselection.json"
    if not p.exists(): raise RSRefusal("no audit-preselection.json")  # RM2-anchor
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def _check_papers(papers):
    seen = set()
    for p in papers:
        pid = p.get("paper")
        if p.get("half") is None: raise RSRefusal(f"paper {pid}: has no half")  # RM3-anchor
        if p.get("half") not in K.HALVES: raise RSRefusal(f"paper {pid}: half {p.get('half')!r} outside {K.HALVES}")  # RM4-anchor
        if pid in seen: raise RSRefusal(f"duplicate paper id {pid}")  # RM5-anchor
        if p.get("purpose") == "probe" or (p.get("manifest") or {}).get("purpose") == "probe": raise RSRefusal(f"paper {pid}: a probe result is measurement only (purpose probe), never assembled")  # RM11-anchor
        seen.add(pid)
        nc, ne = len(p["result"]["census"]), len(p["claims"])
        if nc != ne: raise RSRefusal(f"paper {pid}: census count {nc} differs from extraction count {ne}")  # RM6-anchor
    return sorted(seen)


def _ingest_counts(inputs, d):
    c = inputs.get("ingest_counts")
    if c is None:
        c = json.loads((d / "verdicts.json").read_bytes()).get("counts")
    if c is None:
        raise RSRefusal("no ingest counts: pass ingest_counts or carry `counts` in verdicts.json")
    return T.ingest_counts(c)


def _kappas(papers, B, seed):
    return {"s1": K.by_step(papers, "s1", True, B, seed), "s2": K.by_step(papers, "s2", True, B, seed),
            "s3": K.conditional_move_up(papers, "s3", B, seed),
            "s4": K.conditional_move_up(papers, "s4", B, seed),
            "note": ("S1/S2 over placed ladder claims; S3/S4 conditional on move-up, n stated; "
                     "per half and per condition (chunked apart), never pooled; SEALED grades")}


def assemble(inputs):
    d = data_dir(inputs)
    papers = inputs["papers"]
    B, seed = inputs.get("B"), inputs.get("seed")
    vsha = _check_verdicts(d)  # RM7-anchor
    psha = _check_preselection(d)
    ids = _check_papers(papers)
    audit = list(inputs.get("audit", ()))
    lines = inputs["cost_lines"] if "cost_lines" in inputs else C.read_cost_logs(inputs.get("cost_logs", ()))
    out = {"note": NOTE,
           "inputs": {"verdicts_sha256": vsha, "audit_preselection_sha256": psha,
                      "n_papers": len(ids), "papers": ids},
           "kappa": _kappas(papers, B, seed)}
    out["by_rule"] = {h: K.by_rule_counts([p for p in papers if p["half"] == h]) for h in K.HALVES}  # RM8-anchor
    out["chunked_papers"] = {h: {"papers": sorted(p["paper"] for p in papers if p["half"] == h and p["chunked"]),
                                 "kappa_and_n": "kappa.<step>.halves.<half>.chunked"} for h in K.HALVES}
    out.update({k: T.with_without(fn, papers, audit) for k, fn in TABLES})  # RM9-anchor
    out["ingest_counts"] = _ingest_counts(inputs, d)
    out["per_paper_strata"] = T.per_paper_strata(papers)
    out["cost"] = C.cost(lines, inputs.get("claims_carried", {}), ids, inputs.get("build_cost_weighted"))
    out["determinism"] = "no timestamp; sorted keys, fixed separators; two runs are byte-identical"  # RM10-anchor
    return out


def canonical(result):
    b = json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    return b, hashlib.sha256(b).hexdigest()


def write_output(result, path):
    b, sha = canonical(result)
    p = Path(path)
    p.write_bytes(b)
    Path(str(p) + ".sha256").write_text(f"{sha}  {p.name}\n", encoding="utf-8")
    return sha
