# LOCI Diagnostic Report

Generated: 2026-06-01 15:43:00 UTC

## Versions

| Component | Version |
|-----------|---------|
| Claude Code | 2.1.159 (Claude Code) |
| Claude model | claude-sonnet-4-6 |
| LOCI plugin | 0.1.75 |
| OS | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 2025-03-03 17:26 UTC x86_64 Msys |

## User Description

After updating the LOCI plugin to 0.1.75, `asm_analyze.py` fails with
`ModuleNotFoundError: No module named 'pandas'` (later confirmed as
`No module named 'loci'`). Skills that invoke asm-analyze stop rather than
degrading gracefully. User had to run `setup.sh` manually, but it also fails
with a `client error (Connect)` when attempting to install packages via
`uv pip install`.

## Environment

| Field | Value |
|-------|-------|
| Project root | ~/BLE |
| Git branch | main_MM |
| Compiler | tiarmclang |
| Build system | ccs+make |
| Architecture | armv6-m |
| LOCI target | armv6-m (CortexM0P) |
| MCP status | connected (tools visible) |
| MCP URL | https://mcp.auroralabs.com/mcp/v1 |
| asm-analyze | unavailable — `loci` package not installed in venv |
| venv python | ~/. loci/venv/Scripts/python.exe (Python 3.12.13) |
| LOCI_VENV_DIR | ~/.loci/venv |
| LOCI_STATE_DIR | ~/.loci/state |

## Diagnostics Checklist

| # | Check | Status | Detail |
|---|-------|--------|--------|
| 1 | MCP tools visible | PASS | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` listed in deferred tools |
| 2 | Session context exists | PASS | `~/.loci/state/project-context-e9ece1306620.json` — has `project_root` |
| 3 | Compiler detected | PASS | `tiarmclang` |
| 4 | Architecture detected | PASS | `armv6-m` |
| 5 | LOCI target supported | PASS | `armv6-m` in supported set {aarch64, armv7e-m, armv6-m, tc399} |
| 6 | Python venv working | PASS | Python 3.12.13 at `~/.loci/venv/Scripts/python.exe` |
| 7 | asm-analyze installed | FAIL | `ModuleNotFoundError: No module named 'loci'` — packages never installed |
| 8 | Setup complete | FAIL | `~/.loci/venv/.setup-complete` is MISSING — setup never completed |
| 9 | Build artifacts exist | PASS | `.loci-build/armv6-m/*.o` present (ClockP_freertos.o and others) |
| 10 | c++filt available | FAIL | `cxxfilt_dir` is `null` in `loci-paths.json` — no c++filt variant found on PATH |
| 11 | session-init executable | PASS | `hooks/session-init.sh` is executable |
| 12 | hooks.json valid | PASS | Valid JSON |
| 13 | Quota not exceeded | PASS | 56 / 30,000 daily tokens used (free tier) |

**Result: 10/13 checks passed.**

## Reasoning

### What the user was trying to do

After updating LOCI to 0.1.75, the user ran `/plan` with a C source edit request.
`loci-preflight` invoked correctly, but `asm-analyze` (`asm_analyze.py`) could not
run because `pandas` (a new dependency in 0.1.75's `requirements.txt`) was not
installed in the venv. The user ran `setup.sh` manually to fix this, but setup
still failed.

### What should have happened

On session start, `session-init.sh` detects a stale venv (missing
`.setup-complete` fingerprint) and triggers `setup.sh`, which runs
`VIRTUAL_ENV=~/.loci/venv uv pip install -r requirements.txt` to populate the
venv. After setup, `asm_analyze.py` imports successfully and preflight runs
through to timing/energy results.

### What actually happened

`setup.sh` ran (both automatically at session start and again manually) but
the `uv pip install` step failed with:

```
client error (Connect)
```

This is a network-level failure — `uv` could not establish a TCP/TLS
connection to `https://pypi.org/simple/` to download packages. As a result:

- The venv has Python 3.12.13 but zero packages installed
  (only `_virtualenv.py` / `_virtualenv.pth` in site-packages)
- `.setup-complete` was never written
- `asm_analyze.py` fails on `import pandas` (or `import loci`)
- Preflight reported the asm-analyze step as unavailable and stopped
  rather than degrading silently

### Why it failed

Dependency chain:

```
session-init → setup.sh → uv pip install → [BLOCKED: network] → no packages → asm-analyze FAIL
```

Root failure: `uv pip install` cannot reach PyPI. Secondary failures
(checks 7, 8) are all downstream consequences of this single network block.

Check 10 (c++filt) is an independent secondary failure — no c++filt variant
was found during the `_detect_cxxfilt` scan. On Windows with tiarmclang,
`tiarmdem.exe` is the expected fallback, but it was not found on the scanned
paths. This affects symbol demangling in asm-analyze output but is not the
root cause of the asm-analyze outage.

### Skill trigger analysis

- `loci-preflight`: trigger matched correctly (`/plan` mode + implementation
  request). The skill invoked, compiled the source file (build-metadata
  succeeded because it uses the compiler directly, not the venv), then
  stopped at `extract-symbols` when `asm_analyze.py` failed to import.
  Skill correctly reported the failure rather than producing wrong results.
- `loci-post-edit`: would face the same asm-analyze failure on any subsequent
  source edit.

## Diagnosis

**Root cause:** `uv pip install` cannot connect to `https://pypi.org/simple/`
(network error: `client error (Connect)`) — likely a corporate proxy,
firewall, or VPN blocking outbound PyPI traffic — so `loci-service-asmslicer`,
`pandas`, `unicorn`, and `pydot` were never installed into `~/.loci/venv`.

**Contributing factors:**
- Check 10 (c++filt): no demangler found — `tiarmdem.exe` not on expected
  paths under `/c/ti/`; affects symbol display but not root cause.
- Check 8 (setup marker): MISSING — correctly reflects that setup never
  completed, so every session restart re-attempts (and re-fails) setup.

**Suggested fix:**

1. **Determine if PyPI is reachable** — run in terminal:
   ```
   curl -I https://pypi.org/simple/ 2>&1 | head -5
   ```
   If it times out or returns a proxy error, proceed to step 2.

2. **Set proxy for uv** (if behind a corporate proxy) — set before running setup:
   ```
   export HTTPS_PROXY=http://your-proxy:port
   export HTTP_PROXY=http://your-proxy:port
   ```
   Then re-run:
   ```
   ! /c/Users/melisa/.claude/plugins/cache/loci/loci/0.1.75/setup/setup.sh
   ```

3. **Offline install alternative** — if the machine cannot reach PyPI at all,
   download the wheel files on a connected machine and install locally:
   ```
   # On connected machine:
   pip download loci-service-asmslicer==1.0.12 unicorn==2.1.4 pandas==3.0.2 pydot==4.0.1 -d ./loci-wheels/
   # Copy loci-wheels/ to this machine, then:
   VIRTUAL_ENV=~/.loci/venv uv pip install --no-index --find-links=./loci-wheels/ \
     loci-service-asmslicer unicorn pandas pydot
   ```

4. **After successful install** — verify with:
   ```
   ~/.loci/venv/Scripts/python.exe -c "from loci.service.asmslicer import asmslicer; print('OK')"
   ```
   Then restart Claude Code — session-init will write `.setup-complete` and
   asm-analyze will be available.

5. **c++filt (secondary)** — locate `tiarmdem.exe` in your CCS/tiarmclang
   install and add it to PATH, or re-run `setup.sh` after tiarmclang's `bin/`
   is on PATH. Expected location:
   `/c/ti/ccs<version>/tools/compiler/ti-cgt-armllvm_<version>/bin/tiarmdem.exe`

## Stats

stats unavailable — `loci` package not installed in venv

## Raw Data

<details>
<summary>project-context.json</summary>

```json
{
  "language_stack": ["cpp"],
  "compiler": "tiarmclang",
  "compiler_path": null,
  "build_compiler": null,
  "build_system": "ccs+make",
  "project_type": "cpp",
  "architecture": "armv6-m",
  "source_files": [],
  "binaries": [],
  "elf_files": [
    "~/.loci-build/armv6-m/app_broadcaster.o",
    "~/.loci-build/armv6-m/app_connection.o",
    "~/.loci-build/armv6-m/app_main.o",
    "~/.loci-build/armv6-m/app_peripheral.o",
    "~/.loci-build/armv6-m/bleapputil_init.o",
    "~/.loci-build/armv6-m/ClockP_freertos.o",
    "~/.loci-build/armv6-m/ClockPLPF3_freertos.o",
    "~/.loci-build/armv6-m/data_stream_profile.o",
    "~/.loci-build/armv6-m/det_mempool.o",
    "~/.loci-build/armv6-m/gapbondmgr.o",
    "~/BLE/CC2340R5/basic_ble.out",
    "~/BLE/examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/basic_ble.out"
  ],
  "loci_compatible": true,
  "loci_target": "armv6-m",
  "detected_at": "2026-06-01T13:41:24Z",
  "project_root": "~/BLE",
  "git_branch": "main_MM",
  "branch_slug": "main_MM",
  "cwd_hash": "e9ece1306620"
}
```
</details>

<details>
<summary>loci-paths.json</summary>

```json
{"cxxfilt_dir":null}
```
</details>

<details>
<summary>hooks.json</summary>

Valid JSON — contents omitted (contains hook command paths).
</details>

<details>
<summary>.mcp.json</summary>

```json
{
  "mcpServers": {
    "loci": {
      "type": "http",
      "url": "https://mcp.auroralabs.com/mcp/v1"
    }
  }
}
```
</details>

<details>
<summary>.setup-complete</summary>

MISSING — setup never completed successfully.
Expected content: sha256 fingerprint of requirements.txt (`7fd91a97b0dce03a...`).
</details>

<details>
<summary>Recent git log</summary>

```
3f29eba main
1b22365 main
f9fee3c main
```
</details>
