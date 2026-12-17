/* Host stand-in (tests/test_flashdisk.c): one thread, no lock needed. */
#ifndef PICO_CRITICAL_SECTION_H
#define PICO_CRITICAL_SECTION_H
typedef int critical_section_t;
static inline void critical_section_init(critical_section_t *c) { (void) c; }
static inline void critical_section_enter_blocking(critical_section_t *c) { (void) c; }
static inline void critical_section_exit(critical_section_t *c) { (void) c; }
#endif
