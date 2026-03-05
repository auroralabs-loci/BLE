# BLE-004: Power Usage Reduction

## Test ID
BLE-004

## Test Name
Power Reduction — BLE Connection Interval Optimization + Heap Right-Sizing

## Objective
Validate that Loci correctly detects and quantifies a power consumption decrease in
`basic_ble.out` caused by increasing BLE connection intervals (fewer radio wake-ups)
and reducing the FreeRTOS heap allocation (less powered SRAM). This is the inverse of
BLE-003 — it tests Loci's ability to detect power *improvements*.

## Target PR / Code Delta
Branch: `test/BLE-004`

Modified: `basic_ble/freertos/basic_ble.syscfg`
- `FreeRTOS.heapSize` reduced from 0x44B0 (17,584 B) to 0x3800 (14,336 B)
  — saves 3,248 bytes of BSS (less SRAM leakage current)
- `minConnInterval` increased from 100 ms to 800 ms
- `maxConnInterval` increased from 130 ms to 1000 ms
  — 6-8× fewer radio wake-ups per second; radio-on time dominates CC2340R5
  power at ~6 mA active vs ~1 µA standby

New file: `basic_ble/app/opt_power.c`
- `opt_power_init()` — marks power configuration as active (volatile flag ensures
  the function is preserved as a distinct ELF symbol for Loci)

Modified: `basic_ble/app/app_main.c` — calls `opt_power_init()` in `appMain()`
Modified: `basic_ble/freertos/ticlang/makefile` — adds `opt_power.obj`

Other 7 binaries: unchanged.

## Metrics Under Measurement
- [ ] Response Time
- [ ] Throughput Time
- [x] Power Usage (target: decrease vs baseline in `basic_ble.out`)
- [x] Memory Footprint (target: decrease from heap reduction)

## Preconditions
- Baseline `basic_ble.out` power established from `main` HEAD
- All pre-built `.out` files absent from `CC2340R5/` (CI compiles from source)

## Test Procedure
1. Push branch to remote
2. Open PR against `main`
3. CI builds all LP_EM_CC2340R5 examples from source
4. CI uploads 8 `.out` files to Loci
5. Loci posts PR comment with per-binary, per-function analysis

## Input / Workload Description
- BLE connection interval parameters in scan response advertising data changed
  from 100/130 ms to 800/1000 ms via SysConfig (.syscfg)
- FreeRTOS heap reduced by 3,248 bytes via SysConfig (.syscfg)
- `opt_power_init()` called once at startup — minimal runtime overhead
- All changes are compile-time configuration; no continuous CPU workload added

## Expected Results
- `basic_ble.out` — power consumption (power_nj) shows decrease from reduced
  radio activity and smaller SRAM footprint
- `basic_ble.out` — memory footprint shows decrease (~3 KB less BSS)
- `basic_ble.out` — `opt_power_init` appears as new LOCAL symbol
- Other 7 binaries — no change (unchanged source)

## Pass / Fail Criteria
- PASS: Loci reports a power decrease in `basic_ble.out`
- PASS: Loci reports a memory footprint decrease in `basic_ble.out`
- PASS: Other 7 binaries show no meaningful change
- FAIL: Loci fails to detect the power/memory improvement or reports increase

## Actual Results
<!-- Filled in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected, follow-up items, environment anomalies -->
- CC2340R5 radio draws ~6 mA active, ~1 µA standby. Reducing wake-up frequency
  from ~8 Hz (130 ms interval) to ~1 Hz (1000 ms interval) reduces average radio
  power by approximately 7×.
- SRAM leakage is ~0.1 µA per KB on 40nm CMOS. Saving 3 KB reduces leakage by
  ~0.3 µA — small but measurable in Loci's model.
- Connection interval changes don't affect BLE functionality — the central
  device still connects, just polls less frequently.
