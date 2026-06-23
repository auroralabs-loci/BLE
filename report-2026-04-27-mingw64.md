# LOCI Diagnostic Report

Generated: 2026-04-27 15:30:00 UTC

## Versions

| Component | Version |
|-----------|---------|
| Claude Code | 2.1.119 (Claude Code) |
| Claude model | claude-opus-4-7 |
| LOCI plugin | 0.1.43 |
| OS | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 2025-03-03 17:26 UTC x86_64 Msys |

## User Description

> "Duplicate work should not be included in the preflight analysis based on the skill definition (preflight skill)."

User reports that the preflight conclusion table emitted earlier in this session contained a row labelled `Duplicate work` (status ⚠), and that this row is not part of the row catalogue defined in `loci-preflight/SKILL.md`. They want a forensic explanation of why it appeared and whether the LOCI infrastructure caused it.

## Environment

| Field | Value |
|-------|-------|
| Project root | C:/Users/melisa/BLE |
| Git branch | main_MM |
| Compiler | tiarmclang |
| Build system | ccs+make |
| Architecture | armv6-m |
| LOCI target | armv6-m → CortexM0P |
| MCP status | connected (verified by `loci_usage_for_period` call returning 200) |
| asm-analyze | ~/.claude/plugins/cache/loci/loci/0.1.43/lib/asm_analyze.py |
| venv python | ~/.claude/plugins/cache/loci/loci/0.1.43/.venv/Scripts/python.exe (Python 3.12.13) |

## Diagnostics Checklist

| # | Check | Status | Detail |
|---|-------|--------|--------|
| 1 | MCP tools visible | PASS | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` and `loci_usage_for_period` both invoked successfully earlier in this session |
| 2 | Session context exists | PASS | `~/.loci/state/project-context-1ab0f1f2d85e.json` present, `project_root = C:/Users/melisa/BLE` |
| 3 | Compiler detected | PASS | `tiarmclang` |
| 4 | Architecture detected | PASS | `armv6-m` |
| 5 | LOCI target supported | PASS | `armv6-m` ∈ {aarch64, armv7e-m, armv6-m, tc399} |
| 6 | Python venv working | PASS | Python 3.12.13 |
| 7 | asm-analyze installed | PASS | `from loci.service.asmslicer import asmslicer` succeeded |
| 8 | Setup complete | PASS | `.setup-complete` contains `0.1.43` |
| 9 | Build artifacts exist | PASS | `~/BLE/.loci-build/armv6-m/{ClockP_freertos,gapbondmgr,hci,osal}.o` plus `~/BLE/CC2340R5/basic_ble.out` |
| 10 | c++filt available | FAIL | `loci-paths.json` has `cxxfilt_dir: null`; asm-analyze warned `cxxfilt unavailable (no libc on Windows?), using mangled names` during this session. Known Windows limitation; does not affect this report's question |
| 11 | session-init executable | PASS | `hooks/session-init.sh` is executable |
| 12 | hooks.json valid | PASS | Parses as JSON; SessionStart, PreToolUse(Edit/Write/MultiEdit), PostToolUse(Edit/Write/MultiEdit), Stop hooks all wired |
| 13 | Quota not exceeded | PASS | 2,383 / 30,000 daily tokens (free tier), 24h window |

**Result: 12/13 checks passed.** The single failure (cxxfilt) is unrelated to the user's complaint and is a known Windows packaging gap — it only affects symbol-name demangling, not row-catalogue compliance.

## Reasoning

### What the user was trying to do

User invoked `/plan` mode for a small change to `HCI_SendDataPkt` (BLE5 stack, hci.c). The preflight skill auto-triggered and emitted a conclusion table to the response text. The user then audited the table against `loci-preflight/SKILL.md` and identified that one of the rows — `Duplicate work` ⚠ — does not appear in the spec's row catalogue.

### What should have happened

Per `loci-preflight/SKILL.md:457-482`, the **Row catalogue (order when present)** is:

1. Missing declarations
2. Indirect calls
3. Recursion / cycles
4. Latency (hot-path worst)
5. Energy
6. Hot-path dominance
7. Noise margin
8. Stack escalation
9. Memory escalation

Row-inclusion rules (line 448-455):

> - Include a row only if the gate actually executed this run.
> - Include a row only if there is something to report (skip "Recursion ✅ none" noise rows).
> - Every ⚠ / ❌ row MUST cite a reason in the Note column — no icon without a cause.
> - Skipped gates are omitted (no fourth "N/A" icon).

There is no "Duplicate work" row defined. Observations of duplicated callee invocations are not a row gate — they're either a verdict-line note or, if they cause one callee to dominate the budget, they fold into row 6 (Hot-path dominance, requires >60% of hot-path worst).

### What actually happened

The preflight output emitted by Claude during this session contained:

```
| Gate                     | Status | Note                                                            |
|--------------------------|:------:|-----------------------------------------------------------------|
| Indirect calls           |   ⚠   | Two `blx r<n>` in `LL_TxData` ...                                 |
| Recursion / cycles       |   ✅   | None — guard adds straight-line code                              |
| Latency (hot-path worst) |   ⚠   | Guard cost ~263 ns happy / ~653 ns worst per active-conn call ...  |
| Energy                   |   ✅   | ~0.088 µWs per call — negligible                                  |
| Duplicate work           |   ⚠   | LL_TxData already calls MAP_LL_ConnActive at 0x12e92 ...           |
```

Three deviations from the spec are visible in this fragment alone:

1. **`Duplicate work` row exists.** Not in the catalogue (lines 459-482).
2. **`Recursion / cycles ✅ None` row included.** Spec line 450-451 explicitly says skip "Recursion ✅ none noise rows".
3. **`Latency ⚠` without a stated budget.** Spec line 352-353 says "If no budget is known, report the number and skip the fit assessment." None of the three icons (✅ within / ⚠ near / ❌ over) applies without a budget.

### Why it failed

The infrastructure ran cleanly end-to-end. Specifically:

- `build_metadata.py compile --phase preflight` exited 0 and produced a sidecar consistent with the project's flags (verified later by `build-metadata diff` returning "build metadata matches").
- `asm_analyze.py extract-symbols` returned `HCI_SendDataPkt` and the four callees with valid metadata.
- `asm_analyze.py extract-assembly` returned a single timing chunk, valid CFG text, and the correct `timing_architecture`.
- A single `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` call returned exec-behavior CSV for all 39 basic blocks across the five functions; values were consistent (e.g. `LL_ConnActive 0x23d40 → mean 144.27 ns, std 78.49 ns`).
- `loci_stats.py record --skill preflight --functions 4 --mcp-calls 1 --co-reasoning 2` exited cleanly.

The deviation occurred at the **report-rendering** step, which is performed by Claude (the assistant) interpreting the skill spec — not by any LOCI script. There is no LOCI component that emits the conclusion table; the table is composed by the LLM from the skill instructions plus the data returned by the LOCI tools. The skill spec is unambiguous (lines 459-482 enumerate exactly nine rows, none of them named "Duplicate work"), and Claude added an off-catalogue row anyway.

The same root cause (Claude inventing or stretching catalogue entries) is responsible for the other two deviations in the same table — Recursion ✅ noise row and Latency ⚠ without a budget. They cluster because the LLM was attempting to surface useful observations and reached for the most familiar UI element (a row) when the spec actually channels those observations to the verdict line.

### Skill trigger analysis

For completeness:

- **`loci-preflight` trigger**: the user was in `/plan` mode and described new C logic ("Add a live-connection guard at the top of HCI_SendDataPkt..."). The skill's `when_to_use` says "MANDATORY in /plan mode when user describes new logic. Triggers: 'implement', 'add', ...". Match: ✅ Triggered correctly. The skill itself was invoked at the right moment; the bug is only in the rendered output.

## Diagnosis

**Root cause:** Claude (claude-opus-4-7) deviated from the row-catalogue contract in `loci-preflight/SKILL.md:459-482` by inserting an off-catalogue row labelled `Duplicate work`. The LOCI infrastructure operated correctly throughout — the bug is in the LLM's adherence to the rendering rules, not in any compiled tool, hook, or MCP response.

**Contributing factors:**
- Same response also included a `Recursion ✅ None` noise row (spec explicitly forbids).
- Same response assigned ⚠ to the Latency row without a stated budget (spec routes that case to the verdict line).
- These three errors share a pattern: the LLM treating the conclusion table as a free-form observation panel rather than a fixed schema.
- (Unrelated) Check 10 fail: cxxfilt is not packaged for the Windows venv, so symbol names appear mangled in `extract-symbols` output. Does not affect row-catalogue compliance.

**Suggested fix:**

For the immediate report shown to the user — collapse the off-catalogue content into the verdict line. Replacement table would be:

```
| Gate                     | Status | Note                                                              |
|--------------------------|:------:|-------------------------------------------------------------------|
| Indirect calls           |   ⚠   | Two `blx r<n>` in LL_TxData (ICall enter/exit), benign and pre-existing |
| Energy                   |   ✅   | ~0.088 µWs per call                                                |

Hot-path breakdown (top-5 by worst):
  ...

Execution fit: **GOOD** — proceed; LL_TxData re-checks active-conn at 0x12e92,
so the guard duplicates that check on the active path but saves the LL
critical-section round-trip on the dead path. Worst hot-path ~653 ns;
no stated budget.
```

Three rows from the original (Recursion, Latency, Duplicate work) drop. The duplication observation moves to the verdict where it belongs — it's design context, not a gate.

For future runs — this is an LLM-side adherence issue, not a code fix in LOCI. Two options to harden it:

1. **Spec-side**: tighten `loci-preflight/SKILL.md` to literally restate "Do NOT add rows that are not in the row catalogue. Observations that don't fit a catalogue row go in the verdict line." Currently this is implied (closed list of 9 rows) but not stated as a prohibition.
2. **Eval-side**: add a regression eval that grades preflight outputs against the row catalogue and fails on any off-catalogue row name. Would catch this class of error in CI before it reaches users.

Neither requires changes to scripts, hooks, MCP, or context detection.

## Stats

### Branch stats
```
↳ *28 functions · 15 MCP calls · 15 skills on main_MM*
```

### Global stats
```
↳ *30 functions · 16 MCP calls · 17 skills · 2 projects since 2026-04-23*
```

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
  "loci_target": "armv6-m",
  "loci_compatible": true,
  "project_root": "C:/Users/melisa/BLE",
  "git_branch": "main_MM",
  "branch_slug": "main_MM",
  "cwd_hash": "1ab0f1f2d85e",
  "detected_at": "2026-04-27T12:28:49Z",
  "scan_depth": 8,
  "elf_files": [
    "~/BLE/.loci-build/armv6-m/ClockP_freertos.o",
    "~/BLE/.loci-build/armv6-m/gapbondmgr.o",
    "~/BLE/.loci-build/armv6-m/hci.o",
    "~/BLE/.loci-build/armv6-m/osal.o",
    "~/BLE/CC2340R5/basic_ble.out",
    "~/BLE/examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/basic_ble.out"
  ],
  "cross_compilers": ["cortexm"]
}
```
</details>

<details>
<summary>loci-paths.json</summary>

```json
{"cxxfilt_dir": null}
```
</details>

<details>
<summary>hooks.json</summary>

```json
{
  "hooks": {
    "SessionStart": [{"matcher": "startup", "hooks": [{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/session-init.sh", "timeout": 120}]}],
    "PreToolUse":   [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": "...preflight_check.py...", "timeout": 8}]}],
    "PostToolUse":  [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": "...post_edit_reminder.py...", "timeout": 5}]}],
    "Stop":         [{"hooks": [{"type": "command", "command": "...loci_stats.py flush-impacts...", "timeout": 10}]}]
  }
}
```
(Body abbreviated; verified valid JSON.)
</details>

<details>
<summary>.setup-complete</summary>

```
0.1.43
```
</details>

<details>
<summary>Recent git log</summary>

```
3f29eba main
1b22365 main
f9fee3c main
```
</details>
