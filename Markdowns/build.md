# BLE Build Guide

Target: **basic_ble** example for **CC2340R5** (Cortex-M0+) using FreeRTOS and TICLANG.

## Prerequisites

Install the following tools before building:

### 1. Homebrew packages

```bash
brew install cmake
brew install --cask gcc-arm-embedded
```

### 2. TI Code Composer Studio

Download CCS **2041** from https://www.ti.com/tool/CCSTUDIO and install to the default location.
After installation you should have:

- **TICLANG compiler**: `/Applications/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS`
- **SysConfig CLI**: `/Applications/ti/ccs2041/ccs/utils/sysconfig_1.26.0/sysconfig_cli.sh`

### 3. FreeRTOS v202104.00

**Must be exactly this version.** Newer versions use CMSIS handler names (`SVC_Handler`,
`PendSV_Handler`) which are incompatible with this SDK — it expects the older names
(`vPortSVCHandler`, `xPortPendSVHandler`).

```bash
git clone https://github.com/FreeRTOS/FreeRTOS.git --branch 202104.00 --depth 1 ~/FreeRTOS
```

### 4. SimpleLink Low Power F3 SDK

The SDK is included in this repository at `simplelink-lowpower-f3-sdk/`.
No separate download is needed.

## Project Layout

```
BLE/
├── simplelink-lowpower-f3-sdk/    # TI SimpleLink Low Power F3 SDK
│   ├── imports.mak                # SDK tool paths — EDIT THIS
│   ├── source/                    # SDK source and pre-built libraries
│   └── build/ticlang/             # CMake-built SDK libraries (after Step 2)
├── examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/
│   ├── freertos/
│   │   ├── basic_ble.syscfg       # SysConfig device configuration
│   │   └── ticlang/
│   │       ├── Makefile           # Build entry point — EDIT THIS
│   │       └── cc23x0_app_freertos.cmd
│   ├── app/                       # Application source
│   └── common/Startup/            # Startup code
└── build.md                       # This file
```

## Step 1: Configure Tool Paths

Two files contain tool paths that must match your system. Edit them before building.

### A. `simplelink-lowpower-f3-sdk/imports.mak`

Update these lines to match your installation:

```makefile
SYSCONFIG_TOOL         ?= /Applications/ti/ccs2041/ccs/utils/sysconfig_1.26.0/sysconfig_cli.sh
FREERTOS_INSTALL_DIR   ?= $(HOME)/FreeRTOS
CMAKE                  ?= /opt/homebrew/bin/cmake
PYTHON                 ?= python3
TICLANG_ARMCOMPILER    ?= /Applications/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS
GCC_ARMCOMPILER        ?= /Applications/ArmGNUToolchain/15.2.rel1/arm-none-eabi
```

### B. `examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/Makefile`

Update the tool paths at the top of the file:

```makefile
TICLANG_ROOT     ?= /Applications/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS
SYSCONFIG_TOOL   ?= /Applications/ti/ccs2041/ccs/utils/sysconfig_1.26.0/sysconfig_cli.sh
FREERTOS_DIR     ?= $(HOME)/FreeRTOS
```

> **Note:** The CCS and ARM GNU Toolchain paths above are the macOS defaults.
> Only `FREERTOS_DIR` / `FREERTOS_INSTALL_DIR` typically needs changing (replace `$(HOME)` with
> your actual home directory path if `$(HOME)` doesn't expand correctly in your shell).

## Step 2: Build SDK Libraries (one-time)

The SDK ships with incomplete stub libraries. The full libraries must be built with CMake first.

```bash
cd simplelink-lowpower-f3-sdk
mkdir -p build/ticlang && cd build/ticlang
cmake ../.. -G "Unix Makefiles"
make -j$(sysctl -n hw.ncpu)
cd ../..
```

## Step 3: Re-archive SDK Libraries for TI Linker (one-time)

The CMake build creates archives in GNU ar format, but the TI linker requires TI-format archives.
macOS `ranlib` (called automatically by CMake) also corrupts them. This step re-creates the
archives from the individual `.obj`/`.o` files using TI's `tiarmar`.

Run from the `BLE/` root directory:

```bash
TIARMAR=/Applications/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS/bin/tiarmar
SDK=simplelink-lowpower-f3-sdk

# drivers_cc23x0r5.a
rm -f $SDK/source/ti/drivers/lib/ticlang/m0p/drivers_cc23x0r5.a
find $SDK/build/ticlang/source/ti/drivers/CMakeFiles/drivers_cc23x0r5.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs $TIARMAR r $SDK/source/ti/drivers/lib/ticlang/m0p/drivers_cc23x0r5.a

# display_cc23x0r5.a
rm -f $SDK/source/ti/display/lib/ticlang/m0p/display_cc23x0r5.a
find $SDK/build/ticlang/source/ti/display/CMakeFiles/display_cc23x0r5.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs $TIARMAR r $SDK/source/ti/display/lib/ticlang/m0p/display_cc23x0r5.a

# driverlib.a (includes aes_ticlang.o assembly)
rm -f $SDK/source/ti/devices/cc23x0r5/driverlib/lib/ticlang/driverlib.a
find $SDK/build/ticlang/source/ti/devices/cc23x0r5/CMakeFiles/driverlib_cc23x0r5.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs $TIARMAR r $SDK/source/ti/devices/cc23x0r5/driverlib/lib/ticlang/driverlib.a

# spiffs.a
rm -f $SDK/source/third_party/spiffs/lib/ticlang/m0p/spiffs.a
find $SDK/build/ticlang/source/third_party/spiffs/CMakeFiles/spiffs_m0p.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs $TIARMAR r $SDK/source/third_party/spiffs/lib/ticlang/m0p/spiffs.a
```

**Important:** If you ever re-run `make` inside `build/ticlang/`, you must repeat this step —
the CMake build overwrites the archives back to GNU ar format.

## Step 4: Build the Application

```bash
cd examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang
make syscfg   # generate SysConfig files (required before first build)
make          # compile and link
```

**Important:** `make syscfg` must run before `make` on a fresh/clean build. SysConfig generates
source files that the compiler needs. On subsequent builds (without `make clean`), just `make`
is sufficient.

### Build outputs

```
Release/basic_ble_LP_EM_CC2340R5_freertos_ticlang.out   # ELF (for debugging)
Release/basic_ble_LP_EM_CC2340R5_freertos_ticlang.hex   # Intel HEX (for flashing)
```

### Clean and rebuild

```bash
make clean    # removes entire Release/ directory including SysConfig output
make syscfg   # regenerate SysConfig files
make          # compile and link
```

### Incremental rebuild (after editing app source)

```bash
make          # only recompiles changed files
```

## Flashing

Flash the `.hex` or `.out` file to the LP-EM-CC2340R5 LaunchPad using UniFlash or CCS:

```bash
# UniFlash CLI (if installed)
dslite.sh --config CC2340R5.ccxml \
    -f Release/basic_ble_LP_EM_CC2340R5_freertos_ticlang.hex

# Or open CCS: Run > Load > select the .out file
```

## Troubleshooting

### "Corrupt member header" on .a files during linking

The SDK archives are in GNU ar format. Re-run Step 3 to re-archive them with `tiarmar`.

### FreeRTOS handler name mismatch (`vPortSVCHandler` vs `SVC_Handler`)

You have the wrong FreeRTOS version. The SDK requires **v202104.00**. Delete and re-clone:

```bash
rm -rf ~/FreeRTOS
git clone https://github.com/FreeRTOS/FreeRTOS.git --branch 202104.00 --depth 1 ~/FreeRTOS
```

### Unresolved `AESCopyBlock` / `AESProcessAligned*` symbols

The `aes_ticlang.o` assembly object is missing from `driverlib.a`. Make sure the `find` command
in Step 3 uses both `-name "*.obj" -o -name "*.o"` — the AES assembly compiles to `.o` not `.obj`.

### SysConfig errors

If SysConfig fails, verify the path in the Makefile is correct and that the SDK's
`.metadata/product.json` exists at `simplelink-lowpower-f3-sdk/.metadata/product.json`.

---

## Windows Build Guide

All steps above use macOS paths. This section covers the Windows equivalents.
**Use Git Bash** for all commands — the `find ... | xargs` pipeline in Step 3 requires bash.

### Prerequisites (Windows)

#### 1. Code Composer Studio

Download CCS **2041** (or later) from https://www.ti.com/tool/CCSTUDIO and install
to the default location `C:\ti\`.  After installation you will have:

- **TICLANG compiler**: `C:\ti\ccs2041\ccs\tools\compiler\ti-cgt-armllvm_4.0.4.LTS`
- **SysConfig CLI**: `C:\ti\ccs2041\ccs\utils\sysconfig_1.26.0\sysconfig_cli.bat`
- **gmake**: `C:\ti\ccs2041\ccs\utils\bin\gmake.exe`

Add `C:\ti\ccs2041\ccs\utils\bin` to your `PATH` so `gmake` is available in Git Bash.

#### 2. FreeRTOS v202104.00

Clone in Git Bash:

```bash
git clone https://github.com/FreeRTOS/FreeRTOS.git --branch 202104.00 --depth 1 ~/FreeRTOS
```

This puts it at `C:\Users\<you>\FreeRTOS` (Git Bash expands `~` to your Windows home).

#### 3. SimpleLink Low Power F3 SDK

Included in this repository at `simplelink-lowpower-f3-sdk/`. No separate download needed.

### Step 1: Configure Tool Paths (Windows)

#### A. `simplelink-lowpower-f3-sdk/imports.mak`

Use forward slashes throughout — make and bash handle them on Windows:

```makefile
SYSCONFIG_TOOL         ?= C:/ti/ccs2041/ccs/utils/sysconfig_1.26.0/sysconfig_cli.bat
FREERTOS_INSTALL_DIR   ?= C:/Users/<you>/FreeRTOS
CMAKE                  ?= cmake
PYTHON                 ?= python3
TICLANG_ARMCOMPILER    ?= C:/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS
GCC_ARMCOMPILER        ?=
```

> Set `GCC_ARMCOMPILER` to empty to skip the GCC build — it is not needed for BLE.

#### B. `examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang/Makefile`

```makefile
TICLANG_ROOT     ?= C:/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS
SYSCONFIG_TOOL   ?= C:/ti/ccs2041/ccs/utils/sysconfig_1.26.0/sysconfig_cli.bat
FREERTOS_DIR     ?= C:/Users/<you>/FreeRTOS
```

### Step 2: Build SDK Libraries (Windows, one-time)

Open **Git Bash** and run from the `BLE/` root directory:

```bash
cd simplelink-lowpower-f3-sdk
mkdir -p build/ticlang && cd build/ticlang
cmake ../.. -G "MinGW Makefiles"
cmake --build . -- -j$(nproc)
cd ../..
```

> If `cmake` is not on your PATH, add `C:\Program Files\CMake\bin` (CMake for Windows) or
> install it with `winget install Kitware.CMake`.

### Step 3: Re-archive SDK Libraries for TI Linker (Windows, one-time)

Run from the `BLE/` root directory in **Git Bash**:

```bash
TIARMAR="C:/ti/ccs2041/ccs/tools/compiler/ti-cgt-armllvm_4.0.4.LTS/bin/tiarmar"
SDK=simplelink-lowpower-f3-sdk

# drivers_cc23x0r5.a
rm -f $SDK/source/ti/drivers/lib/ticlang/m0p/drivers_cc23x0r5.a
find $SDK/build/ticlang/source/ti/drivers/CMakeFiles/drivers_cc23x0r5.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs "$TIARMAR" r $SDK/source/ti/drivers/lib/ticlang/m0p/drivers_cc23x0r5.a

# display_cc23x0r5.a
rm -f $SDK/source/ti/display/lib/ticlang/m0p/display_cc23x0r5.a
find $SDK/build/ticlang/source/ti/display/CMakeFiles/display_cc23x0r5.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs "$TIARMAR" r $SDK/source/ti/display/lib/ticlang/m0p/display_cc23x0r5.a

# driverlib.a (includes aes_ticlang.o assembly)
rm -f $SDK/source/ti/devices/cc23x0r5/driverlib/lib/ticlang/driverlib.a
find $SDK/build/ticlang/source/ti/devices/cc23x0r5/CMakeFiles/driverlib_cc23x0r5.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs "$TIARMAR" r $SDK/source/ti/devices/cc23x0r5/driverlib/lib/ticlang/driverlib.a

# spiffs.a
rm -f $SDK/source/third_party/spiffs/lib/ticlang/m0p/spiffs.a
find $SDK/build/ticlang/source/third_party/spiffs/CMakeFiles/spiffs_m0p.dir \
    \( -name "*.obj" -o -name "*.o" \) -type f | \
    xargs "$TIARMAR" r $SDK/source/third_party/spiffs/lib/ticlang/m0p/spiffs.a
```

### Step 4: Build the Application (Windows)

In **Git Bash**:

```bash
cd examples/rtos/LP_EM_CC2340R5/ble5stack/basic_ble/freertos/ticlang
gmake syscfg   # generate SysConfig files
gmake          # compile and link
```

> Use `gmake` (from CCS) rather than `make` — Windows ships a `make` that may not be GNU make.

### Windows Troubleshooting

#### CMake cannot find compiler

Set `TICLANG_ARMCOMPILER` in `imports.mak` and make sure `tiarmclang` is on your PATH,
or pass it directly: `cmake ../.. -G "MinGW Makefiles" -DTICLANG_ARMCOMPILER=C:/ti/...`

#### `gmake syscfg` fails with "sysconfig_cli.bat not found"

Verify the `.bat` file exists at the path you set in the Makefile. CCS installs SysConfig
under `ccs/utils/sysconfig_<version>/`.

#### `find: command not found`

You are running in CMD or PowerShell instead of Git Bash. All pipeline commands in Steps 3
and 4 require Git Bash (or WSL).
