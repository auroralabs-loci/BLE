# Test Template

## Test ID
ble_improvement-memory-reduction_medium

## Test Name
improvement-memory-reduction (medium)

## Objective
Use stack instead of heap-style allocation

## Target PR / Code Delta
Branch: `test/ble_improvement-memory-reduction_medium_20260317_100052`
PR: #TBD

## Metrics Under Measurement

- [x] improvement


## Preconditions
- Clean build from test/ble_improvement-memory-reduction_medium_20260317_100052
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_improvement_memory_reduction_medium
Operations:
  uint32_t tmp = acc;
  acc = tmp + 1;

## Expected Results
Loci detects improvement-memory-reduction in loci_test_improvement_memory_reduction_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the improvement-memory-reduction scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->