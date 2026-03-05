# BLE-003: Massive Power Usage Increase

## Test ID
BLE-003

## Test Name
Power Increase — Continuous CPU Activity + Maximum Bit-Toggle Workload

## Objective
Validate that Loci correctly detects and quantifies a large power consumption increase in
`basic_ble.out` caused by adding a FreeRTOS task that keeps the CPU continuously active
with maximum CMOS switching activity. Establishes the upper bound of measurable power
increase on the CC2340R5 platform.

## Target PR / Code Delta
Branch: `test/ble-power-increase_2026-03-04_10-30`

New file: `basic_ble/app/perf_power.c`
- `perf_power_init()` — creates a FreeRTOS task before the BLE stack starts
- `perf_power_task()` — calls all three workloads in a tight while(1) loop:
  1. `pwr_bit_toggle()` — writes alternating 0xAAAAAAAA / 0x55555555 to a 256-element
     volatile array. On CMOS silicon, P = α × C × V² × f; alternating all-ones/all-zeros
     maximises α (every bit toggles every write cycle) → maximum capacitor switching current
  2. `pwr_mac_burn()` — 512 MUL+XOR pairs on a volatile accumulator with inverted feedback
     (XOR ~0u) to keep all bits active. MUL instructions have higher gate-switching
     activity than shift/add on M0+ silicon.
  3. `pwr_scatter_write()` — writes to a 512-element volatile array at 8 power-of-2 strides
     (1, 2, 4, 8, 16, 32, 64, 128). Wide address-bus toggling increases bus switching current.
- No `vTaskDelay` — task runs continuously, preventing the CC2340R5 from entering any
  low-power mode (WFI is only reached when ALL FreeRTOS tasks are blocked)
- BSS: 256×4 + 512×4 + 4 + 4 = 3,080 bytes volatile

Modified: `basic_ble/app/app_main.c` — calls `perf_power_init()` in `appMain()`
Modified: `basic_ble/freertos/ticlang/makefile` — adds `perf_power.obj`

Other 7 binaries: unchanged.

## Metrics Under Measurement
- [ ] Response Time (expected: small change from CPU contention)
- [ ] Throughput Time (expected: small change)
- [x] Power Usage (target: large increase vs baseline in `basic_ble.out`)
- [ ] Memory Footprint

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
- `pwr_bit_toggle`: 256-element volatile uint32 array; even/odd phase writes 0xAAAAAAAA
  to even indices and 0x55555555 to odd indices (or vice versa); phase alternates each
  iteration → every bit in all 256 words toggles on every other iteration
- `pwr_mac_burn`: 512 MUL(accumulator, unique_constant) + XOR_NOT pairs; result stored
  volatile → no elimination; unique constant per iteration prevents folding
- `pwr_scatter_write`: 8 passes over 512-element array at doubling strides; writes
  XOR-mixed constants derived from iteration index and `s_pwr_phase`; each write touches
  a different row of the SRAM address space
- No `vTaskDelay` — task competes for CPU every quantum

## Expected Results
- `basic_ble.out` — `pwr_bit_toggle`, `pwr_mac_burn`, `pwr_scatter_write`,
  `perf_power_task` appear as new LOCAL symbols
- `basic_ble.out` — power consumption (power_nj) shows large increase
- `basic_ble.out` — response and throughput time: small-to-moderate increase from
  CPU contention, not the primary metric
- Other 7 binaries — no change (unchanged source)

## Pass / Fail Criteria
- PASS: Loci reports a significant power increase in `basic_ble.out`
- PASS: Loci correctly identifies the new functions as the source of increased power
- PASS: Other 7 binaries show no meaningful change
- FAIL: Loci fails to detect the power increase or reports no change

## Actual Results
<!-- Filled in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected, follow-up items, environment anomalies -->
- CC2340R5 (ARM Cortex-M0+) enters low-power STANDBY when FreeRTOS idle hook calls WFI.
  A continuously running task at priority 1 prevents WFI entirely.
- Alternating 0xAAAAAAAA / 0x55555555 pattern is the worst-case CMOS toggle: every node
  in the SRAM cell array switches on every write cycle.
- 512 scatter-write accesses touch ~2KB of SRAM at varying address strides, which
  maximises switching activity on the SRAM row address decoder circuits.
- Loci's power model likely integrates switching activity from the ELF binary +
  execution trace, so the bit-toggle pattern should be detectable as a high-energy region.
- Total additional volatile BSS: ~3KB — well within CC2340R5 SRAM budget (20KB).
