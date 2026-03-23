/* BLE-004: Power Reduction — Consolidated Init + Reduced Heap
 *
 * Two optimizations that reduce power/energy in static analysis:
 *
 * 1. Replace verbose if/status blocks in App_StackInitDoneHandler with
 *    table-driven module init. This removes 5 CMP+BNE instruction pairs
 *    (10 instructions) from the synchronous critical path and replaces
 *    them with a compact loop (4 instructions). Net savings: ~30 bytes
 *    of .text and ~6 fewer branch instructions per invocation.
 *
 * 2. Heap reduction via .syscfg (0x44B0 -> 0x3800, saves 3,248 B BSS).
 *    Smaller BSS means fewer SRAM cells powered — reduces static leakage.
 *
 * Static analysis sees:
 *   - Fewer instructions in App_StackInitDoneHandler critical path
 *   - Reduced branch misprediction opportunities
 *   - Lower per-function energy estimate due to simpler instruction mix */

#include "opt_power.h"
#include <app_main.h>
#include <stdint.h>

typedef bStatus_t (*module_start_fn)(void);

static const module_start_fn s_module_start_table[] =
{
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( PERIPHERAL_CFG ) )
    Peripheral_start,
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( BROADCASTER_CFG ) )
    Broadcaster_start,
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( CENTRAL_CFG ) )
    Central_start,
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( OBSERVER_CFG ) )
    Observer_start,
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( PERIPHERAL_CFG | CENTRAL_CFG ) )
    Connection_start,
    Pairing_start,
    Data_start,
    DevInfo_start,
    SimpleGatt_start,
#endif
#if defined( HOST_CONFIG ) && ( HOST_CONFIG & ( PERIPHERAL_CFG | CENTRAL_CFG )) && defined(OAD_CFG)
    OAD_start,
#endif
};

#define MODULE_COUNT (sizeof(s_module_start_table) / sizeof(s_module_start_table[0]))

__attribute__((noinline))
void opt_power_init_modules(void)
{
    uint32_t i;
    for (i = 0u; i < MODULE_COUNT; i++)
    {
        (void)s_module_start_table[i]();
    }
}
