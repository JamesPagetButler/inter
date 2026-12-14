"""Line L4 items 4-5 (packet #41; spec L4 rev3 items 4-5): the dispatch-log and verdict ingest.

Input: qbp-oppenheimer's dispatch log, JSONL, one record per item:
{"id","packet_sha256","dispatch_sha256","model","settings","grade","reason","rule_question",
 "rule_question_text","evidence_missing"}.
Refused and logged, never defaulted: unparseable, unknown id, a duplicated id (every record of
it), no reason, a grade outside the six v3 grades (a grade "evidence_missing" included: the pinned
prompt makes evidence_missing a FIELD, so that record is refused, never mapped to the flag), a
packet_sha256 unequal to the manifest's, a missing dispatch_sha256, any other missing field.
The adjudicator's grade STANDS. A reason whose quoted span ("..." or curly quotes) fails the
pinned normalise() check against the item's context is span_check_fail: counted, grade stands,
nobody regrades. A non-empty evidence_missing is counted (undecidable at maximum context, never
escalated). A rule question is logged (id, text), never overrides or blocks a grade; those whose
text mentions proves/predicts are counted apart. verdicts.json + verdicts.sha256 are written and
`verdicts_committed` checks them. Build only: no model call, no statistic."""
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


A = _load("r1.2a_l4_audit.py", "r1_2a_l4_audit_in")
PK = _load("r1.2a_l4_packet.py", "r1_2a_l4_packet_in")
PA = _load("r1.2a_l3_parse.py", "r1_2a_l3_parse_in")
FL = _load("r1.2a_l3_flow.py", "r1_2a_l3_flow_in")
GRADES = PA.GRADES
sha256 = A.sha256
load_normalise = FL.load_normalise
RECORD_KEYS = ("id", "packet_sha256", "dispatch_sha256", "model", "settings", "grade", "reason",
               "rule_question", "rule_question_text", "evidence_missing")
QUOTE = re.compile(r'"([^"]+)"|“([^”]+)”')
PP = re.compile(r"\b(proves|predicts)\b", re.I)
STAT_NOTE = "no statistic is computed here; agreement figures belong to the report-script line"  # K1-anchor


def spans(reason):
    return [a or b for a, b in QUOTE.findall(reason)]


def ingest(log_path, packet_dir, normalise):
    pdir = Path(packet_dir)
    man = json.loads((pdir / "manifest.json").read_bytes())
    ents = {e["id"]: e for e in man["items"]}
    recs = []
    for i, raw in enumerate(Path(log_path).read_bytes().decode("utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            rec = None
        recs.append((i, rec))
    dup = {}
    for i, rec in recs:
        if isinstance(rec, dict):
            dup[rec.get("id")] = dup.get(rec.get("id"), 0) + 1
    verdicts, refused, rqs = [], [], []
    counts = {"span_check_fail": 0, "span_check_none": 0, "evidence_missing": 0, "rule_questions": 0,
              "rule_questions_proves_predicts": 0}

    def refuse(i, rid, why):
        refused.append({"line": i, "id": rid, "why": why})

    for i, rec in recs:
        if not isinstance(rec, dict):
            refuse(i, None, "unparseable"); continue
        rid = rec.get("id")
        if rid not in ents:  # I7-anchor
            refuse(i, rid, "unknown-id"); continue
        if dup[rid] > 1:  # I11-anchor
            refuse(i, rid, "duplicate-id"); continue
        if not isinstance(rec.get("reason"), str) or not rec["reason"].strip():  # I1-anchor
            refuse(i, rid, "no-reason"); continue
        if rec.get("grade") not in GRADES:  # I8-anchor
            refuse(i, rid, "grade-outside-six"); continue
        if rec.get("packet_sha256") != ents[rid]["sha256"]:  # I9-anchor
            refuse(i, rid, "packet-sha-mismatch"); continue
        if not rec.get("dispatch_sha256"):  # I10-anchor
            refuse(i, rid, "no-dispatch-sha"); continue
        miss = [k for k in RECORD_KEYS if k not in rec]
        if miss:
            refuse(i, rid, "missing-field:" + ",".join(miss)); continue
        PK.assert_packet(pdir / f"item-{rid}.json", ents[rid]["sha256"])
        ctx = json.loads((pdir / f"item-{rid}.json").read_bytes())["context"]
        v = {"id": rid}
        v["claim"] = ents[rid]["claim"]  # I5-anchor
        v["grade"] = rec["grade"]  # Q1-anchor
        v["reason"] = rec["reason"]
        v["model"] = rec["model"]
        v["settings"] = rec["settings"]
        v["packet_sha256"] = rec["packet_sha256"]
        v["dispatch_sha256"] = rec["dispatch_sha256"]  # I6-anchor
        sp = spans(rec["reason"])
        bad = [s for s in sp if FL.norm(normalise, s) not in FL.norm(normalise, ctx)]
        v["span_check"] = "fail" if bad else ("ok" if sp else "none")  # I13-anchor
        if bad:
            counts["span_check_fail"] += 1
        if v["span_check"] == "none": counts["span_check_none"] += 1  # I14-anchor
        em = rec["evidence_missing"]
        v["evidence_missing"] = em
        rq, rqt = rec["rule_question"], rec["rule_question_text"] or ""
        v["rule_question"], v["rule_question_text"] = rq, rqt
        if rq:
            counts["rule_questions"] += 1
            rqs.append({"id": rid, "text": rqt})  # Q2-anchor
            if PP.search(rqt): counts["rule_questions_proves_predicts"] += 1  # Q3-anchor
        if em: counts["evidence_missing"] += 1  # I2-anchor
        verdicts.append(v)  # I3-anchor
    return {"verdicts": verdicts, "refused": refused, "rule_question_log": rqs, "counts": counts,
            "accepted_n": len(verdicts), "refused_n": len(refused), "manifest_items_n": len(ents)}


def write_verdicts(outdir, res):
    outdir = Path(outdir)
    b = A.canonical(res)
    h = sha256(b)
    (outdir / "verdicts.json").write_bytes(b)
    (outdir / "verdicts.sha256").write_text(f"{h}  verdicts.json\n")  # I4-anchor
    return h


def verdicts_committed(outdir):
    """True only when verdicts.json and verdicts.sha256 both exist and agree."""
    j, s = Path(outdir) / "verdicts.json", Path(outdir) / "verdicts.sha256"
    if not (j.exists() and s.exists()): return False  # I12-anchor
    return s.read_text().split()[0] == sha256(j.read_bytes())
