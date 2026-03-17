# Test Template

## Test ID
ble_neutral-no-change_medium

## Test Name
neutral-no-change (medium)

## Objective
Cosmetic-only edit (comment change, whitespace)

## Target PR / Code Delta
Branch: `test/ble_neutral-no-change_medium_20260317_100136`
PR: #TBD

## Metrics Under Measurement

- [x] neutral


## Preconditions
- Clean build from test/ble_neutral-no-change_medium_20260317_100136
- Baseline from main branch

## Test Procedure
1. Clean build: `make -C examples/rtos/LP_EM_CC2340R5/ clean`
2. Build: `make -C examples/rtos/LP_EM_CC2340R5/`
3. Upload binaries to Loci via CI
4. Collect PR comment from loci-review[bot]

## Input / Workload Description
Workload: loci_test_neutral_no_change_medium
Operations:
  /* LociTesting: cosmetic change for neutral baseline */
  acc = acc;  /* no-op */

## Expected Results
Loci detects neutral-no-change in loci_test_neutral_no_change_medium

## Actual Results
<!-- Filled in after execution -->

## Pass / Fail Criteria
Loci comment correctly identifies the neutral-no-change scenario

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes / Observations
<!-- Anything unexpected -->