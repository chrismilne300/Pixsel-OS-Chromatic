#ifndef CHR_R07_RLE_H
#define CHR_R07_RLE_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
/* Untrusted byte stream, trusted allocation extent. R7RL, LE w/h, bpp,
 * reserved=0, header=12; (h+1) LE32 payload-relative offsets, repeated
 * [count:1, pixel:bpp]. Immutable stream throughout a transaction. */
typedef struct { const uint8_t *bytes; size_t size; uint16_t w,h; uint8_t bpp; } chr_rle;
bool chr_rle_info(chr_rle *r,const uint8_t *bytes,size_t size);
bool chr_rle_validate(const chr_rle *r);
bool chr_rle_read(const chr_rle *r,uint16_t x,uint16_t y,uint16_t len,uint8_t *out,size_t capacity);
#endif
