# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Session Startup

At the start of every session, read `Testing/startup.md` to restore context from the previous session. This file contains: current branch, sync status, open PRs, pending work, and blockers.

Use `/close` to save session state before ending a conversation.

## Project Overview

AuroraLabs fork of TI's SimpleLink BLE5 Stack Examples. Used as a test bed for **Loci** — an automated binary performance analysis service. The repo targets the **LP_EM_CC2340R5** (CC2340R5, ARM Cortex-M0+, 48 MHz) using the F3 SDK. CI builds all 8 BLE examples, uploads the `.out` ELF binaries to Loci, which posts performance analysis as PR comments.

## Branch Structure & Workflow

```
main  ← stable, CI-verified builds. Workflow triggers on push here.
  └─ dev  ← rebased from main. Container for test branches. PRs target dev.
       ├─ test/BLE-001
       ├─ test/BLE-002
       └─ ...
```

**Sync procedure (must follow this order):**

1. **Pull & verify main** — `git checkout main && git pull origin main` then build locally to confirm it compiles.
2. **Rebase dev onto main** — `git checkout dev && git rebase main` then push.
3. **Rebase all test branches onto dev** — For each `test/BLE-*` branch: checkout, rebase onto `dev`, build locally to verify, then push.
4. **Create PRs** — PRs from `test/BLE-*` branches target `dev`. The GitHub CI workflow fires automatically on PR events (`pull_request_target`).

**Key rules:**
- Never merge `dev` into `main` or test branches into `dev` — rebase only.
- Always verify local builds before pushing. A failed CI run wastes time.
- `imports.mak` in the submodule resets on every checkout — re-apply local tool paths each time.
- Never run parallel agents on a shared working tree — use `isolation: "worktree"` for parallel work.

## Build Commands

```bash
# Build the F3 SDK libraries first (required before examples)
make -C simplelink-lowpower-f3-sdk/ -j8

# Build all LP_EM_CC2340R5 BLE examples
make -C examples/rtos/LP_EM_CC2340R5/

# Build a single example (e.g., basic_ble)
make -C examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/

# Clean build (required per testing directives)
make -C examples/rtos/LP_EM_CC2340R5/ clean
make -C examples/rtos/LP_EM_CC2340R5/
```

**Required toolchain (set via environment or `imports.mak`):**
- `TICLANG_ARMCOMPILER` — TI Clang 2.1.3.LTS
- `SYSCONFIG_TOOL` — SysConfig 1.17.0 CLI
- `FREERTOS_INSTALL_DIR` — FreeRTOS v202104.00
- `GCC_ARMCOMPILER` — gcc-arm-none-eabi (for F3 SDK build)
- `CMAKE` — cmake path

The CI workflow (`.github/workflows/loci-analysis.yml`) is the canonical reference for exact tool versions, download URLs, and SHA checksums.

## Architecture

### SDK and Examples

- `simplelink-lowpower-f3-sdk/` — F3 SDK submodule (CC23xx). Must be built first; produces static libraries consumed by examples.
- `examples/rtos/LP_EM_CC2340R5/ble5stack/` — 8 BLE examples (basic_ble, data_stream, basic_ble_ptm, basic_persistent, basic_ble_profiles, basic_ble_oad_onchip, basic_ble_oad_offchip, basic_dual_image). Each has `app/`, `common/Startup/`, and `freertos/ticlang/makefile`.
- `examples/rtos/CC1352P*/` — F2 SDK platforms (CC13x2/CC26x2). Not actively built in CI.
- `imports.mak` — Top-level shim that routes to the active SDK's `imports.mak`.
- Each example's makefile runs SysConfig to generate peripheral configs, compiles with `tiarmclang` (`-mcpu=cortex-m0plus -Oz`), and links against SDK prebuilt libraries.

### Testing Infrastructure (`Testing/`)

Binary-level performance testing only — no unit tests. Tests validate compiled `.out` files via Loci.

- `Directives.md` — Non-negotiable testing rules (clean builds, single variable, baselines required, results immutable). **Read this before creating or modifying tests.**
- `Test_template.md` — Template for test case markdown files.
- `testPlan.md` — Overall test scope and execution order.
- `State.md` — Live tracker of testing phase and blockers. Updated after test activity.
- `research.md` — CC2340R5 platform knowledge base.
- `report_config.json` — Loci config: baseline metrics, hallucination detection patterns.
- `generate_report.py` — Parses Loci PR comments via `gh` CLI, scores them, generates reports.
- `Established/` — Defined/completed test cases.
- `Running/` — Active tests that CI reads from. Moving a file here triggers CI validation.

### Test Lifecycle

1. Create branch: `test/<name>_<YYYY-MM-DD_HH-MM>`
2. Write test case in `Testing/Established/` using `Test_template.md`
3. Open PR → move test file to `Testing/Running/` → CI builds and runs Loci
4. After results: merge PR, move file back to `Established/` with results filled in, update `State.md`

### CI Pipeline

`.github/workflows/loci-analysis.yml` triggers on PRs, pushes to `main`, and manual dispatch. It:
1. Checks out repo + submodules
2. Installs toolchain (SysConfig, TI Clang, FreeRTOS, gcc-arm-none-eabi)
3. Skips build if `CC2340R5/*.out` files already exist (pre-built binaries committed)
4. Builds F3 SDK, then all CC2340R5 examples
5. Copies 8 `.out` files to `CC2340R5/` and uploads to Loci

Loci threshold is configured in `.github/loci.yml` (currently `threshold: 30`).

### Upstream Sync

- `sync-upstream.yml` — Daily cron sync from TI upstream
- `sync-upstream-prs.yml` — Mirrors TI upstream PRs into this repo
