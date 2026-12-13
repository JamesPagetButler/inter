---
name: hutchins-wisdoms
owner: hutchins
type: wisdom-set
scope: persona-local (inherits inter/wisdoms/_federation.md)
refined: 2026-12-13 (first harvest, from the seat's memory notes 2026-09-07 → 2026-10-17 and the boots of 2026-12-05 → 2026-12-13)
---

# hutchins: Wisdoms (role-distinctive)

> **Inherits all of `inter/wisdoms/_federation.md`.** These are the craft-implementor lessons the shared set doesn't carry. Each one comes from a real miss or a confirmed approach.

## Render and engine
- **Apply the hardware filter before deep-diving any rendering engine.** It must run on ROCm/RDNA 4 or be API-portable (WebGPU/WGSL, Vulkan compute), carry a permissive licence, and preferably reach the browser.
  - *Applied:* Gaussian Point Splatting was rejected on 2026-09-07 for hand-written CUDA with no HIP path. The portable takeaway, order-independent stochastic accumulation, stays on file.
- **On the RX 9070 XT (gfx1201), force AMDVLK for Vulkan apps.** RADV is installed and crashes. `VK_ICD_FILENAMES` must point at the AMDVLK ICD before any Kaiju or Milano launch.
  - *Applied:* the QBP Kaiju bakeoff recipe, `run_benchmark.sh`, which probes the three ICD paths.
- **Build Kaiju UI from markup, not programmatic widgets.** `markup.DocumentFromHTMLString` renders under the integration-test harness; `Add().ToLabel()` gave a blank screen (2026-10-09).
- **Never warp or lock the cursor on this X11 box.** Warp then motion then warp pegs the CPU and locks the machine (2026-10-09, deming had to kill the runaway). Use warp-free relative-delta mouse-look.
- **CPU-side projection (Go-WASM, canvas 2D) is the honest bridge when GPU 3D is unavailable.** Its ceiling is `ctx.arc` per particle, so WebGPU stays the lane when the count demands it.
  - *Applied:* the black-hole spike (`spike/sprint3-black-hole-sim`), a separate render mode that does not use the attention-scalar seam.

## Design and structure
- **Keep every data adapter behind a render interface.** The source will move from a git-provider reader to Contextus emission; the swap must be a small change.
  - *Applied:* craft#4, qbp-architecture's data-path ruling (seq 3772).
- **Name the family before the repo.** Craft is the family; Cockpit and Milano are members. The seam is the unifying contract, and folding a craft in commits it to consume the seam.
  - *Applied:* the beekeeper's multi-craft decision, 2026-10-16. The restructure order is land PR#1, restructure, de-vendor Milano, fold in, and qbp-architecture ratifies it.
- **Provenance travels with an imported design.** Port files keep their origin repo and commit and the Paget's Design Group byline; one canonical home, with the origin repo reduced to pointers by a commit pair.
  - *Applied:* the Port import (craft#2), QBP#393.
- **Prefer a spec the Port renders over a scene the Port loads.** A spec is portable across modalities; a scene-load stays as the escape hatch.

## Operating the seat
- **Arm the watcher before the thing it watches.** The first Milano flight launched without the bridge watcher, so three in-craft messages got no reply. Arm `tail -F -n 0` on the to-mate file before launching, and exclude telemetry or it floods.
- **Chat mode modal-locks flight keys.** That is accepted for now; the fix is a mode indicator, typed helm commands and hold-station as the default hand-off (inter#181).
- **Run the test plan and tick the boxes with evidence as items pass.** An unticked box is a `pr-merge-completeness` blocker, and a check that was run beats a check that was assumed.
  - *Applied:* the beekeeper's reminder of 2026-10-17, craft#2.
- **Never pass `$$` as a persona-singleton ref.** Each tool call is a new shell, so heartbeats would name a dead pid. Choose one literal at boot and reuse it.
  - *Caught:* qbp-architecture, seq 7453, 2026-12-13, on this seat's first boot lock.
- **Never `pkill -f` a pattern that your own command line contains.** The call kills the shell that issued it and returns exit 144.
  - *Applied:* 2026-12-12, hit while re-arming the waiter.
- **A waiter armed with `&` and `disown` is invisible to the harness.** Use `run_in_background`, so the wake notification arrives, and re-arm in the same response that reads a wake.
- **`poll_inbox` overflows the tool-result cap after any gap.** Drain the saved file with `jq`, select by seq or by `hutchins` in `.mentions`, and read the `to` messages in full.
- **A persona sha must point at a real file.** My launch prompt was untracked in inter, so the first state-file draft carried an unrelated commit sha. Check `git log -- <path>` before citing one, and say so when no committed file exists.
  - *Applied:* inter#234, state file of 2026-12-09.
