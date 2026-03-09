/* BLE-003: Power Increase — Synchronous High-Energy Compute
 *
 * Called directly from App_StackInitDoneHandler (synchronous call path).
 * Static analysis traces the full call chain:
 *   App_StackInitDoneHandler -> perf_power_run
 *     -> pwr_bit_toggle   (256 volatile writes with max bit-flip pattern)
 *     -> pwr_mac_burn      (512 MUL+XOR on volatile accumulator)
 *     -> pwr_scatter_write (8-stride scatter across 512-element array)
 *
 * Instruction mix is deliberately MUL-heavy and memory-intensive to
 * maximize the per-instruction energy estimate in static analysis:
 *   - MUL activates hardware multiplier (higher gate switching)
 *   - XOR with ~0u maximizes Hamming distance (max data bus toggling)
 *   - Volatile arrays force real LDR/STR (2 cycles each on M0+)
 *
 * No FreeRTOS tasks — single synchronous pass, not infinite loop. */

#include "perf_power.h"
#include <stdint.h>

/* Working arrays — volatile, in BSS */
static volatile uint32_t s_pwr_toggle[256];    /* 1 KB */
static volatile uint32_t s_pwr_scatter[512];   /* 2 KB */
static volatile uint32_t s_pwr_acc;
static volatile uint32_t s_pwr_phase;

/* 1. Bit-toggle: alternate 0xAAAAAAAA / 0x55555555 across 256 volatile slots.
 * Maximum switching activity factor alpha. */
__attribute__((noinline))
static void pwr_bit_toggle(void)
{
    uint32_t i;
    uint32_t phase = s_pwr_phase & 1u;
    uint32_t val_a = phase ? 0xAAAAAAAAu : 0x55555555u;
    uint32_t val_b = phase ? 0x55555555u : 0xAAAAAAAAu;
    for (i = 0u; i < 256u; i += 2u) {
        s_pwr_toggle[i]     = val_a;
        s_pwr_toggle[i + 1u] = val_b;
    }
}

/* 2. Multiply-accumulate burn: 512 MUL+XOR pairs on a volatile accumulator.
 * MUL instructions draw more current than shift/add on M0+. */
__attribute__((noinline))
static void pwr_mac_burn(void)
{
    uint32_t acc = s_pwr_acc;
    uint32_t i;
    for (i = 1u; i <= 512u; i++) {
        acc *= (uint32_t)(0x6C62272Eu + i);
        acc ^= ~0u;
    }
    s_pwr_acc = acc;
}

/* 3. Scatter write: stride across 512-element array at 8 power-of-2 offsets. */
__attribute__((noinline))
static void pwr_scatter_write(void)
{
    uint32_t phase = s_pwr_phase;
    uint32_t i, base;
    for (i = 0u; i < 8u; i++) {
        uint32_t stride = 1u << i;
        for (base = 0u; base < 512u; base += stride * 2u) {
            s_pwr_scatter[base]          = phase ^ (uint32_t)(i * 0x9E3779B9u);
            s_pwr_scatter[base + stride] = ~phase ^ (uint32_t)(i * 0x6C62272Eu);
        }
    }
}

/* Single synchronous entry point — one pass of all three workloads. */
__attribute__((noinline))
void perf_power_run(void)
{
    pwr_bit_toggle();
    pwr_mac_burn();
    pwr_scatter_write();
    s_pwr_phase++;
}
