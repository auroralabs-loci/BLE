# Plugin Validation Test Spec

## Test ID
BLE-PV-003

## Category
timing

## Description
Timing info returned for known BLE functions

## Platforms

- ubuntu-lts

- macos-arm


## Validation Type
semi-automated


## Target Functions

- `BLEAppUtil_Task`

- `ClockP_walkQueueDynamic`






## Plugin Command
`/loci-plugin/timing`


## Pass Criteria

- [ ] Timing data returned for BLEAppUtil_Task

- [ ] Timing data returned for ClockP_walkQueueDynamic

- [ ] Cycle counts are non-zero integers


## Execution Steps


1. Open project with LOCI plugin active
2. Run `/loci-plugin/timing` for each target function:

   - `BLEAppUtil_Task`

   - `ClockP_walkQueueDynamic`

3. Verify timing data (cycle counts) is returned
4. Verify cycle counts are non-zero integers


## Results
<!-- Fill in after execution -->

## Verdict
<!-- PASS | FAIL | INCONCLUSIVE -->

## Notes
<!-- Observations, issues encountered -->