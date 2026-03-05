# BLE-005: Memory Footprint Reduction

## Test ID
BLE-005

## Test Name
Memory Footprint Reduction — FreeRTOS Heap + Stack Right-Sizing

## Objective
Validate that Loci correctly detects and quantifies a memory footprint decrease in
`basic_ble.out` caused by reducing oversized FreeRTOS allocations. The default TI
example uses generous heap and stack sizes for compatibility with complex applications;
this test right-sizes them for the basic_ble peripheral use case.

## Target PR / Code Delta
Branch: `test/BLE-005`

Modified: `basic_ble/freertos/basic_ble.syscfg`
- `FreeRTOS.heapSize` reduced from 0x44B0 (17,584 B) to 0x3000 (12,288 B) — saves 5,296 B
- `FreeRTOS.timerStackSize` reduced from 0x190 (400 B) to 0x140 (320 B) — saves 80 B
- `FreeRTOS.idleStackSize` reduced from 0x130 (304 B) to 0x100 (256 B) — saves 48 B

Modified: `basic_ble/app/app_main.c`
- `appMainParams.taskStackSize` reduced from 1024 to 768 words — saves 256 words (1,024 B)
- Calls `opt_memory_init()` in `appMain()`

New file: `basic_ble/app/opt_memory.c`
- `opt_memory_init()` — marks memory configuration as active (volatile flag ensures
  the function is preserved as a distinct ELF symbol for Loci)

Modified: `basic_ble/freertos/ticlang/makefile` — adds `opt_memory.obj`

Other 7 binaries: unchanged.

Total BSS savings: ~6,448 bytes.

## Metrics Under Measurement
- [ ] Response Time
- [ ] Throughput Time
- [ ] Power Usage
- [x] Memory Footprint (target: significant decrease vs baseline in `basic_ble.out`)

## Preconditions
- Baseline `basic_ble.out` memory footprint established from `main` HEAD
- All pre-built `.out` files absent from `CC2340R5/` (CI compiles from source)

## Test Procedure
1. Push branch to remote
2. Open PR against `main`
3. CI builds all LP_EM_CC2340R5 examples from source
4. CI uploads 8 `.out` files to Loci
5. Loci posts PR comment with per-binary, per-function analysis

## Input / Workload Description
- FreeRTOS heap reduced by 5,296 bytes via SysConfig (.syscfg)
- FreeRTOS timer stack reduced by 80 bytes via SysConfig (.syscfg)
- FreeRTOS idle stack reduced by 48 bytes via SysConfig (.syscfg)
- BLE app task stack reduced by 1,024 bytes (256 words × 4 B/word) in app_main.c
- `opt_memory_init()` called once at startup — single volatile write
- All changes are compile-time configuration; no runtime behavior change

## Expected Results
- `basic_ble.out` — memory footprint (BSS section) shows significant decrease (~6.4 KB)
- `basic_ble.out` — `opt_memory_init` appears as new LOCAL symbol
- `basic_ble.out` — power may show slight decrease from less SRAM leakage
- Other 7 binaries — no change (unchanged source)

## Pass / Fail Criteria
- PASS: Loci reports a memory footprint decrease in `basic_ble.out`
- PASS: Other 7 binaries show no meaningful change
- FAIL: Loci fails to detect the memory improvement or reports increase

## Actual Results
<!-- Filled in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected, follow-up items, environment anomalies -->
- CC2340R5 has 36 KB total SRAM. The default basic_ble uses ~17.5 KB heap alone.
  Reducing to 12 KB leaves ample margin for the peripheral-only role.
- Stack sizes were verified against TI's stack usage analysis for basic_ble:
  idle task uses ~40 words peak, timer task uses ~60 words peak, BLE task uses ~500 words peak.
- The reduced allocations directly shrink the BSS section of the ELF binary, which
  Loci should detect as a memory footprint improvement.
