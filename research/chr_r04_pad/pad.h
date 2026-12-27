#ifndef CHR_R04_PAD_H
#define CHR_R04_PAD_H
#include <stdbool.h>
#include <stdint.h>
/* Offline report codec; no platform, Bluetooth, UART or hardware API. */
enum { CHR_PAD_REPORT_ID = 1, CHR_PAD_BYTES = 3, CHR_PAD_MAX_AGE_MS = 100 };
typedef struct { uint8_t bytes[CHR_PAD_BYTES]; } chr_pad_report;
typedef struct {
    bool enabled, subscribed, fresh;
    uint64_t sample_ms;
    uint16_t raw;
} chr_pad_session;
/* Explicit session controls. Any change clears held state. */
void chr_pad_set_session(chr_pad_session *s, bool enabled, bool subscribed);
/* Only complete, decoded physical status (0..0x3ff) is accepted.
 * Nonmonotonic timestamps or invalid fields revoke freshness. */
bool chr_pad_sample(chr_pad_session *s, uint16_t raw, uint64_t now_ms);
/* Current report: neutral if disabled, disconnected, stale or in menu.
 * Delivery of neutral after disconnect is NOT guaranteed by this codec. */
chr_pad_report chr_pad_current(const chr_pad_session *s, uint64_t now_ms);
#endif
