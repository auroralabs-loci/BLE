/* BLE-001: Response Time Degradation — Synchronous Heavy Compute
 *
 * Called directly from App_StackInitDoneHandler (synchronous call path).
 * Static analysis traces the full call chain:
 *   App_StackInitDoneHandler -> perf_response_run
 *     -> rsp_matrix_multiply  (4,096 MUL+ADD on volatile arrays)
 *     -> rsp_bubble_sort      (32,640 comparisons on volatile array)
 *     -> rsp_hash_flood       (20,000 XOR+MUL iterations)
 *
 * All arrays are volatile (forces real LDR/STR on Cortex-M0+).
 * All helpers are noinline (distinct ELF symbols for Loci).
 * No FreeRTOS tasks — everything executes synchronously. */

#include "perf_response.h"
#include <stdint.h>

/* Volatile working arrays — in BSS */
static volatile int32_t  s_rsp_mat_a[16][16];   /* 1 KB */
static volatile int32_t  s_rsp_mat_b[16][16];   /* 1 KB */
static volatile int32_t  s_rsp_result[16][16];  /* 1 KB */
static volatile uint32_t s_rsp_sort[256];        /* 1 KB */
static volatile uint32_t s_rsp_sink;

/* 16x16 integer matrix multiply — 4,096 MAC operations.
 * Every element access is a real LDR/STR due to volatile. */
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

/* Bubble sort 256 volatile elements — worst-case descending input.
 * O(n^2): up to 32,640 comparisons per call. */
__attribute__((noinline))
static void rsp_bubble_sort(void)
{
    int32_t i, j;
    uint32_t tmp;
    for (i = 0; i < 256; i++) {
        s_rsp_sort[i] = (uint32_t)(256 - i);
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

/* FNV-1a hash flood — 20,000 XOR+MUL iterations. */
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

/* Single synchronous entry point — called from App_StackInitDoneHandler.
 * Static analysis follows the entire call chain. */
__attribute__((noinline))
void perf_response_run(void)
{
    rsp_matrix_multiply();
    rsp_bubble_sort();
    rsp_hash_flood();
}
