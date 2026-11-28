#!/usr/bin/env python3
"""Round 1.1 L1 ingest (inter#224; pre-reg §5 L1, freeze-record addendum "L1 scope"). Pure code, no model call.

Builds the escalation router's items (escalation_router.py docstring, "Item shape") from:
  - the verifier runs that count (amendment 5 E4/E5; freeze-record addendum "verifier phase complete"):
      every <verifier-dir-v2>/*.out whose meta has api_calls <= 2 and sum_all <= 110,000
      (a run over either is budget-incomplete: excluded and listed by name), plus the one kept
      batch-1 run, W1820708574 (--verifier-b1-file). No other batch-1 file is accepted.
  - the doubt list (verifier_doubts_all_r11.json, {paper: [n, ...]}; L1 scope = every verifier doubt);
  - the L1 checker answers (<l1-dir>/<paper>.answer_RAW.txt + <paper>.meta.json, one fresh
    checker_v1.py call per doubted paper, full grader input). Only the doubted n's are read.

The L1 answer parser is NOT reimplemented: `parse_grade_lines` is loaded from checker_v1.py at
contextus-spike commit 4448e85 by verified content (git show into memory, sha256 == amendment 4's
pin, then exec). A mismatched sha is a ParserPinError; nothing unverified is executed.

Per item:
  id = [paper, n]; source = "verifier";
  l0 = L0 status of that paper's verifier output (l0_checks.check_rater_run, role "verifier"):
       ok | reject | void. A void is printed loudly to stderr and makes summary.run_validity void (§8).
  verifier = {"grade": g, "doubt": bool}   (grade None when the paper's L0 is not ok)
  l1 = {"grade": g} for a doubted claim once L1 is ingested; None otherwise (L1 dir absent ->
       every doubted item routes as pending at L1).

Named errors (never a silent None): ParserPinError, VerifierInputError, DoubtListMismatch,
L1AnswerError (missing/bad meta; a successful parse that lacks a doubted n), L1ParityVoid (L1 checker
meta fails C3/prompt parity), L1SetMismatch (graded (paper, n) set, plus the doubted claims of
L1-L0-rejected papers, != the doubt list; e.g. a doubted paper missing from the L1 dir).

L1 L0 reject (coordinator ruling on real data, contextus-spike caf58d2): an answer the pinned parser
rejects (e.g. a one-ended ```json fence, amendment 4 D4) does not raise. The paper is recorded in
summary.l1_l0_reject (paper, reason, doubted n's), its doubted items keep l1 = None and route as
pending at L1, and the summary counts them (overall and without W1820708574). Never repaired.

Interpretations (spec silent):
  I1 The expected n-set for both the verifier L0 check and the L1 parse is the paper's claim set,
     read from its grader input (the JSON lines after the last "## Claims" line). The checker grades
     the full input, so the pinned parser is given the full set; doubted n's are then selected.
  I2 The L1 checker meta goes through l0_checks.check_rater_run("L1-checker", ...) (R2: C3 for every
     rater run). Void -> L1ParityVoid; reject cannot occur after a successful parse.
  I3 Verifier doubt flags on L0-ok papers must equal the doubt list exactly (DoubtListMismatch).

CLI:
  l1_ingest.py --doubts D --verifier-dir-v2 V2 --verifier-b1-file B1 --l1-dir L1 --out ITEMS.json
               [--grader-inputs-dir G] [--route]
  writes ITEMS.json, ITEMS.summary.json, and with --route ITEMS.routed.json.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import escalation_router  # noqa: E402
import l0_checks  # noqa: E402

RUN1 = HERE.parent
PINNED_RUBRIC_FILE = RUN1 / "vocab" / "relation-rubric-v1.txt"
PINNED_RUBRIC_SHA = "f950c385c016e8c0b23b6e8e8941d0448fcb049a31eb7fa404f3ed7f1b4eed23"
DEFAULT_GRADER_INPUTS = RUN1 / "s5_grader_inputs_A2"

# Amendment 4 "Runner re-pin": checker_v1.py at contextus-spike 4448e85.
PARSER_COMMIT = "4448e85"
PARSER_PATH = "spikes/run1/checker_v1.py"
PARSER_SHA = "5f2997e15f2e87ab6f36d386197994b3b61e6ebaa09b5a996cc7e736290d0eb5"

# Amendment 5 E1/E3/E5: a counting run makes <= 2 API calls and is <= 110,000 four-field.
MAX_API_CALLS = 2
PER_RUN_STOP = 110_000
B1_KEPT_PAPER = "W1820708574"   # amendment 5 E4; C1 note: report with and without it


class L1IngestError(Exception):
    pass


class ParserPinError(L1IngestError):
    pass


class VerifierInputError(L1IngestError):
    pass


class DoubtListMismatch(L1IngestError):
    pass


class L1AnswerError(L1IngestError):
    pass


class L1ParityVoid(L1IngestError):
    pass


class L1SetMismatch(L1IngestError):
    pass


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


# ---------------- pinned parser ----------------

def git_show_bytes(commit=PARSER_COMMIT, path=PARSER_PATH, repo=HERE):
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"],
                          check=True, capture_output=True).stdout


def load_pinned_parser(source_bytes=None, pin=PARSER_SHA):
    """Return the pinned parse_grade_lines. The bytes are verified against the pin before any exec."""
    b = git_show_bytes() if source_bytes is None else source_bytes
    got = sha256_bytes(b)
    if got != pin:
        raise ParserPinError(f"checker_v1.py sha {got} != pinned {pin}; refusing to exec")
    mod = types.ModuleType("checker_v1_pinned")
    mod.__file__ = f"<git {PARSER_COMMIT}:{PARSER_PATH}>"
    exec(compile(b, mod.__file__, "exec"), mod.__dict__)
    return mod.parse_grade_lines


# ---------------- inputs ----------------

def claim_ns(grader_inputs_dir, paper):
    p = Path(grader_inputs_dir) / f"{paper}.grader_input.txt"
    if not p.is_file():
        raise VerifierInputError(f"{paper}: no grader input at {p}")
    lines = p.read_text(encoding="utf-8").splitlines()
    heads = [i for i, ln in enumerate(lines) if ln == "## Claims"]
    if not heads:
        raise VerifierInputError(f"{paper}: grader input has no '## Claims' line")
    ns = [json.loads(ln)["n"] for ln in lines[heads[-1] + 1:] if ln.strip()]
    if not ns or len(ns) != len(set(ns)):
        raise VerifierInputError(f"{paper}: empty or duplicate claim n's in grader input")
    return ns


def load_doubts(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise DoubtListMismatch("doubt list must be {paper: [n, ...]}")
    out = {}
    for p, ns in d.items():
        if not isinstance(ns, list) or len(ns) != len(set(ns)) or not all(
                isinstance(n, int) and not isinstance(n, bool) for n in ns):
            raise DoubtListMismatch(f"{p}: doubt entry must be a list of distinct ints")
        out[p] = set(ns)
    return out


def counting_runs(verifier_dir_v2, verifier_b1_file):
    """[(paper, out_path, meta)] for the runs that count, plus the budget-incomplete list."""
    b1 = Path(verifier_b1_file)
    if b1.name != f"{B1_KEPT_PAPER}.out":
        raise VerifierInputError(f"batch-1 file must be {B1_KEPT_PAPER}.out (amendment 5 E4), got {b1.name}")
    cands = [(p.stem, p) for p in sorted(Path(verifier_dir_v2).glob("*.out"))]
    if not cands:
        raise VerifierInputError(f"no verifier outputs in {verifier_dir_v2}")
    if any(stem == B1_KEPT_PAPER for stem, _ in cands):
        raise VerifierInputError(f"{B1_KEPT_PAPER} is in the v2 dir as well as kept from batch 1")
    cands.append((B1_KEPT_PAPER, b1))
    runs, incomplete = [], []
    for paper, out in cands:
        mp = out.with_suffix(".meta.json")
        if not mp.is_file():
            raise VerifierInputError(f"{paper}: no meta at {mp}")
        meta = json.loads(mp.read_text(encoding="utf-8"))
        if meta.get("paper") != paper:
            raise VerifierInputError(f"{paper}: meta paper is {meta.get('paper')!r}")
        calls, total = meta.get("api_calls"), meta.get("sum_all")
        if not isinstance(calls, int) or not isinstance(total, int):
            raise VerifierInputError(f"{paper}: meta lacks int api_calls/sum_all")
        if calls > MAX_API_CALLS or total > PER_RUN_STOP:
            incomplete.append({"paper": paper, "api_calls": calls, "sum_all": total,
                               "source": "b1" if out == b1 else "v2"})
            continue
        runs.append((paper, out, meta))
    return runs, incomplete


# ---------------- build ----------------

def build_verifier_items(runs, grader_inputs_dir, doubts):
    rubric_id = PINNED_RUBRIC_FILE.read_text(encoding="utf-8").splitlines()[0]
    pin_errs = l0_checks.check_pin_consistency(PINNED_RUBRIC_FILE, PINNED_RUBRIC_SHA, rubric_id)
    if pin_errs:
        raise VerifierInputError(f"pinned rubric incoherent: {pin_errs}")
    items, l0_by_paper, ns_by_paper = [], {}, {}
    for paper, out, meta in runs:
        ns = claim_ns(grader_inputs_dir, paper)
        ns_by_paper[paper] = ns
        rec = {"text": out.read_text(encoding="utf-8"), "received_rubric_sha": meta.get("rubric_sha"),
               "prompt_sha": meta.get("prompt_sha")}
        r = l0_checks.check_rater_run("verifier", rec, PINNED_RUBRIC_SHA, rubric_id, set(ns))
        l0_by_paper[paper] = {k: r[k] for k in ("status", "void_reasons", "errors")}
        if r["status"] == "void":
            print(f"!!! L0 VOID: {paper}: {r['void_reasons']} -- the run is void (§8)", file=sys.stderr)
        by_n = {g["n"]: g for g in r["grades"]}
        if r["status"] == "ok":
            vd = {n for n, g in by_n.items() if g["doubt"]}
            if vd != doubts.get(paper, set()):
                raise DoubtListMismatch(f"{paper}: verifier doubts {sorted(vd)} != doubt list "
                                        f"{sorted(doubts.get(paper, set()))}")
        for n in ns:
            g = by_n.get(n)
            items.append({"id": [paper, n], "source": "verifier", "l0": r["status"],
                          "verifier": {"grade": g["grade"] if g else None,
                                       "doubt": g["doubt"] if g else (n in doubts.get(paper, set()))},
                          "l1": None, "l2": None, "l3": None, "l4": None})
    papers = set(l0_by_paper)
    unknown = set(doubts) - papers
    if unknown:
        raise DoubtListMismatch(f"doubt list names papers with no counting verifier run: {sorted(unknown)}")
    for p, ds in doubts.items():
        bad = ds - set(ns_by_paper[p])
        if bad:
            raise DoubtListMismatch(f"{p}: doubted n's not in the paper's claims: {sorted(bad)}")
    return items, l0_by_paper, ns_by_paper


def read_l1(l1_dir, doubts, ns_by_paper, parse):
    """({(paper, n): grade} for exactly the doubted claims, defenced count, l1_meta, l1_l0_reject).

    A pinned-parser rejection of a paper's answer is an L1 L0 reject (amendment 4 D4: a one-ended
    fence is refused by design): recorded with its reason, never repaired, never raised. Its doubted
    items get no L1 grade and route as pending at L1."""
    rubric_id = PINNED_RUBRIC_FILE.read_text(encoding="utf-8").splitlines()[0]
    graded, defenced, l1_meta, rejected = {}, 0, {}, {}
    for paper in sorted(doubts):
        ans, mp = Path(l1_dir) / f"{paper}.answer_RAW.txt", Path(l1_dir) / f"{paper}.meta.json"
        if not ans.is_file():
            continue   # caught by the set-equality check below, by name
        if not mp.is_file():
            raise L1AnswerError(f"{paper}: L1 answer without meta ({mp})")
        meta = json.loads(mp.read_text(encoding="utf-8"))
        if meta.get("label") != paper:
            raise L1AnswerError(f"{paper}: L1 meta label is {meta.get('label')!r}")
        full = ns_by_paper[paper]
        try:
            grades, was_fenced = parse(ans.read_text(encoding="utf-8"), full)
        except SystemExit as e:
            # C3/prompt parity still applies to a rejected run's meta: void dominates reject.
            pv = l0_checks.check_rater_run("L1-checker", {"meta": meta, "grades": {}},
                                           PINNED_RUBRIC_SHA, rubric_id, set(full))
            if pv["status"] == "void":
                raise L1ParityVoid(f"{paper}: L1 checker parity void: {pv['void_reasons']}")
            rejected[paper] = {"paper": paper, "reason": str(e), "doubted_n": sorted(doubts[paper])}
            print(f"!!! L1 L0 REJECT: {paper}: {e} -- doubted items stay pending at L1", file=sys.stderr)
            continue
        defenced += bool(was_fenced)
        lacking = sorted(set(doubts[paper]) - set(grades))
        if lacking:   # a successful parse that lacks a doubted n is an error, never a silent None
            raise L1AnswerError(f"{paper}: L1 answer lacks doubted n={lacking[0]} (all lacking: {lacking})")
        chk =l0_checks.check_rater_run("L1-checker", {"meta": meta, "grades": grades},
                                        PINNED_RUBRIC_SHA, rubric_id, set(full))
        if chk["status"] == "void":
            raise L1ParityVoid(f"{paper}: L1 checker parity void: {chk['void_reasons']}")
        if chk["status"] != "ok":
            raise L1AnswerError(f"{paper}: L1 L0 {chk['status']}: {chk['errors']}")
        l1_meta[paper] = {"defenced": bool(was_fenced), "rubric_sha": meta.get("rubric_sha"),
                          "prompt_sha": meta.get("prompt_sha")}
        for n in sorted(doubts[paper]):
            if n not in grades:
                raise L1AnswerError(f"{paper}: L1 answer lacks doubted n={n}")
            graded[(paper, n)] = grades[n]
    return graded, defenced, l1_meta, rejected


def check_set_equality(graded, doubts, rejected=()):
    """L1-graded claims plus the doubted claims of L1-L0-rejected papers must equal the doubt list."""
    want = {(p, n) for p, ns in doubts.items() for n in ns}
    rej = {(p, n) for p in rejected for n in doubts.get(p, ())}
    got = set(graded)
    if got & rej or (got | rej) != want:
        raise L1SetMismatch(f"L1-graded set != doubt list: missing {sorted(want - got - rej)}, "
                            f"extra {sorted((got | rej) - want)}, graded-and-rejected {sorted(got & rej)}")


def _counts(ver, rejected):
    return {"verifier_items": len(ver),
            "l0_ok_items": sum(i["l0"] == "ok" for i in ver),
            "doubted": sum(bool(i["verifier"]["doubt"]) for i in ver),
            "l1_graded": sum(i["l1"] is not None for i in ver),
            "l1_l0_reject_items": sum(bool(i["verifier"]["doubt"]) and i["id"][0] in rejected for i in ver),
            "l1_l0_reject_papers": len({i["id"][0] for i in ver if i["id"][0] in rejected}),
            "papers": len({i["id"][0] for i in ver})}


def ingest(doubts_path, verifier_dir_v2, verifier_b1_file, l1_dir, grader_inputs_dir=DEFAULT_GRADER_INPUTS,
           parse=None):
    doubts = load_doubts(doubts_path)
    runs, incomplete = counting_runs(verifier_dir_v2, verifier_b1_file)
    items, l0_by_paper, ns_by_paper = build_verifier_items(runs, grader_inputs_dir, doubts)
    l1_present = l1_dir is not None and Path(l1_dir).is_dir()
    defenced, l1_meta, rejected = 0, {}, {}
    if l1_present:
        parse = parse or load_pinned_parser()
        graded, defenced, l1_meta, rejected = read_l1(l1_dir, doubts, ns_by_paper, parse)
        check_set_equality(graded, doubts, rejected)
        for it in items:
            g = graded.get(tuple(it["id"]))
            if it["id"][0] in rejected:
                it["l1"] = None   # L1 L0 reject: unusable, never repaired -> pending at L1
            elif g is not None:
                it["l1"] = {"grade": g}
    items.sort(key=lambda i: (i["id"][0], i["id"][1]))
    validity = l0_checks.run_validity(list(l0_by_paper.values()))
    without = [i for i in items if i["id"][0] != B1_KEPT_PAPER]
    summary = {
        "l1_status": "ingested" if l1_present else "absent (all doubted items pending at L1)",
        "counts": _counts(items, rejected),
        "counts_without_" + B1_KEPT_PAPER: _counts(without, rejected),
        "l1_l0_reject": [rejected[p] for p in sorted(rejected)],
        "doubt_list": {"papers": len(doubts), "claims": sum(len(v) for v in doubts.values()),
                       "sha256": sha256_bytes(Path(doubts_path).read_bytes())},
        "defenced": defenced,
        "budget_incomplete": incomplete,
        "l0_by_paper": l0_by_paper,
        "l0_void_papers": sorted(p for p, r in l0_by_paper.items() if r["status"] == "void"),
        "l0_reject_papers": sorted(p for p, r in l0_by_paper.items() if r["status"] == "reject"),
        "run_validity": validity,
        "l1_meta": l1_meta,
        "parser_pin": {"commit": PARSER_COMMIT, "path": PARSER_PATH, "sha256": PARSER_SHA,
                       "loaded": l1_present},
        "c1_note": f"{B1_KEPT_PAPER} is a verifier-v1 dispatch rating (batch 1, before the read plan); "
                   "every headline figure is reported with and without it.",
    }
    return items, summary


def route(items):
    without = [i for i in items if i["id"][0] != B1_KEPT_PAPER]
    return {"with_" + B1_KEPT_PAPER: escalation_router.route_all(items),
            "without_" + B1_KEPT_PAPER: escalation_router.route_all(without)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--doubts", required=True)
    ap.add_argument("--verifier-dir-v2", required=True)
    ap.add_argument("--verifier-b1-file", required=True)
    ap.add_argument("--l1-dir", required=True, help="s5_r1.1_l1/; if absent, L1 is pending")
    ap.add_argument("--out", required=True, help="items JSON; sidecars <stem>.summary.json / .routed.json")
    ap.add_argument("--grader-inputs-dir", default=str(DEFAULT_GRADER_INPUTS))
    ap.add_argument("--route", action="store_true")
    a = ap.parse_args(argv)
    items, summary = ingest(a.doubts, a.verifier_dir_v2, a.verifier_b1_file, a.l1_dir, a.grader_inputs_dir)
    out = Path(a.out)
    stem = out.with_suffix("")
    out.write_text(json.dumps(items, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    Path(f"{stem}.summary.json").write_text(json.dumps(summary, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    if a.route:
        Path(f"{stem}.routed.json").write_text(json.dumps(route(items), sort_keys=True, indent=1) + "\n",
                                               encoding="utf-8")
    c = summary["counts"]
    print(f"items {c['verifier_items']} doubted {c['doubted']} l1_graded {c['l1_graded']} "
          f"defenced {summary['defenced']} budget_incomplete {[b['paper'] for b in summary['budget_incomplete']]} "
          f"run_validity {summary['run_validity']['status']} l1 {summary['l1_status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
