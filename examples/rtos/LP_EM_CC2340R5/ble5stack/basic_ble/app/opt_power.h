/* BLE-004: Power reduction — consolidated init + reduced heap */
#ifndef OPT_POWER_H
#define OPT_POWER_H

#include <ti/bleapp/ble_app_util/inc/bleapputil_api.h>

/* Consolidated module initialization using table-driven dispatch.
 * Replaces 5+ individual Module_start() + if/status blocks with a
 * single loop — fewer instructions on the synchronous critical path. */
void opt_power_init_modules(void);

#endif /* OPT_POWER_H */
