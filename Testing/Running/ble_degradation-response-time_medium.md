# Test Template

## Test ID
ble_degradation-response-time_medium

## Test Name
degradation-response-time (medium)

## Objective
CPU-bound loop that increases response time

## Target PR / Code Delta
Branch: `test/ble_degradation-response-time_medium_20260317_095934`
PR: #TBD

## Metrics Under Measurement

- [x] degradation


## Preconditions
- Clean build from test/ble_degradation-response-time_medium_20260317_095934
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_degradation_response_time_medium
Operations:
  for (volatile int i = 0; i < 1000; i++) { acc += i * i; }

## Expected Results
Loci detects degradation-response-time in loci_test_degradation_response_time_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the degradation-response-time scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->