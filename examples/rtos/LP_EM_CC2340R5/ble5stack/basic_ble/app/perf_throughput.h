#ifndef PERF_THROUGHPUT_H_
#define PERF_THROUGHPUT_H_

/* BLE-002: Throughput Time Degradation — 32-function call-chain workload.
 * Call perf_throughput_init() once from appMain() before BLEAppUtil_init(). */

void perf_throughput_init(void);

#endif /* PERF_THROUGHPUT_H_ */
