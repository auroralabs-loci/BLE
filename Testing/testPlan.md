# Test Plan — Performance Processing for Code Deltas (BLE CC2340R5)

## Scope
Stress testing the performance-processing model against various PR scenarios on the BLE repo.
Target: TI CC2340R5 (SimpleLink Low-Power F3, ARM Cortex-M33, TI Clang).
Key metrics: response times, throughput, power usage, and related performance indicators.
All tests executed via GitHub Actions. Test files in `Testing/Running/` drive CI execution and validation.

---

## Environments
| Environment | Description | Status |
|-------------|-------------|--------|
| Remote (GitHub Actions) | CI pipeline — builds, uploads to Loci, receives analysis | Active |
| Target Hardware | LP_EM_CC2340R5 (CC2340R5 LaunchPad) | Pending confirmation |

---

## Binaries Under Test
| Binary | Description |
|--------|-------------|
| `basic_ble.out` | Basic BLE example — primary test target |
| `data_stream.out` | BLE data streaming example |
| `basic_ble_ptm.out` | Production Test Mode example |
| `basic_persistent.out` | BLE with persistent storage |
| `basic_ble_profiles.out` | BLE profiles example |
| `basic_ble_oad_onchip.out` | OAD on-chip update |
| `basic_ble_oad_offchip.out` | OAD off-chip update |
| `basic_ble_oad_dual_image.out` | OAD dual image |

---

## Test Matrix

| Test ID | Scenario | Scale | Key Metrics | Priority | Status |
|---------|----------|-------|-------------|----------|--------|
| — | TBD | — | — | — | — |

---

## Execution Order (Recommended)

1. **Baseline** — Establish reference measurements on `main` HEAD. Populate `report_config.json`.
2. **Small delta tests** — Single-function additions/removals. Validates pipeline sensitivity.
3. **Large delta tests** — Multi-function changes. Validates scaling behavior.
4. **Degradation tests** — Intentional heavy workloads. Tests >100% response time detection.
5. **Improvement tests** — Optimizations. Tests improvement detection and power reduction.

---

## Open Questions
- Exact pass/fail thresholds for each metric (need baseline first)
- Which binary is the primary analysis target (`basic_ble.out`?)
- Number of repetitions (N) per test
- Baseline commit to pin as reference
- BLE-specific bottleneck mechanisms (RF stack latency, RTOS scheduling, DMA, etc.)

---

## Schedule
| Phase | Description | Target Date | Owner |
|-------|-------------|-------------|-------|
| Setup | Infrastructure in place | 2026-03-04 | — |
| Baseline | Establish Loci baseline values | TBD | — |
| Planning | Define scenarios and thresholds | TBD | — |
| Execution | Run tests on remote | TBD | — |
| Analysis | Collect and review results | TBD | — |
