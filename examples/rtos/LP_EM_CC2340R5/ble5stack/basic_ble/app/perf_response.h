#ifndef PERF_RESPONSE_H_
#define PERF_RESPONSE_H_

/* BLE-001: Response Time Degradation — heavy per-iteration compute workload.
 * Call perf_response_init() once from appMain() before BLEAppUtil_init(). */

void perf_response_init(void);

#endif /* PERF_RESPONSE_H_ */
