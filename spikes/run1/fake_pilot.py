#!/usr/bin/env python3
"""Fakes for the L5 pilot driver tests (packet #46): a synthetic LaTeXML-style paper, a fake
extractor runner, a fake per-part check and a fixed clock. No pinned real paper, no model call."""
import json
import re

SENT = re.compile(r"This is sentence \d+ of ([A-Za-z0-9]+)\.")
UNPLACED = "A sentence that appears nowhere in the paper."


def para(tag, chars):
    out, t = [], 0
    while len(" ".join(out)) < chars:
        out.append(f"This is sentence {t} of {tag}.")
        t += 1
    return " ".join(out)


def html(sections, abstract="We study zorbic lattices and their flurb index."):
    h = ['<html><body><article class="ltx_document">',
         '<h1 class="ltx_title ltx_title_document">A Synthetic Paper</h1>',
         '<div class="ltx_abstract"><h6 class="ltx_title ltx_title_abstract">Abstract</h6>'
         f'<p class="ltx_p">{abstract}</p></div>']
    P = lambda x: f'<div class="ltx_para"><p class="ltx_p">{x}</p></div>'
    for title, blocks in sections:
        h.append(f'<section class="ltx_section"><h2 class="ltx_title ltx_title_section">{title}</h2>')
        for b in blocks:
            h.append(P(b))
        h.append("</section>")
    h.append("</article></body></html>")
    return "".join(h).encode("utf-8")


def sections(n_sec=3, n_para=3, chars=300):
    return [(f"Section {s}", [para(f"s{s}p{p}", chars) for p in range(1, n_para + 1)])
            for s in range(1, n_sec + 1)]


def bm_of(ts, secs):
    text, elems = ts.replay(html(secs))
    return {"text": text, "elems": elems}


def usage_of(text):
    """The fake usage: an oracle the tests recompute, never read back from the module."""
    return {"input_tokens": 1000 + len(text) // 4, "cache_creation_input_tokens": 200,
            "cache_read_input_tokens": 50, "output_tokens": 300}


class FakeRunner:
    """One claim per paragraph tag seen in the call text (its first sentence there).
    fail_at / usage_none_at: the 1-based call number that exits non-zero / returns usage None."""

    def __init__(self, fail_at=None, usage_none_at=None, unplaced=False, rc_fail=3):
        self.calls, self.fail_at, self.usage_none_at = [], fail_at, usage_none_at
        self.unplaced, self.rc_fail = unplaced, rc_fail

    def __call__(self, b):
        self.calls.append(b)
        i, t = len(self.calls), b.decode("utf-8")
        seen, claims = set(), []
        for m in SENT.finditer(t):
            tag = m.group(1)
            if tag in seen:
                continue
            seen.add(tag)
            claims.append({"n": len(claims) + 1, "quote": m.group(0), "relation_type": "states",
                           "subject": tag, "object": f"o-{tag}", "locator": "Section 1",
                           "modality": "stated"})
        if self.unplaced and i == 1:
            claims.append({"n": len(claims) + 1, "quote": UNPLACED, "relation_type": "states",
                           "subject": "u", "object": "o-u", "locator": "", "modality": "stated"})
        out = "".join(json.dumps(c, sort_keys=True) + "\n" for c in claims).encode("utf-8")
        usage = None if i == self.usage_none_at else usage_of(t)
        rc = self.rc_fail if i == self.fail_at else 0
        return rc, out, usage


class FakeCheck:
    """Records the text each output is checked against; keeps every parsed line, counts misses."""

    def __init__(self):
        self.seen = []

    def __call__(self, result_text, part_text):
        self.seen.append(part_text)
        lines = [s for s in result_text.splitlines() if s.strip()]
        bad = sum(1 for s in lines if json.loads(s)["quote"] not in part_text)
        return {"n_claims": len(lines), "quote_not_verbatim": bad}, lines


def never(name):
    def f(b):
        raise AssertionError(f"runner {name} must not be called by stages A and B")
    return f


def runners(extract):
    return {"extract": extract, "opus": never("opus"), "gemini": never("gemini")}


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        self.t += 0.5
        return self.t
