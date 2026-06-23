# LOCI Diagnostic Report

Generated: 2026-04-28 09:52:17 UTC

## Versions

| Component     | Version                                                            |
|---------------|--------------------------------------------------------------------|
| Claude Code   | 2.1.121                                                            |
| Claude model  | claude-opus-4-7                                                    |
| LOCI plugin   | 0.1.43                                                             |
| OS            | MINGW64_NT-10.0-26200 DESKTOP-73R7GCS 3.5.7-463ebcdc.x86_64 x86_64  |

## User Description

Bug #11 from the prior audit — **Post-edit footer trend-line has no defined
fallback for the first-measurement case.** `loci-post-edit/SKILL.md:476–489`
mandates rendering the footer by parsing `loci_stats.py trend-line` output
into `<fn> · <pre> → <post> ns (<±pct>, <N> edits)`. The script returns
**empty stdout, exit 0** when there is no prior measurement on the branch
(or no record at all for the function). The spec defines no fallback render
for that case, leaving the LLM to improvise. In this session the post-edit
run on `ClockP_construct` was the first measurement, so I rendered an
ad-hoc string `— → 1506 ns (first measurement, baseline recorded)` that is
nowhere in the spec.

## Environment

| Field         | Value                                                          |
|---------------|----------------------------------------------------------------|
| Project root  | C:/Users/melisa/BLE                                            |
| Git branch    | main_MM                                                        |
| Compiler      | tiarmclang                                                     |
| Build system  | ccs+make                                                       |
| Architecture  | armv6-m                                                        |
| LOCI target   | armv6-m                                                        |
| MCP status    | disconnected at report time (was connected during post-edit)   |
| asm-analyze   | ~/.claude/plugins/cache/loci/loci/0.1.43/lib/asm_analyze.py    |
| venv python   | ~/.claude/plugins/cache/loci/loci/0.1.43/.venv/Scripts/python.exe |

## Diagnostics Checklist

| # | Check                       | Status | Detail                                                                            |
|---|-----------------------------|--------|-----------------------------------------------------------------------------------|
| 1 | MCP tools visible           | FAIL   | Disconnected at report time. Was connected during the post-edit run earlier this session — analysis itself succeeded. |
| 2 | Session context exists      | PASS   | `~/.loci/state/project-context-1ab0f1f2d85e.json` present.                        |
| 3 | Compiler detected           | PASS   | `compiler: "tiarmclang"`.                                                         |
| 4 | Architecture detected       | PASS   | `architecture: "armv6-m"`.                                                        |
| 5 | LOCI target supported       | PASS   | `loci_target: "armv6-m"` (Cortex-M0+).                                            |
| 6 | Python venv working         | PASS   | Python 3.12.13, exit 0.                                                           |
| 7 | asm-analyze installed       | PASS   | `from loci.service.asmslicer import asmslicer` exit 0.                            |
| 8 | Setup complete              | PASS   | `.setup-complete` present, contents `0.1.43`.                                     |
| 9 | Build artifacts exist       | PASS   | 4 `.o` files in `.loci-build/armv6-m/` plus a `.o.prev` baseline.                 |
| 10| c++filt available           | FAIL   | `cxxfilt_dir: null`; `c++filt` not on PATH. Pre-existing Windows degradation.     |
| 11| session-init executable     | PASS   | `hooks/session-init.sh` is `-x`.                                                  |
| 12| hooks.json valid            | PASS   | Valid JSON; SessionStart, PreToolUse, PostToolUse, Stop hooks all wired.          |
| 13| Quota not exceeded          | FAIL   | MCP not connected at report time. Was not the cause of any observed failure during the run. |

**Result: 10/13 checks passed.** Failures (#1, #13) reflect MCP
disconnection *after* post-edit ran. (#10) is unrelated. None are causes
of this bug.

## Reasoning

### What the user was trying to do

Run `loci-post-edit` on `ClockP_construct` after inserting a NULL-pointer
guard at the top of the function. The skill ran end-to-end:

- `build-metadata compile` succeeded
- `build-metadata diff` returned exit 0 (parity match)
- `diff-elfs` flagged `ClockP_construct` as `modified`, similarity 0.456
- `extract-assembly` produced both pre and post CFG/timing chunks
- MCP `get_assembly_block_exec_behavior` returned timing/energy for both
- Worst path 1338 → 1506 ns (+12.6%), Happy 584 → 708 ns (+21.2%),
  Energy 0.184 → 0.193 µWs (+5.0%)
- Verdict: ⚠ CAUTION (acceptable)

The numerical analysis was sound. The issue surfaced only at footer
rendering.

### What should have happened

Per `SKILL.md:472–489`, the footer is rendered by parsing
`loci_stats.py trend-line` output:

```
<icon> LOCI post-edit · <fn> · <pre> → <post> ns (<±pct>, <N> edits)
```

For a CAUTION verdict, the spec at `SKILL.md:509–511` says to expand the
footer to the multi-line `─── LOCI · post-edit ───` block, with a
`↳ trend: <trend-line-output>` line per function. Either form depends on
`trend-line` returning a parseable scalar.

### What actually happened

I called the trend-line script:

```
$ <venv-py> <plugin-dir>/lib/loci_stats.py trend-line \
      --context-file <project-context> \
      --function ClockP_construct
$ echo $?
0
```

**Stdout: empty.** Exit code: 0. Re-verified at report time:

```
$ <venv-py> ... trend-line --function ClockP_construct
$ echo $?
0    # still empty
$ <venv-py> ... trend-line --function NonexistentFunction_xyz
$ echo $?
0    # also empty — same behavior for unknown function
```

The script does not differentiate "function exists with one measurement
(insufficient for a trend)" from "function never recorded." Both produce
identical empty output and exit 0.

The spec offers no template, no sentinel, no fallback string for an empty
result. The skill text at SKILL.md:474–479 reads:

> *"The `trend-line` output is the primary scalar — parse it into
> `<fn> · <pre> → <post> ns (<±pct>, <N> edits)`"*

There is no `<pre>` to parse. There is no `<±pct>` because there is no
delta. `<N edits>` is ambiguous — is it lifetime edits (1, the current one)
or prior edits (0)? The spec doesn't say.

I improvised:

```
✅ LOCI post-edit · ClockP_construct · — → 1506 ns (first measurement, baseline recorded)
```

That string is **not in the spec**. It also compounds with the separate
bug #5 (icon should have been ⚠ for the CAUTION verdict, not ✅) and
the separate bug #6 (footer should have been the EXPANDED form for
CAUTION).

### Why it failed

Not an environmental failure. Dependency chain healthy at run time:

```
hooks → setup → venv → asm-analyze → project-context → MCP → compilation → analysis
   ✅      ✅      ✅         ✅              ✅            ✅         ✅            ✅
```

The failure is in `loci-post-edit/SKILL.md`. Three concrete gaps:

1. **`SKILL.md:475–479` (the parse rule)** assumes a non-empty trend-line
   string. There's no "if empty, render X" branch.

2. **`SKILL.md:486–490` (the worked example)** shows
   `Connection_ConnEventHandler · 1815 → 1498 ns (-17%, 2 edits)` — a
   second-or-later measurement. There is no example for `N=1` (first
   measurement).

3. **`SKILL.md:519–525` (the expanded form template)** also uses the
   trend-line output verbatim:
   ```
   ↳ trend: <trend-line-output>
   ```
   Empty `<trend-line-output>` would render as
   `↳ trend:` with nothing after it. The spec doesn't say whether to
   omit the line, render a placeholder, or substitute a fallback.

4. **`loci_stats.py trend-line` itself** silently emits nothing on
   no-history. A simple sentinel like `<fn> · — → <current> ns (baseline, 1 edit)`
   from the script side would make the LLM-side fallback unnecessary.

### Skill trigger analysis

The post-edit skill triggered correctly:

- Trigger condition (`when_to_use`): "MANDATORY after any
  Edit/Write/MultiEdit to C/C++/Rust source (.c,.cc,.cpp,.cxx,.h,.hpp,.hxx,.rs)."
- Edit was made to `ClockP_freertos.c` (a `.c` file). **Match.**
- Skill fired via PostToolUse hook + explicit invocation. **Correct.**

The trigger logic and the skill's analysis path are both correct. The
fault is purely in the footer-rendering contract for the no-prior-history
case.

## Diagnosis

**Root cause:** `loci-post-edit/SKILL.md:476–489` mandates that the footer
be rendered by parsing the output of `loci_stats.py trend-line`, and that
output is **empty** for any function on its first measurement on a branch
or for any function with no history. The spec defines no fallback render
for empty trend-line output, and `trend-line` itself emits no sentinel
or placeholder. The LLM is forced to improvise, producing inconsistent
footers across runs.

**Contributing factors:**

- Spec compounds with two adjacent bugs: the icon-must-mirror-verdict rule
  (SKILL.md:482–483) and the expanded-form-on-CAUTION rule
  (SKILL.md:509–511). When the trend-line is empty *and* the verdict is
  CAUTION, the LLM has to improvise the entire footer line, not just one
  field.
- The expanded form (SKILL.md:519–525) embeds the trend-line output
  verbatim with an arrow prefix `↳ trend:`, so an empty trend-line
  produces an orphaned arrow.
- No worked example in the spec covers `N edits = 1`. Every example shows
  a function with at least two prior measurements.

**Suggested fix:**

1. **Define a sentinel in `loci_stats.py trend-line`.** When no prior
   record exists for a function, emit a non-empty, parseable string. For
   example:

   ```
   ClockP_construct · baseline · 1 edit
   ```

   Or a structured form the LLM can match-case on:

   ```
   <fn> · baseline · <N> edit(s)        # first measurement
   <fn> · <pre> → <post> ns (<±pct>, <N> edits)   # second-or-later
   ```

   With the sentinel coming from the script, the LLM never has to
   improvise.

2. **Add a fallback render rule to SKILL.md.** Insert after the parse
   rule at SKILL.md:479:

   > **First-measurement fallback:** When `trend-line` returns the
   > `baseline` sentinel (or empty stdout, for backward compat), render
   > the footer as:
   >
   > ```
   > <icon> LOCI post-edit · <fn> · <current_worst> ns (baseline, 1 edit)
   > ```
   >
   > For the expanded form, render `↳ trend: <fn> · baseline · 1 edit`
   > and omit the `<pre> → <post>` arrow.

3. **Add a first-measurement worked example** alongside SKILL.md:488–490:

   ```
   ✅ LOCI post-edit · ClockP_construct · 1506 ns (baseline, 1 edit)
   ```

4. **Tighten the expanded-form template at SKILL.md:519–525** so that an
   empty trend-line output omits the `↳ trend:` line entirely rather than
   leaving an orphan label.

5. **Optional: deprecate the empty-stdout convention.** Have
   `trend-line --function NonexistentFunction_xyz` exit non-zero rather
   than exit 0 with empty output, so the LLM can distinguish "function
   has no history yet" from "function not in the database at all." Today
   both cases produce identical output and that's already a bug — the
   user could mistype a function name and silently get a baseline-style
   footer for a function that was never measured.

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
<summary>project-context.json (sanitized)</summary>

```json
{
  "language_stack": ["cpp"],
  "compiler": "tiarmclang",
  "build_system": "ccs+make",
  "architecture": "armv6-m",
  "loci_target": "armv6-m",
  "loci_compatible": true,
  "project_root": "C:/Users/melisa/BLE",
  "git_branch": "main_MM",
  "branch_slug": "main_MM",
  "cwd_hash": "1ab0f1f2d85e",
  "elf_files": [
    "~/BLE/.loci-build/armv6-m/ClockP_freertos.o",
    "~/BLE/.loci-build/armv6-m/gapbondmgr.o",
    "~/BLE/.loci-build/armv6-m/hci.o",
    "~/BLE/.loci-build/armv6-m/osal.o",
    "~/BLE/CC2340R5/basic_ble.out",
    "~/BLE/examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/basic_ble.out"
  ],
  "detected_at": "2026-04-27T12:28:49Z"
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
<summary>trend-line probe (verbatim)</summary>

```
$ <venv-py> <plugin-dir>/lib/loci_stats.py trend-line \
      --context-file <project-context> \
      --function ClockP_construct
[empty stdout]
$ echo $?
0

$ <venv-py> <plugin-dir>/lib/loci_stats.py trend-line \
      --context-file <project-context> \
      --function NonexistentFunction_xyz
[empty stdout]
$ echo $?
0
```

Both first-measurement (one record) and never-recorded function produce
identical empty output and exit 0. The script provides no signal that
distinguishes the two cases.
</details>

<details>
<summary>hooks.json (key entries)</summary>

```json
{
  "hooks": {
    "PostToolUse": [
      { "matcher": "Edit|Write|MultiEdit",
        "hooks": [{ "command": "[venv-py] $CLAUDE_PLUGIN_ROOT/hooks/post_edit_reminder.py",
                    "timeout": 5 }] }
    ],
    "Stop": [
      { "hooks": [{ "command": "[venv-py] $CLAUDE_PLUGIN_ROOT/lib/loci_stats.py flush-impacts",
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
