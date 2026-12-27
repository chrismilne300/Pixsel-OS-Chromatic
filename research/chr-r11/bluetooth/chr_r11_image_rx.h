#ifndef CHR_R11_IMAGE_RX_H
#define CHR_R11_IMAGE_RX_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
/* Existing !I wire protocol, smallest actual Bluefruit preset. RAM-only,
 * single explicitly authorised transaction. Caller supplies unique nonzero
 * owner, serialises calls, aborts on timeout/disconnect/cancel. */
#define CHR_R11_IMAGE_PIXELS_BYTES 32u
#define CHR_R11_IMAGE_FRAME_BYTES 40u
typedef enum {
    CHR_R11_IMAGE_REJECTED = -1,
    CHR_R11_IMAGE_MORE = 0,
    CHR_R11_IMAGE_READY = 1
} chr_r11_image_result_t;
typedef struct {
    uint32_t owner;
    size_t used;
    uint8_t frame[CHR_R11_IMAGE_FRAME_BYTES];
    bool ready;
    bool fault;
} chr_r11_image_rx_t;
/* Initialise {0}; begin only after take or abort. */
bool chr_r11_image_begin(chr_r11_image_rx_t *rx, uint32_t owner);
chr_r11_image_result_t chr_r11_image_feed(chr_r11_image_rx_t *rx, uint32_t owner,
                                         const uint8_t *bytes, size_t count);
/* Only validated pixels; atomically releases/zeros the session.
 * Output must not alias rx. On failure unchanged. */
bool chr_r11_image_take(chr_r11_image_rx_t *rx, uint32_t owner,
                        uint8_t out[CHR_R11_IMAGE_PIXELS_BYTES]);
bool chr_r11_image_abort(chr_r11_image_rx_t *rx, uint32_t owner);
#endif
