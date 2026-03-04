# BLE-002: Massive Throughput Time Degradation

## Test ID
BLE-002

## Test Name
Throughput Time Degradation — 32-Function Call-Chain Workload

## Objective
Validate that Loci correctly detects and quantifies a large throughput time increase in
`basic_ble.out` caused by adding a FreeRTOS task that runs 32 `__attribute__((noinline))`
worker functions per iteration in a tight while(1) loop. Establishes the upper bound of
measurable throughput time degradation on the CC2340R5 platform.

## Target PR / Code Delta
Branch: `test/ble-throughput-degradation_2026-03-04_10-15`

New file: `basic_ble/app/perf_throughput.c`
- `perf_throughput_init()` — creates a FreeRTOS task before the BLE stack starts
- `perf_throughput_task()` — calls `tput_dispatch()` in a tight while(1) loop
- `tput_dispatch()` — calls all 32 worker functions in sequence, then folds accumulators
- `tput_w00()` .. `tput_w31()` — 32 noinline static workers; each reads a volatile slot,
  applies a unique multiply-XOR mix, reads a cross-slot volatile, and writes back

On ARM Cortex-M0+, each noinline function call requires PUSH {lr} + BL + POP {pc}
(~6 cycles overhead). 32 calls per dispatch × repeated tight iteration = significant
throughput time increase from pure call overhead plus volatile load/store serialization.

Modified: `basic_ble/app/app_main.c` — calls `perf_throughput_init()` in `appMain()`
Modified: `basic_ble/freertos/ticlang/makefile` — adds `perf_throughput.obj`

Other 7 binaries: unchanged.

## Metrics Under Measurement
- [ ] Response Time (expected: small or no change)
- [x] Throughput Time (target: large increase vs baseline in `basic_ble.out`)
- [x] Power Usage (expected: moderate increase from CPU staying active)
- [ ] Memory Footprint

## Preconditions
- Baseline `basic_ble.out` throughput time established from `main` HEAD
- All pre-built `.out` files absent from `CC2340R5/` (CI compiles from source)

## Test Procedure
1. Push branch to remote
2. Open PR against `main`
3. CI builds all LP_EM_CC2340R5 examples from source
4. CI uploads 8 `.out` files to Loci
5. Loci posts PR comment with per-binary, per-function analysis

## Input / Workload Description
- 32 noinline worker functions (`tput_w00`..`tput_w31`), each:
  - Reads `s_tp[N]` (volatile uint32)
  - Applies a unique constant multiply-XOR transform
  - Reads a second cross-slot `s_tp[(N+B) & 31]` (volatile, forces extra load)
  - Writes result back to `s_tp[N]`
- Dispatcher folds all 32 slots via XOR into `s_tp_sink` (prevents dead-code elimination)
- No `vTaskDelay` — task runs at max rate
- ARM Cortex-M0+: every function call flushes the 2-stage pipeline; 32 BL/POP pairs per
  dispatch plus 64 volatile loads + 32 volatile stores per dispatch

## Expected Results
- `basic_ble.out` — `tput_w00`..`tput_w31` appear as 32 new LOCAL symbols
- `basic_ble.out` — `tput_dispatch`, `perf_throughput_task` appear as new symbols
- `basic_ble.out` — throughput time shows large increase
- Other 7 binaries — no change (unchanged source)
- Loci correctly distinguishes throughput time degradation from response time

## Pass / Fail Criteria
- PASS: Loci reports a significant throughput time increase in `basic_ble.out`
- PASS: Loci correctly identifies the 32 new worker symbols and dispatcher
- PASS: Other 7 binaries show no meaningful change
- FAIL: Loci fails to detect the workload or reports no throughput change

## Actual Results
<!-- Filled in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected, follow-up items, environment anomalies -->
- M0+ has a 2-stage pipeline with no branch predictor — every BL instruction
  costs extra cycles relative to a deeper pipeline.
- 32 volatile loads per dispatch (cross-slot reads) prevent any compiler batching
  of loads across function boundaries.
- Each worker's unique multiply constant ensures the compiler cannot fold workers together
  even if it were to violate noinline (which it cannot with __attribute__((noinline))).
- s_tp array: 32 × 4 = 128 bytes BSS — negligible memory overhead.
