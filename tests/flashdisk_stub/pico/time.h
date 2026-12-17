/* Host stand-in (tests/test_flashdisk.c). */
#ifndef PICO_TIME_H
#define PICO_TIME_H
#include <stdint.h>
extern uint64_t host_now_us;
static inline uint64_t time_us_64(void) { return host_now_us; }
#endif
