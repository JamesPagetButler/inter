#!/usr/bin/env python3
"""Round 1.2a line L3 seat 3b, G3 (packet #33; spec L3 rev2 items 6-8): the grading flow.

BUILD ONLY: no model call is made here; tests drive fake_grader_l3.py through a `run` callable
run(grader, text) -> (rc, stdout) or (rc, stdout, usage).
  * Item 6: both graders grade every placed (ladder) claim at S1 and at S2, in separate calls
    built by seat 1's build_step alone; a grader's call bytes never carry another reading.
    Each reading is sealed (sha only is committed) before the next call runs.
  * Item 7: a move-up with a stated (non-empty) reason from EITHER grader moves the claim to
    the next step for BOTH graders: S3 if the record has one, else S4; s4-direct claims start at
    S4. The nesting S1 within S2 within S3 within S4 is asserted for ladder claims.
  * Item 8: the reveal happens only when every key of the step is sealed and each revealed
    byte string's sha equals its seal. Resolution is ONE round, simultaneous, once per claim at
    the highest step it reached, only where both graded and the grades differ. Each grader sees
    its own sealed grade and reason and the other's SEALED grade and reason (never p4, never a
    revised grade). Resolution output is parsed strictly to the pinned resolution prompt: six
    keys n, grade, changed, span, reason, unresolved; the rubric_id line; RESOLUTION-END; one
    p4. `changed` contradicting the grade (either direction) and `unresolved` with an empty
    reason are grade-invalid. A change whose span is empty or not verbatim in the step context
    (after the pinned normalise) counts as unchanged and is logged span_check_fail. Revised
    grades that still differ (a swap included), an unresolved flag or an invalid resolution
    send the claim to the tiebreak queue. Final grades sit at the highest step; lower-step
    rows with move_up true are kept and marked provisional.
  * Halts (item 9) come from a hooks object (r1.2a_l3_log.CostLog); a halted paper keeps a
    census record per claim, marked incomplete. A sealed key is never re-called on resume.
  * r61 G4 (packet #64): S4 goes by the one-claim layout (r1.2a_s4layout build_s4 / run_s4):
    system = the assembled grader system + the paper block (the system-file route, through the
    injected s4["make_runner"](g, system, system_sha) -> run(text), run.meta system_file_sha256),
    user = the ONE claim. Per grader, the paper's S4 calls run back to back, one runner per
    (grader, system). The stop gate gets a projection: the first S4 call of a paper (per grader,
    in this run) is the cold write (10 x estimate); later calls are cached (the paper block at the
    read rate). The cost log carries the call sha and the system file sha of every S4 call.
"""
import hashlib
import importlib.util
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


L3 = _load("r1.2a_l3_call.py", "r1_2a_l3_call_f")
P = _load("r1.2a_l3_parse.py", "r1_2a_l3_parse_f")
QN = _load("r1.2a_quote_norm.py", "r1_2a_quote_norm_f")
S4L = _load("r1.2a_s4layout.py", "r1_2a_s4layout_f")

LADDER = ("s1", "s2")  # L33-anchor
MAX_STEPS = ("s2", "s4")
CHECK_STEPS = ("s3", "s4")
ROUNDS = 1  # L39-anchor
RES_FIELDS = frozenset(("n", "grade", "changed", "span", "reason", "unresolved"))
RES_END = "RESOLUTION-END"


class Refusal(Exception):
    pass


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def load_normalise(repo):
    """The pinned round 1.1 normalise, via `git show` of the pin and the shared loader."""
    qp = QN.PIN
    src = subprocess.run(["git", "-C", repo, "show", f"{qp['commit']}:{qp['path']}"], check=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE).stdout
    return QN.load(src)


def norm(normalise, s):
    return normalise(s, latex=True)[0]


class State:
    """Seals (sha only, the committed record) and the sealed bytes, held back until reveal."""

    def __init__(self, seals=None, vault=None):
        self.seals = dict(seals or {})
        self._vault = dict(vault or {})

    def sealed(self, key):
        return key in self.seals

    def seal(self, key, out):
        if key in self.seals:  # L56-anchor
            raise Refusal(f"seal {key} exists: a seal is never overwritten")
        self.seals[key] = sha256(out)
        self._vault[key] = bytes(out)
        return self.seals[key]

    def reveal(self, keys):
        missing = [k for k in keys if k not in self.seals]
        if missing:  # L37-anchor
            raise Refusal(f"reveal before every reading is sealed: {missing}")
        out = {}
        for k in keys:
            b = self._vault[k]
            if sha256(b) != self.seals[k]:  # L38-anchor
                raise Refusal(f"revealed bytes for {k} do not match the sealed sha")
            out[k] = b
        return out

    def to_json(self):
        return json.dumps({"seals": self.seals,
                           "vault": {k: v.hex() for k, v in self._vault.items()}}, sort_keys=True)

    @classmethod
    def from_json(cls, s):
        o = json.loads(s)
        return cls(o["seals"], {k: bytes.fromhex(v) for k, v in o["vault"].items()})


class _StopAt(Exception):
    """max_step reached: not a halt."""


class NullHooks:
    def before(self, paper_id, key, projected_x10=0):
        pass

    def after(self, paper_id, rec):
        pass

    def clock(self):
        return time.monotonic()


class _Run:
    def __init__(self, paper_id, paper, claims, recs, graders, run, state, rid, normalise, hooks, s4=None):
        self.paper_id, self.paper, self.claims, self.recs = paper_id, paper, claims, recs
        self.graders, self.run, self.state, self.rid = graders, run, state, rid
        self.normalise, self.hooks, self.s4 = normalise, hooks, s4
        self.log, self.p4, self.parsed, self.over, self.rows = [], {}, [], set(), {}
        self.s4_pending, self.s4_runners, self.s4_warm, self.s4_seq = {}, {}, set(), []
        self.last = (0, {})

    def call(self, g, key, step, text, stage="grade", run=None, projected_x10=0, extra=None):
        """One strictly sequential grader call: stop gate first, then the call, then the record."""
        if projected_x10:
            self.hooks.before(self.paper_id, key, projected_x10)
        else:
            self.hooks.before(self.paper_id, key)
        t0 = self.hooks.clock()
        got = (run or self.run)(g, text)
        wall = self.hooks.clock() - t0
        rc, out = got[0], got[1]
        usage = got[2] if len(got) > 2 else {}
        self.last = (rc, usage)
        self.hooks.after(self.paper_id, {"key": key, "grader": g["name"], "model": g["model"],
                                         "step": step, "stage": stage, "call_sha256": sha256(text), "rc": rc,
                                         "usage": usage, "wall": wall,
                                         "stop_reason": getattr(run or self.run, "stop_reason", None),
                                         "num_turns": getattr(run or self.run, "num_turns", None),  # N5-anchor
                                         **(extra or {})})
        if rc != 0:
            out = b"GRADER-RC-%d\n" % rc + out  # never parses: the whole call is grade-invalid
        return out


def grade_step(cx, step, ns):
    """Both graders, every claim of `ns` with a context at `step`: build, call, seal, then reveal
    and parse. A key already sealed is not called again (resume). S4: the r61 layout (_grade_s4)."""
    if step == "s4":  # F5-anchor
        return _grade_s4(cx, ns)
    built = {}
    for g in cx.graders:
        b = L3.build_step(cx.paper, cx.claims, cx.recs, step, g, ns)
        built[g["name"]] = b
        cx.log.extend(b["log"])
        cx.over.update(b["over_window"])
    keys = []
    for g in cx.graders:
        for call in built[g["name"]]["calls"]:
            key = f"{step}/{g['name']}/{call['group']}"
            keys.append((key, g["name"], call))
            if cx.state.sealed(key):  # L57-anchor
                continue
            text = call["text"]  # L32-anchor
            cx.state.seal(key, cx.call(g, key, step, text))
    return _reveal_parse(cx, step, keys)


def _reveal_parse(cx, step, keys):
    shown = cx.state.reveal([k for k, _, _ in keys])
    rows = {g["name"]: {} for g in cx.graders}
    for key, gname, call in keys:
        p = P.parse(shown[key], call["ns"], cx.rid)
        cx.p4[key] = p["p4"]
        cx.parsed.append(p)
        for r in p["rows"]:
            rows[gname][r["n"]] = r
    cx.rows[step] = rows
    return rows


# r69 (packet #69, cartan 1844): the uncached per-call block of every warm S4 call. Measured
# [M, n=1, synthetic: packet #60 cache test B, only the question changed: created 6,918, read
# 73,478]. Created tokens are charged at weight 1.0, so +10 x 6918 in x10 units per warm call.
S4_UNCACHED_PER_CALL = 6918


def _s4_projection(g, call, warm):
    """Weighted x10 projection of one S4 call: cold = the whole estimate at full weight; cached =
    the paper block at the read rate (1/10), the rest at full weight, plus S4_UNCACHED_PER_CALL
    (the per-call block the cache still creates, r69) at full weight."""
    est = call["estimate"]
    line = L3.estimate(g, len(call["text"].decode("utf-8")), 1)
    return 10 * line + (est - line) + 10 * S4_UNCACHED_PER_CALL if warm else 10 * est  # F9-anchor


def _s4_maker(cx, g):
    """run_s4's make_runner for grader g: one cached runner per (grader, system); each call goes
    through cx.call (stop gate with the projection, cost record with the system file sha), sealed."""
    def make(system, system_sha):
        if (g["name"], system_sha) in cx.s4_runners:
            return cx.s4_runners[g["name"], system_sha]
        inner = cx.s4["make_runner"](g, system, system_sha)  # F1-anchor
        meta = dict(getattr(inner, "meta", {}))

        def run(text):
            key, call = cx.s4_pending[g["name"], sha256(text)]
            warm = (cx.paper_id, g["name"]) in cx.s4_warm  # F4-anchor
            proj = _s4_projection(g, call, warm)
            cx.log.append({"event": "s4-projection", "key": key, "grader": g["name"], "n": call["ns"][0],
                           "phase": "cached" if warm else "cold", "projected_x10": proj})
            def s4call(_g, t):  # r75: S4 rows carry the inner runner's stop_reason
                if hasattr(inner, "pending_x10"): inner.pending_x10 = proj  # W3-anchor
                got = inner(t)
                s4call.stop_reason = (getattr(inner, "last", None) or {}).get("stop_reason")
                s4call.num_turns = (getattr(inner, "last", None) or {}).get("num_turns")  # N6-anchor
                return got
            out = cx.call(g, key, "s4", text, run=s4call, projected_x10=proj,  # F6-anchor
                          extra={"system_file_sha256": meta.get("system_file_sha256")})
            cx.s4_warm.add((cx.paper_id, g["name"]))
            cx.state.seal(key, out)
            return cx.last[0], out, cx.last[1]
        run.meta = meta
        cx.s4_runners[g["name"], system_sha] = run
        return run
    return make


def _grade_s4(cx, ns):
    """S4 by the r61 layout: build_s4 per grader, then run_s4 per call in strict sequence (each
    grader's calls of the paper back to back), then the same reveal and parse as S1/S2."""
    if not cx.s4 or "assembled" not in cx.s4 or "make_runner" not in cx.s4:
        raise Refusal("S4 needs the r61 layout: run_paper(..., s4={'assembled', 'make_runner'})")
    keys, todo = [], {}
    for g in cx.graders:
        b = S4L.build_s4(cx.paper_id, cx.paper, cx.claims, cx.recs, g, cx.s4["assembled"], ns)
        cx.log.extend(b["log"])
        cx.over.update(b["over_window"])
        todo[g["name"]] = []
        for c in b["calls"]:
            key = f"s4/{g['name']}/{c['ns'][0]}"  # F7-anchor
            keys.append((key, g["name"], c))
            cx.s4_pending[g["name"], c["sha256"]] = (key, c)
            if not cx.state.sealed(key):
                todo[g["name"]].append(c)
    cx.s4_seq = [(g, c) for g in cx.graders for c in todo[g["name"]]]  # F3-anchor
    for g, c in cx.s4_seq:
        S4L.run_s4([c], _s4_maker(cx, g), cx.log)
    return _reveal_parse(cx, "s4", keys)


def moves(row):
    """A move-up counts only with a stated reason."""
    return row.get("status") == "graded" and row["move_up"] is True and bool(row["move_up_reason"].strip())  # L35-anchor


def moved(rows, ns, names):
    """Claims either grader moves; the result is one shared set for both graders."""
    return [n for n in ns if any(moves(rows[g].get(n, {})) for g in names)]  # L34-anchor


def _inside(seg, segs):
    return any(s <= seg[0] and seg[1] <= e for s, e in segs)


NO_S3 = ("s3-none", "s3-oversize")
LADDER_STRATA = ("ladder",) + NO_S3


def ladder_view(r):
    """cartan seq 1682: for stratum s3-none / s3-oversize the S3 step is ABSENT (any span the record
    carries is ignored), so a mover goes to S4 by rule and nesting skips S3; the label is kept."""
    if r.get("stratum") in NO_S3:
        return dict(r, s3=None)  # L69-anchor
    return r


def check_nesting(rec):
    """Each present step's segments lie inside the next present step's (S1 in S2 in S3 in S4)."""
    present = [s for s in L3.STEPS if rec.get(s)]
    for a, b in zip(present, present[1:]):
        bad = [x for x in rec[a] if not _inside(x, rec[b])]
        if bad:  # L36-anchor
            raise Refusal(f"claim {rec['id']}: {a} segments {bad} not inside {b}")


def _graded(r):
    return r is not None and r.get("status") == "graded"


def res_line(paper, claim, rec, step, own, other):
    """The claim's line at its highest step + own and other SEALED grade and reason (no p4)."""
    line = json.loads(L3.claim_line(paper, claim, rec, step))
    line["own"] = {"grade": own["grade"], "reason": own["reason"]}
    line["other"] = {"grade": other["grade"], "reason": other["reason"]}
    return json.dumps(line, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _res_invalid(ns, why, p4=None):
    return {"call_error": why, "p4": p4,
            "rows": {n: {"n": n, "status": "grade-invalid", "error": why} for n in ns}}


def _res_claim_error(o, own):
    if set(o) != RES_FIELDS:  # L49-anchor
        return "keys-not-pinned"
    if o["grade"] not in P.GRADES:
        return "unknown-grade"
    if not isinstance(o["changed"], bool) or not isinstance(o["unresolved"], bool):
        return "field-type"
    if not isinstance(o["span"], str) or not isinstance(o["reason"], str):
        return "field-type"
    if o["changed"] and o["grade"] == own:  # L45-anchor
        return "changed-contradicts-grade"
    if not o["changed"] and o["grade"] != own:  # L46-anchor
        return "changed-contradicts-grade"
    if o["unresolved"] and not o["reason"].strip():  # L47-anchor
        return "unresolved-without-reason"
    return None


def parse_resolution(stdout, ns, rid, own_rows, ctx, normalise, log, grader, step):
    """One grader's resolution stdout -> {call_error, rows {n: row}, p4}. Strict as seat 2's
    parser: nothing repaired or guessed; p4 kept apart."""
    ns = list(ns)
    try:
        text = stdout.decode("utf-8")
    except UnicodeDecodeError:
        return _res_invalid(ns, "not-utf8")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if lines.count(RES_END) != 1:
        return _res_invalid(ns, "resolution-end-count")
    e = lines.index(RES_END)
    head, tail = lines[:e], lines[e + 1:]
    objs = [P._obj(s) for s in head + tail]
    if any(o is None for o in objs):
        return _res_invalid(ns, "unparseable-line")
    p4s = [o for o in objs if "p4" in o]
    if len(p4s) != 1 or len(tail) != 1 or set(P._obj(tail[0])) != {"p4"}:
        return _res_invalid(ns, "p4-count")
    p4 = p4s[0]["p4"]
    if not head or set(P._obj(head[-1])) != {"rubric_id"}:
        return _res_invalid(ns, "rubric-id-missing", p4)
    if P._obj(head[-1])["rubric_id"] != rid:  # L50-anchor
        return _res_invalid(ns, "rubric-id-mismatch", p4)
    seen = {}
    for s in head[:-1]:
        o = P._obj(s)
        n = o.get("n")
        if isinstance(n, bool) or n not in ns:
            return _res_invalid(ns, "n-not-in-call", p4)
        seen.setdefault(n, []).append(o)
    rows = {}
    for n in ns:
        got = seen.get(n, [])
        own = own_rows[n]["grade"]
        err = _res_claim_error(got[0], own) if len(got) == 1 else None
        if not got:
            rows[n] = {"n": n, "status": "grade-invalid", "error": "missing"}
        elif len(got) > 1:
            rows[n] = {"n": n, "status": "grade-invalid", "error": "duplicate-n"}
        elif err:
            rows[n] = {"n": n, "status": "grade-invalid", "error": err}
        else:
            o = got[0]
            row = {"n": n, "status": "graded", "grade": o["grade"], "changed": o["changed"],
                   "unresolved": o["unresolved"], "reason": o["reason"], "span_check_fail": False}
            if o["changed"]:
                fail = None
                if not o["span"]:  # L41-anchor
                    fail = "empty-span"
                elif norm(normalise, o["span"]) not in norm(normalise, ctx[n]):  # L42-anchor
                    fail = "span-not-in-context"
                if fail:
                    row.update(grade=own, changed=False, span_check_fail=True)
                    log.append({"event": "span_check_fail", "step": step, "grader": grader, "n": n, "why": fail})  # L44-anchor
            rows[n] = row
    return {"call_error": None, "rows": rows, "p4": p4}


def resolve(cx, highest):
    """ONE simultaneous round per step, for claims whose highest step it is, both graded, grades
    differ -> {n: {outcome, grade, revised, revised_reasons, revised_changed}}."""
    a, b = [g["name"] for g in cx.graders]
    by_id = {r["id"]: r for r in cx.recs}
    claims_by = {c["n"]: c for c in cx.claims}
    out = {}
    for step in L3.STEPS:
        rows = cx.rows.get(step)
        if not rows:
            continue
        ns = [n for n in sorted(highest) if highest[n] == step and _graded(rows[a].get(n))
              and _graded(rows[b].get(n)) and rows[a][n]["grade"] != rows[b][n]["grade"]]
        if not ns:
            continue
        cx.log.append({"event": "resolution", "step": step, "ns": ns})
        sealed = {g: {n: rows[g][n] for n in ns} for g in (a, b)}
        ctx = {n: L3.step_context(cx.paper, [tuple(x) for x in by_id[n][step]]) for n in ns}
        for rnd in range(ROUNDS):
            keys = {}
            for g in cx.graders:
                me = g["name"]
                other = b if me == a else a
                view = sealed[other]  # L40-anchor
                lines = [res_line(cx.paper, claims_by[n], by_id[n], step, sealed[me][n], view[n])
                         for n in ns]
                text = L3.call_text(lines)
                key = f"res{rnd}/{step}/{me}"
                keys[me] = key
                if not cx.state.sealed(key):
                    cx.state.seal(key, cx.call(g, key, step, text))
            shown = cx.state.reveal([keys[a], keys[b]])
            got = {g: parse_resolution(shown[keys[g]], ns, cx.rid, sealed[g], ctx, cx.normalise,
                                       cx.log, g, step) for g in (a, b)}
            for g in (a, b):
                cx.p4[keys[g]] = got[g]["p4"]
        for n in ns:
            ra, rb = got[a]["rows"][n], got[b]["rows"][n]
            bad = ra["status"] != "graded" or rb["status"] != "graded"
            ga, gb = ra.get("grade"), rb.get("grade")
            ua, ub = ra.get("unresolved", False), rb.get("unresolved", False)
            # cartan seq 1610 choice 2: each grader's RESOLUTION reason and whether it really
            # changed (a span_check_fail row was already set changed=False: NOT a change).
            rr = {a: ra.get("reason"), b: rb.get("reason")}  # L60-anchor
            rc = {a: ra.get("changed") is True, b: rb.get("changed") is True}  # L61-anchor
            extra = {"revised_reasons": rr, "revised_changed": rc}
            if bad or ua or ub or ga != gb:  # L43-anchor
                out[n] = {"outcome": "unresolved", "grade": None, "revised": {a: ga, b: gb}, **extra}
            else:
                out[n] = {"outcome": "resolved", "grade": ga, "revised": {a: ga, b: gb}, **extra}
    return out


def run_check(cx, cc):
    """L5 item 4 (cartan seq 1655): ONE named claim at ONE named step (s3 or s4), both graders, with
    its OWN stop (the summed call estimate must fit it, checked before any call). Logged stage
    "check"; never part of the L3 rows, final, census or resolution."""
    if not isinstance(cc, dict) or not cc.get("stop") or cc["stop"] <= 0: raise Refusal("check_call needs its own stop (> 0)")  # L66-anchor
    step, n = cc.get("step"), cc.get("n")
    if step not in CHECK_STEPS:
        raise Refusal(f"check_call step must be one of {CHECK_STEPS}, got {step!r}")
    by_id = {r["id"]: r for r in cx.recs}
    if n not in by_id or not by_id[n].get(step):
        raise Refusal(f"check_call: claim {n!r} has no {step} context")
    ns = [n]  # L64-anchor
    built = [(g, L3.build_step(cx.paper, cx.claims, cx.recs, step, g, ns)) for g in cx.graders]
    est = sum(c["estimate"] for _, b in built for c in b["calls"])
    rec = {"stage": "check", "n": n, "step": step, "stop": cc["stop"], "estimate": est,
           "resolved": False, "keys": [], "rows": {}, "halted": None}
    if est > cc["stop"]:
        rec["halted"] = f"check estimate {est} > its own stop {cc['stop']}: no call"
        return rec
    try:
        for g, b in built:
            for call in b["calls"]:
                key = f"check/{step}/{g['name']}/{call['group']}"
                out = cx.call(g, key, step, call["text"], stage="check")  # L65-anchor
                rec["keys"].append(key)
                rows = P.parse(out, call["ns"], cx.rid)["rows"]
                rec["rows"].setdefault(g["name"], []).extend(rows)
    except Exception as e:
        if not getattr(e, "is_halt", False):
            raise
        rec["halted"] = str(e)
    return rec


def run_paper(paper_id, paper, claims, recs, graders, run, state, rid, normalise, hooks=None,
              max_step="s4", check_call=None, s4=None):
    """One paper through S1/S2, move-up, S3/S4 and resolution -> a deterministic result dict.
    max_step "s2" (L5 item 4): S1 and S2 for both graders, move_up recorded, then STOP (no S3, no
    S4, no resolution); the claims left get census status stage-not-run. check_call (only with
    max_step s2) runs one claim at one step apart from the result (run_check)."""
    if len(graders) != 2 or graders[0]["name"] == graders[1]["name"]:
        raise Refusal("exactly two distinct graders are required")
    if max_step not in MAX_STEPS:
        raise Refusal(f"max_step must be one of {MAX_STEPS}, got {max_step!r}")
    if check_call is not None and max_step != "s2":
        raise Refusal("check_call is only for max_step s2")
    views = [ladder_view(r) for r in recs]
    cx = _Run(paper_id, paper, claims, views, graders, run, state, rid, normalise,
              hooks or NullHooks(), s4)
    names = [g["name"] for g in graders]
    by_id = {r["id"]: r for r in views}
    ladder = [r["id"] for r in views if r.get("stratum") in LADDER_STRATA and r.get("s1")]  # L67-anchor
    for n in ladder:
        check_nesting(by_id[n])
    direct = [r["id"] for r in recs if r.get("stratum") == "s4-direct" and r.get("s4")]
    highest, resolution, halted, left = {}, {}, False, []
    try:
        for step in LADDER:
            grade_step(cx, step, ladder)
            for n in ladder:
                highest[n] = step
        up = moved(cx.rows[LADDER[-1]], ladder, names)
        if max_step == "s2":  # L62-anchor
            left = sorted(set(up) | set(direct))
            for n in up:
                highest.pop(n, None)
            raise _StopAt()
        s3ns = [n for n in up if by_id[n].get("s3")]
        up3 = []
        if s3ns:
            grade_step(cx, "s3", s3ns)
            for n in s3ns:
                highest[n] = "s3"
            up3 = moved(cx.rows["s3"], s3ns, names)
        s4ns = sorted({n for n in up if not by_id[n].get("s3")} | set(up3) | set(direct))  # L70-anchor
        s4ns = [n for n in s4ns if by_id[n].get("s4")]
        if s4ns:
            grade_step(cx, "s4", s4ns)
            for n in s4ns:
                highest[n] = "s4"
        resolution = resolve(cx, highest)
    except _StopAt:
        cx.log.append({"event": "max-step-stop", "paper": paper_id, "max_step": max_step, "left": left})
    except Exception as e:  # a halt from the stop gate; anything else propagates
        if not getattr(e, "is_halt", False):  # F2-anchor
            raise
        halted = True
        cx.log.append({"event": "halt", "paper": paper_id, "why": str(e)})
    final, provisional = [], []
    if not halted:
        for n in sorted(highest):
            top = highest[n]
            for s in L3.STEPS[:L3.STEPS.index(top)]:
                for g in names:
                    r = cx.rows.get(s, {}).get(g, {}).get(n)
                    if _graded(r) and r["move_up"]:
                        provisional.append({"n": n, "step": s, "grader": g, "grade": r["grade"], "provisional": True})  # L48-anchor
            ra, rb = (cx.rows[top][g].get(n) for g in names)
            row = {"n": n, "step": top, "stratum": by_id[n]["stratum"]}
            if not (_graded(ra) and _graded(rb)):
                row.update(grade=None, outcome="grade-invalid")
            elif ra["grade"] == rb["grade"]:
                row.update(grade=ra["grade"], outcome="agreed")
            elif max_step == "s2":
                row.update(grade=None, outcome="resolution-not-run")
            else:
                row.update(grade=resolution[n]["grade"], outcome=resolution[n]["outcome"],
                           revised=resolution[n]["revised"],
                           revised_reasons=resolution[n]["revised_reasons"],
                           revised_changed=resolution[n]["revised_changed"])
            final.append(row)
    census = P.census(paper_id, recs, cx.parsed, sorted(cx.over))  # L68-anchor
    if halted:
        for r in census:
            if r["status"] != "over-window":
                r["status"] = "incomplete"  # L54-anchor
    else:
        for r in census:
            if r["n"] in left and r["status"] != "over-window":
                r["status"] = "stage-not-run"  # L63-anchor
    kept = census  # L55-anchor
    check = run_check(cx, check_call) if (check_call is not None and not halted) else None
    return {"paper": paper_id, "halted": halted, "graders": names,
            "rows": {s: {g: [cx.rows[s][g][n] for n in sorted(cx.rows[s][g])] for g in names}
                     for s in sorted(cx.rows)},
            "final": final, "provisional": provisional,
            "tiebreak": sorted(n for n, v in resolution.items() if v["outcome"] == "unresolved"),
            "census": kept, "strata": P.strata_counts(kept),
            "seals": dict(sorted(state.seals.items())), "log": cx.log,
            "p4": dict(sorted(cx.p4.items())),
            **({} if max_step == "s4" else {"max_step": max_step, "stage_not_run": left, "check": check})}
