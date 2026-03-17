# Test State Tracker

> This file tracks the current state of all testing activity.
> Updated by Claude based on user instructions.

---

## Current Phase
**Setup** — Testing infrastructure initialised. Awaiting baseline measurement and scenario definition.

## Active Tests
_None yet — awaiting scenario definition._

## Test Status Overview

| Test ID | Name | State | Last Updated | Notes |
|---------|------|-------|--------------|-------|
| — | — | — | — | — |

## Recent Activity Log
<!-- Most recent entries at the top -->
- **2026-03-04** — Created testing infrastructure (Directives, Test_template, testPlan, State, Established/, Running/, generate_report.py, report_config.json).

## Blockers
- Baselines not yet established — run Loci on `main` HEAD to populate `report_config.json` baseline values.

## Next Steps
- Establish Loci baselines for all 8 CC2340R5 binaries on `main`
- Populate `report_config.json` with real baseline numbers
- Collaborate on specific PR scenarios to test
- Define pass/fail thresholds for each metric
- Create first test case from template into `Testing/Established/`
