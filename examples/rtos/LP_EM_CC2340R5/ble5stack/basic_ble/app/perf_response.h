/* BLE-001: Response time degradation — synchronous compute workload */
#ifndef PERF_RESPONSE_H
#define PERF_RESPONSE_H

/* Run heavy compute workloads synchronously. Called from
 * App_StackInitDoneHandler — all instructions are on the
 * synchronous call path visible to static analysis. */
void perf_response_run(void);

#endif /* PERF_RESPONSE_H */
