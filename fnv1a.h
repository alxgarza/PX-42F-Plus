#ifndef FNV1A_H
#define FNV1A_H

#include <stddef.h>
#include <stdint.h>

/* FNV-1a, 32 bits: the checksum of the settings record, the RAM copy of the
 * memory and the built-in sounds on the drive. Each is stored, so this must
 * never change. Start with FNV1A_START; a long run can go in pieces, each
 * piece's result the next one's start. */
#define FNV1A_START 0x811C9DC5u

static inline uint32_t fnv1a(uint32_t h, const void *data, size_t n) {
    const uint8_t *p = (const uint8_t *) data;
    for (size_t i = 0; i < n; i++)
        h = (h ^ p[i]) * 16777619u;
    return h;
}

#endif
