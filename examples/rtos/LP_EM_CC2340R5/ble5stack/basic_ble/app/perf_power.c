/* BLE-003: Power Increase — Continuous CPU Activity + Maximum Bit-Toggle Workload
 *
 * Runs as an independent FreeRTOS task in a tight while(1) loop.
 * Three workloads are applied every iteration to maximize power draw:
 *
 *   1. pwr_bit_toggle()  — writes alternating 0xAAAAAAAA / 0x55555555 patterns
 *      to a 256-element volatile array. On CMOS silicon, power consumption is
 *      P = α × C × V² × f where α is the switching activity factor. Writing
 *      alternating all-ones / all-zeros patterns maximises α (every bit flips
 *      every write cycle), driving the maximum possible SRAM switching current.
 *
 *   2. pwr_mac_burn()    — 512 iterations of volatile multiply-accumulate with
 *      inverted feedback. MUL instructions draw more gate-switching current
 *      than shift/add on M0+, and the inversion (XOR ~0u) keeps all bits active.
 *
 *   3. pwr_scatter_write() — writes to 8 independent volatile uint32 slots at
 *      power-of-2 strides across a 512-element array, keeping the SRAM address
 *      bus switching across a wider range of address bits each write cycle.
 *
 * No vTaskDelay — task runs at max rate, preventing M0+ from entering any
 * low-power mode (WFI). The CC2340R5 enters sleep only when all tasks are
 * blocked; a running task at any priority keeps the CPU clock active.
 *
 * All arrays volatile, all helpers __attribute__((noinline)): every access is
 * a real load/store and every function appears as a distinct ELF symbol. */

#include "perf_power.h"
#include <FreeRTOS.h>
#include <task.h>
#include <stdint.h>

/* Working arrays — volatile, in BSS */
static volatile uint32_t s_pwr_toggle[256];    /* 1 KB — bit-toggle target */
static volatile uint32_t s_pwr_scatter[512];   /* 2 KB — scatter-write target */
static volatile uint32_t s_pwr_acc;            /* MAC accumulator sink */
static volatile uint32_t s_pwr_phase;          /* tracks even/odd iteration */

/* 1. Bit-toggle: alternate 0xAAAAAAAA / 0x55555555 across 256 volatile slots.
 * Every element flips all 32 bits each pair of calls — maximum switching α. */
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
 * Inverted feedback (XOR ~0u) ensures all bits stay active across iterations. */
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

/* 3. Scatter write: stride across 512-element array at 8 power-of-2 offsets,
 * keeping the address bus toggling across a wide range of address bits. */
__attribute__((noinline))
static void pwr_scatter_write(void)
{
    uint32_t phase = s_pwr_phase;
    uint32_t i, base;
    /* 8 passes, stride doubles each pass: 1, 2, 4, 8, 16, 32, 64, 128 */
    for (i = 0u; i < 8u; i++) {
        uint32_t stride = 1u << i;
        for (base = 0u; base < 512u; base += stride * 2u) {
            s_pwr_scatter[base]          = phase ^ (uint32_t)(i * 0x9E3779B9u);
            s_pwr_scatter[base + stride] = ~phase ^ (uint32_t)(i * 0x6C62272Eu);
        }
    }
}

/* Task body — all three workloads every iteration, no delay. */
__attribute__((noinline))
static void perf_power_task(void *arg)
{
    (void)arg;
    for (;;) {
        pwr_bit_toggle();
        pwr_mac_burn();
        pwr_scatter_write();
        s_pwr_phase++;
    }
}

/* Call once from appMain() before BLEAppUtil_init(). */
void perf_power_init(void)
{
    xTaskCreate(perf_power_task,
                "pwr",
                256,   /* stack words (1 KB) */
                NULL,
                1,     /* priority — same as BLE app task */
                NULL);
}
