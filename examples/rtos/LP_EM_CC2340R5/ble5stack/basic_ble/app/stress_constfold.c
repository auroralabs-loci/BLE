#include "stress_constfold.h"
#include <stdint.h>

/* Volatile inputs prevent compile-time constant folding */
static volatile uint32_t s_cf_seed_a = 0x12345678u;
static volatile uint32_t s_cf_seed_b = 0x9ABCDEF0u;
static volatile uint32_t s_cf_result[8];

__attribute__((noinline))
static uint32_t cf_runtime_poly(uint32_t x, uint32_t a, uint32_t b, uint32_t c)
{
    /* Polynomial: a*x^2 + b*x + c — all runtime, cannot be folded */
    return (a * x * x) + (b * x) + c;
}

__attribute__((noinline))
static void cf_runtime_chain(void)
{
    uint32_t a = s_cf_seed_a;
    uint32_t b = s_cf_seed_b;
    uint32_t i;

    for (i = 0u; i < 8u; i++)
    {
        uint32_t r = cf_runtime_poly(a, b, a ^ b, i);
        s_cf_result[i] = r;
        /* Feed forward — each iteration depends on previous */
        a = r ^ (b >> 1u);
        b = r * 0x01000193u;
    }
}

__attribute__((noinline))
static void cf_bit_manipulation(void)
{
    volatile uint32_t v = s_cf_seed_a;
    uint32_t i;

    /* 128 iterations of bit manipulation that can't be folded */
    for (i = 0u; i < 128u; i++)
    {
        uint32_t hi = v >> 16u;
        uint32_t lo = v & 0xFFFFu;
        v = (lo << 16u) | (hi ^ (uint32_t)i);
        v = v * 0x6C078965u;
    }
    s_cf_result[0] ^= v;
}

__attribute__((noinline))
static void cf_dependent_divmod(void)
{
    volatile uint32_t v = s_cf_seed_b;
    uint32_t i;

    /* Division/modulo — very expensive on M0+ (no hardware divider) */
    for (i = 1u; i <= 16u; i++)
    {
        uint32_t divisor = (i * 7u) + 1u;
        uint32_t q = v / divisor;
        uint32_t r = v - (q * divisor);  /* manual modulo */
        v = q ^ (r << 4u);
    }
    s_cf_result[1] ^= v;
}

__attribute__((noinline))
void stress_constfold_run(void)
{
    cf_runtime_chain();
    cf_bit_manipulation();
    cf_dependent_divmod();
}
