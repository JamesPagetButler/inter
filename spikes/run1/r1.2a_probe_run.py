#!/usr/bin/env python3
"""Round 1.2a line L5 packet #52: THE PROBE ENTRY POINT. main(argv) runs r1.2a_pilot.run_probe for ONE
paper with the REAL runners bound to the PINNED inputs; it writes nothing outside --out-dir (which
must not exist). It is the only thing the probe run executes; the full run gets its own entry.

  * Every argument is REQUIRED, none defaulted (--check-call alone is optional; the data directory
    is --data-dir or CONTEXTUS_R12A_DATA, never written into a file). --purpose must be `probe`,
    --max-step must be `s2`, --window-tokens `unknown` is refused (pre-reg r46).
  * Binds the extraction prompt, rubric, registry and validator exactly as r1.2a_x1_extract.PINS pins
    them (git show + check_pin; a mismatch refuses); the grader / resolution / adjudicator prompts and
    the v3 rubric as r1.2a_l3_call pins them; the assembled grader system message's sha256 for both
    graders is checked against r1.2a_l3_call.ASSEMBLED_SHA and recorded in the manifest inputs.
  * --dry-run creates no runner and writes no file: it prints the plan (paper, k parts, calls per
    stage, per-call projections and their sum against --stop, the Gemini ceiling in tokens and in
    dollars) and its sha256, and exits 0. A real run needs --dry-run-sha256 equal to that sha (so
    the run is the plan that was shown); a wrong or missing one refuses.
  * Gemini dollars (cartan seq 1698): prompt at the input rate; thoughts AND candidates at the
    OUTPUT rate (as r1.2a_pilot_cost.GeminiGate counts them).
BUILD ONLY here: the tests exercise it with the stub binaries; no model call, no network.
"""
import argparse
import importlib.util
import json
import os
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P = _load("r1.2a_pilot.py", "r1_2a_pilot_pr")
G, CK, X, L3 = P.G, P.CK, P.X, P.FLOW.L3
TS = CK.TS
R = _load("r1.2a_runners.py", "r1_2a_runners_pr")

# The S4 plan-stop claims bound (contextus-impl seq 1874): a PLANNING bound, not a measurement; claims are
# unknown before extraction. About twice the pilot average of ~206 claims a paper; the probe paper had 57.
S4_PLAN_MAX_CLAIMS = 400
WINDOW_SOURCE_PREFIX = "Anthropic model documentation (pointer), "
# (flag, type); every one required
ARGS = (("paper-id", str), ("out-dir", str), ("repo", str), ("purpose", str), ("head", str),
        ("seed", str), ("claude-bin", str), ("extract-model", str), ("grader-opus-model", str),
        ("gemini-python", str), ("gemini-server-dir", str), ("gemini-model", str),
        ("gemini-temperature", str), ("gemini-thinking-budget", int), ("gemini-estimate", str),
        ("window-tokens", str), ("window-source", str), ("S", int), ("stop", int),
        ("max-output-reserve", int), ("gemini-token-ceiling", int), ("gemini-price-in", str),
        ("gemini-price-out", str), ("gemini-max-output", int), ("max-step", str), ("timeout", int),
        ("grader-prompt", str), ("resolution-prompt", str), ("adjudicator-prompt", str))


class ProbeRefusal(Exception):
    pass


def parse_args(argv):
    p = argparse.ArgumentParser(prog="r1.2a_probe_run.py")
    for name, t in ARGS:
        p.add_argument(f"--{name}", type=t, required=True)  # PR0-anchor
    p.add_argument("--data-dir", default=None)
    p.add_argument("--check-call", default=None, help="<n>,<step>,<stop>")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--dry-run-sha256", default=None)
    return p.parse_args(argv)


def validate(a):
    if a.purpose != "probe": raise ProbeRefusal(f"--purpose must be probe (this entry runs only the probe), got {a.purpose!r}")  # PR1-anchor
    if a.max_step != "s2": raise ProbeRefusal(f"--max-step must be s2 while --purpose probe, got {a.max_step!r}")  # PR2-anchor
    if not a.window_tokens.isdigit(): raise ProbeRefusal(f"--window-tokens must be a stated integer (r46), got {a.window_tokens!r}")  # PR3-anchor
    if not a.window_source.startswith(WINDOW_SOURCE_PREFIX):
        raise ProbeRefusal(f"--window-source must read '{WINDOW_SOURCE_PREFIX}<date>' (r46)")
    est = a.gemini_estimate.split(",")
    if len(est) != 3 or not all(x.isdigit() for x in est):
        raise ProbeRefusal("--gemini-estimate must be <fixed>,<milli_per_char>,<out_per_claim>")
    cc = None
    if a.check_call is not None:
        parts = a.check_call.split(",")
        if len(parts) != 3 or not parts[0].isdigit() or not parts[2].isdigit():
            raise ProbeRefusal("--check-call must be <n>,<step>,<stop>")
        cc = {"n": int(parts[0]), "step": parts[1], "stop": int(parts[2])}
    return {"W": int(a.window_tokens), "gemini_est": [int(x) for x in est], "check_call": cc,
            "data_dir": L3.data_dir(a.data_dir)}


def load_inputs(a, v):
    """The pinned blobs (sha-checked), the assembled grader system message, normalise and the paper."""
    x1 = {}
    for name in sorted(X.PINS):
        pin = X.PINS[name]
        blob = X.git_show(a.repo, pin["commit"], pin["path"])
        X.check_pin(name, blob)  # PR4-anchor
        x1[name] = blob
    l3 = {"grader": Path(a.grader_prompt).read_bytes(), "resolution": Path(a.resolution_prompt).read_bytes(),
          "adjudicator": Path(a.adjudicator_prompt).read_bytes(), "rubric": x1["rubric"]}
    l3_shas = L3.check_inputs(l3)
    system = L3.assemble(l3["grader"], l3["rubric"])
    got = L3.sha256(system)
    for g in sorted(L3.ASSEMBLED_SHA):
        if got != L3.ASSEMBLED_SHA[g]: raise ProbeRefusal(f"assembled system message for {g}: expected {L3.ASSEMBLED_SHA[g]}, got {got}")  # PR5-anchor
    ent = [(d, e) for d, e in TS.manifest_entries(v["data_dir"]) if e["arxiv"] == a.paper_id]
    if len(ent) != 1:
        raise ProbeRefusal(f"paper {a.paper_id}: {len(ent)} manifest entries (exactly one required)")
    paper = TS.load_paper(*ent[0])
    shas = {f"x1_{n}": X.sha256(b) for n, b in x1.items()}
    shas.update({f"l3_{n}": s for n, s in l3_shas.items()})
    shas.update({f"assembled_{g}": got for g in sorted(L3.ASSEMBLED_SHA)})
    rub = x1["rubric"]  # B4-anchor
    ext = X.extraction_system(x1["prompt"], rub)  # B5-anchor
    return {"x1": x1, "system": system, "extract_system": ext, "shas": shas, "paper": paper,
            "rubric_id": x1["rubric"].decode("utf-8").split("\n", 1)[0],
            "normalise": CK.load_normalise(a.repo)}


def gemini_dollars(prompt, thoughts, candidates, price_in, price_out):
    """Dollars for Gemini tokens; prices per million tokens. Thoughts are billed as OUTPUT (seq 1698)."""
    return (Fraction(price_in) * prompt + Fraction(price_out) * (thoughts + candidates)) / 10 ** 6  # PR7-anchor # PR10-anchor


def plan(a, v, inp):
    pl = CK.plan(inp["paper"], v["W"], a.window_source, a.S)
    proj = [G.projected(len(c), G.RATE_DEFAULT, a.max_output_reserve) for c in pl["calls"]]
    per_call = gemini_dollars(0, a.gemini_thinking_budget, a.gemini_max_output, a.gemini_price_in, a.gemini_price_out)
    ceiling = gemini_dollars(0, 0, a.gemini_token_ceiling, a.gemini_price_in, a.gemini_price_out)
    d = {"paper": a.paper_id, "purpose": a.purpose, "head": a.head, "seed": a.seed, "S": a.S,
            "W": v["W"], "W_source": a.window_source, "k": len(pl["calls"]), "plan_log_sha256": pl["log_sha256"],
            "inputs_sha256": dict(sorted(inp["shas"].items())), "paper_text_sha256": G.sha256(inp["paper"]["text"]),
            "models": {"extract": a.extract_model, "grader_opus": a.grader_opus_model, "gemini": a.gemini_model},
            "stage_A": {"calls": len(pl["calls"]), "projected": proj, "projected_sum": sum(proj),
                        "stop": a.stop, "within_stop": sum(proj) <= a.stop},
            "stage_B": {"calls": 0},
            "stage_C": {"max_step": a.max_step, "check_call": v["check_call"],
                        "calls": "S1 and S2 for both graders, batched by L3 after extraction; each Claude call "
                                 "behind the stop gate, each Gemini call behind the ceiling"},
            "gemini": {"ceiling_tokens": a.gemini_token_ceiling, "price_in_per_mtok": a.gemini_price_in,
                       "price_out_per_mtok": a.gemini_price_out, "max_output": a.gemini_max_output,
                       "thinking_budget": a.gemini_thinking_budget, "temperature": a.gemini_temperature,
                       "estimate": v["gemini_est"],
                       "per_call_output_dollars_max": str(per_call),
                       "ceiling_dollars_upper": str(ceiling),
                       "pricing": "prompt at the input rate; thoughts and candidates at the output rate; "
                                  "ceiling_dollars_upper prices every ceiling token at the output rate"},
            "reserve": a.max_output_reserve, "rate": G.RATE_DEFAULT}
    d["s4"] = {"max_claims": S4_PLAN_MAX_CLAIMS, "modes": s4_modes(grading(a, v, inp)["graders"], len(inp["paper"]["text"]), S4_PLAN_MAX_CLAIMS)}  # T2-anchor
    return d


def s4_modes(graders, chars, n_claims):
    """packet #71 (cartan 1846): each grader's S4 mode for the paper, from ITS OWN window."""
    return {g["name"]: L3.s3.s4_mode(chars, n_claims, g["window"]) for g in graders}  # T4-anchor


def s4_refusal(modes):
    part = sorted(g for g, m in modes.items() if m == "s4-part")
    return (f"S4 plan-stop: s4-part for {', '.join(part)} at {S4_PLAN_MAX_CLAIMS} claims; the cached-paper "
            "layout cannot build s4-part (build_s4 raises), so this paper cannot run") if part else None


def runner_systems(inp):
    """r82 (cartan 1990 items 1-2): the system text each runner receives; make_runners and the plan read it."""
    ext = inp["extract_system"]  # B2-anchor
    gsys = inp["system"]  # B3-anchor
    return {"extract": ext, "opus": inp["system"], "gemini": gsys}


def system_shas(inp):
    return {k: X.sha256(v) for k, v in sorted(runner_systems(inp).items())}


def make_runners(a, inp, grade_turns_halt=True):
    s = {k: v.decode("utf-8") for k, v in runner_systems(inp).items()}
    return {"extract": R.opus_runner(a.claude_bin, s["extract"], a.extract_model, a.timeout),
            "opus": R.opus_runner(a.claude_bin, s["opus"], a.grader_opus_model, a.timeout, turns_halt=grade_turns_halt),  # TH3-anchor
            "gemini": R.gemini_runner(a.gemini_python, a.gemini_model, s["gemini"], a.gemini_temperature,
                                      a.gemini_thinking_budget, a.timeout, a.gemini_server_dir)}


def grading(a, v, inp):
    fixed, milli, opc = v["gemini_est"]
    return {"graders": [L3.grader("opus", a.grader_opus_model, v["W"]),
                        L3.grader("gemini", a.gemini_model, v["W"], fixed=fixed, milli_per_char=milli, out_per_claim=opc)],
            "rid": inp["rubric_id"], "max_step": a.max_step, "gemini_token_ceiling": a.gemini_token_ceiling,
            "gemini_price_per_mtok_in": a.gemini_price_in, "gemini_price_per_mtok_out": a.gemini_price_out,
            "gemini_max_output": a.gemini_max_output, "sampling": f"temperature={a.gemini_temperature}",
            "thinking_budget": a.gemini_thinking_budget, "check_call": v["check_call"]}


def main(argv=None, out=None):
    out = out or sys.stdout
    a = parse_args(argv)
    v = validate(a)
    inp = load_inputs(a, v)
    pbytes, psha = G.canonical(plan(a, v, inp))
    bad = s4_refusal(s4_modes(grading(a, v, inp)["graders"], len(inp["paper"]["text"]), S4_PLAN_MAX_CLAIMS))  # T1-anchor
    if a.dry_run:
        text = pbytes.decode("utf-8") if isinstance(pbytes, bytes) else pbytes
        out.write(text.rstrip("\n") + "\n" + f"dry-run-sha256 {psha}\n")
        if bad:
            out.write(f"REFUSED: {bad}\n")
            return 3
        return 0  # PR8-anchor
    if bad: raise ProbeRefusal(bad)
    if a.dry_run_sha256 != psha: raise ProbeRefusal(f"--dry-run-sha256 {a.dry_run_sha256!r} != this plan's {psha}: run --dry-run first and pass its sha")  # PR6-anchor
    od = Path(a.out_dir)
    if od.exists():
        raise ProbeRefusal("--out-dir must not exist")
    x1 = inp["x1"]
    check = P.make_check(inp["rubric_id"], X.load_validator(x1["validator"]),
                         json.loads(x1["registry"].decode("utf-8")), inp["normalise"])
    man = P.run_probe(a.paper_id, inp["paper"], out_dir=od, runners=make_runners(a, inp),
                      stop=a.stop,  # PR9-anchor
                      purpose=a.purpose, normalise=inp["normalise"], check=check, W=v["W"],
                      W_source=a.window_source, head=a.head, inputs_sha256=inp["shas"], seed=a.seed, S=a.S,
                      reserve=a.max_output_reserve, model=a.extract_model, grading=grading(a, v, inp))
    man = dict(man, dry_run_sha256=psha)
    G.write_canonical(od / "manifest.json", man)
    out.write(json.dumps({"halted": man["halted"], "stages_run": man["stages_run"],
                          "manifest_sha256": G.sha256((od / "manifest.json").read_bytes())}) + "\n")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ProbeRefusal, G.PilotRefusal, L3.Refusal, X.Refusal, R.RunnerRefusal, TS.TextStructRefusal) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        sys.exit(2)
