/* Host stand-in (tests/test_flashdisk.c). */
#ifndef HARDWARE_TIMER_H
#define HARDWARE_TIMER_H
#include "pico/time.h"
static inline void busy_wait_us(uint32_t us) { host_now_us += us; }
#endif
