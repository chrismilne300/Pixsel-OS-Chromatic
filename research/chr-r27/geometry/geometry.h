#ifndef R27_GEOMETRY_H
#define R27_GEOMETRY_H
#include <stdint.h>
/* Explicit external format selection. Narrower than R06: capacity is
 * 1..UINT32_MAX, exclusive end must be representable in uint32_t.
 * Caller supplies verified full-sector callback and private 512-byte scratch.
 * No hardware attachment, no direct device I/O or writes. */
#define R27_SUPERFLOPPY 1u
#define R27_MBR 2u
typedef struct {
 uint32_t start,end,reserved,fatsz,spc,root,clusters,data;
} R27Geometry;
typedef uint8_t (*R27VerifiedRead)(uint32_t lba, uint8_t *scratch);
uint8_t r27_geometry(uint8_t kind,uint32_t capacity,R27VerifiedRead verified_read,
                     uint8_t *scratch,R27Geometry *out);
#endif
