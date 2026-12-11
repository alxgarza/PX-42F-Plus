#ifndef PROFILE_H
#define PROFILE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* A sampling profiler for core 1 (!BENCH, free42_app.cc): its SysTick
 * interrupts `hz` times a second and records the address it interrupted.
 * The samples live in the 32 KB below RETAINED_RAMSTATE that nothing uses
 * until an app runs (retained.h): only call it outside apps. */
void profile_start(uint32_t hz);
/* Stops it; returns how many samples it took (at most PROFILE_MAX). */
uint32_t profile_stop(void);
/* Prints the sample count and the share in flash (XIP) and in RAM, then
 * "PC LR count" for each address sampled. tools/bench.py names the functions. */
void profile_print(void);

#define PROFILE_MAX 4096

#ifdef __cplusplus
}
#endif

#endif
