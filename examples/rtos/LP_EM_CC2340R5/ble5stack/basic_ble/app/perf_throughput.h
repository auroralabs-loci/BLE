/* BLE-002: Throughput degradation — synchronous 32-function call chain */
#ifndef PERF_THROUGHPUT_H
#define PERF_THROUGHPUT_H

/* Call 32 noinline workers synchronously. Called from
 * App_StackInitDoneHandler — wide call graph visible to static analysis. */
void perf_throughput_run(void);

#endif /* PERF_THROUGHPUT_H */
