# BLE-001: Massive Response Time Degradation

## Test ID
BLE-001

## Test Name
Response Time Degradation — Heavy Per-Iteration Compute

## Objective
Validate that Loci correctly detects and quantifies a large response time increase in
`basic_ble.out` caused by adding a FreeRTOS task that runs compute-heavy workloads
continuously. Establishes the upper bound of measurable response time degradation on
the CC2340R5 platform.

## Target PR / Code Delta
Branch: `test/ble-response-time-degradation_2026-03-04_10-00`

New file: `basic_ble/app/perf_response.c`
- `perf_response_init()` — creates a FreeRTOS task before the BLE stack starts
- `perf_response_task()` — runs three heavy workloads in a tight while(1) loop:
  1. `rsp_matrix_multiply()` — 16×16 volatile matrix multiply (4,096 MAC ops)
  2. `rsp_bubble_sort()` — 256-element volatile bubble sort (up to 32,640 comparisons)
  3. `rsp_hash_flood()` — FNV-1a hash over 20,000 iterations
- All helpers: `__attribute__((noinline))`, all arrays: `volatile`

Modified: `basic_ble/app/app_main.c` — calls `perf_response_init()` in `appMain()`
Modified: `basic_ble/freertos/ticlang/makefile` — adds `perf_response.obj`

Other 7 binaries: unchanged.

## Metrics Under Measurement
- [x] Response Time (target: large increase vs baseline in `basic_ble.out`)
- [ ] Throughput (expected: small or no change)
- [x] Power Usage (expected: moderate increase from CPU staying active)
- [ ] Memory Footprint

## Preconditions
- Baseline `basic_ble.out` response time established from `main` HEAD
- All pre-built `.out` files removed from `CC2340R5/` so CI recompiles from source

## Test Procedure
1. Push branch to remote
2. Open PR against `main`
3. CI builds all LP_EM_CC2340R5 examples from source (pre-built binaries absent)
4. CI uploads 8 `.out` files to Loci
5. Loci posts PR comment with per-binary, per-function analysis

## Input / Workload Description
- 16×16 matrix multiply: 4,096 multiply-accumulate ops on volatile int32 arrays
- 256-element bubble sort: O(n²) worst-case on descending-sorted volatile array
- FNV-1a hash: 20,000 XOR+MUL pairs, result written to volatile sink
- No `vTaskDelay` — task runs at max rate, competing with BLE event task for CPU time
- ARM Cortex-M0+: no data cache, no FPU — all work is instruction-throughput-bound

## Expected Results
- `basic_ble.out` — `perf_response_task` appears as a new symbol with large response time
- `basic_ble.out` — response time of existing BLE functions may increase due to CPU contention
- Other 7 binaries — no change (unchanged source)
- Loci correctly identifies the 3 new LOCAL helper symbols and 1 new GLOBAL task function

## Pass / Fail Criteria
- PASS: Loci reports a significant response time increase in `basic_ble.out`
- PASS: Loci correctly identifies the new functions (`perf_response_task`, `rsp_matrix_multiply`, etc.)
- PASS: Other 7 binaries show no meaningful change
- FAIL: Loci fails to detect the workload or reports no change

## Actual Results
<!-- Filled in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected, follow-up items, environment anomalies -->
- ARM Cortex-M0+ has no data cache — pointer-chase techniques (TC397 PERF-007) would not cause
  cache misses here. Compute-bound workloads (matrix multiply, sort) are the primary mechanism.
- M0+ MUL instruction: 1 cycle for 32-bit multiply. 4,096 MACs ≈ ~16K cycles ≈ 0.33ms @ 48MHz.
- Bubble sort: ~32K comparisons ≈ ~160K cycles ≈ 3.3ms @ 48MHz.
- Hash flood: ~100K cycles ≈ 2ms @ 48MHz.
- Total estimated per-iteration overhead: ~6ms.
