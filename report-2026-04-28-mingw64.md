# LOCI Diagnostic Report

Generated: 2026-04-28 09:40:51 UTC

## Versions

| Component     | Version                                                            |
|---------------|--------------------------------------------------------------------|
| Claude Code   | 2.1.121                                                            |
| Claude model  | claude-opus-4-7                                                    |
| LOCI plugin   | 0.1.43                                                             |
| OS            | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 x86_64  |

## User Description

For the 4th bug surfaced in the prior audit — **Preflight scope when no
callees exist.** The preflight skill ran successfully on `ClockP_construct`
and produced an apparently-clean GOOD verdict, but the analysis was
substantively misaligned with the skill's stated contract: the skill is
defined to analyze "callees of the new code," but the new code (a single
`if (clockFxn == NULL) return NULL;` guard) calls nothing. The skill text
gives no instruction for this case, and the run nevertheless proceeded by
silently substituting the modified function for "the callees" — a defensible
but undocumented interpretation. This is filed as a **specification bug**
in `loci-preflight/SKILL.md`, not an environmental failure.

## Environment

| Field         | Value                                                          |
|---------------|----------------------------------------------------------------|
| Project root  | C:/Users/melisa/BLE                                            |
| Git branch    | main_MM                                                        |
| Compiler      | tiarmclang                                                     |
| Build system  | ccs+make                                                       |
| Architecture  | armv6-m                                                        |
| LOCI target   | armv6-m                                                        |
| MCP status    | disconnected at report time (was connected during preflight)   |
| asm-analyze   | ~/.claude/plugins/cache/loci/loci/0.1.43/lib/asm_analyze.py    |
| venv python   | ~/.claude/plugins/cache/loci/loci/0.1.43/.venv/Scripts/python.exe |

## Diagnostics Checklist

| # | Check                       | Status | Detail                                                                            |
|---|-----------------------------|--------|-----------------------------------------------------------------------------------|
| 1 | MCP tools visible           | FAIL   | `mcp__plugin_loci_loci__get_assembly_block_exec_behavior` listed as disconnected at report time. WAS connected during the preflight + post-edit runs earlier this session — analysis itself ran cleanly. |
| 2 | Session context exists      | PASS   | `~/.loci/state/project-context-1ab0f1f2d85e.json` present, contains `project_root`. |
| 3 | Compiler detected           | PASS   | `compiler: "tiarmclang"`.                                                         |
| 4 | Architecture detected       | PASS   | `architecture: "armv6-m"`.                                                        |
| 5 | LOCI target supported       | PASS   | `loci_target: "armv6-m"` — Cortex-M0+, in supported set.                          |
| 6 | Python venv working         | PASS   | Python 3.12.13 in plugin venv, exit 0.                                            |
| 7 | asm-analyze installed       | PASS   | `from loci.service.asmslicer import asmslicer` exit 0.                            |
| 8 | Setup complete              | PASS   | `.setup-complete` present, contents `0.1.43`.                                     |
| 9 | Build artifacts exist       | PASS   | 4 `.o` files in `.loci-build/armv6-m/` (ClockP_freertos, gapbondmgr, hci, osal).  |
| 10| c++filt available           | FAIL   | `loci-paths.json` has `cxxfilt_dir: null`; `c++filt` not on PATH. asm-analyze emits the warning `"cxxfilt unavailable (no libc on Windows?), using mangled names"` — non-fatal but degrades demangling. |
| 11| session-init executable     | PASS   | `hooks/session-init.sh` is `-x`.                                                  |
| 12| hooks.json valid            | PASS   | Parses as JSON; SessionStart, PreToolUse Edit\|Write\|MultiEdit, PostToolUse, Stop all wired. |
| 13| Quota not exceeded          | FAIL   | MCP not connected at report time — cannot check quota. Quota was not the root cause of any observed failure during the run. |

**Result: 10/13 checks passed.** Failures (#1, #13) reflect MCP disconnection
*after* the preflight ran, not during. Failure (#10) is a known pre-existing
Windows degradation of demangling, not relevant to this bug.

## Reasoning

### What the user was trying to do

The user wanted a preflight analysis before adding a NULL-pointer guard to
`ClockP_construct` in
`simplelink-lowpower-f3-sdk/kernel/freertos/dpl/ClockP_freertos.c`.
The proposed change:

```c
ClockP_Handle ClockP_construct(ClockP_Struct *clockP, ClockP_Fxn clockFxn,
                               uint32_t timeout, ClockP_Params *params)
{
    if (clockFxn == NULL)            // ← new guard
    {
        return NULL;
    }
    /* existing body */
}
```

The new code's call set is **∅**. It invokes no functions. There are no
callees to extract assembly for, no callees to send to the LOCI MCP for
timing/energy.

### What should have happened

The preflight skill should either:
(a) explicitly handle the "no-callees, modifying existing function" case
    by documenting that the modified function itself becomes the analysis
    target (with a clear renaming of "callees" → "analysis targets"); or
(b) explicitly bail out and tell the user that preflight does not apply
    when the proposed change has no callees, with a suggestion to use
    post-edit (which compares pre/post `.o` directly) instead.

Neither path is currently in the skill text.

### What actually happened

The skill ran and silently substituted `ClockP_construct` (the function
*being modified*) for "the callees" without acknowledging the substitution
in the report. The user only learned about this mismatch when the cumulative
audit was later compared back against `SKILL.md` — at which point the
silent-substitution behavior surfaced as Issue #4 in the audit. Specifically:

- `extract-assembly` was called with `--functions ClockP_construct`,
  treating the modified function as a callee of itself.
- `get_assembly_block_exec_behavior` returned timings for the function's
  own basic blocks.
- The footer reported `N=1 callees` even though strictly there were 0
  callees of the *new code*.

The numerical analysis itself was sound. The problem is contractual: the
skill's output asserts something the skill text didn't actually request.

### Why it failed

This is not an environmental failure. All of the dependencies in the
chain were healthy at run time:

```
hooks → setup → venv → asm-analyze → project-context → MCP → compilation → analysis
   ✅      ✅      ✅         ✅              ✅            ✅         ✅            ✅
```

The failure is in `loci-preflight/SKILL.md` itself. Three concrete gaps:

1. **`SKILL.md:5–6` (description)**: "Execution-aware preflight analysis on
   existing **callees** using compiled artifacts." The whole skill is framed
   around analyzing callees of code-yet-to-be-written.

2. **`SKILL.md:216–217` (Step 2 goal)**: "The goal is to analyze existing
   compiled callees — functions the new code will invoke — before writing
   anything." This is the operative directive, and it has no "if there are
   no callees, do X" branch.

3. **`SKILL.md:475–477` (Noise margin row)** and **`SKILL.md:268–272` (`.o.prev`
   delta)**: these *imply* the modify-an-existing-function flow is supported,
   because they reference the pre-edit baseline. But the imports of "modify
   support" never reach back to Step 2 — they live only in the output table.

   Net effect: Step 2 is callee-extraction-only, but Steps 5–6 act as if a
   modified-function delta will be present. When the user's edit is a
   no-callee modification, Step 2 has no defined behavior and the LLM is left
   to improvise.

### Skill trigger analysis

Trigger conditions (`when_to_use`): "MANDATORY in /plan mode when user
describes new logic. Triggers: 'implement', 'add', 'write a function', 'new
feature', 'how should I'."

The user's prompt was: *"Implement a guard in ClockP_construct in
$LOCI_TEST_BLE_ROOT/kernel/freertos/dpl/ClockP_freertos.c so it returns NULL
immediately if clockFxn is NULL, before any timer setup occurs."*

- Plan mode: **active** (user invoked `/plan`).
- Trigger word "Implement": **matched**.
- Skill should fire: **yes**, and it did.

The trigger logic is correct. The fault is downstream — the skill fires for
"implement a guard" but the skill body assumes "implement = adding new
function calls," which a guard does not do.

## Diagnosis

**Root cause:** `loci-preflight/SKILL.md` defines its analysis target as
"callees of the new code" (SKILL.md:216–217) but does not define behavior
when the new code introduces no callees — a very common shape of edit
(early-return guards, parameter validation, branch elision, simple
refactors). The skill silently degrades to analyzing the function under
modification, which is a defensible interpretation but undocumented and
produces a footer that misrepresents what was measured (`N callees` when
the true number is 0).

**Contributing factors:**
- The skill mentions `.o.prev` and `Noise margin` in the output section,
  which signals partial awareness that modifications are in scope, but the
  Step 2 extraction logic is never updated to match that awareness.
- The footer template (`<N> callees`) hard-codes the noun "callees" — even
  if Step 2 were updated to support modify-only edits, the footer would
  still need a different label (`functions`, `targets`, etc.) to be honest.
- No example in the SKILL.md illustrates a modify-only edit, so neither a
  human reader nor an LLM gets a worked reference for the case.

**Suggested fix:**

1. **Add a Step 2 case-split.** Right after the existing "The goal is to
   analyze existing compiled callees…" sentence at SKILL.md:216, insert:

   > **Two analysis modes:**
   > - **Authoring new logic** — the analysis target is the set of callees
   >   the new code will invoke. Extract assembly for each callee. The
   >   modified function (if any) is *not* re-extracted.
   > - **Modifying existing logic** with no new callees (guards,
   >   validation, refactors that don't change the call set) — the
   >   analysis target is the function being modified. Extract assembly
   >   for it from the current `.o`. If `.o.prev` exists, also extract
   >   from `.o.prev` so the Noise margin row can compare.
   > - **Modifying existing logic** *with* new callees — extract both the
   >   modified function and the new callees.

2. **Rename `<N> callees`** in the footer (SKILL.md:620, 670) to
   `<N> targets` or split into `<callees>+<modified>`, and update the
   examples accordingly. The current label promises something the skill
   cannot honestly deliver in the modify-only case.

3. **Add a worked example** for a no-callees guard insertion (mirroring
   the "Connection_tx_linkEstablished" clean-run example at SKILL.md:534–545
   but for a guard-style modification). The example should show:
   - Single target = the modified function
   - Noise margin row populated (since `.o.prev` exists when preflight is
     re-run, though for the very first preflight on a function `.o.prev`
     will not exist — call this out explicitly).
   - Footer reading `1 target` (or chosen replacement noun) rather than
     `1 callees`.

4. **Cross-link with post-edit.** The post-edit skill already handles
   the modify-with-baseline case correctly via `diff-elfs` and pre/post
   timing. Preflight could explicitly defer to post-edit for the
   modify-only-no-callees case if the team prefers a stricter scope split:

   > If your edit introduces no new callees, the change cannot be
   > meaningfully analyzed before writing the code. Skip preflight and
   > rely on the mandatory post-edit pass to surface any timing or
   > control-flow regression.

   This is the cleaner of the two fixes — it keeps preflight semantically
   focused on *forward-looking* analysis and avoids overloading "callee."

## Stats

### Branch stats

```
28 functions · 15 MCP calls · 15 skills on main_MM
```

### Global stats

```
30 functions · 16 MCP calls · 17 skills · 2 projects since 2026-04-23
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
  "source_files": [],
  "binaries": [],
  "elf_files": [
    "~/BLE/.loci-build/armv6-m/ClockP_freertos.o",
    "~/BLE/.loci-build/armv6-m/gapbondmgr.o",
    "~/BLE/.loci-build/armv6-m/hci.o",
    "~/BLE/.loci-build/armv6-m/osal.o",
    "~/BLE/CC2340R5/basic_ble.out",
    "~/BLE/examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/basic_ble.out"
  ],
  "build_dirs": ["[~/BLE/... 39 entries truncated for brevity]"],
  "asm_files": [],
  "cross_compilers": ["cortexm"],
  "loci_compatible": true,
  "loci_target": "armv6-m",
  "detected_at": "2026-04-27T12:28:49Z",
  "scan_depth": 8,
  "project_root": "C:/Users/melisa/BLE",
  "git_branch": "main_MM",
  "branch_slug": "main_MM",
  "cwd_hash": "1ab0f1f2d85e"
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
      { "matcher": "startup",
        "hooks": [{ "type": "command",
                    "command": "${CLAUDE_PLUGIN_ROOT}/hooks/session-init.sh",
                    "timeout": 120 }] }
    ],
    "PreToolUse": [
      { "matcher": "Edit|Write|MultiEdit",
        "hooks": [{ "type": "command",
                    "command": "[venv-py] $CLAUDE_PLUGIN_ROOT/hooks/preflight_check.py",
                    "timeout": 8,
                    "statusMessage": "LOCI — execution-aware analysis..." }] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write|MultiEdit",
        "hooks": [{ "type": "command",
                    "command": "[venv-py] $CLAUDE_PLUGIN_ROOT/hooks/post_edit_reminder.py",
                    "timeout": 5 }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command",
                    "command": "[venv-py] $CLAUDE_PLUGIN_ROOT/lib/loci_stats.py flush-impacts",
                    "timeout": 10 }] }
    ]
  }
}
```
</details>

<details>
<summary>.setup-complete</summary>

0.1.43
</details>

<details>
<summary>Recent git log</summary>

```
3f29eba main
1b22365 main
f9fee3c main
```
</details>
