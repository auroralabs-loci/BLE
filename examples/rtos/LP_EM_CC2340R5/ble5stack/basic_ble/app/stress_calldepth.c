#include "stress_calldepth.h"
#include <stdint.h>

static volatile uint32_t s_cd_acc[12];

/* Forward declarations */
static void cd_level_00(uint32_t v);
static void cd_level_01(uint32_t v);
static void cd_level_02(uint32_t v);
static void cd_level_03(uint32_t v);
static void cd_level_04(uint32_t v);
static void cd_level_05(uint32_t v);
static void cd_level_06(uint32_t v);
static void cd_level_07(uint32_t v);
static void cd_level_08(uint32_t v);
static void cd_level_09(uint32_t v);
static void cd_level_10(uint32_t v);
static void cd_level_11(uint32_t v);

__attribute__((noinline))
static void cd_level_11(uint32_t v)
{
    v ^= 0xDEADBEEFu;
    v = v * 0x01000193u;
    s_cd_acc[11] = v;
}

__attribute__((noinline))
static void cd_level_10(uint32_t v)
{
    v ^= 0xCAFEBABEu;
    v = v * 0x0100012Bu;
    s_cd_acc[10] = v;
    cd_level_11(v * 3u);
}

__attribute__((noinline))
static void cd_level_09(uint32_t v)
{
    v ^= 0xFEEDFACEu;
    v = v * 0x01000137u;
    s_cd_acc[9] = v;
    cd_level_10(v * 3u);
}

__attribute__((noinline))
static void cd_level_08(uint32_t v)
{
    v ^= 0x8BADF00Du;
    v = v * 0x01000145u;
    s_cd_acc[8] = v;
    cd_level_09(v * 3u);
}

__attribute__((noinline))
static void cd_level_07(uint32_t v)
{
    v ^= 0xD15EA5E0u;
    v = v * 0x0100014Fu;
    s_cd_acc[7] = v;
    cd_level_08(v * 3u);
}

__attribute__((noinline))
static void cd_level_06(uint32_t v)
{
    v ^= 0xC0DEB00Cu;
    v = v * 0x01000159u;
    s_cd_acc[6] = v;
    cd_level_07(v * 3u);
}

__attribute__((noinline))
static void cd_level_05(uint32_t v)
{
    v ^= 0xBADDCAFEu;
    v = v * 0x01000163u;
    s_cd_acc[5] = v;
    cd_level_06(v * 3u);
}

__attribute__((noinline))
static void cd_level_04(uint32_t v)
{
    v ^= 0xFACEB00Cu;
    v = v * 0x0100016Fu;
    s_cd_acc[4] = v;
    cd_level_05(v * 3u);
}

__attribute__((noinline))
static void cd_level_03(uint32_t v)
{
    v ^= 0xBEEFCAFEu;
    v = v * 0x01000177u;
    s_cd_acc[3] = v;
    cd_level_04(v * 3u);
}

__attribute__((noinline))
static void cd_level_02(uint32_t v)
{
    v ^= 0xA5A5A5A5u;
    v = v * 0x01000181u;
    s_cd_acc[2] = v;
    cd_level_03(v * 3u);
}

__attribute__((noinline))
static void cd_level_01(uint32_t v)
{
    v ^= 0x5A5A5A5Au;
    v = v * 0x0100018Bu;
    s_cd_acc[1] = v;
    cd_level_02(v * 3u);
}

__attribute__((noinline))
static void cd_level_00(uint32_t v)
{
    v ^= 0x1BADB002u;
    v = v * 0x01000193u;
    s_cd_acc[0] = v;
    cd_level_01(v * 3u);
}

__attribute__((noinline))
void stress_calldepth_run(void)
{
    cd_level_00(0x12345678u);
}
