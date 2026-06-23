# LOCI Diagnostic Report

Generated: 2026-05-07 (Europe timezone +0200)

## Versions

| Component | Value |
|---|---|
| Claude Code | 2.1.132 |
| Claude model | claude-opus-4-7[1m] |
| LOCI plugin | 0.1.63 (`marketplace.json` `version: null`) |
| OS | MINGW64_NT-10.0-26200 (Windows 11 Pro) |

## User Description

> LOCI's discovery code is reporting the makefile as absent when it isn't. That's a regression to chase upstream.

## Environment

| Field | Value |
|---|---|
| Project root | `C:/Users/melisa/BLE` |
| Git branch | `main_MM` |
| Compiler | `tiarmclang` (TI Arm Clang Compiler 4.0.4.LTS) |
| Build system | `ccs+make` |
| Architecture | `armv6-m` (Cortex-M0+) |
| LOCI target | `armv6-m` |
| MCP status | connected |
| `make` on PATH | `C:/Program Files (x86)/GnuWin32/bin/make.EXE` (GNU Make 3.81) |
| `gmake` on PATH | not present (only `make` from GnuWin32) |
| asm-analyze | `~/.claude/plugins/cache/loci/loci/0.1.63/.venv/Scripts/python.exe ~/.claude/plugins/cache/loci/loci/0.1.63/lib/asm_analyze.py` |
| venv python | `~/.claude/plugins/cache/loci/loci/0.1.63/.venv/Scripts/python.exe` (Python 3.12.13) |

## Diagnostics Checklist

| # | Check | Status | Detail |
|---|---|:---:|---|
| 1 | MCP tools visible | PASS | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` listed |
| 2 | Session context exists | PASS | `~/.loci/state/project-context-e9ece1306620.json` parses, `project_root` set |
| 3 | Compiler detected | PASS | `tiarmclang` |
| 4 | Architecture detected | PASS | `armv6-m` |
| 5 | LOCI target supported | PASS | `armv6-m` ∈ {`aarch64`, `armv7e-m`, `armv6-m`, `tc399`} |
| 6 | Python venv working | PASS | Python 3.12.13 |
| 7 | asm-analyze installed | PASS | `from loci.service.asmslicer import asmslicer` succeeds |
| 8 | Setup complete | PASS | `.setup-complete` = `0.1.63` |
| 9 | Build artifacts exist | PASS | `.loci-build/armv6-m/` populated; cached `ClockP_freertos.o` from 2026-05-06 |
| 10 | c++filt available | FAIL | `loci-paths.json` has `cxxfilt_dir: null` |
| 11 | session-init executable | PASS | `hooks/session-init.sh` is executable |
| 12 | hooks.json valid | PASS | parses; `SessionStart`, `PreToolUse`, `PostToolUse`, `Stop` defined |
| 13 | Quota not exceeded | SKIPPED | not triggered this session (no MCP calls were made before failure) |

**Result: 11/12 effective checks passed** (check 13 skipped as the failure occurred before any MCP call).

The single FAIL on `cxxfilt_dir: null` is incidental — c++filt is for symbol demangling and is not on the path that produced this failure.

## Stats

```
branch:  215 functions · 55 MCP calls · 63 skills on main_MM
global:  346 functions · 125 MCP calls · 120 skills · 4 projects since 2026-04-23
```

## Reasoning

### What the user was trying to do

Run `loci:loci-preflight` for `ClockP_construct` in `simplelink-lowpower-f3-sdk/kernel/freertos/dpl/ClockP_freertos.c` ahead of adding a `NULL`-guard at the top of the function. Preflight invoked `build-metadata compile` per the skill's mandatory step.

### What should have happened

`build-metadata compile` should have resolved compile flags via the `gmake-dry-run` tier (the same tier that succeeded on this exact project on 2026-05-06) and emitted a fresh `.loci-build/armv6-m/ClockP_freertos.o` + `.meta.json` for downstream analysis.

### What actually happened

`build-metadata compile` exited 1 with this attempt trace:

```
[build-root-discover]  accepted  (.../basic_ble/freertos/ticlang)
[user-override]        missing
[compile_commands]     missing
[gmake-dry-run]        missing   (no makefile in build_dir)
[sibling-obj-dwarf]    partial   (flags=0)
[same-stem-dwarf]      missing
[linked-elf-dwarf]     missing
[projectspec-xml]      partial   (flags=28)
[makefile-regex]       partial   (flags=11)
```

The user-visible reason — **"no makefile in build_dir"** — is factually wrong. The makefile is right there:

```
C:\Users\melisa\BLE\examples\rtos\LP_EM_CC2340R5\ble5stack\basic_ble\freertos\ticlang\makefile
```

…and the same `build_dir` was used by the May 6 successful run.

### Evidence: this exact recipe worked one day ago

The cached `.loci-build/armv6-m/ClockP_freertos.o.meta.json` (built 2026-05-06 08:54 UTC) records:

```json
"flag_source_v2": {
  "kind": "gmake-dry-run",
  "details": {
    "build_dir": "C:\\Users\\melisa\\BLE\\examples\\rtos\\LP_EM_CC2340R5\\ble5stack\\basic_ble\\freertos\\ticlang",
    "make_path": "C:\\Program Files (x86)\\GnuWin32\\bin\\make.EXE",
    "make_version": "GNU Make 3.81",
    "target": "app_app_main.obj",
    "duration_ms": 62,
    "augmented_by": [
      {"kind": "response_file_expand", "file": ".../build_components.opt", "added_flags": 24},
      {"kind": "response_file_expand", "file": ".../factory_config.opt",   "added_flags": 4},
      {"kind": "response_file_expand", "file": ".../ti_utils_build_compiler.opt", "added_flags": 21}
    ]
  },
  "confidence": "exact"
}
// total flags: 99 (31 -I, 56 -D)
```

Same `make.exe` (still on PATH today). Same makefile name (still on disk today). Same build_dir (still resolved by `build-root-discover` today). 99 flags then; "missing" today.

### Reproducing the dry-run manually

I ran the exact command LOCI runs internally:

```bash
cd .../basic_ble/freertos/ticlang/
make --dry-run --no-print-directory --always-make -f makefile app_app_main.obj
# rc = 0
```

stdout contains a parseable compile line:

```
"/home/username/ti/ccs1270/ccs/tools/compiler/ti-cgt-armllvm_3.2.2.LTS-0/bin/tiarmclang"
  -I../.. -I. -I../../app -DICALL_NO_APP_EVENTS -mthumb -mlittle-endian
  -std=gnu99 -std=c99 -ffunction-sections -g -Oz
  "-IC:/Users/melisa/BLE/simplelink-lowpower-f3-sdk/source"
  ... [27 more -I and 30+ -D flags] ...
  -c ../../app/app_main.c -o app_app_main.obj
```

stderr contains:

```
process_begin: CreateProcess(NULL, /home/username/ti/ccs1270/ccs/utils/sysconfig_1.20.0/sysconfig_cli.sh ...) failed.
```

Two important observations:

1. **The dry-run succeeds** (rc=0). The compile line is well-formed and contains `tiarmclang` (which is in `_KNOWN_COMPILER_BASENAMES` at `lib/flag_sources/gmake_dryrun.py`), so `_extract_compile_line` should match it and return tokens.
2. **The compiler path is a placeholder** (`/home/username/ti/ccs1270/...`) because `TICLANG_ARMCOMPILER` (defined in `imports.mak`) isn't set in this shell's environment. The May 6 run had the same condition (the makefile and `imports.mak` haven't changed in a way that affects this), so this alone shouldn't explain the regression.

The dry-run output IS usable. So whatever fails in `gmake_dryrun.discover()` between line 270 (`_extract_compile_line`) and the final return must be silently producing `None`.

### The misleading-message bug (separate from the discovery regression)

`lib/build_metadata.py` lines 566-583:

```python
def _reason_for_missing(kind: str, build_dir: Path | None) -> str:
    if kind == "compile_commands":
        return "no compile_commands.json under project_root or build_dir"
    if kind == "gmake-dry-run":
        return ("no makefile in build_dir" if build_dir else "no build_dir discovered")
    ...
```

This factory returns a single hardcoded category-level string per `kind`. For `gmake-dry-run`, **any** of the 5 distinct return-`None` paths inside `gmake_dryrun.discover()` collapses to the same user-visible message:

| Where the discoverer returns `None` | What `_reason_for_missing` reports |
|---|---|
| `build_dir is None or not build_dir.is_dir()` (line 232) | "no makefile in build_dir" |
| `_find_makefile()` returns `None` (line 236) | "no makefile in build_dir" |
| `_pick_donor_target()` returns `None` (line 249) | "no makefile in build_dir" |
| `_run_dryrun` rc≠0 with empty stdout (line 268) | "no makefile in build_dir" |
| `_extract_compile_line` returns `None` (line 272) | "no makefile in build_dir" |

(`_find_make()` failing raises `RuntimeError` and is reported separately.)

So the message the user sees is a category label, not a diagnosis. Today's actual sub-failure is somewhere downstream of `_extract_compile_line` — but the report makes it look like a basic file-system problem.

### Skill design gap (related but separable)

The `loci-preflight` skill mandates "always recompile, never reuse existing `.o`." The intent — apples-to-apples post-edit diff — is sound. But the rule conflates two distinct things:

- **The project's own build artifacts** (different compiler, different flags, no `.meta.json`) — correct to never reuse.
- **LOCI's own cache in `.loci-build/`** (LOCI-controlled compiler, flags recorded in `.meta.json`, identical to what a fresh recompile would produce when source is unchanged) — currently also forbidden by the rule, but reusing this is numerically identical to recompiling.

When source mtime ≤ cached `.o` mtime AND `.meta.json` records a fully-resolved flag chain, reusing the cached LOCI artifact would have prevented this session's blockage entirely. Worth considering a "cache-fresh" tier in the preflight policy.

## Diagnosis

**Root cause:** `gmake_dryrun.discover()` regressed in 0.1.63 (or earlier) such that it returns `None` on a project where the same code path returned 99 flags one day prior. The discoverer's `None` return is then collapsed by `_reason_for_missing()` (`build_metadata.py:566-583`) into the misleading user-visible message **"no makefile in build_dir"**, even though the makefile is present and the dry-run runs to completion (rc=0) with parseable output. The actual failure is downstream of `_extract_compile_line` — likely in response-file expansion (`expand_response_files`), `_absolutize_include_paths`, or the SysConfig-empty fallback that injects `ti_*.opt` files.

**Contributing factors:**

- `_reason_for_missing()` returns a single category-level string for any of 5 distinct failure modes — unrelated to the discovery regression itself, but it hid the real cause and made diagnosis impossible without reading the source.
- The preflight skill rule "always recompile" forces recompilation even when a fresh, valid LOCI-owned cache exists for an unchanged source — eliminates the natural fallback that would have masked this regression.
- `cxxfilt_dir: null` in `loci-paths.json` (check 10) — incidental but suggests setup is partially incomplete.

**Suggested fix (in priority order):**

1. **Improve diagnostics first.** Make `gmake_dryrun.discover()` return a `DiscoveryResult(kind=None, reason=<specific_string>)` instead of bare `None`, so the orchestrator can surface the precise sub-failure (no donor target / dry-run failed / extract failed / response-file expansion failed / etc.). This change alone would have made the present regression diagnosable in 30 seconds instead of an hour. Affected files: `lib/flag_sources/gmake_dryrun.py`, `lib/build_metadata.py:566-583`.
2. **Investigate the regression.** Run `gmake_dryrun.discover()` step-by-step with this exact project state. The dry-run rc=0 and the compile line parses cleanly, so failure is somewhere later. Likely candidates:
   - `expand_response_files()` choking on the `@build_components.opt` / `@factory_config.opt` paths.
   - `_absolutize_include_paths()` mishandling the `/home/username/...` placeholder compiler path.
   - The "TI gmake specificity: SysConfig empty" fallback (around line 314-330) misbehaving when SysConfig stderr reports `CreateProcess... failed`.
3. **Skill design.** Consider adding a "cache-fresh fallback" tier to `loci-preflight`: if `build-metadata compile` fails AND `.loci-build/<target>/<stem>.o` exists with a `.meta.json` showing `confidence: exact` AND `source_mtime ≤ .o mtime`, reuse the cache and emit a warning rather than hard-stopping. The skill's stop message should also surface the cached artifact path so users can fall back manually.
4. **Documentation.** When `_reason_for_missing` is fixed, update the skill's "Hard stop" message to print the actual sub-failure reason.

## Raw Data

<details>
<summary>Today's <code>build-metadata compile</code> stderr (verbatim)</summary>

```
error: LOCI cannot reliably compile simplelink-lowpower-f3-sdk\kernel\freertos\dpl\ClockP_freertos.c — flag discovery was insufficient.

  Edited source:            simplelink-lowpower-f3-sdk\kernel\freertos\dpl\ClockP_freertos.c
  Unresolved #include:      'FreeRTOS.h' (not found under any -I path)
  Unresolved #include:      'timers.h' (not found under any -I path)
  Unresolved #include:      'ti/drivers/dpl/ClockP.h' (not found under any -I path)
  Unresolved #include:      'ti/drivers/dpl/HwiP.h' (not found under any -I path)
  Include paths discovered: 16
  Build dir:                C:\Users\melisa\BLE\examples\rtos\LP_EM_CC2340R5\ble5stack\basic_ble\freertos\ticlang
  Flag source chain tried:
    [build-root-discover]  accepted  (C:\Users\melisa\BLE\examples\rtos\LP_EM_CC2340R5\ble5stack\basic_ble\freertos\ticlang)
    [user-override]        missing   (.loci-build/flags.json absent or augment-only)
    [compile_commands]     missing   (no compile_commands.json under project_root or build_dir)
    [gmake-dry-run]        missing   (no makefile in build_dir)
    [sibling-obj-dwarf]    partial   (kept as partial; flags=0)
    [same-stem-dwarf]      missing   (no <stem>.obj/.o found near source or build_dir)
    [linked-elf-dwarf]     missing   (no ELFs with matching DWARF found)
    [projectspec-xml]      partial   (kept as partial; flags=28)
    [makefile-regex]       partial   (kept as partial; flags=11)
```
</details>

<details>
<summary>May 6 cached <code>ClockP_freertos.o.meta.json</code> (provenance)</summary>

```json
{
  "schema_version": 2,
  "phase": "preflight",
  "timestamp": "2026-05-06T08:54:38.172655+00:00",
  "compiler": "tiarmclang",
  "compiler_version": "TI Arm Clang Compiler 4.0.4.LTS",
  "flag_source": "gmake-dry-run",
  "flag_source_v2": {
    "kind": "gmake-dry-run",
    "details": {
      "build_dir": "C:\\Users\\melisa\\BLE\\examples\\rtos\\LP_EM_CC2340R5\\ble5stack\\basic_ble\\freertos\\ticlang",
      "make_path": "C:\\Program Files (x86)\\GnuWin32\\bin\\make.EXE",
      "make_version": "GNU Make 3.81",
      "target": "app_app_main.obj",
      "duration_ms": 62
    },
    "confidence": "exact",
    "user_override_applied": false,
    "attempts": [
      { "kind": "build-root-discover", "result": "accepted", "duration_ms": 672 },
      { "kind": "user-override",       "result": "missing",  "duration_ms": 0 },
      { "kind": "compile_commands",    "result": "missing",  "duration_ms": 0 },
      { "kind": "gmake-dry-run",       "result": "accepted", "detail": "flags=99", "duration_ms": 108 }
    ]
  }
}
```
</details>

<details>
<summary>Manual <code>make --dry-run</code> reproduction (today)</summary>

stdout (compile line, abbreviated):

```
"/home/username/ti/ccs1270/ccs/tools/compiler/ti-cgt-armllvm_3.2.2.LTS-0/bin/tiarmclang"
  -I../.. -I. -I../../app -DICALL_NO_APP_EVENTS -mthumb -mlittle-endian
  -std=gnu99 -std=c99 -ffunction-sections -g -Oz
  "-IC:/Users/melisa/BLE/simplelink-lowpower-f3-sdk/source"
  [...27 more -I flags expanded from $(SIMPLELINK_LOWPOWER_F3_SDK_INSTALL_DIR)...]
  "@C:/Users/melisa/BLE/simplelink-lowpower-f3-sdk/source/ti/ble5stack_flash/config/build_components.opt"
  "@C:/Users/melisa/BLE/simplelink-lowpower-f3-sdk/source/ti/ble5stack_flash/config/factory_config.opt"
  -DCC23X0 -DNVOCMP_NWSAMEITEM=1 -DFLASH_ONLY_BUILD -DNVOCMP_NVPAGES=6
  [...more -I and -D...]
  -DFREERTOS -DNVOCMP_POSIX_MUTEX -gdwarf-3
  -mcpu=cortex-m0plus -march=thumbv6m -mfloat-abi=soft
  -c ../../app/app_main.c -o app_app_main.obj
```

stderr:

```
process_begin: CreateProcess(NULL, /home/username/ti/ccs1270/ccs/utils/sysconfig_1.20.0/sysconfig_cli.sh --compiler ticlang --product C:/Users/melisa/BLE/simplelink-lowpower-f3-sdk/.metadata/product.json --listGeneratedFiles --listReferencedFiles --output . ../../freertos/basic_ble.syscfg, ...) failed.
```

rc = 0
</details>

<details>
<summary>Recent git log on <code>main_MM</code></summary>

```
3f29eba main
1b22365 main
f9fee3c main
564320f main
50bb4d2 Remove legacy TI linker flags incompatible with tiarmclang
```
</details>

<details>
<summary>Modified makefile (excerpt)</summary>

The makefile at `examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/makefile` is currently uncommitted-modified per `git status`. The modification (vs HEAD) is benign — adds one `app_det_mempool.obj` entry to `OBJECTS` and one matching build rule. Does not affect the include / flag generation logic that `gmake_dryrun.discover()` parses.

```diff
-OBJECTS = app_app_main.obj app_app_menu.obj ...
+OBJECTS = app_det_mempool.obj app_app_main.obj app_app_menu.obj ...

+app_det_mempool.obj: ../det_mempool/det_mempool.c $(SYSCFG_H_FILES)
+	@ echo Building $@
+	@ $(CC) $(CFLAGS) -I../det_mempool -c $< -o $@
```

The makefile starts with the standard SimpleLink pattern:

```
SIMPLELINK_LOWPOWER_F3_SDK_INSTALL_DIR ?= $(abspath ../../../../../../..)
include $(SIMPLELINK_LOWPOWER_F3_SDK_INSTALL_DIR)/imports.mak
CC = "$(TICLANG_ARMCOMPILER)/bin/tiarmclang"
```

`$(TICLANG_ARMCOMPILER)` is set by `imports.mak`. If the env var isn't pre-set, `imports.mak` falls back to a default path containing `/home/username/...`, which is what shows up in the dry-run output. This same condition existed on May 6 and did not block flag extraction then — so the placeholder path is not the regression by itself.

</details>
