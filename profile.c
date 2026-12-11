#include "profile.h"

#include <stdio.h>
#include <stdlib.h>

#include "hardware/clocks.h"
#include "hardware/regs/addressmap.h"
#include "hardware/regs/xip.h"
#include "hardware/structs/qmi.h"
#include "hardware/structs/scb.h"
#include "hardware/structs/systick.h"
#include "hardware/watchdog.h"
#include "retained.h"

/* 32 KB from 0x20058000: after the framebuffer's 4 KB, below the RAM state. */
typedef struct {
    uint32_t pc, lr;
} sample_t;
static sample_t *const samples = (sample_t *) (RETAINED_BASE + 0x1000u);
static volatile uint32_t count;
/* The XIP cache's own counters (write to clear), core 0's fetches too. */
#define XIP_CTR(offset) (*(volatile uint32_t *) (XIP_CTRL_BASE + (offset)))
static uint32_t hits, accesses;

_Static_assert(RETAINED_BASE + 0x1000u + PROFILE_MAX * sizeof(sample_t) <= RETAINED_RAMSTATE, "samples fit below the RAM state");

/* The interrupted PC is word 6 of the frame the exception stacked, on
 * whichever stack was in use (EXC_RETURN bit 2), and LR word 5: in a
 * function that has called nothing yet, or in a leaf, its caller. */
void profile_sample(const uint32_t *frame) {
    if (count < PROFILE_MAX)
        samples[count++] = (sample_t){frame[6], frame[5]};
}

__attribute__((naked)) static void systick_handler(void) {
    __asm volatile("tst lr, #4\n"
                   "ite eq\n"
                   "mrseq r0, msp\n"
                   "mrsne r0, psp\n"
                   "b profile_sample\n");
}

void profile_start(uint32_t hz) {
    count = 0;
    /* The vector table is in RAM, and both cores use it; core 0 never
     * enables its SysTick. */
    ((uint32_t *) scb_hw->vtor)[15] = (uint32_t) systick_handler;
    systick_hw->csr = 0;
    systick_hw->rvr = clock_get_hz(clk_sys) / hz - 1;
    systick_hw->cvr = 0;
    XIP_CTR(XIP_CTR_HIT_OFFSET) = 0;
    XIP_CTR(XIP_CTR_ACC_OFFSET) = 0;
    systick_hw->csr = 0x7; /* processor clock, interrupt, on */
}

uint32_t profile_stop(void) {
    systick_hw->csr = 0;
    hits = XIP_CTR(XIP_CTR_HIT_OFFSET);
    accesses = XIP_CTR(XIP_CTR_ACC_OFFSET);
    return count;
}

static int by_address(const void *a, const void *b) {
    const sample_t *x = (const sample_t *) a, *y = (const sample_t *) b;
    if (x->pc != y->pc)
        return x->pc < y->pc ? -1 : 1;
    return x->lr < y->lr ? -1 : x->lr > y->lr;
}

void profile_print(void) {
    uint32_t n = count, in_flash = 0;
    qsort(samples, n, sizeof(sample_t), by_address);
    for (uint32_t i = 0; i < n; i++)
        if (samples[i].pc >> 28 == 1)
            in_flash++;
    printf("samples %lu flash %lu ram %lu\n", (unsigned long) n, (unsigned long) in_flash,
           (unsigned long) (n - in_flash));
    printf("xip hits %lu of %lu (%lu.%lu%%), qmi timing %08lx rfmt %08lx rcmd %08lx\n", (unsigned long) hits,
           (unsigned long) accesses, (unsigned long) (accesses ? hits * 1000ull / accesses / 10 : 0),
           (unsigned long) (accesses ? hits * 1000ull / accesses % 10 : 0), (unsigned long) qmi_hw->m[0].timing,
           (unsigned long) qmi_hw->m[0].rfmt, (unsigned long) qmi_hw->m[0].rcmd);
    for (uint32_t i = 0; i < n;) {
        uint32_t j = i;
        while (j < n && samples[j].pc == samples[i].pc && samples[j].lr == samples[i].lr)
            j++;
        printf("%08lx %08lx %lu\n", (unsigned long) samples[i].pc, (unsigned long) samples[i].lr,
               (unsigned long) (j - i));
        i = j;
        if ((i & 63) == 0)
            watchdog_update();
    }
}
