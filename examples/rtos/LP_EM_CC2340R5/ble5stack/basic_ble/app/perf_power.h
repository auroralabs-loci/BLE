/* BLE-003: Power increase — synchronous high-energy compute */
#ifndef PERF_POWER_H
#define PERF_POWER_H

/* Run power-intensive workloads synchronously. Called from
 * App_StackInitDoneHandler — all instructions are on the
 * synchronous call path visible to static analysis. */
void perf_power_run(void);

#endif /* PERF_POWER_H */
