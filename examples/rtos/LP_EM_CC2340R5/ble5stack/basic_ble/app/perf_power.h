#ifndef PERF_POWER_H_
#define PERF_POWER_H_

/* BLE-003: Power Increase — continuous CPU activity + maximum bit-toggle workload.
 * Call perf_power_init() once from appMain() before BLEAppUtil_init(). */

void perf_power_init(void);

#endif /* PERF_POWER_H_ */
