#!/usr/bin/env python3
"""Round 1.2a packet #72 (R72 G1): THE REAL-RUN ENTRY, its SAFE FRONT. Everything before any call: the
arguments, the all-paper dry-run plan and its sha, the refusals, and the run-wide ceiling gate. The run
path that binds the runners to many papers is Group 2 (packet #73); until then a real run that passes
every check stops with RunRefusal('run path not built'). Reuses r1.2a_probe_run's helpers by import.
  * Every argument required, none defaulted for anything that spends. The papers are a FILE, one id a
    line, in RUN ORDER; line 1 is the chunked sentinel / Opus echo check (recorded in the plan). Scope
    is the list: nothing about E, S, M or F here. --purpose must be pilot; --max-step extract|s2|s4.
  * --dry-run creates no runner, writes nothing, calls nothing; prints the plan and its sha256 and exits
    0, or 3 with REFUSED lines. A real run needs --dry-run-sha256 equal to that sha.
  * Claude projections (weighted tokens): each extraction call G.projected(chars, RATE, reserve); each
    Opus grading call s3.grader_estimate(chars, S4_PLAN_MAX_CLAIMS) + reserve, 2 calls at s2, 4 at s4.
BUILD ONLY: the tests use the stub binaries and fakes; no model call, no network."""
import argparse
import hashlib
import importlib.util
import json
import stat
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("r1_2a_probe_run_pl", HERE / "r1.2a_probe_run.py")
PR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PR)
G, CK, L3, TS = PR.G, PR.CK, PR.L3, PR.TS
LOOP = PR._load("r1.2a_run_loop.py", "r1_2a_run_loop_pl")  # r75: the run loop
LOGS = PR._load("r1.2a_run_logs.py", "r1_2a_run_logs_pl")  # r75: the beekeeper's logs
SF = PR._load("r1.2a_sysfile.py", "r1_2a_sysfile_pl")
STEPS = {"extract": 0, "s2": 2, "s4": 4}  # Opus grading calls per paper
EXTRA = (("papers", str), ("run-ceiling", int), ("gemini-dollar-cap", str))
# r93 (packet #93 item 3, cartan 2111): the HIGH density re-fit to the worst part measured, part 2 of 2011.08808:
# 39,695 output tokens / 30,404 characters = 1.306 -> 1.31 output tokens per character, rounded up (the old
# 1.5 claims x 435 per 1,000 chars = 0.6525 under-projected). A part's projected output may not exceed
# PART_OUT_MAX_HIGH: headroom under the 128,000 pin (runners.MAX_OUTPUT_TOKENS, claude-opus-5-5's max output).
PART_OUT_MAX_HIGH = 120000  # U2-anchor
HIGH_OUT_PER_10K_CHARS = 13100  # 1.31 per character, x10,000 so the arithmetic stays exact  # DF93-anchor
# r93 item 4 (cartan 2113): PROJECTION ONLY (the part cut points stay on EST_FIXED / EST_MILLI_PER_CHAR). Part 1
# of 2011.08808 weighed 51,816 against pilot-1's about 40.8k with output unchanged (16,701 vs 16,721): the rubric
# rides in the system text of every extraction call. Added to each EXTRACTION call's projection; grading: none.
RUBRIC_INPUT_ALLOWANCE = 11000  # RA93-anchor


def part_out_high(chars):
    """The projected output tokens of one part at the high density, rounded up."""
    return -(-chars * HIGH_OUT_PER_10K_CHARS // 10000)


def part_out_over(chars):
    return chars * HIGH_OUT_PER_10K_CHARS > PART_OUT_MAX_HIGH * 10000


def extract_projected(n, chars, reserve):
    """r93 items 2 and 4 (cartan 2111, 2113): ONE rule for an EXTRACTION call's projection, used by the plan
    total and the per-call gate: input on n characters, output max(reserve, part_out_high(chars)), plus the
    rubric allowance. Grading calls keep G.projected with the flat reserve."""
    out = max(int(reserve), part_out_high(chars))  # PJ93-anchor
    return G.projected(n, G.RATE_DEFAULT, out) + RUBRIC_INPUT_ALLOWANCE


def gate_projections(reserve):
    """r93: the per-call gate's (grading, extraction) projections. The gate cannot see the part's character
    count, so the extraction output term uses the call's text length (conservative: it holds the part)."""
    return (lambda n: G.projected(n, G.RATE_DEFAULT, reserve)), (lambda n, chars: extract_projected(n, chars, reserve))


class RunRefusal(Exception):
    pass


def parse_args(argv):
    p = argparse.ArgumentParser(prog="r1.2a_pilot_run.py")
    for name, t in tuple(x for x in PR.ARGS if x[0] != "paper-id") + EXTRA:
        p.add_argument(f"--{name}", type=t, required=True)
    p.add_argument("--data-dir", default=None)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--dry-run-sha256", default=None)
    p.add_argument("--prediction", default=None)
    p.add_argument("--prediction-sha256", default=None)
    return p.parse_args(argv)


def read_papers(path):
    try:
        ids = [x.strip() for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    except (OSError, UnicodeDecodeError) as e:
        raise RunRefusal(f"paper list {path!r} missing or unreadable: {e}")
    if not ids: raise RunRefusal(f"paper list {path!r} is empty")  # Q6-anchor
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup: raise RunRefusal(f"duplicate paper id(s) in the list: {', '.join(dup)}")  # Q4-anchor
    return ids


def validate(a):
    if a.purpose != "pilot": raise RunRefusal(f"--purpose must be pilot (this entry runs only the pilot), got {a.purpose!r}")  # Q5-anchor
    if a.max_step not in STEPS: raise RunRefusal(f"--max-step must be one of {sorted(STEPS)}, got {a.max_step!r}")
    ids = read_papers(a.papers)
    v = PR.validate(argparse.Namespace(**dict(vars(a), purpose="probe", max_step="s2", check_call=None)))
    return dict(v, ids=ids)


def ceiling_gate(spent_x10, projected_x10, ceiling):
    """The run-wide pre-call gate: True iff the call may go (spent + projection within the ceiling)."""
    return spent_x10 + projected_x10 <= 10 * ceiling  # Q8-anchor


def plan(a, v):
    inp = PR.load_inputs(argparse.Namespace(**dict(vars(a), paper_id=v["ids"][0])), v)
    ents = {e["arxiv"]: (d, e) for d, e in TS.manifest_entries(v["data_dir"])}
    gr = PR.grading(a, v, inp)
    rows, bad, total = [], [], 0
    for pid in v["ids"]:
        if pid not in ents: raise RunRefusal(f"paper {pid}: no manifest entry")
        bm = TS.load_paper(*ents[pid])
        text = bm["text"]
        pl = CK.plan(bm, v["W"], a.window_source, a.S)
        plen = [p["end"] - p["start"] for p in pl["log"]["parts"]]
        oc = plen if len(plen) == len(pl["calls"]) else [len(c) for c in pl["calls"]]  # r93: the part chars
        proj = [extract_projected(len(c), o, a.max_output_reserve) for c, o in zip(pl["calls"], oc)]
        grade = [L3.s3.grader_estimate(len(text), PR.S4_PLAN_MAX_CLAIMS) + a.max_output_reserve] * STEPS[a.max_step]
        modes = PR.s4_modes(gr["graders"], len(text), PR.S4_PLAN_MAX_CLAIMS)
        total += sum(proj) + sum(grade)
        if proj[0] > a.stop: bad.append(f"{pid}: first extraction call {proj[0]} over its stop {a.stop}")  # Q3-anchor
        if PR.s4_refusal(modes): bad.append(f"{pid}: {PR.s4_refusal(modes)}")  # Q1-anchor
        over = [i for i, n in enumerate(plen, 1) if part_out_over(n)]
        if over: bad.append(f"{pid}: part(s) {over} projected output at high density over PART_OUT_MAX_HIGH {PART_OUT_MAX_HIGH}")  # U1-anchor
        rows.append({"paper": pid, "k": len(pl["calls"]), "plan_log_sha256": pl["log_sha256"],
                     "paper_text_sha256": G.sha256(text), "calls": {"A": len(proj), "C_opus": len(grade),
                     "C_gemini": STEPS[a.max_step]}, "projected": proj, "grading_projected": grade,
                     "projected_sum": sum(proj) + sum(grade), "stop": a.stop, "s4_modes": modes,
                     "part_chars": plen, "part_out_high": [part_out_high(n) for n in plen]})
    pt = None
    if a.prediction or a.prediction_sha256:  # r76 F2 (cartan 1918): the plan prints the prediction beside the ceiling
        pt = LOGS.read_prediction(a.prediction, a.prediction_sha256)["total"]
        if not pt: raise RunRefusal(f"prediction {a.prediction}: no TOTAL line (central, high, pass line)")
        if a.run_ceiling < pt["pass_line"]: bad.append(f"--run-ceiling {a.run_ceiling} below the prediction's pass line {pt['pass_line']}")  # W4-anchor
    if total > a.run_ceiling: bad.append(f"projected Claude total {total} over the run-wide ceiling {a.run_ceiling}")  # Q2-anchor
    gem = PR.gemini_dollars(0, 0, a.gemini_token_ceiling, a.gemini_price_in, a.gemini_price_out)
    d = {"purpose": a.purpose, "head": a.head, "seed": a.seed, "max_step": a.max_step, "S": a.S, "W": v["W"],
         "W_source": a.window_source, "sentinel": v["ids"][0], "papers": rows, "part_out_max_high": PART_OUT_MAX_HIGH,
         "system_sha256": PR.system_shas(inp),  # B6-anchor
         "claude_env": {PR.R.MAX_OUTPUT_ENV: PR.R.check_max_output(PR.R.MAX_OUTPUT_TOKENS)}, "s4_max_claims": PR.S4_PLAN_MAX_CLAIMS,
         "inputs_sha256": dict(sorted(inp["shas"].items())), "reserve": a.max_output_reserve, "rate": G.RATE_DEFAULT,
         "models": {"extract": a.extract_model, "grader_opus": a.grader_opus_model, "gemini": a.gemini_model},
         "totals": {"claude_projected": total, "run_ceiling": a.run_ceiling, "prediction": pt, "within": total <= a.run_ceiling,
                    "gemini_ceiling_tokens": a.gemini_token_ceiling, "gemini_dollars_upper": str(gem),
                    "gemini_dollar_cap": a.gemini_dollar_cap, "gemini_prices": [a.gemini_price_in, a.gemini_price_out]}}
    return d, bad


def main(argv=None, out=None):
    out = out or sys.stdout
    a = parse_args(argv)
    v = validate(a)
    d, bad = plan(a, v)
    pbytes, psha = G.canonical(d)
    if a.dry_run:
        text = pbytes.decode("utf-8") if isinstance(pbytes, bytes) else pbytes
        out.write(text.rstrip("\n") + "\n" + f"dry-run-sha256 {psha}\n" + "".join(f"REFUSED: {b}\n" for b in bad))
        return 3 if bad else 0
    if bad: raise RunRefusal("; ".join(bad))
    if a.dry_run_sha256 != psha: raise RunRefusal(f"--dry-run-sha256 {a.dry_run_sha256!r} != this plan's {psha}: run --dry-run first")  # Q7-anchor
    if not (a.prediction and a.prediction_sha256): raise RunRefusal("--prediction and --prediction-sha256 are required for a real run")
    res = real_run(a, v, psha, LOGS.read_prediction(a.prediction, a.prediction_sha256))
    out.write(json.dumps({"run_halt": res["run_halt"], "papers": res["papers"]}, sort_keys=True) + "\n")
    return 0


def s4_make(a, ctx, sysdir, log):
    """S4 on the file route, one runner per (grader, system) as L3's flow caches them, each behind Wrap."""
    def make(g, system, system_sha):
        if g["name"] == "gemini":  # r80 (cartan 1956): no file route; the sha is of the EXACT str handed to the runner
            gst = system.decode("utf-8") if isinstance(system, bytes) else system
            inner = PR.R.gemini_runner(a.gemini_python, a.gemini_model, gst,
                                       a.gemini_temperature, a.gemini_thinking_budget, a.timeout, a.gemini_server_dir)
            inner.meta = dict(inner.meta, system_route="gemini-text", system_file_sha256=hashlib.sha256(gst.encode("utf-8")).hexdigest())  # Y8-anchor
        else:
            inner = SF.opus_file_runner(a.claude_bin, sysdir, system, system_sha, a.grader_opus_model, a.timeout, log, turns_halt=False)  # Y1-anchor  # TH5-anchor
        gem = g["name"] == "gemini"  # r76 F1: Gemini S4 carries the paper in its system text; Claude S4 takes L3's projection
        st = system.decode("utf-8") if isinstance(system, bytes) else system
        return LOOP.Wrap(g["name"], PR.P.PROVIDERS[g["name"]], inner, ctx, "C", sys_chars=len(st) if gem else 0, s4=not gem)
    return make


def make_sysdir(rd):
    """r79: the per-run S4 system-file directory, created in the REAL run only (mode 0o700) before any runner;
    one that already exists looser than 0o700 is REFUSED, never chmodded (cartan 1947). check_run_dir is unchanged."""
    sd = rd / "s4-system"
    if sd.is_dir() and stat.S_IMODE(sd.stat().st_mode) & 0o077:  # Y7-anchor
        raise RunRefusal(f"the per-run system-file directory {sd} exists with mode {oct(stat.S_IMODE(sd.stat().st_mode))}, "
                         "looser than 0o700: refused, never chmodded (fix or remove it by hand)")
    sd.mkdir(mode=0o700, exist_ok=True)  # Y6-anchor
    return sd


def refused(name):
    """r84: the grader slot in --max-step extract: no runner exists; a call is refused, never sent."""
    def f(text): raise RunRefusal(f"{name}: no grader runner under --max-step extract (r84)")
    f.meta = {"refused": True}
    return f


def real_run(a, v, psha, pred):
    """The loop over the list with the real runners; a resume reuses --out-dir (sealed papers skipped)."""
    P = PR.P
    rd = Path(a.out_dir)
    rd.mkdir(parents=True, exist_ok=True)
    sysdir = make_sysdir(rd)  # r79: before any runner; the dry run never reaches here
    inp = PR.load_inputs(argparse.Namespace(**dict(vars(a), paper_id=v["ids"][0])), v)
    cost = P.PC.PilotCost(rd / "cost.jsonl", a.stop, P.PROVIDERS)
    ctx = LOOP.Ctx(cost=cost, gate=ceiling_gate, projected=gate_projections(a.max_output_reserve)[0], projected_a=gate_projections(a.max_output_reserve)[1],
                   ceiling=a.run_ceiling, gemini_cap=a.gemini_dollar_cap, price_in=a.gemini_price_in,
                   price_out=a.gemini_price_out, gemini_rate=G.RATE_DEFAULT, gemini_max_output=a.gemini_max_output,
                   calls_path=rd / "calls.jsonl", clock=time.monotonic, halt_cls=P.PC.Halt)
    ns = len(inp["system"].decode("utf-8"))  # r76 F1: the grader system goes with every grading call
    rs = PR.make_runners(a, inp, grade_turns_halt=False)  # r84 # TH4-anchor: num_turns > 1 is RECORDED on a grading call, never a halt (cartan 2323) (cartan 2020): --max-step extract runs stage A (+B records) only
    live = ("extract",) if a.max_step == "extract" else tuple(rs)  # XM2-anchor
    runners = LOOP.wrap_all({n: (r if n in live else refused(n)) for n, r in rs.items()}, ctx, P.PROVIDERS, sys_chars={"opus": ns, "gemini": ns})
    stages = ("A", "B") if a.max_step == "extract" else ("A", "B", "C")  # XM1-anchor
    pstop = a.stop  # XM3-anchor
    grading = dict(PR.grading(a, v, inp), s4={"assembled": inp["system"], "make_runner": s4_make(a, ctx, sysdir, [])})
    check = P.make_check(inp["rubric_id"], PR.X.load_validator(inp["x1"]["validator"]),
                         json.loads(inp["x1"]["registry"].decode("utf-8")), inp["normalise"])
    ents = {e["arxiv"]: (d, e) for d, e in TS.manifest_entries(v["data_dir"])}
    per = lambda pid, od: P.run_probe(pid, TS.load_paper(*ents[pid]), out_dir=od, runners=runners, stop=pstop,  # noqa: E731
                                      stages=stages, purpose=a.purpose, normalise=inp["normalise"], check=check, W=v["W"],
                                      W_source=a.window_source, head=a.head, inputs_sha256=inp["shas"], seed=a.seed,
                                      S=a.S, reserve=a.max_output_reserve, model=a.extract_model, cost=cost, grading=grading)
    rep = lambda pid, od: LOGS.paper_report(pid, od, cost_path=rd / "cost.jsonl", calls_path=rd / "calls.jsonl",  # noqa: E731
                                            pred=pred, price_in=a.gemini_price_in, price_out=a.gemini_price_out)
    meta = {"dry_run_sha256": psha, "prediction_sha256": pred["sha256"], "head": a.head, "max_step": a.max_step, "runners_live": sorted(live),
            "claude_env": {PR.R.MAX_OUTPUT_ENV: PR.R.check_max_output(PR.R.MAX_OUTPUT_TOKENS)},
            "run_ceiling": a.run_ceiling, "gemini_dollar_cap": a.gemini_dollar_cap, "papers_list": v["ids"]}
    return LOOP.run_loop(v["ids"], run_dir=rd, ctx=ctx, per_paper=per, report=rep, meta=meta)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RunRefusal, PR.ProbeRefusal, G.PilotRefusal, L3.Refusal, PR.X.Refusal, TS.TextStructRefusal, LOGS.PredictionRefusal) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
