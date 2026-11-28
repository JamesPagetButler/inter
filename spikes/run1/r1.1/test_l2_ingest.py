#!/usr/bin/env python3
"""Tests for l2_ingest.py (amendment 6 H6/H7): real H7 fixtures, H7 refusals, backslash rule, outcomes."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import l1_ingest  # noqa: E402
import l2_ingest as I  # noqa: E402

FIX = HERE / "fixtures_l2"
RID = l1_ingest.PINNED_RUBRIC_FILE.read_text(encoding="utf-8").splitlines()[0]
P4 = {"p4": {k: "x" for k in ("friction", "doubt", "missing_context", "proposed_change", "process_observation")}}
PARSE = l1_ingest.load_pinned_parser()


def chk_text(grades, fence=False):
    body = "".join(json.dumps({"n": n, "grade": g, "reason": r}) + "\n" for n, (g, r) in sorted(grades.items()))
    return ("```json\n" + body + "```\nGRADES-END\n") if fence else (body + "GRADES-END\n")


def ver_text(grades):
    body = "".join(json.dumps({"n": n, "grade": g, "reason": r, "doubt": False, "doubt_reason": ""}) + "\n"
                   for n, (g, r) in sorted(grades.items()))
    return body + json.dumps({"rubric_id": RID}) + "\nGRADES-END\n" + json.dumps(P4) + "\n"


def parse_or_fail(tc, text, ns):
    try:
        return PARSE(text, ns)
    except SystemExit as e:
        tc.fail(f"pinned parser refused: {e}")


class H7Fixtures(unittest.TestCase):
    def setUp(self):
        self.fx = json.loads((FIX / "fixtures.json").read_text(encoding="utf-8"))["fixtures"]

    def test_fixture_shas(self):
        sums = dict(reversed(l.split("  ", 1)) for l in (FIX / "SHA256SUMS").read_text().splitlines())
        self.assertEqual(sorted(sums), sorted(f["file"] for f in self.fx))
        for name, sha in sums.items():
            self.assertEqual(hashlib.sha256((FIX / name).read_bytes()).hexdigest(), sha)

    def test_fixtures_refused_raw_parsed_after_h7(self):
        for f in self.fx:
            raw = (FIX / f["file"]).read_text(encoding="utf-8")
            with self.assertRaises(SystemExit, msg=f["file"]):
                PARSE(raw, f["expected_ns"])
            text, info = I.h7_normalise(raw)
            grades, _ = parse_or_fail(self, text, f["expected_ns"])
            self.assertEqual(sorted(grades), sorted(f["expected_ns"]), f["file"])
            if f["shape"].startswith("fence"):
                self.assertTrue(info["fence_dropped"], f["file"])

    def test_fixture_n_sets_match_grader_input_for_full_papers(self):
        for f in self.fx:
            if f["role"] in ("L1-checker", "checker"):
                self.assertEqual(f["expected_ns"], l1_ingest.claim_ns(l1_ingest.DEFAULT_GRADER_INPUTS, f["paper"]))

    def test_latex_fixture_backslashes(self):
        raw = (FIX / "audit_W4313326288.answer_RAW.txt").read_text(encoding="utf-8")
        text, info = I.h7_normalise(raw)
        self.assertGreater(info["backslashes_doubled"], 0)
        self.assertFalse(info["fence_dropped"])
        reasons = I._read_reason_lines(text)
        self.assertIn("\\delta_{", reasons[7][1])


class H7Refusals(unittest.TestCase):
    G = {1: ("faithful", "ok")}

    def _rej(self, text):
        with self.assertRaises(I.H7Reject):
            I.h7_normalise(text)
        r = I.parse_side("checker", text, [1], PARSE)
        self.assertEqual(r["status"], "reject")

    def test_observed_shape_repaired(self):
        r = I.parse_side("checker", chk_text(self.G, fence=True), [1], PARSE)
        self.assertEqual(r["status"], "ok")
        r = I.parse_side("checker", "\n```\n" + chk_text(self.G).replace("GRADES-END", "```\n\n\nGRADES-END"), [1], PARSE)
        self.assertEqual(r["status"], "ok")

    def test_second_fence_pair(self):
        self._rej("```json\n" + chk_text(self.G).replace("GRADES-END\n", "") + "```\n```json\n```\nGRADES-END\n")

    def test_text_before_opening_fence(self):
        self._rej("Here are the grades:\n" + chk_text(self.G, fence=True))

    def test_nonblank_between_closing_fence_and_end(self):
        self._rej(chk_text(self.G, fence=True).replace("```\nGRADES-END", "```\nnote: done\nGRADES-END"))

    def test_fence_wrapping_grades_end_is_reject(self):
        # F-0b-1 shape (closing fence after GRADES-END): the frozen parser alone would accept it; H7 refuses.
        self._rej("```json\n" + chk_text(self.G) + "```\n")

    def test_valid_escapes_untouched(self):
        for s in ('{"reason": "a\\nb \\u00e9 \\" \\\\ \\/ \\t"}', '{"reason": "café é"}'):
            t, info = I.h7_backslash(s + "\nGRADES-END\n")
            self.assertEqual(t, s + "\nGRADES-END\n")
            self.assertEqual(info, 0)

    def test_invalid_escape_doubled(self):
        t, n = I.h7_backslash('x \\d y \\u12 z\nGRADES-END\n')
        self.assertEqual(t, 'x \\\\d y \\\\u12 z\nGRADES-END\n')
        self.assertEqual(n, 2)

    def test_escaped_backslash_then_d_unchanged(self):
        s = 'x \\\\d y\nGRADES-END\n'
        self.assertEqual(I.h7_backslash(s), (s, 0))

    def test_backslash_after_grades_end_untouched(self):
        s = 'a\nGRADES-END\n{"p4": "\\d"}\n'
        self.assertEqual(I.h7_backslash(s)[0], s)


def write_plan(d, sessions, rules, no_passage=None):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    files = {}
    objs = [("sessions.json", sessions), ("passage_rules.json", rules)]
    if no_passage is not None:
        objs.append(("no_passage.json", no_passage))
    for name, obj in objs:
        b = (json.dumps(obj, sort_keys=True, indent=1) + "\n").encode()
        (d / name).write_bytes(b)
        files[name] = hashlib.sha256(b).hexdigest()
    (d / "manifest.json").write_text(json.dumps({"files": files}), encoding="utf-8")


class Ingest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.plan, self.l2 = self.tmp / "plan", self.tmp / "l2"
        self.l2.mkdir()
        sessions = {"1": [[1, "W1820708574", 3], [2, "WP2", 1], [3, "WP2", 2]], "2": [[1, "WP3", 5], [2, "WP3", 6]],
                    "3": [[1, "WP4", 1]]}
        rules = [{"paper": p, "n": n, "q": n == 1, "l": n == 2, "fallback": n not in (1, 2)}
                 for rows in sessions.values() for _, p, n in rows]
        write_plan(self.plan, sessions, rules)

    def put(self, k, side, text):
        (self.l2 / I.L2_FILES[side].format(k=k)).write_text(text, encoding="utf-8")

    def run_ingest(self):
        items, summary = I.ingest(self.plan, self.l2, parse=PARSE)
        return {(i["paper"], i["n"]): i for i in items}, summary

    def test_converged_impasse_rule_meaning(self):
        # an unescaped LaTeX backslash (\alpha) in the raw text: invalid JSON until H7 doubles it
        self.put(1, "verifier", ver_text({1: ("faithful", "a"), 2: ("wrong-relation", "RULE-MEANING: b"),
                                          3: ("not-in-paper", "c ALPHA")}).replace("ALPHA", "\\alpha"))
        self.put(1, "checker", chk_text({1: ("faithful", "a"), 2: ("faithful", "b"), 3: ("not-in-paper", "c")},
                                        fence=True))
        self.put(2, "verifier", ver_text({1: ("faithful", "x"), 2: ("faithful", "y")}))
        self.put(2, "checker", chk_text({1: ("faithful", "x"), 2: ("faithful", "RULE-MEANING: y")}))
        it, s = self.run_ingest()
        self.assertEqual(it[("W1820708574", 3)]["outcome"], "converged")
        self.assertEqual(it[("W1820708574", 3)]["grade"], "faithful")
        self.assertEqual(it[("WP2", 1)]["outcome"], "impasse")
        self.assertEqual(it[("WP2", 1)]["reason"], "grade-split")
        self.assertTrue(it[("WP2", 1)]["rule_meaning"])
        self.assertEqual(it[("WP2", 2)]["outcome"], "converged")       # LaTeX backslash repaired by H7
        self.assertFalse(it[("WP2", 2)]["rule_meaning"])
        self.assertTrue(it[("WP3", 6)]["rule_meaning"])
        self.assertEqual(it[("WP3", 6)]["outcome"], "converged")
        self.assertEqual(it[("WP4", 1)]["outcome"], "pending")
        self.assertEqual(it[("WP4", 1)]["reason"], "missing:verifier,checker")
        c = s["counts"]["overall"]
        self.assertEqual((c["converged"], c["impasse"], c["pending"], c["rule_meaning"]), (4, 1, 1, 2))
        w = s["counts_without_W1820708574"]["overall"]
        self.assertEqual((w["items"], w["converged"]), (5, 3))
        self.assertEqual(s["counts"]["per_session"]["1"]["converged"], 2)
        self.assertEqual(s["counts"]["by_passage_rule"]["q"]["items"], 2)
        self.assertEqual(s["counts"]["by_passage_rule"]["fallback"]["items"], 3)
        self.assertEqual(s["counts"]["by_passage_rule"]["fallback"]["converged"], 3)
        self.assertEqual(s["counts"]["by_passage_rule_set"]["q"]["impasse"], 1)
        self.assertIn("\\alpha", it[("WP2", 2)]["l2"]["verifier"]["reason"])

    def test_one_side_l0_reject_is_impasse(self):
        same = {1: ("faithful", "a"), 2: ("faithful", "b"), 3: ("faithful", "c")}
        self.put(1, "verifier", ver_text(same))
        self.put(1, "checker", "Sure! " + chk_text(same, fence=True))     # text before fence -> H7 reject
        self.put(2, "verifier", ver_text({1: ("faithful", "x"), 2: ("faithful", "y")}).replace("GRADES-END\n", ""))
        self.put(2, "checker", chk_text({1: ("faithful", "x"), 2: ("faithful", "y")}))
        it, s = self.run_ingest()
        for k in (("W1820708574", 3), ("WP2", 1), ("WP2", 2)):
            self.assertEqual(it[k]["outcome"], "impasse")
            self.assertEqual(it[k]["reason"], "L0-reject:checker")
        for k in (("WP3", 5), ("WP3", 6)):
            self.assertEqual(it[k]["outcome"], "impasse")
            self.assertEqual(it[k]["reason"], "L0-reject:verifier")
        self.assertEqual(s["counts"]["overall"]["converged"], 0)
        self.assertEqual(s["sides"]["1"]["checker"]["status"], "reject")

    def test_wrong_n_set_is_reject(self):
        self.put(2, "verifier", ver_text({1: ("faithful", "x"), 2: ("faithful", "y")}))
        self.put(2, "checker", chk_text({1: ("faithful", "x"), 3: ("faithful", "y")}))
        it, _ = self.run_ingest()
        self.assertEqual(it[("WP3", 5)]["reason"], "L0-reject:checker")

    def test_one_side_missing_is_pending(self):
        self.put(2, "checker", chk_text({1: ("faithful", "x"), 2: ("faithful", "y")}))
        it, _ = self.run_ingest()
        self.assertEqual(it[("WP3", 5)]["outcome"], "pending")
        self.assertEqual(it[("WP3", 5)]["reason"], "missing:verifier")

    def test_no_passage_items_reported_as_l3_impasse(self):
        sessions = {"1": [[1, "WP2", 1]]}
        rules = [{"paper": "WP2", "n": 1, "q": True, "l": False, "fallback": False, "no_passage": False}]
        np_ = [{"paper": "WP9", "n": 4, "outcome": "impasse", "reason": "no-passage", "route": "L3", "why": "x"}]
        plan = self.tmp / "plan_np"
        write_plan(plan, sessions, rules, np_)
        self.put(1, "verifier", ver_text({1: ("faithful", "a")}))
        self.put(1, "checker", chk_text({1: ("faithful", "a")}))
        items, s = I.ingest(plan, self.l2, parse=PARSE)
        it = {(i["paper"], i["n"]): i for i in items}
        self.assertEqual((it[("WP9", 4)]["outcome"], it[("WP9", 4)]["reason"]), ("impasse", "no-passage"))
        self.assertIsNone(it[("WP9", 4)]["session"])
        self.assertEqual(s["counts"]["overall"]["impasse_no_passage"], 1)
        self.assertEqual(s["counts"]["overall"]["impasse_l0_reject"], 0)
        self.assertEqual(s["counts"]["no_passage"], 1)
        self.assertEqual(s["counts"]["by_passage_rule_set"]["no-passage"]["items"], 1)
        self.assertEqual(list(s["counts"]["per_session"]), ["1"])
        bad = self.tmp / "plan_bad"
        write_plan(bad, sessions, rules, [dict(np_[0], paper="WP2", n=1)])
        with self.assertRaises(I.PlanIntegrityError):
            I.ingest(bad, self.l2, parse=PARSE)

    def test_plan_tamper_refused(self):
        (self.plan / "passage_rules.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(I.PlanIntegrityError):
            I.ingest(self.plan, self.l2, parse=PARSE)


if __name__ == "__main__":
    unittest.main()
