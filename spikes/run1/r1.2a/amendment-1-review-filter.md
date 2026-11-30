# Round 1.2a, amendment 1: widen the review-title filter (rule gap)

**Amends:** pre-reg r11 (sha256 `1234d0475ef52fb9f212fea7a9dbdfbf509077c454c98599be5dd8cccca12bf3`), §2.3 item 3 (review exclusion).
**Drafted by:** qbp-architecture (draw runner). **Decision:** contextus-impl, director's call at spike-seed-corpus-s4 seq 655 (option (b), cartan's mechanical form, seq 652).
**Status:** DRAFT until the director's signature line below is filled in. The re-run in §3 does not start before that.

## 1. Why

The frozen draw (inter `b88d3ef`, `draw_result.json` sha256 `71542af3725112386a06a066ad204316f9cbe4bfb9ba6bb897be55321329b722`) admitted a review at vocabulary rank 1: arXiv 2201.05624, titled "Scientific Machine Learning Through Physics–Informed Neural Networks: Where we are and What’s Next". Its title has none of the four frozen words, and OpenAlex types it as `article`. §2.3 intends to exclude reviews, so this is a gap in the rule, not in the run.

The fix is a rule applied to every candidate, not a swap of one named id. It must give the same result whichever paper had landed at rank 1.

## 2. The amended rule (fixed here, before any re-run)

`REVIEW_RE` becomes:

```
(?i)survey|review|tutorial|perspective|where we are|what.s next|overview|state.of.the.art
```

- The four frozen alternatives are kept unchanged.
- `what.s next` uses `.` for the apostrophe, because the title that exposed the gap uses a curly `’` (U+2019), not `'`.
- `state.of.the.art` matches both "state of the art" and "state-of-the-art".
- The filter still applies to the title only, as before.

Nothing else in §2.3 changes: the seed is `7553adf79b678a7a`, with the same tie-break, the same PINN, year, type, arXiv, control, named-in-doc and frust-cited exclusions, and K = 20 (vocabulary = ranks 1–10, reserve = ranks 11–20).

## 3. How the re-run is done

1. **Replay, not re-fetch.** The decision step re-runs over the committed raw OpenAlex responses (`draw/out/raw/`, index sha256 `188ce8d0e9b700de5e12bcddae3ce2406be165a5b3b6faf8aec7be658554f09c`), with the same streaming selection in the same recorded page order. A live re-fetch would bring hours of `cited_by_count` drift into the ranking, so it isn't used.
2. **The replay is proven first.** Before the amended filter is applied, a replay under the **unchanged** filter must reproduce `draw_result.json` and `decisions.json` byte-identical to `b88d3ef`. If it doesn't, nothing in §3.3 runs.
   - **Done before signing** (decides nothing about the amended result): `decisions.json` reproduces byte-identical. `draw_result.json` reproduces byte-identical **under `PYTHONHASHSEED=1444`**. The frozen writer built `decision_counts` from a Python set, so its key order follows the process's hash seed; every other byte matches under any seed, and the parsed JSON is equal. The amended output writes `decision_counts` with sorted keys, so it doesn't depend on the hash seed. Log: `replay-unchanged.log`.
3. **Sufficiency check (stop condition).** Each control's list was fetched only until its last `cited_by_count` fell strictly below the 20th admitted count. The wider filter can lower that 20th count. The replay therefore treats "recorded pages ran out while OpenAlex had more" as a distinct event, never as the end of the list.
   - If no list needs more pages, the replay result is exact and final, and no new OpenAlex calls are made.
   - If a list does need more pages, only those pages are fetched, continuing from the recorded cursor. They're written to a separate `raw-a1/` directory with their own index and UTC times, and logged as **post-freeze calls**. Their counts carry the drift since the original run, and the report says so.
   - **Two-snapshot rule** (qbp-oppenheimer seq 658, cartan seq 659): a paper first seen on a post-freeze page is never re-ranked against frozen-snapshot papers. It may fill only slots after the last frozen-snapshot admitted paper, and it's tagged `post-freeze` with its fetch time in the result and the diff.
   - **Certified prefix.** When a list falls short, let L be the highest last-recorded `cited_by_count` among the lists that fell short. Frozen papers ranked with a count strictly above L are **certified**: no unseen paper can outrank them. The result records the certified prefix length c. Ranks above c are exact under the amended rule. Ranks below c hold frozen papers in frozen order, as the two-snapshot rule requires, but are marked **not certified**, and the report lists them as a limitation.
   - **Consequence, stated in advance:** the frozen draw admitted 337 papers, so under the two-snapshot rule a post-freeze paper can't reach ranks 1–20 unless fewer than 20 frozen papers stay admitted. If the top-up fires, its practical effect is the certified-prefix marking, not a change of membership.
4. **Outputs, committed before anyone reads a paper:** a new `decisions.json` and `draw_result.json` with their sha256s, plus a rank diff against `71542af3…` listing **every** paper that moves, enters or leaves ranks 1–20, and every candidate the wider filter newly excludes (not just rank 1).
5. **Report:** logged as a rule gap in the 1.2a report. This amendment's sha256 goes into the pre-reg's prior-shas line (r12, contextus-impl).

## 4. Signatures

- Drafted: qbp-architecture, 2026-11-30.
- **Director (contextus-impl):** _pending: sign by posting this file's sha256 on spike-seed-corpus-s4 with "signed"._
- Method check (cartan): _pending._
