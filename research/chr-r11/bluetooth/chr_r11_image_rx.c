#include "chr_r11_image_rx.h"
#include <string.h>

static bool owns(const chr_r11_image_rx_t *rx, uint32_t owner)
{
    return rx && owner && rx->owner == owner;
}
static chr_r11_image_result_t fail(chr_r11_image_rx_t *rx)
{
    memset(rx->frame, 0, sizeof(rx->frame));
    rx->used = 0;
    rx->ready = false;
    rx->fault = true;
    return CHR_R11_IMAGE_REJECTED;
}
bool chr_r11_image_begin(chr_r11_image_rx_t *rx, uint32_t owner)
{
    if (!rx || !owner || rx->owner) return false;
    memset(rx, 0, sizeof(*rx));
    rx->owner = owner;
    return true;
}
chr_r11_image_result_t chr_r11_image_feed(chr_r11_image_rx_t *rx, uint32_t owner,
                                         const uint8_t *bytes, size_t count)
{
    static const uint8_t header[] = {0x21, 0x49, 16, 4, 0, 4, 0};
    if (!owns(rx, owner) || rx->fault) return CHR_R11_IMAGE_REJECTED;
    if (!bytes || !count || rx->ready || rx->used > sizeof(rx->frame) ||
        count > sizeof(rx->frame) - rx->used) return fail(rx);
    for (size_t i = 0; i < count; ++i) {
        if (rx->used < sizeof(header) && bytes[i] != header[rx->used])
            return fail(rx);
        rx->frame[rx->used++] = bytes[i];
    }
    if (rx->used < sizeof(rx->frame)) return CHR_R11_IMAGE_MORE;
    uint8_t sum = 0;
    for (size_t i = 0; i < sizeof(rx->frame); ++i)
        sum = (uint8_t)(sum + rx->frame[i]);
    if (sum != 0xff) return fail(rx);
    rx->ready = true;
    return CHR_R11_IMAGE_READY;
}
bool chr_r11_image_take(chr_r11_image_rx_t *rx, uint32_t owner,
                        uint8_t out[CHR_R11_IMAGE_PIXELS_BYTES])
{
    if (!owns(rx, owner) || rx->fault || !rx->ready || !out) return false;
    memcpy(out, rx->frame + 7, CHR_R11_IMAGE_PIXELS_BYTES);
    memset(rx, 0, sizeof(*rx));
    return true;
}
bool chr_r11_image_abort(chr_r11_image_rx_t *rx, uint32_t owner)
{
    if (!owns(rx, owner)) return false;
    memset(rx, 0, sizeof(*rx));
    return true;
}
