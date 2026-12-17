/* Host stand-in (tests/test_flashdisk.c). */
#ifndef HARDWARE_WATCHDOG_H
#define HARDWARE_WATCHDOG_H
#include <stdbool.h>
#include <stdint.h>
typedef struct { uint32_t scratch[8]; } watchdog_hw_t;
extern watchdog_hw_t host_watchdog;
#define watchdog_hw (&host_watchdog)
static inline void watchdog_update(void) {}
static inline void watchdog_disable(void) {}
static inline void watchdog_enable(uint32_t ms, bool pause_on_debug) { (void) ms; (void) pause_on_debug; }
#endif
