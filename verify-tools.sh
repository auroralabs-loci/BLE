#!/bin/bash
# Tool installation verification script for BLE build on Linux

echo "=== BLE Build Tool Verification ==="
echo ""

# Check cmake
echo -n "Checking cmake... "
if command -v cmake &> /dev/null; then
    CMAKE_VER=$(cmake --version | head -n1)
    echo "✓ Found: $CMAKE_VER"
else
    echo "✗ NOT FOUND - Install with: sudo apt install cmake"
fi

# Check for TI CCS installation
echo -n "Checking TI CCS... "
if [ -d "$HOME/ti" ]; then
    CCS_DIRS=$(find "$HOME/ti" -maxdepth 1 -type d -name "ccs*" 2>/dev/null)
    if [ -n "$CCS_DIRS" ]; then
        echo "✓ Found in ~/ti/"
        for dir in $CCS_DIRS; do
            echo "  - $(basename $dir)"
        done
    else
        echo "✗ ~/ti/ exists but no ccs* directories found"
    fi
else
    echo "✗ NOT FOUND - Install from https://www.ti.com/tool/CCSTUDIO"
    echo "  Recommended install location: ~/ti/"
fi

# Check TICLANG compiler
echo -n "Checking TICLANG compiler... "
TICLANG_PATHS=$(find "$HOME/ti" -path "*/tools/compiler/ti-cgt-armllvm*/bin/tiarmclang" 2>/dev/null)
if [ -n "$TICLANG_PATHS" ]; then
    echo "✓ Found:"
    for path in $TICLANG_PATHS; do
        echo "  - $(dirname $(dirname $path))"
    done
else
    echo "✗ NOT FOUND"
fi

# Check SysConfig
echo -n "Checking SysConfig... "
SYSCONFIG_PATHS=$(find "$HOME/ti" -path "*/utils/sysconfig*/sysconfig_cli.sh" 2>/dev/null)
if [ -n "$SYSCONFIG_PATHS" ]; then
    echo "✓ Found:"
    for path in $SYSCONFIG_PATHS; do
        echo "  - $path"
    done
else
    echo "✗ NOT FOUND"
fi

# Check FreeRTOS
echo -n "Checking FreeRTOS... "
if [ -d "$HOME/FreeRTOS" ]; then
    if [ -d "$HOME/FreeRTOS/FreeRTOS/Source" ]; then
        echo "✓ Found at ~/FreeRTOS"
        # Try to detect version
        if [ -f "$HOME/FreeRTOS/History.txt" ]; then
            VERSION=$(grep -m1 "V" "$HOME/FreeRTOS/History.txt" 2>/dev/null | head -1)
            if [ -n "$VERSION" ]; then
                echo "  Version info: $VERSION"
            fi
        fi
    else
        echo "⚠ ~/FreeRTOS exists but structure looks wrong"
    fi
else
    echo "✗ NOT FOUND - Install with:"
    echo "  git clone https://github.com/FreeRTOS/FreeRTOS.git --branch 202104.00 --depth 1 ~/FreeRTOS"
fi

# Check Python
echo -n "Checking Python... "
if command -v python3 &> /dev/null; then
    PYTHON_VER=$(python3 --version)
    echo "✓ Found: $PYTHON_VER"
else
    echo "✗ NOT FOUND - Install with: sudo apt install python3"
fi

echo ""
echo "=== Configuration Status ==="

# Check imports.mak
echo -n "Checking imports.mak... "
if [ -f "simplelink-lowpower-f3-sdk/imports.mak" ]; then
    echo "✓ Found"
    echo "  Current tool paths:"
    grep "^TICLANG_ARMCOMPILER" simplelink-lowpower-f3-sdk/imports.mak | sed 's/^/  /'
    grep "^SYSCONFIG_TOOL" simplelink-lowpower-f3-sdk/imports.mak | sed 's/^/  /'
    grep "^FREERTOS_INSTALL_DIR" simplelink-lowpower-f3-sdk/imports.mak | sed 's/^/  /'
else
    echo "✗ NOT FOUND"
fi

echo ""
echo "=== Next Steps ==="
echo "1. Install any missing tools listed above"
echo "2. Edit simplelink-lowpower-f3-sdk/imports.mak with correct paths"
echo "3. Follow build.md to build SDK libraries and application"
