# Test Template

## Test ID
ble_improvement-code-size-reduction_medium

## Test Name
improvement-code-size-reduction (medium)

## Objective
Inline-friendly small function body

## Target PR / Code Delta
Branch: `test/ble_improvement-code-size-reduction_medium_20260317_100114`
PR: #TBD

## Metrics Under Measurement

- [x] improvement


## Preconditions
- Clean build from test/ble_improvement-code-size-reduction_medium_20260317_100114
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_improvement_code_size_reduction_medium
Operations:
  acc = acc + 1;

## Expected Results
Loci detects improvement-code-size-reduction in loci_test_improvement_code_size_reduction_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the improvement-code-size-reduction scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->