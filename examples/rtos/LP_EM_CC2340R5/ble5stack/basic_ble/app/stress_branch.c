#include "stress_branch.h"
#include <stdint.h>

static volatile uint32_t s_br_state = 0u;
static volatile uint32_t s_br_out[16];

__attribute__((noinline))
static uint32_t br_classify(uint32_t v)
{
    /* 16-way switch to generate a branch table */
    switch (v & 0x0Fu)
    {
        case 0:  return v + 1u;
        case 1:  return v ^ 0xFFu;
        case 2:  return v << 1u;
        case 3:  return v >> 1u;
        case 4:  return v * 3u;
        case 5:  return v + 0x100u;
        case 6:  return v ^ 0xAAAAu;
        case 7:  return v & 0xFFF0u;
        case 8:  return v | 0x000Fu;
        case 9:  return v - 1u;
        case 10: return v * 5u;
        case 11: return v + 0x1000u;
        case 12: return v ^ 0x5555u;
        case 13: return v << 2u;
        case 14: return v >> 2u;
        case 15: return v * 7u;
        default: return v;
    }
}

__attribute__((noinline))
static void br_nested_if(uint32_t v)
{
    /* Deep nested if/else — 6 levels */
    if (v & 1u)
    {
        if (v & 2u)
        {
            if (v & 4u)
            {
                if (v & 8u)
                {
                    if (v & 16u)
                    {
                        if (v & 32u)
                            s_br_state = v ^ 0xDEADu;
                        else
                            s_br_state = v ^ 0xBEEFu;
                    }
                    else
                        s_br_state = v + 100u;
                }
                else
                    s_br_state = v + 200u;
            }
            else
                s_br_state = v + 300u;
        }
        else
            s_br_state = v + 400u;
    }
    else
        s_br_state = v + 500u;
}

__attribute__((noinline))
static void br_conditional_loop(uint32_t seed)
{
    uint32_t i;
    volatile uint32_t v = seed;
    for (i = 0u; i < 64u; i++)
    {
        if (v > 0x80000000u)
            v = v >> 1u;
        else if (v > 0x40000000u)
            v = v * 3u + 1u;
        else if (v > 0x20000000u)
            v = v ^ 0x9E3779B9u;
        else if (v > 0x10000000u)
            v = v + (i << 8u);
        else
            v = v * 0x01000193u;
        s_br_out[i & 0x0Fu] = v;
    }
}

__attribute__((noinline))
void stress_branch_run(void)
{
    uint32_t i;
    volatile uint32_t v = 0xA5A5A5A5u;
    for (i = 0u; i < 32u; i++)
    {
        v = br_classify(v);
    }
    br_nested_if(v);
    br_conditional_loop(v);
}
