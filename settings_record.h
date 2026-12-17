#ifndef SETTINGS_RECORD_H
#define SETTINGS_RECORD_H

#include <stdbool.h>
#include <stdint.h>

#include "settings.h"

#ifdef __cplusplus
extern "C" {
#endif

/* The settings as stored in flash (settings.c writes and reads the sectors):
 * the record's layout, and reading the layouts older firmware wrote. Kept
 * free of hardware for tests/run.sh (tests/test_settings.c). */

#define SETTINGS_MAGIC   0x32345850u /* "PX42" */
#define SETTINGS_VERSION 15          /* bump when px_settings_t changes, and add the old one to older[] */

typedef struct {
    uint32_t magic;
    uint32_t version;
    px_settings_t settings;
    uint32_t checksum;
} settings_record_t;

/* A record of s, today's layout: zeroed first (the padding too, so the
 * checksum is stable), then filled and checksummed. */
void settings_record_make(settings_record_t *r, const px_settings_t *s);

/* Reads r into out, which holds the defaults: a record from older firmware
 * fills only what it has. False (out untouched) if r isn't a good record of
 * today's layout or one of the older ones. */
bool settings_record_load(const settings_record_t *r, px_settings_t *out);

/* The record is kept in two flash sectors, written in turn (settings.c), each
 * holding it at the start of its first page, with a count at the page's end
 * that says which is newer. */
#define SETTINGS_PAGE_SIZE 256 /* a flash page: written whole */

/* A page's count: 0 if unwritten (an erased sector, or older firmware's
 * record, which had none). */
uint32_t settings_record_sequence(const uint8_t *page);

/* Puts the count at the page's end, after settings_record_make() at its start. */
void settings_record_stamp(uint8_t *page, uint32_t sequence);

/* Reads the newer page's record into out (which holds the defaults), else
 * the other's -- a power cut in the middle of a save leaves the newer one
 * cut short; neither good: out untouched. Returns the page the next save
 * counts on from: the one read, or else the newer. */
int settings_record_pick(const uint8_t *const page[2], px_settings_t *out);

#ifdef __cplusplus
}
#endif

#endif
