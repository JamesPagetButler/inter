#!/usr/bin/env python3
"""Tests for l2_build.py (amendment 6 H3/H4). Real repo inputs where the claim is about real data;
synthetic grader inputs where a rule has to be isolated."""
import hashlib
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import l1_ingest  # noqa: E402
import l2_build as B  # noqa: E402
import l2_ingest  # noqa: E402

FIX = HERE / "fixtures_l2"


def synth_gi(paper_text, claims):
    text = "## Paper text\n\n" + paper_text + "\n\n## Claims\n\n" + "".join(json.dumps(c) + "\n" for c in claims)
    d = tempfile.mkdtemp()
    p = Path(d) / "WX.grader_input.txt"
    p.write_text(text, encoding="utf-8")
    return B.read_grader_input(d, "WX")


class RealBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parse = staticmethod(l1_ingest.load_pinned_parser())   # not bound as a method on access
        cls.ids, cls.splits = B.scope(B.DEFAULT_ROUTED, B.DEFAULT_ITEMS)
        cls.tmp = tempfile.mkdtemp()
        cls.d1, cls.d2 = Path(cls.tmp) / "p1", Path(cls.tmp) / "p2"
        # Sizes are asserted by their own test below, so these builds do not depend on the packing ruling.
        cls.m1 = B.build(cls.d1, parse=cls.parse, expected_sizes=None)
        cls.m2 = B.build(cls.d2, parse=cls.parse, expected_sizes=None)
        cls.sessions = json.loads((cls.d1 / "sessions.json").read_text(encoding="utf-8"))
        cls.rules = {(r["paper"], r["n"]): r for r in
                     json.loads((cls.d1 / "passage_rules.json").read_text(encoding="utf-8"))}

    # ---- scope ----
    def test_scope_set_equality_and_count(self):
        routed = json.loads(B.DEFAULT_ROUTED.read_text(encoding="utf-8"))
        want = {tuple(r["id"]) for r in routed["with_W1820708574"]["results"]
                if r["status"] == "pending" and r["at"] == "L2"}
        self.assertEqual(set(self.ids), want)
        self.assertEqual(len(self.ids), 43)
        self.assertEqual(len({p for p, _ in self.ids}), 16)
        self.assertEqual(sum(p != "W1820708574" for p, _ in self.ids), 40)
        covered = {(p, n) for rows in self.sessions.values() for _, p, n in rows}
        self.assertEqual(covered, want)

    def test_scope_refuses_tampered_routed(self):
        routed = json.loads(B.DEFAULT_ROUTED.read_text(encoding="utf-8"))
        for r in routed["with_W1820708574"]["results"]:
            if r["status"] == "pending" and r["at"] == "L2":
                r["status"] = "settled"
                break
        p = Path(self.tmp) / "tampered.routed.json"
        p.write_text(json.dumps(routed), encoding="utf-8")
        with self.assertRaises(B.ScopeMismatch):
            B.scope(p, B.DEFAULT_ITEMS)

    # ---- sessions ----
    def test_real_session_sizes_match_amendment(self):
        sizes = tuple(len(self.sessions[k]) for k in sorted(self.sessions, key=int))
        self.assertEqual(sizes, B.EXPECTED_SIZES["base"])
        self.assertEqual(sizes, (12, 7, 6, 12, 6))   # first-fit <= 12, measured

    def test_sessions_at_most_12_and_numbered(self):
        for k, rows in self.sessions.items():
            self.assertLessEqual(len(rows), 12)
            self.assertEqual([r[0] for r in rows], list(range(1, len(rows) + 1)))
            self.assertEqual([(p, n) for _, p, n in rows], sorted((p, n) for _, p, n in rows))

    def test_papers_never_split_or_interleaved(self):
        home = {}
        for k, rows in self.sessions.items():
            papers = [p for _, p, _ in rows]
            # contiguous: each paper occupies one run of consecutive items
            runs = [p for i, p in enumerate(papers) if i == 0 or papers[i - 1] != p]
            self.assertEqual(len(runs), len(set(runs)), f"session {k} interleaves papers")
            for p in set(papers):
                home.setdefault(p, set()).add(k)
        for p, ks in home.items():
            if p != "W2085099209":
                self.assertEqual(len(ks), 1, f"{p} split across sessions {ks}")

    def test_w2085099209_split(self):
        ns = sorted(n for p, n in self.ids if p == "W2085099209")
        self.assertEqual(len(ns), 13)
        own = [rows for rows in self.sessions.values() if any(p == "W2085099209" for _, p, _ in rows)]
        self.assertEqual(len(own), 2)
        for rows in own:
            self.assertEqual({p for _, p, _ in rows}, {"W2085099209"})
        got = sorted([sorted(n for _, _, n in rows) for rows in own], key=len, reverse=True)
        self.assertEqual(got, [ns[:7], ns[7:]])

    def test_pack_synthetic(self):
        s = B.make_sessions([("P1", 1), ("P1", 2), ("P2", 1)] + [("P3", i) for i in range(1, 14)])
        sizes = [len(v) for _, v in sorted(s.items(), key=lambda kv: int(kv[0]))]
        self.assertEqual(sizes, [3, 7, 6])
        s = B.make_sessions([("A", i) for i in range(1, 8)] + [("B", i) for i in range(1, 7)]
                            + [("C", i) for i in range(1, 6)])
        homes = {p: {k for k, rows in s.items() for _, q, _ in rows if q == p} for p in "ABC"}
        self.assertTrue(all(len(v) == 1 for v in homes.values()), homes)
        self.assertEqual(homes["A"], homes["C"])   # first-fit: C (5) fits back into A's session (7)

    # ---- A/B ----
    def test_ab_determinism(self):
        self.assertEqual((self.d1 / "ab_assignment.json").read_bytes(), (self.d2 / "ab_assignment.json").read_bytes())
        ab = json.loads((self.d1 / "ab_assignment.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ab), 43)
        for r in ab:
            even = hashlib.sha256(f"251117|{r['paper']}|{r['n']}".encode()).digest()[0] % 2 == 0
            self.assertEqual(r["A_source"], "verifier" if even else "L1")
            self.assertEqual({r["A_source"], r["B_source"]}, {"verifier", "L1"})

    def test_items_files_identical_across_builds_and_name_no_family(self):
        for k in self.sessions:
            a = (self.d1 / f"session_{k}.items.txt").read_bytes()
            self.assertEqual(a, (self.d2 / f"session_{k}.items.txt").read_bytes())
            for line in a.decode("utf-8").splitlines():
                if line.startswith(("Grade A:", "Grade B:", "### Item")):
                    for w in ("verifier", "Verifier", "L1", "checker", "Checker", "Opus", "Gemini"):
                        self.assertNotIn(w, line.split(" — ")[0])

    def test_positions_match_items_json(self):
        plan = json.loads((self.d1 / "items.plan.json").read_text(encoding="utf-8"))
        for it in plan:
            src = {it["A"]["source"]: it["A"]["grade"], it["B"]["source"]: it["B"]["grade"]}
            sp = self.splits[(it["paper"], it["n"])]
            self.assertEqual(src["verifier"], sp["verifier"]["grade"])
            self.assertEqual(src["L1"], sp["l1"]["grade"])
            self.assertNotEqual(src["verifier"], src["L1"])
            self.assertTrue(it["A"]["reason"].strip() and it["B"]["reason"].strip())

    # ---- passage ----
    def test_passage_contains_claim_line(self):
        for k, rows in self.sessions.items():
            text = (self.d1 / f"session_{k}.items.txt").read_text(encoding="utf-8")
            blocks = text.split("### Item ")[1:]
            self.assertEqual(len(blocks), len(rows))
            for (sn, p, n), blk in zip(rows, blocks):
                gi = B.read_grader_input(B.DEFAULT_GRADER_INPUTS, p)
                line = gi["claims"][n]["line"]
                self.assertTrue(blk.startswith(f"{sn} (paper {p})\n{line}\n"))
                excerpt = blk.split("\n\n", 1)[1].rsplit("\n\nGrade A:", 1)[0]
                self.assertIn(line, excerpt)

    def test_real_rules_recorded_and_fallback_real(self):
        self.assertEqual(len(self.rules), 43)
        r = self.rules[("W2085099209", 1)]
        self.assertTrue(r["fallback"])
        self.assertFalse(r["q"] or r["l"])
        self.assertTrue(self.rules[("W1820708574", 3)]["l"])
        for r in self.rules.values():
            self.assertEqual(r["fallback"], not (r["q"] or r["l"]))

    def test_fallback_fires_when_nothing_matches(self):
        gi = synth_gi("Alpha beta gamma. " * 10, [{"n": 1, "subject": "s", "relation": "proves", "object": "o",
                                                  "modality": "stated", "locator": "Theorem 9"}])
        ex, r = B.passage(gi, 1, ['no quote here', 'a "short one" only'])
        self.assertTrue(r["fallback"])
        self.assertFalse(r["q"] or r["l"])
        self.assertIn("Alpha beta gamma. " * 10, ex)
        self.assertIn(gi["claims"][1]["line"], ex)

    def test_locator_match(self):
        body = "x" * 2000 + " Lemma 4.2 says it. " + "y" * 2000
        claim = {"n": 1, "subject": "s", "relation": "proves", "object": "o", "modality": "stated",
                 "locator": "Lemma 4.2"}
        gi = synth_gi(body, [claim])
        ex, r = B.passage(gi, 1, ["no quotes", "none either"])
        self.assertTrue(r["l"])
        self.assertFalse(r["fallback"])
        self.assertEqual(r["l_occurrences"], 1)   # the occurrence in the claim line itself is not counted
        self.assertIn(" Lemma 4.2 says it. ", ex)
        self.assertNotIn("x" * 700, ex)
        self.assertIn(B.GAP_LINE, ex)
        i = gi["text"].find(" Lemma 4.2 says it.") + 1
        self.assertEqual(r["windows"][0], [i - 600, i + len("Lemma 4.2") + 600])

    def test_locator_only_in_claims_section_does_not_match(self):
        gi = synth_gi("nothing relevant " * 20, [{"n": 1, "subject": "s", "relation": "proves", "object": "o",
                                                 "modality": "stated", "locator": "Lemma 4.2"}])
        _, r = B.passage(gi, 1, ["", ""])
        self.assertFalse(r["l"])
        self.assertTrue(r["fallback"])

    def test_quote_match_and_merge(self):
        frag = "the main theorem holds for all n"
        body = "a" * 3000 + frag + "b" * 300 + frag + "c" * 3000
        gi = synth_gi(body, [{"n": 1, "subject": "s", "relation": "proves", "object": "o", "modality": "stated"}])
        ex, r = B.passage(gi, 1, [f'It says "{frag}".', 'no'])
        self.assertTrue(r["q"])
        self.assertFalse(r["fallback"])
        self.assertEqual(r["q_occurrences"], 2)
        self.assertEqual(len(r["windows"]), 2)   # both quote windows merged; claim line separate
        self.assertEqual(ex.count("\n" + B.GAP_LINE + "\n"), 1)
        _, r2 = B.passage(gi, 1, ['"short quote"', ''])
        self.assertFalse(r2["q"])

    # ---- manifest ----
    def test_manifest_shas(self):
        files = sorted(p.name for p in self.d1.iterdir() if p.name != "manifest.json")
        self.assertEqual(sorted(self.m1["files"]), files)
        for name, sha in self.m1["files"].items():
            self.assertEqual(hashlib.sha256((self.d1 / name).read_bytes()).hexdigest(), sha)
        self.assertEqual(self.m1["inputs"]["parser"]["sha256"], l1_ingest.PARSER_SHA)
        self.assertEqual(self.m1["counts"]["l1_parse_mode"], {"raw": 16, "h7": 0})
        sessions, rules, _, _ = l2_ingest.load_plan(self.d1)
        d3 = Path(self.tmp) / "p3"
        shutil.copytree(self.d1, d3)
        (d3 / "sessions.json").write_text("{}", encoding="utf-8")
        with self.assertRaises(l2_ingest.PlanIntegrityError):
            l2_ingest.load_plan(d3)

    def test_l1_positions_h7_path_on_real_fixture(self):
        b = (FIX / "l1_W1778604937.answer_RAW.txt").read_bytes()
        grades, mode, _ = B.l1_positions("W1778604937", list(range(1, 21)), self.parse, raw_bytes=b)
        self.assertEqual(mode, "h7")
        self.assertEqual(sorted(grades), list(range(1, 21)))


NO_PASSAGE_REAL = {("W2890203879", 16), ("W4390962404", 10)}
LEAK_MIN = 15        # cartan seq 469: subject/object strings shorter than this are too generic to count
LEAK_EXCLUDED = 15   # measured: subject/object strings of the 43 items under LEAK_MIN (no pair fully excluded)


class RealBuildPlus(unittest.TestCase):
    """--matching plus (M+), no fallback, measured 30,000-byte session limit."""

    @classmethod
    def setUpClass(cls):
        cls.parse = staticmethod(l1_ingest.load_pinned_parser())
        cls.ids, _ = B.scope(B.DEFAULT_ROUTED, B.DEFAULT_ITEMS)
        cls.d = Path(tempfile.mkdtemp()) / "plus"
        # sizes asserted by their own test, so a packing change fails that test instead of erroring here
        cls.m = B.build(cls.d, parse=cls.parse, expected_sizes=None, matching="plus")
        cls.sessions = json.loads((cls.d / "sessions.json").read_text(encoding="utf-8"))
        cls.np = {(r["paper"], r["n"]) for r in json.loads((cls.d / "no_passage.json").read_text(encoding="utf-8"))}

    def test_plus_session_sizes(self):
        sizes = tuple(len(self.sessions[k]) for k in sorted(self.sessions, key=int))
        self.assertEqual(sizes, B.EXPECTED_SIZES["plus"])

    def test_plus_session_files_at_most_30000_bytes(self):
        for k in self.sessions:
            self.assertLessEqual((self.d / f"session_{k}.items.txt").stat().st_size, 30_000, f"session {k}")

    def test_plus_no_passage_items_not_sent_to_l2(self):
        in_l2 = {(p, n) for rows in self.sessions.values() for _, p, n in rows}
        self.assertEqual(self.np, NO_PASSAGE_REAL)
        self.assertFalse(in_l2 & self.np)
        self.assertEqual(in_l2 | self.np, set(self.ids))
        _, _, _, npl = l2_ingest.load_plan(self.d)
        self.assertEqual({(r["paper"], r["n"]) for r in npl}, self.np)
        for r in npl:
            self.assertEqual((r["outcome"], r["reason"], r["route"]), ("impasse", "no-passage", "L3"))

    def test_plus_rule_counts_and_no_fallback(self):
        self.assertEqual(self.m["counts"]["passage_rule_exclusive"],
                         {"quote_only": 6, "locator_only": 29, "both": 6, "neither": 2})
        self.assertEqual(self.m["counts"]["q_claims_section_only"], 0)
        rules = json.loads((self.d / "passage_rules.json").read_text(encoding="utf-8"))
        self.assertEqual(len(rules), 41)
        self.assertFalse(any(r["fallback"] or r["no_passage"] for r in rules))

    def _blocks(self):
        """{(paper, n): (session k, block text)} for every L2 item, in file order."""
        out = {}
        for k, rows in self.sessions.items():
            t = (self.d / f"session_{k}.items.txt").read_text(encoding="utf-8")
            parts = t.split("### Item ")[1:]
            self.assertEqual(len(parts), len(rows))
            for (sn, p, n), b in zip(rows, parts):
                out[(p, n)] = (k, "### Item " + b)
        return out

    def test_plus_no_original_n_key(self):
        for k in self.sessions:
            t = (self.d / f"session_{k}.items.txt").read_text(encoding="utf-8")
            self.assertIsNone(re.search(r'"n"\s*:', t), f"session {k} carries an original \"n\" key")
            self.assertNotIn('"n": ', t)

    def test_plus_claim_line_is_input_minus_n(self):
        for (p, n), (_, b) in self._blocks().items():
            line = B.read_grader_input(B.DEFAULT_GRADER_INPUTS, p)["claims"][n]["line"]
            prefix = '{"n": %d, ' % n
            self.assertTrue(line.startswith(prefix))
            self.assertEqual(b.split("\n")[1], "{" + line[len(prefix):], f"{p} n={n}")

    def test_plus_excerpts_are_paper_text_only(self):
        rules = {(r["paper"], r["n"]): r for r in json.loads((self.d / "passage_rules.json").read_text(encoding="utf-8"))}
        for (p, n), (_, b) in self._blocks().items():
            gi = B.read_grader_input(B.DEFAULT_GRADER_INPUTS, p)
            paper = gi["text"][:gi["claims_at"]]
            wins = rules[(p, n)]["windows"]
            self.assertTrue(wins and all(e <= gi["claims_at"] for _, e in wins), f"{p} n={n}")
            excerpt = b.split("\n", 2)[2][1:].rsplit("\n\nGrade A:", 1)[0]
            self.assertEqual(excerpt, ("\n" + B.GAP_LINE + "\n").join(paper[s:e] for s, e in wins))
            self.assertNotIn("## Claims", excerpt)
            for cl in gi["claims"].values():
                self.assertNotIn(cl["line"], excerpt)

    def test_plus_no_other_items_claim_in_any_session(self):
        """cartan seq 469: across all 43 items, no session file holds another item's claim; own once."""
        col = lambda s: re.sub(r"\s+", " ", s)  # noqa: E731
        blocks = {x: col(b) for x, (_, b) in self._blocks().items()}
        files = {k: col((self.d / f"session_{k}.items.txt").read_text(encoding="utf-8")) for k in self.sessions}
        where = {(p, n): k for k, rows in self.sessions.items() for _, p, n in rows}
        excluded = 0
        for p, n in self.ids:
            cl = B.read_grader_input(B.DEFAULT_GRADER_INPUTS, p)["claims"][n]
            disp, orig = col(B.claim_display(cl)), col(cl["line"])
            for k, t in files.items():
                self.assertNotIn(orig, t)
                want = 1 if where.get((p, n)) == k else 0
                self.assertEqual(t.count(disp), want, f"{p} n={n} claim line in session {k}")
            if (p, n) in where:
                self.assertEqual(blocks[(p, n)].count(disp), 1)
            strs = [col(cl["obj"][key]) for key in ("subject", "object") if len(cl["obj"][key]) >= LEAK_MIN]
            excluded += 2 - len(strs)
            if not strs:
                continue
            for y, b in blocks.items():
                if y != (p, n):
                    self.assertFalse(all(s in b for s in strs), f"{p} n={n} subject+object in block of {y}")
        self.assertEqual(excluded, LEAK_EXCLUDED)

    def test_plus_papers_never_interleaved_and_split(self):
        home = {}
        for k, rows in self.sessions.items():
            self.assertLessEqual(len(rows), 12)
            self.assertEqual([r[0] for r in rows], list(range(1, len(rows) + 1)))
            papers = [p for _, p, _ in rows]
            runs = [p for i, p in enumerate(papers) if i == 0 or papers[i - 1] != p]
            self.assertEqual(len(runs), len(set(runs)))
            for p in set(papers):
                home.setdefault(p, set()).add(k)
        for p, ks in home.items():
            if p != "W2085099209":
                self.assertEqual(len(ks), 1, p)
        own = [sorted(n for _, _, n in rows) for rows in self.sessions.values()
               if {p for _, p, _ in rows} == {"W2085099209"}]
        ns = sorted(n for p, n in self.ids if p == "W2085099209" and (p, n) not in self.np)
        self.assertEqual(sorted(own, key=len, reverse=True), [ns[:7], ns[7:]])


class PlusRules(unittest.TestCase):
    CLAIM = {"n": 1, "subject": "s", "relation": "proves", "object": "o", "modality": "stated"}

    def gi(self, body, **claim):
        return synth_gi(body, [dict(self.CLAIM, **claim)])

    def test_q_plus_ellipsis_split(self):
        body = "z" * 1500 + " first part of the long quote here. " + "y" * 2000 + " second part of that same quote."
        g = self.gi(body)
        reason = 'It says "first part of the long quote here ... second part of that same quote".'
        _, r = B.passage(g, 1, [reason, ""], "plus")
        self.assertTrue(r["q"])
        self.assertEqual(r["q_occurrences"], 2)
        _, r0 = B.passage(g, 1, [reason, ""], "base")
        self.assertFalse(r0["q"])

    def test_q_plus_latex_whitespace_quotes_cut_original_bytes(self):
        orig = "We have $\\alpha_{1}$ \n   equal to ‘one’ in every case shown"
        g = self.gi("w" * 1500 + " " + orig + " " + "v" * 1500)
        reason = "Text: \"We have \\alpha_1 equal to 'one' in every case shown\"."
        ex, r = B.passage(g, 1, [reason, ""], "plus")
        self.assertTrue(r["q"])
        self.assertIn(orig, ex)
        s, e = r["windows"][0]
        i = g["text"].find(orig)
        self.assertEqual((s, e), (i - 600, i + len(orig) + 600))

    def test_q_plus_match_in_claims_section_does_not_count(self):
        g = self.gi("unrelated paper text " * 50, object="a very particular claimed statement")
        _, r = B.passage(g, 1, ['quotes "a very particular claimed statement"', ""], "plus")
        self.assertFalse(r["q"])
        self.assertTrue(r["no_passage"])
        _, r0 = B.passage(g, 1, ['quotes "a very particular claimed statement"', ""], "base")
        self.assertTrue(r0["q"] and r0["q_claims_section_only"])

    def test_l_plus_range_interior_label(self):
        g = self.gi("q" * 1500 + " as in (18) we see " + "r" * 1500, locator="Eq. (16)-(21)")
        _, r = B.passage(g, 1, ["", ""], "plus")
        self.assertTrue(r["l"])
        self.assertIn("(17)", r["l_parts"])
        _, r0 = B.passage(g, 1, ["", ""], "base")
        self.assertFalse(r0["l"])

    def test_range_labels(self):
        self.assertEqual(B.range_labels("Eq. (16)-(18)"), ["(16)", "(17)", "(18)"])
        self.assertEqual(B.range_labels("(3.7)-(3.9)"), ["(3.7)", "(3.8)", "(3.9)"])
        self.assertEqual(B.range_labels("(A1)-(B3)"), ["(A1)", "(B3)"])
        self.assertEqual(B.range_labels("(9)-(2)"), ["(9)", "(2)"])

    def test_l_plus_word_boundary(self):
        g = self.gi("Remark 11 holds. " * 3, locator="Remark 1")
        _, r = B.passage(g, 1, ["", ""], "plus")
        self.assertFalse(r["l"])
        self.assertTrue(r["no_passage"])
        _, r0 = B.passage(g, 1, ["", ""], "base")
        self.assertTrue(r0["l"])
        g2 = self.gi("see Remark 1. Remark 11 too", locator="Remark 1")
        _, r2 = B.passage(g2, 1, ["", ""], "plus")
        self.assertEqual(r2["l_occurrences"], 1)

    def test_locator_parts(self):
        self.assertEqual(B.locator_parts("Lemma 3.3, eq. (3.5)"), ["Lemma 3.3, eq. (3.5)", "Lemma 3.3", "eq. (3.5)"])
        parts = B.locator_parts("Theorem 2 and Lemma 4; Prop. 1/(2.1)")
        for p in ("Theorem 2", "Lemma 4", "Prop. 1", "(2.1)"):
            self.assertIn(p, parts)
        self.assertNotIn("1", B.locator_parts("(1)/1"))   # parts under 3 characters are dropped

    def test_byte_limit_packing(self):
        big = lambda sn, p, n: f"### Item {sn} (paper {p})\n" + "x" * 8000 + "\n"   # noqa: E731
        ids = [("P1", n) for n in range(1, 6)] + [("P2", 1)]
        s = B.make_sessions_bytes(ids, big)
        for rows in s.values():
            self.assertLessEqual(B.session_bytes([(p, n) for _, p, n in rows], big), 30_000)
        p1 = [sorted(n for _, p, n in rows if p == "P1") for rows in s.values()]
        self.assertEqual([x for x in p1 if x], [[1, 2, 3], [4, 5]])
        self.assertEqual(sum(len(r) for r in s.values()), 6)


if __name__ == "__main__":
    unittest.main()
