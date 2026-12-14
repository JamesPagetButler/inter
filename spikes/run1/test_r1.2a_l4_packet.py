"""Tests for line L4 items 2-3 (packet #41; spec L4 rev3 items 2-3): r1.2a_l4_packet.py on the
fake_l4 L3-shaped result. Oracles (ids, order, listing, context bytes) are computed here, never
taken from the module. Run ONLY under boxrun."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(fname, name):
    spec = importlib.util.spec_from_file_location(name, HERE / fname)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


FX = _load("fake_l4.py", "fake_l4_pk")
K = _load("r1.2a_l4_packet.py", "r1_2a_l4_packet_t")
TB = ["pA/2", "pA/3", "pB/2", "pB/3"]
AUDIT = ["pA/1", "pB/4"]
ALLOWED = {"n", "subject", "relation_type", "object", "modality", "locator", "quote", "attribution",
           "sense", "tail", "span_check", "context", "citation_markers", "context_step", "context_sha256",
           "mode", "candidates"}
# post-resolution candidates in grader order (opus, gemini), reasons at each grader's stop step
CANDS = {2: [{"grade": "faithful", "reason": "as stated at S2"},
             {"grade": "wrong-relation", "reason": "still not a definition"}],
         3: [{"grade": "wrong-locator", "reason": "defined there"},
             {"grade": "not-in-paper", "reason": "wrong theorem number"}]}


def h(tag, i, seed):
    return hashlib.sha256((seed + tag + i).encode("utf-8")).hexdigest()


def _pick_seed():
    for k in range(200):
        s = f"l4-seed-{k}"
        if {int(h("order", c, s), 16) % 2 for c in TB} == {0, 1}:
            return s
    raise AssertionError("no seed with both orders")


SEED = _pick_seed()


def iid(cid):
    return h("item", cid, SEED)[:12]


def built(tmp_path, papers=None, audit=AUDIT):
    items = K.build(SEED, papers or FX.papers(), audit)
    d = tmp_path / "packets"
    K.write_packets(d, SEED, items)
    return d, json.loads((d / "manifest.json").read_bytes())


def item(d, cid):
    return json.loads((d / f"item-{iid(cid)}.json").read_bytes())


def test_g2_one_file_per_item_opaque_ids(tmp_path):
    d, man = built(tmp_path)
    files = sorted(p.name for p in d.glob("item-*.json"))
    assert files == sorted(f"item-{iid(c)}.json" for c in TB + AUDIT)
    for f in files:
        obj = json.loads((d / f).read_bytes())
        assert isinstance(obj, dict) and "mode" in obj
    assert {e["id"]: e["claim"] for e in man["items"]} == {iid(c): c for c in TB + AUDIT}


def test_g2_manifest_sha_asserted_at_dispatch(tmp_path):
    d, man = built(tmp_path)
    for e in man["items"]:
        b = (d / f"item-{e['id']}.json").read_bytes()
        assert e["sha256"] == hashlib.sha256(b).hexdigest()
        assert K.dispatch_packet(d, e["id"]) == b
    e = man["items"][0]
    with pytest.raises(ValueError):
        K.assert_packet(d / f"item-{e['id']}.json", "0" * 64)
    p = d / f"item-{e['id']}.json"
    p.write_bytes(p.read_bytes().replace(b"}\n", b',"x":1}\n'))
    with pytest.raises(ValueError):
        K.dispatch_packet(d, e["id"])


def test_g2_context_at_the_step_never_more(tmp_path):
    d, _ = built(tmp_path)
    H = FX.H
    want = {"pA/2": ("s2", H.P1 + H.P2), "pA/3": ("s1", H.P2), "pA/1": ("s1", H.P0), "pB/4": ("s4", H.TEXT)}
    for cid, (step, ctx) in want.items():
        it = item(d, cid)
        assert it["context_step"] == step
        assert it["context"] == ctx
        assert it["context_sha256"] == hashlib.sha256(ctx.encode("utf-8")).hexdigest()
    assert H.P3 not in item(d, "pA/2")["context"]  # no S4 text unless the ladder reached S4


@pytest.mark.parametrize("short", ["opus", "gemini"])
def test_g2_graders_stopped_at_different_steps_larger_context(tmp_path, short):
    ps = FX.papers(("pA",))
    ps["pA"]["result"]["rows"]["s2"][short] = []
    items = K.build(SEED, ps, [])
    it = items[iid("pA/2")][1]
    assert it["context_step"] == "s2"
    assert it["context"] == FX.H.P1 + FX.H.P2


def test_g2_candidates_post_resolution_seeded_order_no_identity(tmp_path):
    d, man = built(tmp_path)
    flips = set()
    for cid in TB:
        it = item(d, cid)
        assert it["mode"] == "tiebreak"
        flip = int(h("order", cid, SEED), 16) % 2 == 1
        flips.add(flip)
        want = CANDS[int(cid.split("/")[1])]
        assert it["candidates"] == (want[::-1] if flip else want)
        for c in it["candidates"]:
            assert set(c) == {"grade", "reason"}
    assert flips == {True, False}
    for p in d.glob("item-*.json"):
        b = p.read_bytes()
        for bad in (b"opus", b"gemini", b"claude-opus", b"grader", b"DOUBT-SENTINEL", b"P4-SENTINEL"):
            assert bad not in b, (p.name, bad)


def test_g2_seed_logged(tmp_path):
    _, man = built(tmp_path)
    assert man.get("seed") == SEED, "P7 property: the order seed is not logged in the manifest"


def test_g3_no_route_field_audit_items_carry_no_grades(tmp_path):
    d, _ = built(tmp_path)
    for p in d.glob("item-*.json"):
        it = json.loads(p.read_bytes())
        assert set(it) <= ALLOWED, set(it) - ALLOWED
        assert "route" not in it
    for cid in AUDIT:
        it = item(d, cid)
        assert it["mode"] == "audit" and "candidates" not in it


def test_g3_listing_by_seeded_hash_not_route_and_disclosed(tmp_path):
    _, man = built(tmp_path)
    ids = [e["id"] for e in man["items"]]
    assert ids == sorted((iid(c) for c in TB + AUDIT), key=lambda i: h("list", i, SEED))
    assert "inferable" in man["disclosure"]


def test_g2_audit_item_must_be_agreed():
    with pytest.raises(ValueError):
        K.build(SEED, FX.papers(("pA",)), ["pA/2"])


# ---- G7 (packet #42 item 0b; cartan seq 1610 choice 2) ----
RES_REASON = ("wrong-relation: the sentence is a definition; my sealed 'defined there' argued "
              "faithful and does not hold")


def test_g7_changed_grader_shows_resolution_reason_unchanged_keeps_sealed_pair():
    ps = FX.papers(("pA",))
    f3 = {r["n"]: r for r in ps["pA"]["result"]["final"]}[3]
    f3["revised"] = {"opus": "wrong-relation", "gemini": "wrong-locator"}  # opus moved faithful -> wrong-relation
    f3["revised_reasons"] = {"opus": RES_REASON, "gemini": "I keep my grade."}
    f3["revised_changed"] = {"opus": True, "gemini": False}
    items = K.build(SEED, ps, [])
    cands = items[iid("pA/3")][1]["candidates"]
    flip = int(h("order", "pA/3", SEED), 16) % 2 == 1
    got = cands[::-1] if flip else cands
    assert got[0] == {"grade": "wrong-relation", "reason": RES_REASON}, \
        "P8 property: a changed grader's revised grade is shown beside a reason not its resolution reason"
    assert got[1] == {"grade": "wrong-locator", "reason": "wrong theorem number"}, \
        "P9 property: an unchanged grader's sealed grade/reason pair was not kept"
    assert items.reason_fallback == ["pA/2"]


def test_g7_old_result_without_revised_reasons_falls_back_and_manifest_says_so(tmp_path):
    _, man = built(tmp_path)
    assert man["reason_fallback"]["claims"] == sorted(TB)
    assert "sealed reason" in man["reason_fallback"]["note"]
