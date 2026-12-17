/* The drive's write-back cache (flashdisk.c) on the Mac, the flash a RAM
 * array (tests/flashdisk_stub/). Everything the drive holds goes through
 * it: the calculator's writes (core 1, which flushes itself when the cache
 * is full), the computer's over USB (core 0, which waits for core 1), and
 * the writes back to flash -- during which core 0 may write again. A model
 * of the drive is kept beside it: every read, and the flash at the end,
 * must match it. Losing a write here is losing a file. */
#include <stdio.h>
#include <string.h>

#include "flash_layout.h"
#include "flashdisk.h"
#include "hardware/flash.h"
#include "hardware/watchdog.h"

static int failures;

#define CHECK(cond, ...)                  \
    do {                                  \
        if (!(cond)) {                    \
            printf("FAIL: " __VA_ARGS__); \
            printf("\n");                 \
            failures++;                   \
        }                                 \
    } while (0)

/* ----- the stand-ins' state ----- */

uint64_t host_now_us;
watchdog_hw_t host_watchdog;
uintptr_t host_xip_base;
char __flash_binary_end; /* flashdisk_init() checks the program ends below the drive */

static uint8_t host_flash[FLASH_DISK_OFFSET + FLASH_DISK_SIZE];
static uint8_t model[FLASH_DISK_SIZE];
static int erases;
static int fail_rc;               /* flash_safe_execute()'s answer: 0 writes */
static void (*during_flush)(void); /* what core 0 does while core 1 writes flash */

void flash_range_erase(uint32_t offset, size_t count) {
    memset(host_flash + offset, 0xFF, count);
    erases++;
}

void flash_range_program(uint32_t offset, const uint8_t *data, size_t count) {
    for (size_t i = 0; i < count; i++)
        host_flash[offset + i] &= data[i]; /* as the chip: bits only cleared */
}

int flash_safe_execute(void (*fn)(void *), void *param, uint32_t timeout_ms) {
    (void) timeout_ms;
    static bool inside;
    if (during_flush != NULL && !inside) {
        inside = true;
        during_flush();
        inside = false;
    }
    if (fail_rc != 0)
        return fail_rc; /* the SDK's: couldn't park the other core, nothing written */
    fn(param);
    return 0;
}

void crash_note_flash_error(int rc, uint32_t flash_offset) {
    (void) rc;
    (void) flash_offset;
}

/* ----- the test ----- */

static uint32_t rng = 12345;

static uint32_t next(void) { /* xorshift32 */
    rng ^= rng << 13;
    rng ^= rng >> 17;
    rng ^= rng << 5;
    return rng;
}

#define AREA (12 * FLASH_SECTOR_SIZE) /* three times the cache: evictions all the time */

/* Core 1's bytes, and core 0's: core 0 writes while core 1 is in the
 * middle of its own write (it may flush to make room). */
static uint8_t buf[3 * FLASH_SECTOR_SIZE], buf0[FLASH_SECTOR_SIZE];

static void random_bytes(uint8_t *p, uint32_t n) {
    for (uint32_t i = 0; i < n; i++)
        p[i] = (uint8_t) next();
}

static bool reads_as_model(uint8_t *into, uint32_t addr, uint32_t len) {
    return flashdisk_read(addr, into, len) && memcmp(into, model + addr, len) == 0;
}

/* Core 0's waits: core 1 flushes a sector meanwhile (core 0 is waiting,
 * so it writes nothing during that flush), or core 0 gives up. */
static bool core1_flushes(void) {
    void (*hook)(void) = during_flush;
    during_flush = NULL;
    flashdisk_flush_one();
    during_flush = hook;
    return true;
}

static bool gives_up(void) {
    return false;
}

/* A computer's write, within one sector (a USB block): all of it or none. */
static void core0_write(bool (*keep_waiting)(void)) {
    uint32_t sector = next() % (AREA / FLASH_SECTOR_SIZE);
    uint32_t off = next() % FLASH_SECTOR_SIZE;
    uint32_t len = 1 + next() % (FLASH_SECTOR_SIZE - off);
    uint32_t addr = sector * FLASH_SECTOR_SIZE + off;
    random_bytes(buf0, len);
    if (flashdisk_write(addr, buf0, len, keep_waiting))
        memcpy(model + addr, buf0, len);
    else
        CHECK(keep_waiting == gives_up, "core 0's write failed though core 1 flushed for it");
}

/* While a sector goes to flash: the computer writes, and reads what it wrote. */
static void core0_meanwhile(void) {
    if (next() % 2 == 0)
        core0_write(gives_up);
    uint32_t addr = next() % (AREA - 512);
    CHECK(reads_as_model(buf0, addr, 512), "a read during a flush differs at %u", (unsigned) addr);
}

static bool flash_is_model(void) {
    return memcmp(host_flash + FLASH_DISK_OFFSET, model, sizeof(model)) == 0;
}

int main(void) {
    memset(host_flash, 0xFF, sizeof(host_flash));
    memset(model, 0xFF, sizeof(model));
    host_xip_base = (uintptr_t) &__flash_binary_end; /* the program ends at 0 */
    CHECK(flashdisk_init(), "flashdisk_init() refused the drive");
    host_xip_base = (uintptr_t) host_flash;
    CHECK(flashdisk_block_count() == FLASH_DISK_SIZE / FLASHDISK_BLOCK_SIZE, "block count");

    /* Off the end of the drive: refused, whole. */
    CHECK(!flashdisk_write(FLASH_DISK_SIZE - 10, buf, 20, NULL), "a write past the end taken");
    CHECK(!flashdisk_read(FLASH_DISK_SIZE - 10, buf, 20), "a read past the end taken");

    /* Turn about, as on the calculator: its own writes (FatFs, core 1), then
     * USB Drive mode -- the computer's writes (core 0) while core 1 only
     * flushes (statefs_usb_poll()), the computer writing on during those
     * flushes -- and back, each time with the cache as the last left it. */
    for (int i = 0; i < 40000; i++) {
        bool usb = i / 1000 % 2 == 1;
        during_flush = usb ? core0_meanwhile : NULL;
        uint32_t what = next() % 100;
        if (what < 40) {
            if (usb) {
                core0_write(core1_flushes);
            } else { /* any length, across sectors */
                uint32_t len = 1 + next() % sizeof(buf);
                uint32_t addr = next() % (AREA - len);
                random_bytes(buf, len);
                CHECK(flashdisk_write(addr, buf, len, NULL), "core 1's write failed");
                memcpy(model + addr, buf, len);
            }
        } else if (what < 85) {
            uint32_t len = 1 + next() % sizeof(buf);
            uint32_t addr = next() % (AREA - len);
            CHECK(reads_as_model(buf, addr, len), "a read differs at %u, %u bytes (step %d)", (unsigned) addr,
                  (unsigned) len, i);
        } else {
            flashdisk_flush_one();
        }
    }
    during_flush = NULL;
    CHECK(flashdisk_flush_all() && !flashdisk_dirty(), "the last flush");
    CHECK(flash_is_model(), "the flash isn't what was written");

    /* A write to flash that fails (the other core couldn't be parked): the
     * sector stays cached and dirty, readable, and goes at the next flush. */
    random_bytes(buf, 100);
    CHECK(flashdisk_write(5000, buf, 100, NULL), "write");
    memcpy(model + 5000, buf, 100);
    uint32_t errors = flashdisk_error_count();
    fail_rc = -1;
    CHECK(!flashdisk_flush_all(), "a failed flush reported as done");
    CHECK(flashdisk_error_count() == errors + 1 && flashdisk_dirty(), "a failed flush: not counted, or dropped");
    CHECK(reads_as_model(buf, 4096, 4096), "a sector whose flush failed reads wrong");
    fail_rc = 0;
    CHECK(flashdisk_flush_all() && flash_is_model(), "the sector after a failed flush");

    /* The same bytes again (a computer rewriting its FAT): no erase. */
    memcpy(buf, model, 3 * FLASH_SECTOR_SIZE);
    CHECK(flashdisk_write(0, buf, 3 * FLASH_SECTOR_SIZE, NULL), "write");
    int before = erases;
    CHECK(flashdisk_flush_all(), "flush");
    CHECK(erases == before, "unchanged sectors erased again: %d", erases - before);

    printf(failures ? "Flash cache: %d FAILED\n" : "Flash cache: all passed\n", failures);
    return failures != 0;
}
