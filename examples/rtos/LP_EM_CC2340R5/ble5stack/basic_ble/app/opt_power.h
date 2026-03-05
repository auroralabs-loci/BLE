/* BLE-004: Power Reduction — BLE Parameter Optimization
 *
 * Reduces power consumption by:
 *   1. Increasing BLE connection intervals (via .syscfg) → fewer radio wake-ups
 *   2. Reducing FreeRTOS heap (via .syscfg) → less powered SRAM
 *   3. Lowering TX power at init → less radio transmit energy per event
 */

#ifndef OPT_POWER_H
#define OPT_POWER_H

/* Call once from appMain() before BLEAppUtil_init(). */
void opt_power_init(void);

#endif /* OPT_POWER_H */
