# BLE-006: Code Size Reduction

## Test ID
BLE-006

## Test Name
Code Size Reduction — Compact Table-Driven Module Initialization

## Objective
Validate that Loci correctly detects a code size reduction (smaller .text section) in
`basic_ble.out` caused by replacing verbose sequential if/else initialization blocks
with a compact function pointer table and loop dispatch. Tests Loci's ability to detect
structural code improvements.

## Target PR / Code Delta
Branch: `test/BLE-006`

New file: `basic_ble/app/opt_init.c`
- `opt_init_modules()` — iterates a const function pointer table, calling each
  module's `_start()` function in a single loop
- Table is conditionally compiled with the same `HOST_CONFIG` guards as the original
- On Cortex-M0+ (Thumb-1), each original if/status block compiles to ~8 bytes
  (BL + CMP + BNE). The table-driven loop replaces N×8 bytes with ~16 bytes of
  loop code + N×4 bytes of function pointers in .rodata

Modified: `basic_ble/app/app_main.c`
- `App_StackInitDoneHandler` refactored: removed 5 verbose if/status blocks,
  replaced with single `opt_init_modules()` call
- Removed unused `bStatus_t status` variable
- Kept Menu_start() and address printing (not part of module init pattern)

Modified: `basic_ble/freertos/ticlang/makefile` — adds `opt_init.obj`

Other 7 binaries: unchanged.

## Metrics Under Measurement
- [x] Response Time (target: slight improvement from faster init path)
- [ ] Throughput Time
- [ ] Power Usage
- [x] Memory Footprint (target: smaller .text section)

## Preconditions
- Baseline `basic_ble.out` code size established from `main` HEAD
- All pre-built `.out` files absent from `CC2340R5/` (CI compiles from source)

## Test Procedure
1. Push branch to remote
2. Open PR against `main`
3. CI builds all LP_EM_CC2340R5 examples from source
4. CI uploads 8 `.out` files to Loci
5. Loci posts PR comment with per-binary, per-function analysis

## Input / Workload Description
- `opt_init_modules()` contains a single for-loop iterating over a const array
  of function pointers (`module_start_fn s_module_start_table[]`)
- For PERIPHERAL_CFG: table has 6 entries (Peripheral_start, Connection_start,
  Pairing_start, Data_start, DevInfo_start, SimpleGatt_start)
- Each entry is called via indirect function call (BLX in Thumb-1)
- Return values are intentionally discarded — the original code's error handling
  was empty (`// TODO: Call Error Handler`)

## Expected Results
- `basic_ble.out` — .text section size decreases (fewer branch instructions)
- `basic_ble.out` — `opt_init_modules` appears as new LOCAL symbol
- `basic_ble.out` — `App_StackInitDoneHandler` function size decreases
- `basic_ble.out` — response time may show slight improvement (fewer branches)
- Other 7 binaries — no change (unchanged source)

## Pass / Fail Criteria
- PASS: Loci reports code size decrease or structural improvement in `basic_ble.out`
- PASS: Loci correctly identifies `opt_init_modules` as the optimized init path
- PASS: Other 7 binaries show no meaningful change
- FAIL: Loci fails to detect any improvement

## Actual Results
<!-- Filled in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected, follow-up items, environment anomalies -->
- The original error handling was empty (all blocks had `// TODO: Call Error Handler`
  comments with no actual code). Removing the dead branches has zero behavioral impact.
- Table-driven dispatch trades .text (code) for .rodata (const data). Net savings
  depend on how many modules are compiled in. For PERIPHERAL_CFG (6 modules):
  savings ≈ 6×8 - 16 - 6×4 = 8 bytes of .text + moves 24 bytes to .rodata.
- The refactoring also improves maintainability — adding a new module requires
  only one table entry instead of a new if/status block.
