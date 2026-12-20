# tiny-gpu -> sky130 (Deepesh J + Aashish, Dec 2026)

This is a **fork of [adam-maj/tiny-gpu](https://github.com/adam-maj/tiny-gpu)**. All of the GPU RTL in `src/`, the
tests in `test/` and the architecture docs are Adam Majmudar's work. What this fork adds is the build
and physical-design side, plus our own extensions (each one marked in the log below).

## Licence caveat

The upstream repository has **no LICENSE file** (checked 2026-12-20). This fork is a public **learning
exercise**: the upstream work is credited above and kept intact, and our additions are listed in the
build log. No commercial use is planned.

## Scope (decided 2026-12-20)

- **This sprint (target 2026-12-29):** tiny-gpu (2 cores x 4 threads) -> sky130A GDS with OpenLane 1,
  clean simulations, real area and timing numbers. One small extension of our own if time allows.
- **Not in scope:** 4K / video streaming. Streaming needs a fixed-function video decoder, not GPU
  shader cores. See the feasibility note in the project notes.
- **Later (final-year):** pick one track, either tiny-gpu++ (compute + display) or a video-decoder datapath.

## How to run

| what | where | how |
|---|---|---|
| Simulation (matadd, matmul) | `.github/workflows/sim.yml` | runs on every push; locally `make test_matadd` / `make test_matmul` (iverilog, cocotb 1.9.2, sv2v 0.0.12) |
| Hardening to GDS | `.github/workflows/openlane.yml` + `openlane/gpu/config.json` | Actions -> openlane -> Run workflow. OpenLane 1 @ `ff5509f6` (v1.0.2), sky130A. GDS + reports come back as the `openlane-gpu` artifact; the job summary shows the key metrics |

## Who owns what (learning split)

- **Deepesh:** control path - `core.sv`, `scheduler.sv`, `fetcher.sv`, `decoder.sv`, `controller.sv`, `dcr.sv`
- **Aashish:** data path - `gpu.sv`, `dispatch.sv`, `alu.sv`, `registers.sv`, `pc.sv`, `lsu.sv`

Each of us explains our files to the other before we change them.

## Build log

| date | what | result |
|---|---|---|
| 2026-12-20 | Forked; added sim CI (`sim.yml`) | matadd PASS, matmul PASS (run 50593265360) |
| 2026-12-20 | Added OpenLane 1 sky130A flow (`openlane.yml`, 50 ns clock, 35 % core util) | run 50593500156 (15 min flow): **flow completed**, 13,515 cells, die 0.452 mm^2, router DRC 0, Magic DRC 0, LVS 0, no setup/hold violations at typical corner, **34 pin antenna violations**, max-fanout warnings |
| 2026-12-20 | Iteration 2: heuristic diode insertion (threshold 90 %), worst-slack report for fmax, KLayout `sky130A_mr.drc` signoff DRC | run 50595901207: antenna **34 -> 1** (net1 -> `_13788_/A1`, met1, ratio 1.28), **KLayout DRC 0**, Magic DRC 0, LVS clean (15,762 nets). Worst setup slack at 50 ns: 34.11 ns (signoff STA), **27.49 ns worst RC corner** -> critical path ~22.5 ns, so roughly **44 MHz** is the limit at that corner. Hold slack 0.08-0.29 ns (positive but thin). Reports: branch `ci-results`, `runs/50595901207/` |
| 2026-12-20 | Iteration 3: clock 25 ns (40 MHz), heuristic diode threshold 70 %, `GRT_ANT_MARGIN` 15 | run 50598315384: **timing met at 40 MHz** - worst setup slack 4.03 ns (worst RC corner), 14.12 ns typical; hold 0.08-0.29 ns. KLayout DRC 0, Magic DRC 0, LVS clean. Antenna **2** (net4 ratio 3.44, a scheduler `core_state` net ratio 1.60) - the lower threshold did not help |
| 2026-12-20 | Iteration 4: threshold back to 90 %, `GRT_MAX_DIODE_INS_ITERS` 5, layout PNG | run 50601098255: timing still met at 40 MHz (setup slack 4.04 ns worst RC corner, 14.15 typical; hold 0.09), KLayout DRC 0, Magic DRC 0, LVS clean (15,771 nets) - but antenna got **worse: 9** (all met1, ratios 1.01-1.29). Lesson: diode-iteration count is not the lever; the violations move around with routing. Layout PNG renders but metals hide everything - needs a layer filter. |
| 2026-12-20 | Assembler (`test/helpers/asm.py`) + first own kernel: alpha blend `C[i] = (3*A[i] + B[i]) / 4`, 16 threads | assembler reproduces upstream matadd/matmul machine code bit-exact (`test/check_asm.py`); blend sim **PASS** in CI (run 50601302352) |
| 2026-12-20 | Iteration 5: signal routing starts at met2 (`RT_MIN_LAYER`), threshold 70 %, `GRT_ANT_MARGIN` 20 - attack long met1 runs directly | run 50603291905: **flow failed at step 15** - `GRT-0119 Routing congestion too high`. Taking met1 away removes a whole routing layer; the global router could not fit 13.5 k cells' nets into met2-met5. Also found: the job showed green because `make test \| tee` hides the exit code - fixed with a final check step. |
| 2026-12-20 | Iteration 6: iter-3 knobs (threshold 70, margin 15) + `DIODE_ON_PORTS` both | run 50605263830: **identical to iteration 3** - same 2 antenna nets, same ratios (net4 `_13905_/A0` 3.44, `core_state[6]` `_11472_/A` 1.60), setup slack 4.03 ns worst RC, hold 0.09, DRC 0 / LVS clean, 23m18s. Lessons: the flow is deterministic, and port diodes do nothing for nets whose long met1 run is inside the core. |
| 2026-12-20 | Iteration 7: `PL_RESIZER_MAX_WIRE_LENGTH` 300 um - the resizer cuts long wires with buffers, so each gate input sees less metal while that metal is being etched | run 50609295186: **worst antenna ratio 3.44 -> 1.11** (2 left: `_21877_/A` 1.11, `_20212_/B` 1.08, met1); timing better: setup slack 4.11 ns worst RC, hold 0.09; KLayout DRC 0, Magic 0, LVS clean; runtime 17m56s (faster). Per-layer PNGs came out identical - layer filter also hid the .lyp group nodes. |
| 2026-12-20 | Iteration 8: wire cap 200 um; fix layer filter (only leaf layers toggled) | run 50612301842: **worse** - 4 antenna (worst 1.59, met1), setup slack 4.08 ns worst RC, DRC 0 / LVS clean, 22m57s. Tighter cap adds buffers and congestion; 300 um is the sweet spot. Pictures still identical (view-layer toggling does not work in batch mode). |
| 2026-12-20 | **Baseline frozen = iteration 7 knobs** (cap 300 um). Added a DRC negative control (seeded met1 width/spacing errors must be flagged by the same deck) and per-layer pictures made by deleting layers from a GDS copy | run 50620704457: **reproduced iteration 7 exactly** (antenna report byte-identical: 2 met1 nets, ratios 1.11 / 1.08); setup slack 4.11 ns worst RC corner, hold 0.09 ns; KLayout DRC 0, Magic DRC 0, LVS 0 errors; negative control flagged **2/2** seeded errors -> the DRC 0 is real. Per-layer pictures now differ (met3 = horizontal signals, met4 = vertical signals + power straps, met5 = horizontal power straps). |

| 2026-12-20 | Sweep 1 (parallel, via `workflow_dispatch` input `overrides`): wire cap 250 / 350, `GRT_ANT_MARGIN` 30, `HEURISTIC_ANTENNA_THRESHOLD` 50, each on top of the baseline. Runs 50624828680, 50624829337, 50624829350, 50624829546; each result folder has `overrides.json` naming its knob | **No knob beat the baseline's 2.** Antenna count: cap 250 -> 3, cap 350 -> 4, margin 30 -> 3, threshold 50 -> 7. All variants still DRC 0 / LVS clean. A no-override re-run (50624767775) reproduced the baseline antenna report byte-for-byte, so the override plumbing is a true no-op when empty. Conclusion: OpenLane 1's global knobs are exhausted; the last 2 nets need a targeted fix (hand-placed diode ECO, or a flow with antenna repair after detailed routing). |

## Current baseline (2026-12-20, run 50620704457)

| check | result | evidence |
|---|---|---|
| RTL sims (matadd, matmul, blend) | PASS, each job fails on `FAIL=[1-9]` or missing `PASS=1` | `sim` workflow |
| Assembler vs upstream kernels | matadd 13 words, matmul 28 words, MATCH | `test/check_asm.py` |
| Timing @ 40 MHz (25 ns) | met, worst setup slack 4.11 ns (rcx_max), hold 0.09 ns | `ci-results/runs/50620704457/reports/signoff/` |
| KLayout `sky130A_mr.drc` | 0, deck proven live by negative control (2/2) | `kdrc.md` |
| Magic DRC / LVS | 0 / clean | `manufacturability.rpt`, `42-gpu.lvs.rpt` |
| Antenna | **2 open** (met1, 1.11x and 1.08x the limit) | `44-antenna_violators.rpt` |
| Size | 13,515 cells, die 0.452 mm^2 | `summary.md` |

Open item: the 2 antenna nets. Options not yet tried: manual diode on those two pins, or `GRT_ANTENNA_ITERS`-style detailed-route repair in OpenLane 2. Not a blocker for a learning build; would be for a real shuttle.
