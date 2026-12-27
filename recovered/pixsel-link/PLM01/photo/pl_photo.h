#ifndef PL_PHOTO_H
#define PL_PHOTO_H
#include <stddef.h>
#include <stdint.h>
#define PL_PHOTO_BYTES 3584
/* Both are 128 x 112, white=0/black=3 indices; GBC tile palette assignment
 * must match this convention. Inputs/outputs must be disjoint 3584-byte buffers.
 * Format conversion only; no radio, image rendering, metadata, or compression. */
int pl_photo_gbc_to_lab10(const uint8_t *tiles,size_t n,uint8_t *packed,size_t capacity);
int pl_photo_lab10_to_gbc(const uint8_t *packed,size_t n,uint8_t *tiles,size_t capacity);
#endif
