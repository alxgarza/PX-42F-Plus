/* Host stand-in (tests/test_flashdisk.c): runs the flash write at once,
 * after the test's hook (what the other core may do meanwhile), or fails
 * it with the test's error. */
#ifndef PICO_FLASH_H
#define PICO_FLASH_H
#include <stdint.h>
#define PICO_OK 0
int flash_safe_execute(void (*fn)(void *), void *param, uint32_t timeout_ms);
#endif
