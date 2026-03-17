# Test Template

## Test ID
ble_degradation-power_medium

## Test Name
degradation-power (medium)

## Objective
Tight spin loop that increases power consumption

## Target PR / Code Delta
Branch: `test/ble_degradation-power_medium_20260317_100017`
PR: #TBD

## Metrics Under Measurement

- [x] degradation


## Preconditions
- Clean build from test/ble_degradation-power_medium_20260317_100017
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_degradation_power_medium
Operations:
  for (volatile int i = 0; i < 500; i++) {
      for (volatile int j = 0; j < 10; j++) { acc += i ^ j; }
  }

## Expected Results
Loci detects degradation-power in loci_test_degradation_power_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the degradation-power scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->