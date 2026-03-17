# Test Template

## Test ID
ble_degradation-throughput_medium

## Test Name
degradation-throughput (medium)

## Objective
Memory-heavy loop that reduces throughput

## Target PR / Code Delta
Branch: `test/ble_degradation-throughput_medium_20260317_095957`
PR: #TBD

## Metrics Under Measurement

- [x] degradation


## Preconditions
- Clean build from test/ble_degradation-throughput_medium_20260317_095957
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_degradation_throughput_medium
Operations:
  volatile uint32_t buf[128];
  for (volatile int i = 0; i < 128; i++) { buf[i] = i ^ 0xDEADBEEF; }
  for (volatile int i = 0; i < 128; i++) { acc += buf[i]; }

## Expected Results
Loci detects degradation-throughput in loci_test_degradation_throughput_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the degradation-throughput scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->