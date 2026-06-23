# LOCI Diagnostic Report

Generated: 2026-05-06 09:19:44 UTC

## Versions

| Component | Version |
|-----------|---------|
| Claude Code | 2.1.131 |
| Claude model | claude-opus-4-7[1m] |
| LOCI plugin | 0.1.59 |
| OS | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 2025-03-03 17:26 UTC x86_64 Msys |

## User Description

Function blocks missed in the hot-path sum, timings systematically understated. Same class of bug as `report-2026-04-17-mingw64_nt.md` — that earlier report blamed the MCP transport layer (multi-block CSV payloads were being rejected with `cannot convert the series to <class 'int'>`, forcing the skill into single-row mode and silently dropping callee-internal blocks). The transport bug is fixed in 0.1.59, but the *result* is still wrong: when `loci-preflight` reports a callee's worst-case timing on a hot path, it counts only the `bl <callee>` branch instruction (~32 ns on Cortex-M0+) and does **not** sum the callee's own basic blocks. Now please explain what's happening, in as much depth as possible.

## Environment

| Field | Value |
|-------|-------|
| Project root | ~/BLE |
| Git branch | main_MM |
| Compiler | tiarmclang |
| Build system | ccs+make |
| Architecture | armv6-m |
| LOCI target | armv6-m |
| MCP status | connected (multi-block payload of 28 rows succeeded — quota 6,471 / 30,000 daily tokens) |
| asm-analyze | ~/.claude/plugins/cache/loci/loci/0.1.59/.venv/Scripts/python.exe .../lib/asm_analyze.py |
| venv python | ~/.claude/plugins/cache/loci/loci/0.1.59/.venv/Scripts/python.exe (Python 3.12.13) |

## Diagnostics Checklist

| # | Check | Status | Detail |
|---|-------|--------|--------|
| 1 | MCP tools visible | PASS | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` loaded; the 28-row CSV payload from this session's preflight returned per-row timing data for every row |
| 2 | Session context exists | PASS | `project-context-e9ece1306620.json` present with `project_root: C:/Users/melisa/BLE` |
| 3 | Compiler detected | PASS | `tiarmclang` |
| 4 | Architecture detected | PASS | `armv6-m` |
| 5 | LOCI target supported | PASS | `armv6-m` ∈ {aarch64, armv7e-m, armv6-m, tc399} |
| 6 | Python venv working | PASS | Python 3.12.13 |
| 7 | asm-analyze installed | PASS | `from loci.service.asmslicer import asmslicer` → ok |
| 8 | Setup complete | PASS | `.setup-complete` content: `0.1.59` |
| 9 | Build artifacts exist | PASS | 9 `.o` files in `.loci-build/armv6-m/` plus `CC2340R5/basic_ble.out` |
| 10 | c++filt available | FAIL | `loci-paths.json` still has `cxxfilt_dir: null` — same as in the April report; non-causal here (C-only project) |
| 11 | session-init executable | PASS | `-rwxr-xr-x` on `session-init.sh` |
| 12 | hooks.json valid | PASS | Parses as JSON; new `Stop` hook calls `loci_stats.py flush-impacts` (added since 0.1.26) |
| 13 | Quota not exceeded | PASS | 6,471 / 30,000 daily tokens (free tier) |

**Result: 12/13 checks passed. 1 FAIL (`cxxfilt_dir`, unrelated to this bug).**

## Reasoning

### What the user was trying to do

Run `loci-preflight` on `ClockP_construct` (in `simplelink-lowpower-f3-sdk/kernel/freertos/dpl/ClockP_freertos.c`) before adding a NULL-`clockFxn` guard, and trust the reported worst-case timing as a baseline that the post-edit measurement will be diffed against. This baseline is what gives the verdict line (GOOD / ADJUST / STOP) its meaning — if the baseline is wrong, the noise-margin row in the post-edit table will use a wrong reference and either downgrade real regressions to "within noise" or flag noise as real regressions.

### What should have happened

For every `bl <callee>` site on the hot path, the skill should treat the call as **the cost of the branch instruction itself plus the cost of executing the callee's own hot-path blocks**. Concretely:

```
worst_for_call_site(callsite_X)
    = exec_time_ns(branch_instruction) + std_dev_ns(branch_instruction)
    + sum_over_hot_path_blocks_of_callee(exec_time_ns + std_dev_ns)
```

When the callee's body is in the same `.o` (e.g. `ClockP_Params_init`, `ClockP_start`, `setClockObjTimeout` in this run), all the data needed to compute this is already on hand — the skill extracted those blocks via `extract-assembly --functions <callee_1,callee_2...>` and the MCP returned timing for each. The aggregation is just an arithmetic pass over the result CSV, grouped by the function-name prefix in `function_name` (e.g. `ClockP_start_0xfe`, `ClockP_start_0x106`, …).

When the callee is external (e.g. `xTimerCreateStatic` from FreeRTOS, not in `ClockP_freertos.o`), the skill should mark the cost as `unknown — external callee` rather than letting the `bl` instruction's ~32 ns silently stand in. The Hot-path breakdown row should then say something like `xTimerCreateStatic: ≥ 32 ns (body unmeasured — external)` so the user sees that the number is a lower bound, not a measurement.

The conclusion table's **Latency (hot-path worst)** row should be the sum across the chosen path including all in-binary callee bodies, with a clear annotation when external callees are present and unmeasured.

### What actually happened

In this session's preflight on `ClockP_construct`:

1. **`extract-assembly`** correctly pulled CFGs for `ClockP_construct`, `ClockP_start`, `ClockP_callbackFxn`, `ClockP_Params_init` from `~/BLE/.loci-build/armv6-m/ClockP_freertos.o`. Output written to `.loci-build/extract.json`. `timing_architecture: armv6-m` (correct, matches `loci_target` — the April mismatch is fixed).
2. **MCP `get_assembly_block_exec_behavior`** received a single 28-row CSV (`timing_csv_chunks[0]`, all four functions concatenated) and returned per-row data for **every row**. No transport error — confirms the April primary bug is gone.
3. **The skill's aggregation step** then summed across `ClockP_construct`'s own blocks (10 of the 12 internal blocks for the chosen happy path: 0x88, 0x96, 0xaa, 0xb4, 0xba, 0xc4, 0xc8, 0xcc, 0xe8, 0xea — skipping 0xa0 and 0xb8 because the chosen path takes the `params != NULL` and `timeout != 0` branches). At every `bl` site the *branch instruction's* basic-block cost was the only thing counted:

   - Block `ClockP_construct_0xc4` is a single-instruction block containing `bl #0xc4` (the unresolved relocation that targets `xTimerCreateStatic` after linking). MCP returned `execution_time_ns ≈ 31.82, std_dev_ns ≈ 12.40, energy_ws ≈ 6.10e-9`. The skill counted **31.82 ns**. The actual cost of executing `xTimerCreateStatic`'s body (param-test → fill struct → `prvInitialiseNewTimer` → return — typically 4–5 blocks on Cortex-M0+) is unmeasured here because the FreeRTOS `.o` was not in the extract input.

   - Block `ClockP_construct_0xe4` (call to `ClockP_start` when `params->startFlag` is set) is also a single-instruction block: `bl #0xe4`. The chosen happy path skipped it, so it was not on the summed path *for that path* — but the *worst* hot path through the function (`params == NULL` AND `timeout == 0` AND `startFlag == 1`) does traverse it, and even on that path the skill would only have credited 31.82 ns to the call site, not the 199 ns measured for `ClockP_start`'s own four blocks (87.62 + 50.71 + 31.82 + 28.98) that are sitting in the same MCP response.

   - Block calling `ClockP_Params_init` (reachable from the 0xa0 branch when `params == NULL`) has the same shape. The 104.68 ns measured for the `ClockP_Params_init_0xf4` single-block body is in the MCP response, ignored by the aggregator at the call site.

4. **The conclusion table's Latency row** read `1.34 µs worst` and the verdict line read `Execution fit: GOOD — proceed with plan`. Both numbers are lower bounds. The true worst-case (across the same in-binary callees alone) is ~1.9 µs — and that figure still excludes the unmeasured external `xTimerCreateStatic` body, which on Cortex-M0+ at the FreeRTOS code's typical complexity could plausibly add 200 ns to several µs.

### Why it failed

Root cause chain (most upstream first):

1. **Skill aggregation gap (primary)** — `<plugin-dir>/skills/loci-preflight/SKILL.md` step "Timing and energy via LOCI MCP" tells Claude to call `get_assembly_block_exec_behavior` for all chunks in parallel, compute happy/worst/energy per row, sum across the hot-path call chain, and flag budget violations. It does **not** instruct Claude to: (a) detect `bl` / `blx` rows in the CFG, (b) cross-reference the target callee's basic blocks (which are already in the same MCP response when in-binary), (c) substitute the callee's summed hot-path cost for the bare `bl`-row cost at each call site. Without that explicit step, Claude treats `bl <callee>` as a terminal cost — the same way the row arrives from the MCP — and the resulting Latency number under-counts every in-binary callee on the path.

2. **External-callee handling unspecified (secondary)** — when a `bl` targets an unresolved relocation (the callee's `.o` is not in the extract input — e.g. `xTimerCreateStatic`, `xTimerStart`, `prvInitialiseNewTimer` from FreeRTOS), the skill has no rule for what to report. Today the bare branch cost stands silently. There is no `⚠ external-callee body unmeasured — figure is a lower bound` annotation, no Hot-path breakdown row showing the gap, and no instruction to widen the `--functions` argument to include the callee's source compilation unit.

3. **CFG-to-result correlation not enforced (tertiary)** — the CFG text returned by `extract-assembly` clearly marks branch terminators (e.g. `[ClockP_construct_0xc4] (external-call (unresolved reloc))` and `bl #0xc4`), and the basic-block CSV in the same JSON document already contains the callee's blocks when they are in-binary. The skill expects Claude to perform the join "branch row at addr X targeting symbol Y → all rows whose `function_name` starts with `Y_`" by inference; nothing in the skill enforces that the join actually happens or surfaces it in output. The Hot-path breakdown table in the report (when triggered) lists the top-5 callees by `worst_ns` but, as currently rendered, the per-callee `worst_ns` is again the entry-block worst, not the summed-body worst — so the breakdown reports the same understated numbers as the conclusion row.

4. **Output schema does not require a callee-expansion column (tertiary)** — the conclusion table's Latency row has a single Note like "≈ 1.34 µs". There is no required structure such as `Latency: function-body 1.04 µs + callees 0.30 µs (in-binary) + ? µs (external) → 1.34 µs lower bound`. Without that, even a careful aggregation pass loses the distinction between measured and unmeasured cost.

5. **Post-edit noise margin uses the same understated baseline (downstream)** — `loci-post-edit` records `.o.prev` against `.o`, computes `delta_ns`, and downgrades any ⚠ to ✅ when `|delta| < std_dev_ns`. Both the pre and the post numbers come from the same aggregator, so the *delta* is internally consistent, but the *baseline magnitude* is wrong. A regression that pushes a callee body from 200 → 240 ns will not show up in the diff if the baseline never expanded the callee in the first place — the `delta` is computed at the call site, where the cost is still ~32 ns of `bl` on both sides.

### Skill trigger analysis

- `loci-preflight`: triggered correctly via `/plan` mode + the "Implement a guard…" prompt. Trigger match: "implement", "guard". Skill invoked, all steps executed, output emitted in the required structure.
- The failure is **inside the skill body's aggregation logic**, not in trigger matching, not in the MCP transport, not in `extract-assembly`. Same locus as the April report's "skill regressed silently" observation, but the *mechanism* has shifted: the April report's skill regressed because it had to fall back to single-row mode after the MCP failed; this run's skill has the full multi-row response in hand and still does not aggregate across `bl` sites.

## Diagnosis

**Root cause:** `loci-preflight` does not expand `bl <callee>` rows at hot-path call sites into the callee's summed body cost, so any function whose hot path traverses a `bl` to an in-binary callee is reported with an entry-block-only baseline. The `bl` row's branch-instruction time (~32 ns on Cortex-M0+) is treated as the full call-site cost. For external callees (unresolved relocation in the analyzed `.o`), there is no annotation that the body is unmeasured and the bare `bl` time stands as a silent lower bound.

**Contributing factors:**
- Skill output schema does not separate "function body" from "in-binary callee bodies" from "external callee bodies (unmeasured)" in the Latency row.
- CFG-to-result join (CFG marks unresolved relocations, MCP CSV groups rows by function name) is implicit, not enforced — Claude can pass the result through without performing it.
- `cxxfilt_dir: null` in `loci-paths.json` (FAIL on check 10) — unrelated here, but would compound this bug for C++ targets where mangled callee names make the function-name-prefix join unreliable until demangling lands.
- Post-edit noise margin pipes the same understated baseline forward, so the downstream verdict inherits the same blind spot.

**Suggested fix:**

1. **Skill — explicit callee-expansion step**: add a new sub-step in `<plugin-dir>/skills/loci-preflight/SKILL.md` between "Timing and energy via LOCI MCP" and "Reason over results":

   > **Expand `bl` / `blx` rows at hot-path call sites.** For every block on the hot path whose CFG annotation is `external-call` or whose disassembly contains `bl` / `blx`, identify the callee:
   > - If the callee's symbol is in the extract result (rows whose `function_name` starts with `<callee>_`), replace the call-site cost with `bl_cost + sum over the callee's hot-path blocks of (execution_time_ns ± std_dev_ns) and energy_ws`. Recurse one level if the callee itself contains a `bl` to another in-binary symbol.
   > - If the callee's symbol is NOT in the extract result (unresolved relocation, external library), keep `bl_cost` and append a row in the Hot-path breakdown: `<callee>: ≥ bl_cost ns (body unmeasured — external)`. Add a note to the Latency row's Note column: `(external callees unmeasured — figure is a lower bound)`.

2. **Skill — required output structure for the Latency row**: change the Note format from a single number to:

   ```
   Latency (hot-path worst) | ⚠️/✅/❌ | <total> ns = <body> ns + <in-binary-callees> ns + ≥<external-bl-cost> ns
   ```

   Force the breakdown to be visible; force the lower-bound annotation when external callees are present.

3. **Skill — Hot-path breakdown rendering**: when the breakdown block renders (Latency ⚠️/❌ or Hot-path dominance triggered), require the callee row to use the **summed** `worst_ns` across that callee's own hot-path blocks, not the entry-block value. The current SKILL.md text "top-5 by worst" leaves the meaning of "worst" ambiguous — name it explicitly: `worst_ns_summed_across_callee_hot_path`.

4. **`asm-analyze` — surface the call graph in the JSON output**: today the CFG text annotates `external-call (unresolved reloc)` per block but the JSON has no top-level `call_graph` field listing `(caller_function, caller_block, callee_symbol, resolved: bool)` tuples. Adding that would let the skill (or a small helper in `<plugin-dir>/lib/`) perform the expansion deterministically instead of relying on Claude to grep CFG text.

5. **`asm-analyze` — auto-include callees from sibling `.o` files**: when `extract-assembly --functions A` is called and `A` has unresolved-reloc `bl`s targeting symbols `B`, `C`, search sibling `.o` files in the same `.loci-build/<arch>/` directory for symbols `B`, `C`, and pull their basic blocks into the same `timing_csv_chunks`. This eliminates the "external callee body unmeasured" hole for any callee that is in the project's own object files (e.g. `setClockObjTimeout` is in `ClockP_freertos.o` itself; `xTimerCreateStatic` is in a FreeRTOS `.o` that may or may not be present in `.loci-build/`).

6. **Pipeline check — wire callee-expansion into `loci-post-edit` too**: the same aggregation logic applies on the post-edit side. If only the pre-side is fixed, the noise-margin comparison breaks. Both `loci-preflight` and `loci-post-edit` should share a small Python helper (e.g. `<plugin-dir>/lib/hot_path_aggregate.py`) that takes the extract JSON + MCP CSV and returns `(body_ns, in_binary_callee_ns, external_bl_ns, std_dev_ns, energy_ws)`. Centralizing the math means future fixes (e.g. recursion-depth limit, branch-probability weighting) land in one place.

7. **Test — replay the April report's case**: add a regression test under `<plugin-dir>/lib/tests/` that loads a saved `extract.json` for `ClockP_construct` + `xTimerCreateStatic` (or any function with at least one in-binary `bl` and one external `bl`) and asserts that `aggregate_hot_path()` returns a callee-expanded total, not the entry-block sum. The April report and this report could both be ground-truth fixtures.

## Stats

### Branch stats
```
207 functions · 53 MCP calls · 60 skills on main_MM
```

### Global stats
```
332 functions · 119 MCP calls · 114 skills · 4 projects since 2026-04-23
```

## Raw Data

<details>
<summary>project-context.json</summary>

```json
{
  "language_stack": ["cpp"],
  "compiler": "tiarmclang",
  "compiler_path": null,
  "build_compiler": "iccarm",
  "build_system": "ccs+make",
  "project_type": "cpp",
  "architecture": "armv6-m",
  "source_files": [],
  "binaries": ["compare_results.py"],
  "elf_files": [
    "~/BLE/.loci-build/armv6-m/app_connection.o",
    "~/BLE/.loci-build/armv6-m/app_main.o",
    "~/BLE/.loci-build/armv6-m/bleapputil_init.o",
    "~/BLE/.loci-build/armv6-m/ClockP_freertos.o",
    "~/BLE/.loci-build/armv6-m/ClockPLPF3_freertos.o",
    "~/BLE/.loci-build/armv6-m/gapbondmgr.o",
    "~/BLE/.loci-build/armv6-m/hci.o",
    "~/BLE/.loci-build/armv6-m/osal.o",
    "~/BLE/.loci-build/armv6-m/ti_ble_config.o",
    "~/BLE/CC2340R5/basic_ble.out"
  ],
  "asm_files": [],
  "cross_compilers": ["cortexm"],
  "loci_compatible": true,
  "loci_target": "armv6-m",
  "detected_at": "2026-05-06T08:53:09Z",
  "scan_depth": 8,
  "project_root": "C:/Users/melisa/BLE",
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

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup",
        "hooks": [{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/session-init.sh", "timeout": 120}]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [{"type": "command", "command": "[runs preflight_check.py]", "timeout": 8, "statusMessage": "LOCI — execution-aware analysis..."}]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [{"type": "command", "command": "[runs post_edit_reminder.py]", "timeout": 5}]
      }
    ],
    "Stop": [
      {
        "hooks": [{"type": "command", "command": "[runs loci_stats.py flush-impacts]", "timeout": 10}]
      }
    ]
  }
}
```
</details>

<details>
<summary>.setup-complete</summary>

0.1.59
</details>

<details>
<summary>Recent git log</summary>

3f29eba main
1b22365 main
f9fee3c main
</details>

<details>
<summary>Evidence — MCP response excerpt for `ClockP_construct` 0xc4 (`bl xTimerCreateStatic`)</summary>

```
function_name,std_dev_ns,execution_time_ns,energy_ws
ClockP_construct_0xc4,12.40454387664795,31.824291229248047,6.0956247420501706e-09
```

The aggregator counted 31.82 ns at this site. The body of `xTimerCreateStatic` was not in the extract input (FreeRTOS object not in `.loci-build/armv6-m/`), so its measured cost is unknown. The skill emitted no warning that this `bl` targets an external symbol.
</details>

<details>
<summary>Evidence — in-binary callee bodies present in the same MCP response</summary>

```
ClockP_start_0xfe,20.27,87.62,1.68e-08    (entry)
ClockP_start_0x106,23.94,50.71,9.71e-09
ClockP_start_0x108,12.40,31.82,6.10e-09   (bl into setClockObjTimeout — itself another expansion site)
ClockP_start_0x10c,7.04,28.98,5.55e-09    (exit)

ClockP_Params_init_0xf4,36.40,104.68,2.00e-08   (single-block function — body fully measured)
```

When `ClockP_construct`'s hot path reaches `bl ClockP_start` (block 0xe4) or `bl ClockP_Params_init` (reachable via the `params == NULL` branch), the aggregator should add the corresponding callee-body sum to the call site's cost. Today it does not.
</details>
