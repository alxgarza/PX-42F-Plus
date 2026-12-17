/* Host stand-in (tests/test_flashdisk.c): the flash is a RAM array, as
 * the chip behaves -- an erase sets a sector's bytes to 0xFF, programming
 * can only clear bits. XIP_BASE is where flashdisk.c reads it: the test
 * points it at the array. */
#ifndef HARDWARE_FLASH_H
#define HARDWARE_FLASH_H
#include <stddef.h>
#include <stdint.h>
#define FLASH_SECTOR_SIZE 4096u
#define FLASH_PAGE_SIZE   256u
extern uintptr_t host_xip_base;
#define XIP_BASE host_xip_base
void flash_range_erase(uint32_t offset, size_t count);
void flash_range_program(uint32_t offset, const uint8_t *data, size_t count);
#endif
