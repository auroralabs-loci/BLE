# Bug: LOCI plugin reports "first-time setup running" after a version update, blocking preflight

## Description

After updating the LOCI Claude Code plugin to a new version, the SessionStart
banner shows the post-update welcome message (so the update itself completed
and the onboarding hook ran). However, the per-session subsystems
`asm-analyze`, `build-metadata`, and `venv python` are reported as
**unavailable, first-time setup running**. Because preflight requires those
tools to compile artifacts and extract assembly, the `loci:loci-preflight`
skill cannot run and must STOP — even though this is **not** a first-time
install. The same project has already been analyzed in earlier sessions and
has compiled `.loci-build/armv6-m/*.o` artifacts from prior runs.

A version update should re-use the existing venv / cached binaries and
remain operational. Treating an update like a fresh install — and leaving
the user's preflight blocked behind a "restart after ~60 s" message — is
incorrect.

## Environment

- **OS:** Windows 11 Pro 10.0.26200
- **Shell:** PowerShell 5.1 + Git Bash (mingw64)
- **Claude Code model:** Opus 4.7 (1M context)
- **LOCI plugin version:** 0.1.63
- **Plugin install dir:** `/c/Users/melisa/.claude/plugins/cache/loci/loci/0.1.63`
- **LOCI target:** `armv6-m` (Cortex-M0+)
- **Compiler:** `tiarmclang` (TI Arm Clang 4.0.4 LTS, `/c/ti/ccs2040/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS/bin`)
- **Build system:** CCS + `make`
- **Project root:** `C:\Users\melisa\BLE`
- **Project context file:** `/c/Users/melisa/.loci/state/project-context-e9ece1306620.json` (exists, well-formed, `detected_at: 2026-05-07T09:32:34Z`)
- **Git branch:** `main_MM`
- **Date observed:** 2026-05-07

Indicators that this is **not** a first-time install:
- Plugin cache dir `0.1.63` exists with full layout (`skills/`, `lib/`,
  `hooks/`, `setup/`, etc.).
- Project context JSON already populated from prior session, with
  `loci_compatible: true` and 12 ELF artifacts listed.
- `.loci-build/armv6-m/` already contains compiled objects from earlier
  preflight / post-edit runs (e.g. `ClockP_freertos.o`,
  `ClockPLPF3_freertos.o`, `app_main.o`, `bleapputil_init.o`, etc.).

## What happened

1. Updated the LOCI plugin to 0.1.63.
2. The post-update welcome message appeared (onboarding completed).
3. SessionStart banner reported:
   ```
   loci version: 0.1.63
   Target: armv6-m, Compiler: tiarmclang, Build: ccs+make
   asm-analyze: unavailable (first-time setup running — restart after ~60 s)
   build-metadata: unavailable (first-time setup running — restart after ~60 s)
   venv python: unavailable
   ```
4. Invoked `/plan` on a small C edit
   (`ClockP_construct` NULL guard in
   `simplelink-lowpower-f3-sdk/kernel/freertos/dpl/ClockP_freertos.c`).
5. Per the LOCI auto-run rules, the `loci:loci-preflight` skill was
   triggered.
6. The skill could not run because:
   - `which asm-analyze` → not on PATH
   - `<build-metadata-cmd>` → unavailable
   - `<venv-python>` → unavailable
7. Per spec, preflight must STOP when compiled artifacts cannot be
   produced. No CFG, timing, or energy baseline was recorded for the
   target function.

## What should have happened

A version update should not flip a previously-working LOCI install into
first-time-setup mode. Specifically:

1. **Re-use the existing venv and cached binaries.** If the venv layout and
   binaries are unchanged across `0.1.62 → 0.1.63` (or whatever the prior
   version was), the SessionStart banner should report:
   ```
   asm-analyze: ready
   build-metadata: ready
   venv python: ready
   ```
   immediately after the update, with no 60 s wait.
2. **If a genuine post-update migration is required** (e.g., requirements
   changed, new wheels needed), it should:
   - Run **synchronously** during the post-update onboarding hook so the
     next session starts in a ready state, **or**
   - Run in the background but report an honest status — e.g.
     `post-upgrade migration in progress (not first-time setup)` with an
     ETA — so the user knows this is an upgrade artifact, not a fresh
     install, **or**
   - Block skill auto-runs (`loci-preflight`, `loci-post-edit`) cleanly
     with a dedicated "upgrade in progress" message instead of having
     them STOP with a generic "compiled artifacts unavailable" path.
3. **Persist the ready state across restarts.** If the user has already
   restarted once after the update (which the "~60 s" guidance implies
   should be sufficient) and the tools are still flagged unavailable,
   that's a setup-script regression and should fail loudly with a
   diagnostic, not silently continue to advertise "first-time setup
   running."
4. **Existing project state should be detected.** The presence of a valid
   `project-context-*.json` and `.loci-build/<target>/*.o` artifacts is
   strong evidence this project has been analyzed before; the setup logic
   should treat that as a signal to skip first-time-setup branches and
   only run upgrade-specific migrations.

## Impact

- `loci-preflight` (mandatory in `/plan` mode for new C/C++/Rust logic)
  cannot run → no pre-edit baseline captured.
- `loci-post-edit` (mandatory after every C/C++/Rust edit) will likely
  also fail until the tools come up → no post-edit timing/energy delta
  measurable.
- The user is forced to fall back to source-level reasoning, which the
  preflight skill explicitly forbids ("does not fall back to source-level
  reasoning").
- The "Proof, Not Promises" voice loses its teeth when no measurements
  can be recorded.

## Suggested triage data to collect

- Output of the post-update onboarding hook (stdout/stderr) — was the
  venv re-created? Did it fail silently?
- Contents of `~/.claude/plugins/cache/loci/loci/0.1.63/setup/` — what
  does the first-time-setup script check? Is its readiness sentinel
  (e.g., a `.ready` marker or version pin) present?
- Whether `which python` inside the plugin venv resolves and whether
  `asm-analyze` / `build-metadata` are wheels / scripts inside that venv.
- Diff of plugin layout between the prior version and `0.1.63` — did
  the venv path or activation logic move?
