# Test Template

## Test ID
ble_improvement-power-reduction_medium

## Test Name
improvement-power-reduction (medium)

## Objective
Replace busy-wait with early-exit pattern

## Target PR / Code Delta
Branch: `test/ble_improvement-power-reduction_medium_20260317_100038`
PR: #TBD

## Metrics Under Measurement

- [x] improvement


## Preconditions
- Clean build from test/ble_improvement-power-reduction_medium_20260317_100038
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_improvement_power_reduction_medium
Operations:
  if (acc > 0) { acc = acc >> 1; }

## Expected Results
Loci detects improvement-power-reduction in loci_test_improvement_power_reduction_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the improvement-power-reduction scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->