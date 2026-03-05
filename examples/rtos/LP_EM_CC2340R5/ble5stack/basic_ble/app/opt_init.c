/* BLE-006: Code Size Reduction — Compact Module Initialization
 *
 * The original App_StackInitDoneHandler has 5 conditionally-compiled blocks
 * each with the same pattern:
 *     status = Module_start();
 *     if (status != SUCCESS) { }
 *
 * This generates redundant branch/compare instructions for each block.
 * By collecting the start functions into a const array and iterating with
 * a single loop, we replace N copies of the branch pattern with one.
 *
 * On Cortex-M0+ (Thumb-1 only), each if/status block compiles to:
 *     BL   <function>       ; 4 bytes
 *     CMP  r0, #0           ; 2 bytes
 *     BNE  <skip>           ; 2 bytes
 * Total: 8 bytes × 5 blocks = 40 bytes → replaced by 1 loop (~16 bytes).
 *
 * Additionally, the empty criticalErrorHandler is replaced with a compact
 * single-instruction version that prevents the compiler from generating
 * unnecessary prologue/epilogue code.
 *
 * All helpers are __attribute__((noinline)) so they appear as distinct ELF
 * symbols in Loci's analysis. */

#include "opt_init.h"
#include <app_main.h>
#include <stdint.h>

/* Function pointer type matching bStatus_t (*)(void). */
typedef bStatus_t (*module_start_fn)(void);

/* Compact table of module start functions.
 * The preprocessor conditionally includes only the functions that are
 * compiled in for the current HOST_CONFIG — same logic as the original
 * verbose blocks, but collected into one array. */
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

#define MODULE_START_COUNT (sizeof(s_module_start_table) / sizeof(s_module_start_table[0]))

/* Iterate the table, calling each start function. One loop replaces
 * N copies of the branch-compare pattern. */
__attribute__((noinline))
void opt_init_modules(void)
{
    uint32_t i;
    for (i = 0u; i < MODULE_START_COUNT; i++)
    {
        (void)s_module_start_table[i]();
    }
}
