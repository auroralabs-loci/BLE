/* BLE-002: Throughput Time Degradation — 32-Function Call-Chain
 *
 * Runs as an independent FreeRTOS task in a tight while(1) loop.
 * Each iteration calls 32 __attribute__((noinline)) worker functions in
 * sequence. On ARM Cortex-M0+:
 *   - Every function call: PUSH {lr} + BL + POP {pc}  (~6 cycles overhead)
 *   - 32 calls × 6 cycles = ~192 cycles of pure call overhead per dispatch
 *   - Each worker also performs volatile read-modify-write ops, forcing the
 *     compiler to emit real load/store instructions (no dead-code elimination)
 *   - The chain cannot be inlined or reordered — every function is a full
 *     memory barrier for the volatile state
 *
 * 32 LOCAL ELF symbols (tput_w00..tput_w31) + 1 noinline dispatcher
 * appear as distinct symbols for Loci analysis. */

#include "perf_throughput.h"
#include <FreeRTOS.h>
#include <task.h>
#include <stdint.h>

/* Volatile accumulators — one per worker, in BSS */
static volatile uint32_t s_tp[32];
static volatile uint32_t s_tp_sink;

/* ---- 32 worker functions ---- */

#define TP_WORKER(TAG, IDX, A, B) \
    __attribute__((noinline)) \
    static void tput_w##TAG(void) { \
        uint32_t v = s_tp[(IDX)]; \
        v = (v ^ (uint32_t)(0x9E3779B9u + (IDX))) * (uint32_t)(0x6C62272Eu + (A)); \
        v += s_tp[((IDX) + (B)) & 31u]; \
        s_tp[(IDX)] = v; \
    }

TP_WORKER(00,  0,  3,  7)
TP_WORKER(01,  1,  5, 11)
TP_WORKER(02,  2,  7, 13)
TP_WORKER(03,  3, 11, 17)
TP_WORKER(04,  4, 13,  3)
TP_WORKER(05,  5, 17,  5)
TP_WORKER(06,  6, 19,  7)
TP_WORKER(07,  7, 23, 11)
TP_WORKER(08,  8,  3, 13)
TP_WORKER(09,  9,  5, 17)
TP_WORKER(10, 10,  7, 19)
TP_WORKER(11, 11, 11, 23)
TP_WORKER(12, 12, 13,  3)
TP_WORKER(13, 13, 17,  7)
TP_WORKER(14, 14, 19, 11)
TP_WORKER(15, 15, 23, 13)
TP_WORKER(16, 16,  3, 17)
TP_WORKER(17, 17,  5, 19)
TP_WORKER(18, 18,  7, 23)
TP_WORKER(19, 19, 11,  3)
TP_WORKER(20, 20, 13,  5)
TP_WORKER(21, 21, 17,  7)
TP_WORKER(22, 22, 19, 11)
TP_WORKER(23, 23, 23, 13)
TP_WORKER(24, 24,  3, 17)
TP_WORKER(25, 25,  5, 19)
TP_WORKER(26, 26,  7, 23)
TP_WORKER(27, 27, 11,  3)
TP_WORKER(28, 28, 13,  5)
TP_WORKER(29, 29, 17,  7)
TP_WORKER(30, 30, 19, 11)
TP_WORKER(31, 31, 23, 13)

/* Dispatcher — calls all 32 workers in sequence.
 * noinline keeps it as a distinct ELF symbol. */
__attribute__((noinline))
static void tput_dispatch(void)
{
    tput_w00(); tput_w01(); tput_w02(); tput_w03();
    tput_w04(); tput_w05(); tput_w06(); tput_w07();
    tput_w08(); tput_w09(); tput_w10(); tput_w11();
    tput_w12(); tput_w13(); tput_w14(); tput_w15();
    tput_w16(); tput_w17(); tput_w18(); tput_w19();
    tput_w20(); tput_w21(); tput_w22(); tput_w23();
    tput_w24(); tput_w25(); tput_w26(); tput_w27();
    tput_w28(); tput_w29(); tput_w30(); tput_w31();

    /* Fold all accumulators into sink to prevent elimination */
    uint32_t fold = 0u;
    uint32_t i;
    for (i = 0u; i < 32u; i++) {
        fold ^= s_tp[i];
    }
    s_tp_sink ^= fold;
}

/* Task body — dispatches 32 workers every iteration, no delay. */
__attribute__((noinline))
static void perf_throughput_task(void *arg)
{
    (void)arg;
    for (;;) {
        tput_dispatch();
    }
}

/* Call once from appMain() before BLEAppUtil_init(). */
void perf_throughput_init(void)
{
    xTaskCreate(perf_throughput_task,
                "tput",
                256,   /* stack words (1 KB) */
                NULL,
                1,     /* priority — same as BLE app task */
                NULL);
}
