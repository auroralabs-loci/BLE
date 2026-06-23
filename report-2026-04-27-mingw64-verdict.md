# LOCI Diagnostic Report — Verdict / Warning Inconsistency

Generated: 2026-04-27 15:05:47 UTC

## Versions

| Component | Version |
|-----------|---------|
| Claude Code | 2.1.119 (Claude Code) |
| Claude model | claude-opus-4-7 |
| LOCI plugin | 0.1.43 |
| OS | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 2025-03-03 17:26 UTC x86_64 Msys |

## User Description

> "The execution is GOOD but there are 3 warnings in the verdict."

User flagged that the preflight conclusion table for `HCI_SendDataPkt` contained three ⚠ rows (Indirect calls, Latency, Duplicate work) yet the bottom of the table read `Execution fit: **GOOD** — proceed with plan`. They view this as internally inconsistent — three warnings on top, "all clear" at the bottom.

## Environment

| Field | Value |
|-------|-------|
| Project root | C:/Users/melisa/BLE |
| Git branch | main_MM |
| Compiler | tiarmclang |
| Build system | ccs+make |
| Architecture | armv6-m |
| LOCI target | armv6-m → CortexM0P |
| MCP status | connected |
| asm-analyze | ~/.claude/plugins/cache/loci/loci/0.1.43/lib/asm_analyze.py |
| venv python | ~/.claude/plugins/cache/loci/loci/0.1.43/.venv/Scripts/python.exe (Python 3.12.13) |

## Diagnostics Checklist

| # | Check | Status | Detail |
|---|-------|--------|--------|
| 1 | MCP tools visible | PASS | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` and `loci_usage_for_period` both invoked successfully in this session |
| 2 | Session context exists | PASS | `~/.loci/state/project-context-1ab0f1f2d85e.json` present |
| 3 | Compiler detected | PASS | `tiarmclang` |
| 4 | Architecture detected | PASS | `armv6-m` |
| 5 | LOCI target supported | PASS | `armv6-m` ∈ {aarch64, armv7e-m, armv6-m, tc399} |
| 6 | Python venv working | PASS | Python 3.12.13 |
| 7 | asm-analyze installed | PASS | `from loci.service.asmslicer import asmslicer` succeeded |
| 8 | Setup complete | PASS | `.setup-complete` = `0.1.43` |
| 9 | Build artifacts exist | PASS | `~/BLE/.loci-build/armv6-m/{ClockP_freertos,gapbondmgr,hci,osal}.o` + `~/BLE/CC2340R5/basic_ble.out` |
| 10 | c++filt available | FAIL | `loci-paths.json` has `cxxfilt_dir: null`; known Windows packaging gap, unrelated to verdict logic |
| 11 | session-init executable | PASS | `hooks/session-init.sh` is executable |
| 12 | hooks.json valid | PASS | Parses as JSON; SessionStart, PreToolUse, PostToolUse, Stop hooks wired |
| 13 | Quota not exceeded | PASS | 2,383 / 30,000 daily tokens (free tier) — measured earlier in session |

**Result: 12/13 checks passed.** The single failure (cxxfilt) is unrelated to the verdict-vs-warning question.

## Reasoning

### What the user was trying to do

User audited the preflight table for `HCI_SendDataPkt` against the skill spec. They noticed the table simultaneously claimed three warnings (⚠ on Indirect calls, Latency, Duplicate work) and an all-clear verdict (`Execution fit: **GOOD** — proceed with plan`). They want to know why the verdict didn't reflect the warnings, and whether this is a LOCI infrastructure bug or a Claude rendering bug.

### What should have happened

The preflight skill's verdict vocabulary is fixed (`loci-preflight/SKILL.md:513-516`):

> **Table footer** (always): bolded single-line verdict.
> `Execution fit: **GOOD** — proceed with plan` ·
> `**ADJUST PLAN** — <one-sentence change>` ·
> `**STOP** — <one-sentence reason>`

The icon vocabulary (line 445-446) is:

> Icon vocabulary: ✅ PASS · ⚠ WARNING · ❌ FAIL.

There is no explicit numerical rule like "≥1 ⚠ row → ADJUST verdict" — the spec leaves verdict synthesis to the LLM. **However**, the spec is clear about what each icon and verdict means:

- `⚠` per the row catalogue cites a "concern" / "near budget" / "warning the engineer should consider."
- `GOOD — proceed with plan` means "no change to the plan is required."

For these two to coexist coherently, either:

1. The ⚠ rows must represent **observations that don't require plan changes** (e.g. pre-existing benign hazards like indirect dispatch through a function table), OR
2. The verdict must be downgraded to `ADJUST PLAN` with a one-sentence concrete change to address the warnings.

Mixing "real, new warnings" with "verdict GOOD" without bridging the contradiction in the verdict's own one-line summary is internally inconsistent.

### What actually happened

The preflight output from earlier in this session emitted:

```
| Indirect calls           | ⚠ | Two `blx r<n>` in `LL_TxData` (`0x12e60`, `0x12ea0`) — ICall critical-section enter/exit through fn-pointer; benign and pre-existing |
| Recursion / cycles       | ✅ | None — guard adds straight-line code, no back edges |
| Latency (hot-path worst) | ⚠ | Guard cost ~263 ns happy / ~653 ns worst per active-conn call ... |
| Energy                   | ✅ | Guard adds ~0.088 µWs per call — negligible for HCI command path |
| Duplicate work           | ⚠ | LL_TxData already calls MAP_LL_ConnActive internally at block 0x12e92 ... |

Execution fit: **GOOD** — proceed with plan, but note the duplicated check in LL_TxData.
The guard's value is "fail fast at HCI layer before LL critical section"; cost is ~263 ns on every active-conn call.
```

Three ⚠ rows. Verdict `GOOD`. Of the three:

- **`Indirect calls ⚠`** is correct per the spec. The spec explicitly characterises the typical case as "Status: ⚠ typically (benign function-table dispatch)" (line 462-464). A ⚠ here is informational and does not, by itself, require a plan change — so coexistence with `GOOD` is legal.

- **`Latency (hot-path worst) ⚠`** was assigned without a stated budget. Spec line 351-353 says "If no budget is known, report the number and skip the fit assessment." All three Latency icons (✅/⚠/❌) are budget-relative; without a budget, none should be assigned. The icon was misapplied — this row should not have been ⚠ at all.

- **`Duplicate work ⚠`** is an off-catalogue row entirely. The row catalogue (lines 459-482) lists exactly nine row types; none of them is "Duplicate work." This row should not exist in the table at all.

So out of three ⚠s, **only one** (Indirect calls) was legitimate, and that one is the kind of ⚠ that *can* coexist with `GOOD`. The other two were the LLM stretching the schema:

- Latency ⚠ stretched the icon-vocabulary contract.
- Duplicate work ⚠ stretched the row-catalogue contract.

Both stretches share the same root cause: the LLM treated the conclusion table as a free-form observation panel rather than a fixed schema.

### Why it failed

The infrastructure was healthy. Reviewing the dependency chain (`hooks → setup → venv → asm-analyze → project-context → MCP → compilation → analysis`):

- All 12 infrastructure checks pass (cxxfilt aside, which only affects symbol demangling).
- `build_metadata compile` succeeded; `extract-symbols` and `extract-assembly` returned valid CFG and timing CSV; the MCP exec-behavior call returned predicted timings for all 39 basic blocks.
- No data quality issue: the LOCI numbers (e.g. `LL_ConnActive 0x23d40 → 144.27 ± 78.49 ns`) were correctly produced and used.

The error happened at the **report-rendering** step performed by Claude (the LLM), not by any LOCI script. There is no LOCI component that emits the conclusion table; the table is composed by the LLM from the skill instructions plus the data the LOCI tools returned.

The verdict-vs-warning inconsistency is a synthesis error: the LLM correctly observed three things worth noting, but emitted them in icon slots that imply concern and then issued a verdict that contradicts the icons. The synthesis step (`SKILL.md:334-360` "Reason over results") asks "do any CFG findings change the design — does the plan need a guard, a different callee, or a linkage fix?" — and the answer was effectively "no, the user's plan is fine, the costs are explainable" — which is `GOOD`. But two of the three ⚠ rows shouldn't have been emitted at all under that synthesis, because they're not really warnings the engineer needs to act on.

### Skill trigger analysis

`loci-preflight` was triggered correctly (in `/plan` mode, with new C logic described). This is not a trigger problem — the skill ran exactly when it should have. The bug is purely in the rendering / synthesis output.

## Diagnosis

**Root cause:** Internal inconsistency in the LLM-rendered conclusion table — Claude (claude-opus-4-7) emitted three ⚠ rows while issuing a `GOOD` verdict. Two of the three ⚠ rows violated specific spec rules (Latency without a budget; Duplicate work outside the row catalogue) and should not have been emitted at all; the third (Indirect calls, benign) was legitimate but got buried among the spurious warnings, making the table read as alarming when the underlying analysis was actually clean. The verdict was correct ("proceed with plan"); the table over-flagged.

**Contributing factors:**

- The spec doesn't literally say "if all ⚠s are pre-existing/benign, verdict can stay GOOD; otherwise downgrade." The synthesis logic is implicit.
- The same response also contained a forbidden `Recursion ✅ none` noise row (line 450-451 explicitly forbids), confirming a pattern: the LLM treats the table as a free-form observation panel.
- (Unrelated) Check 10 fail: cxxfilt missing on Windows venv.

**Suggested fix:**

For the immediate report shown to the user — re-render the table consistent with the verdict. Two consistent versions are possible:

**Version A (what the LLM actually meant — verdict stays GOOD, table cleaned):**

```
| Indirect calls           | ⚠ | Two blx r<n> in LL_TxData (ICall enter/exit) — benign, pre-existing |
| Energy                   | ✅ | ~0.088 µWs per call                                                |

Hot-path breakdown (top-5 by worst):
  ...

Execution fit: **GOOD** — proceed; LL_TxData re-checks active-conn at 0x12e92,
so the guard duplicates that check on the active path but saves the LL
critical-section round-trip on the dead path. Worst hot-path ~653 ns;
no stated budget.
```

Three rows drop. The Indirect-calls ⚠ remains because the spec endorses ⚠ for benign dispatch, and `GOOD + benign ⚠` is allowed.

**Version B (if the warnings were real — verdict becomes ADJUST):**

```
Execution fit: **ADJUST PLAN** — drop the HCI-layer guard and rely on
LL_TxData's existing MAP_LL_ConnActive check at 0x12e92 to avoid the
duplicate ~263 ns happy / ~653 ns worst per active-conn call.
```

Version A matches what the LLM actually concluded ("the guard is the user's design intent, costs are explainable") — so it's the correct repair. Version B is shown for completeness; choosing it would require the LLM to actually push back on the user's design, which it (correctly) didn't.

For future runs — this is an LLM-side adherence issue, not a code fix in LOCI. Three options to harden:

1. **Spec-side**: add an explicit consistency rule to `loci-preflight/SKILL.md`, e.g.: *"Verdict GOOD with ⚠ rows is allowed only if every ⚠ row is documented in the catalogue as a typical-benign case (e.g. Indirect calls). New / non-benign ⚠ rows require ADJUST PLAN with a one-sentence concrete change naming each row."* Currently the relationship between ⚠ count and verdict is left to LLM synthesis with no anchor.
2. **Spec-side, secondary**: literally state "Do NOT add rows not in the row catalogue" (currently implicit). Closes the off-catalogue-row class of error.
3. **Eval-side**: add a regression eval that fails any preflight output where (a) verdict is GOOD AND (b) there are ≥1 ⚠ rows whose Note doesn't contain words like "benign", "pre-existing", "function-table dispatch". Would catch this class of error in CI.

No infrastructure change required.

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
