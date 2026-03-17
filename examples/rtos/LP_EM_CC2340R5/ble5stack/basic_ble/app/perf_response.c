/* BLE-001: Response Time Degradation — Heavy Per-Iteration Compute
 *
 * Runs as an independent FreeRTOS task in a tight while(1) loop.
 * ARM Cortex-M0+ has no data cache and no FPU — all bottlenecks are
 * instruction-throughput and SRAM load/store cycles.
 *
 * Three workloads per iteration:
 *   1. 16×16 volatile matrix multiply  — 4,096 MUL+ADD operations
 *   2. 256-element volatile bubble sort — up to 32,640 comparisons/swaps
 *   3. FNV-1a hash flood (20,000 iter) — 20,000 XOR+MUL pairs
 *
 * All arrays are volatile so the compiler (TI Clang -Oz) cannot eliminate
 * any load/store. All helpers are __attribute__((noinline)) so they appear
 * as distinct ELF symbols for analysis. */

#include "perf_response.h"
#include <FreeRTOS.h>
#include <task.h>
#include <stdint.h>

/* Volatile working arrays — in BSS, zero-initialised */
static volatile int32_t  s_rsp_mat_a[16][16];   /* 1 KB */
static volatile int32_t  s_rsp_mat_b[16][16];   /* 1 KB */
static volatile int32_t  s_rsp_result[16][16];  /* 1 KB */
static volatile uint32_t s_rsp_sort[256];        /* 1 KB */
static volatile uint32_t s_rsp_sink;

/* 16×16 integer matrix multiply — 4,096 multiply-accumulate operations.
 * All arrays volatile: every element access is a real load/store. */
__attribute__((noinline))
static void rsp_matrix_multiply(void)
{
    int32_t i, j, k, acc;
    for (i = 0; i < 16; i++) {
        for (j = 0; j < 16; j++) {
            s_rsp_mat_a[i][j] = (int32_t)(i * 17 + j + 1);
            s_rsp_mat_b[i][j] = (int32_t)(j * 17 + i + 1);
            s_rsp_result[i][j] = 0;
        }
    }
    for (i = 0; i < 16; i++) {
        for (j = 0; j < 16; j++) {
            acc = 0;
            for (k = 0; k < 16; k++) {
                acc += s_rsp_mat_a[i][k] * s_rsp_mat_b[k][j];
            }
            s_rsp_result[i][j] = acc;
        }
    }
}

/* Bubble sort 256 volatile uint32 elements — worst-case descending input.
 * O(n^2): up to 32,640 comparisons per call. */
__attribute__((noinline))
static void rsp_bubble_sort(void)
{
    int32_t i, j;
    uint32_t tmp;
    for (i = 0; i < 256; i++) {
        s_rsp_sort[i] = (uint32_t)(256 - i);  /* descending = worst case */
    }
    for (i = 0; i < 255; i++) {
        for (j = 0; j < 255 - i; j++) {
            if (s_rsp_sort[j] > s_rsp_sort[j + 1]) {
                tmp            = s_rsp_sort[j];
                s_rsp_sort[j]  = s_rsp_sort[j + 1];
                s_rsp_sort[j + 1] = tmp;
            }
        }
    }
}

/* FNV-1a hash flood — 20,000 XOR+MUL iterations.
 * Result stored volatile to prevent elimination of the loop. */
__attribute__((noinline))
static void rsp_hash_flood(void)
{
    volatile uint32_t hash = 2166136261u;
    int32_t i;
    for (i = 0; i < 20000; i++) {
        hash ^= (uint32_t)(i & 0xFFu);
        hash *= 16777619u;
    }
    s_rsp_sink = hash;
}

/* Task body — runs all three workloads every iteration, no delay. */
__attribute__((noinline))
static void perf_response_task(void *arg)
{
    (void)arg;
    for (;;) {
        rsp_matrix_multiply();
        rsp_bubble_sort();
        rsp_hash_flood();
    }
}

/* Call once from appMain() before BLEAppUtil_init(). */
void perf_response_init(void)
{
    xTaskCreate(perf_response_task,
                "rsp",
                256,   /* stack words (1 KB) */
                NULL,
                1,     /* priority — same as BLE app task */
                NULL);
}
