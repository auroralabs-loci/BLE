/* BLE-005: Memory Footprint Reduction
 *
 * Reduces memory usage by:
 *   1. Shrinking FreeRTOS heap (via .syscfg) from 17,584 to 12,288 bytes
 *   2. Shrinking idle task stack (via .syscfg) from 304 to 256 bytes
 *   3. Reducing BLE app task stack from 1024 to 768 words
 *   4. Reducing FreeRTOS timer stack (via .syscfg) from 400 to 320 bytes
 */

#ifndef OPT_MEMORY_H
#define OPT_MEMORY_H

/* Call once from appMain() before BLEAppUtil_init(). */
void opt_memory_init(void);

#endif /* OPT_MEMORY_H */
