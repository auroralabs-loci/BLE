#include "stress_bss.h"
#include <stdint.h>

/* Large volatile BSS arrays -- force real memory allocation */
static volatile uint32_t s_bss_block_a[128];  /* 512 bytes */
static volatile uint32_t s_bss_block_b[128];  /* 512 bytes */
static volatile uint32_t s_bss_block_c[256];  /* 1024 bytes */
static volatile uint8_t  s_bss_flags[64];     /* 64 bytes */

__attribute__((noinline))
static void bss_init_block_a(void)
{
    uint32_t i;
    for (i = 0u; i < 128u; i++)
    {
        s_bss_block_a[i] = i * 0x01000193u;
    }
}

__attribute__((noinline))
static void bss_init_block_b(void)
{
    uint32_t i;
    for (i = 0u; i < 128u; i++)
    {
        s_bss_block_b[i] = s_bss_block_a[127u - i] ^ 0xA5A5A5A5u;
    }
}

__attribute__((noinline))
static void bss_init_block_c(void)
{
    uint32_t i;
    for (i = 0u; i < 256u; i++)
    {
        uint32_t src = (i < 128u) ? s_bss_block_a[i] : s_bss_block_b[i - 128u];
        s_bss_block_c[i] = src * 0x6C078965u;
    }
}

__attribute__((noinline))
static void bss_checksum(void)
{
    uint32_t i;
    volatile uint32_t acc = 0u;
    for (i = 0u; i < 256u; i++)
    {
        acc ^= s_bss_block_c[i];
    }
    for (i = 0u; i < 64u; i++)
    {
        s_bss_flags[i] = (uint8_t)((acc >> (i & 0x1Fu)) & 0xFFu);
    }
}

__attribute__((noinline))
void stress_bss_run(void)
{
    bss_init_block_a();
    bss_init_block_b();
    bss_init_block_c();
    bss_checksum();
}
