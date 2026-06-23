# LOCI Diagnostic Report — Footer Form Rendered Expanded Instead of Compact

Generated: 2026-04-27 15:28:22 UTC

## Versions

| Component | Version |
|-----------|---------|
| Claude Code | 2.1.119 (Claude Code) |
| Claude model | claude-opus-4-7 |
| LOCI plugin | 0.1.43 |
| OS | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 2025-03-03 17:26 UTC x86_64 Msys |

## User Description

> "Footer's expanded form rendered."

User flagged that the preflight footer for `HCI_SendDataPkt` rendered as the multi-line expanded box:

```
─── LOCI · preflight ───────────────────
  4 functions · 1 MCP call · 2 co-reasoning
  Verdict: GOOD — proceed; latency row flagged for visibility, not a block
────────────────────────────────────────
```

…when, given the run state, the spec's compact form was the appropriate choice:

```
✅ LOCI preflight · 3 callees · fit GOOD
```

User wants to know whether this is a LOCI infrastructure bug, a spec ambiguity, or a Claude rendering bug.

## Environment

| Field | Value |
|-------|-------|
| Project root | C:/Users/melisa/BLE |
| Git branch | main_MM |
| Compiler | tiarmclang |
| Build system | ccs+make |
| Architecture | armv6-m |
| LOCI target | armv6-m → CortexM0P |
| MCP status | connected (verified earlier this session) |
| asm-analyze | ~/.claude/plugins/cache/loci/loci/0.1.43/lib/asm_analyze.py |
| venv python | ~/.claude/plugins/cache/loci/loci/0.1.43/.venv/Scripts/python.exe (Python 3.12.13) |

## Diagnostics Checklist

| # | Check | Status | Detail |
|---|-------|--------|--------|
| 1 | MCP tools visible | PASS | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` invoked successfully earlier this session |
| 2 | Session context exists | PASS | `~/.loci/state/project-context-1ab0f1f2d85e.json` present |
| 3 | Compiler detected | PASS | `tiarmclang` |
| 4 | Architecture detected | PASS | `armv6-m` |
| 5 | LOCI target supported | PASS | `armv6-m` ∈ {aarch64, armv7e-m, armv6-m, tc399} |
| 6 | Python venv working | PASS | Python 3.12.13 |
| 7 | asm-analyze installed | PASS | `from loci.service.asmslicer import asmslicer` succeeded |
| 8 | Setup complete | PASS | `.setup-complete` = `0.1.43` |
| 9 | Build artifacts exist | PASS | `~/BLE/.loci-build/armv6-m/{ClockP_freertos,gapbondmgr,hci,osal}.o` + `~/BLE/CC2340R5/basic_ble.out` |
| 10 | c++filt available | FAIL | `loci-paths.json` has `cxxfilt_dir: null`; known Windows packaging gap, unrelated to footer rendering |
| 11 | session-init executable | PASS | `hooks/session-init.sh` is executable |
| 12 | hooks.json valid | PASS | Parses as JSON |
| 13 | Quota not exceeded | PASS | 2,383 / 30,000 daily tokens (free tier) |

**Result: 12/13 checks passed.** The single failure (cxxfilt) is unrelated to the footer-rendering question.

## Reasoning

### What the user was trying to do

User audited the preflight skill output against `loci-preflight/SKILL.md`, specifically the footer-rendering rules at lines 614-657. They want to know why the LLM picked the expanded multi-line form when the run state did not match the spec's expansion triggers.

### What should have happened — the spec rules

`loci-preflight/SKILL.md:614-630` defines the **compact-by-default** form:

```
### Render the footer — compact by default

One line. Icon-led, no surrounding bars, middle-dot separators, spaces
around any `→` arrow:

<icon> LOCI preflight · <N> callees · fit <GOOD|ADJUST|STOP>
```

Lines 649-657 define when to **expand**:

```
### Expand when...

Replace the compact form with the expanded multi-line form if **any**
of the following is true:
- Verdict is `⚠ ADJUST PLAN` or `❌ STOP`.
- `N > 1` and the engineer is likely to want per-function detail
  (optional for preflight; safe default: stay compact unless a verdict
  or escalation signal fires).
- MCP returned partial data (some rows skipped) — note it inline.
```

Reading these together — taking the parenthetical override seriously — the rules collapse to:

- ⚠ / ❌ verdict → **must** expand
- Partial MCP → **must** expand
- N > 1 alone → **may** expand, but compact is the safe default unless one of the above also fires

### What this run actually had

Given the session state of the preflight emitted earlier:

| Condition | This run |
|-----------|----------|
| Verdict | `GOOD` |
| MCP partial data | No — single chunk, complete return |
| N > 1 | Yes — 3 callees (`MAP_LL_ConnActive`, `LL_ConnActive`, `LL_TxData`) sent to LOCI |
| Escalation (stack-depth / memory-report) | None |

Only the optional N > 1 trigger fired. With no verdict-driven or partial-MCP-driven trigger, the spec's "safe default: stay compact" rule applies. The correct footer for this run was:

```
✅ LOCI preflight · 3 callees · fit GOOD
```

### What actually happened

I emitted the expanded form:

```
─── LOCI · preflight ───────────────────
  4 functions · 1 MCP call · 2 co-reasoning
  Verdict: GOOD — proceed; latency row flagged for visibility, not a block
────────────────────────────────────────
```

Two issues are visible:

1. **Wrong form.** Expanded instead of compact — violates the safe-default rule.
2. **Wrong N.** I used `4 functions`. Per the spec line 670, `N` = "unique callee functions whose assembly was sent to LOCI." `HCI_SendDataPkt` is the function under analysis, not a callee, so it should not have been counted in N. True N = 3 (`MAP_LL_ConnActive`, `LL_ConnActive`, `LL_TxData`). `MAP_LL_TxData` was requested but absent from the ELF (linker resolved it to `LL_TxData` directly), so it doesn't count either.

### Why it failed

The infrastructure was healthy throughout. Reviewing the dependency chain (`hooks → setup → venv → asm-analyze → project-context → MCP → compilation → analysis`):

- All 12 infrastructure checks pass (cxxfilt aside).
- `build_metadata compile`, `extract-symbols`, `extract-assembly`, MCP exec-behavior, `loci_stats record` all succeeded.
- The data flowing through (CFG, timing CSV, energy values) was correct and used correctly elsewhere in the report body.

The error happened at the **footer-rendering** step, performed by the LLM interpreting the spec's `### Render the footer` and `### Expand when...` sections. There is no LOCI script that emits the footer; the footer is composed by Claude from the rules in those two sections plus the run state.

The cause is twofold:

**A. LLM over-weighted the prescriptive header.** The "Expand when..." section opens with "Replace the compact form with the expanded multi-line form if **any** of the following is true:" — phrasing that reads as prescriptive. The list contains three bullets, and bullet #2 (N > 1) does match this run. A surface-level read of "any → expand" missed the parenthetical inside bullet #2 that demotes it to optional with a compact default.

**B. The spec contains a small phrasing tension.** The header says "any of the following → expand"; bullet #2 then says "(optional for preflight; safe default: stay compact unless a verdict or escalation signal fires)". A literal reading of the header treats N > 1 as a hard trigger; a literal reading of the parenthetical treats it as soft. The tension is resolvable (the parenthetical wins because it's more specific to that bullet), but it requires careful parsing — the kind of reading the LLM didn't perform here.

The N-counting error (4 vs 3) is a separate Claude bug not caused by spec ambiguity — line 670 is unambiguous.

### Skill trigger analysis

Not applicable — `loci-preflight` did trigger correctly for this run. The bug is purely in the rendered output, not in skill invocation.

## Diagnosis

**Root cause:** Claude (claude-opus-4-7) emitted the expanded footer form for a run whose state matched only the optional `N > 1` trigger. The spec's safe-default rule (`SKILL.md:653-655`) directs that compact is the default unless a verdict or escalation signal also fires; neither did. Claude over-weighted the section's prescriptive header ("if any of the following is true") and under-weighted the parenthetical override on the N > 1 bullet. Additionally, the value used for `N` was 4 (counting `HCI_SendDataPkt` itself) instead of the spec-correct 3 (callees only — `SKILL.md:670`).

**Contributing factors:**

- **Spec phrasing tension** at lines 649-657: the "if any → expand" header conflicts with the parenthetical override on the N > 1 bullet. The contradiction is resolvable on careful reading but invites the LLM to grab the prescriptive interpretation.
- **N definition** at line 670 is unambiguous; the off-by-one ("4 functions" vs "3 callees") is a separate Claude bug, not a spec issue.
- (Unrelated) Check 10 fail: cxxfilt missing on Windows venv.

**Suggested fix:**

For the immediate report — the footer should be replaced with the compact form:

```
✅ LOCI preflight · 3 callees · fit GOOD
```

For future runs — three options to harden, in increasing intervention cost:

1. **Spec-side, minimal**: Reword `### Expand when...` to remove the tension. Move the N > 1 case out of the "if any of the following is true" list and into a separate "Expansion is permitted (but not required) when:" section, e.g.:

   ```
   ### Expand when...

   Replace the compact form with the expanded multi-line form if **any**
   of the following is true:
   - Verdict is `⚠ ADJUST PLAN` or `❌ STOP`.
   - MCP returned partial data (some rows skipped) — note it inline.

   ### Expansion permitted (not required) when...
   - `N > 1` and the engineer asked for per-function detail.
   ```

   This makes the rule single-valued at first glance and doesn't require parsing a parenthetical.

2. **Spec-side, alternative**: Drop the N > 1 trigger entirely. Make the rule purely verdict-driven (compact unless verdict ≠ GOOD or partial MCP). Removes the only soft trigger; LLM has nothing to wrestle with.

3. **Eval-side**: Add a regression eval that fails any preflight footer where the form is `expanded` AND verdict = GOOD AND no partial-MCP marker present. Would catch this class of LLM-adherence error in CI without changing the spec.

No infrastructure change required — this is purely an LLM-output-formatting issue. LOCI scripts, hooks, MCP server, and context detection are all healthy.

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
    "SessionStart":  [{"matcher": "startup", "hooks": [{"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/hooks/session-init.sh", "timeout": 120}]}],
    "PreToolUse":    [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": "...preflight_check.py...", "timeout": 8}]}],
    "PostToolUse":   [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": "...post_edit_reminder.py...", "timeout": 5}]}],
    "Stop":          [{"hooks": [{"type": "command", "command": "...loci_stats.py flush-impacts...", "timeout": 10}]}]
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
