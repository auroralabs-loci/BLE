/* BLE-006: Code Size Reduction — Compact Module Initialization
 *
 * Replaces the verbose sequential if/status blocks in
 * App_StackInitDoneHandler with a compact table-driven dispatch loop.
 * Fewer branch instructions → smaller .text section.
 */

#ifndef OPT_INIT_H
#define OPT_INIT_H

#include <ti/bleapp/ble_app_util/inc/bleapputil_api.h>

/* Compact init dispatch — called from App_StackInitDoneHandler. */
void opt_init_modules(void);

#endif /* OPT_INIT_H */
