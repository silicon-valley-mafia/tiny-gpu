# tiny-gpu -> sky130 (Deepesh J + Aashish, Dec 2026)

This is a **fork of [adam-maj/tiny-gpu](https://github.com/adam-maj/tiny-gpu)**. All of the GPU RTL in `src/`, the
tests in `test/` and the architecture docs are Adam Majmudar's work. What this fork adds is the build
and physical-design side, plus our own extensions (each one marked in the log below).

## Licence caveat

The upstream repository has **no LICENSE file** (checked 2026-12-20). Forking on GitHub is allowed by
GitHub's terms, and the upstream README invites contributions, but there is no explicit licence for
redistribution. Before any tape-out or any use outside this fork, **ask the author for permission or a
licence**.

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
| 2026-12-20 | Added OpenLane 1 sky130A flow (`openlane.yml`, 50 ns clock, 35 % core util) | first run in progress |
