#ifndef CHR_R10_MD_TRANSPORT_H
#define CHR_R10_MD_TRANSPORT_H
#include "receiver_gate.h"
#include <stddef.h>

enum { CHR_MD_MAP_INDEX=0, CHR_MD_REPORT_ID=1, CHR_MD_VALUE_BYTES=2 };
/* Sink MUST consume/copy synchronously. True is local acceptance ONLY.
 * No raw 3-byte report crosses this boundary. */
typedef bool (*chr_md_sink)(void *, unsigned map_index, unsigned report_id,
                            uint8_t *value, size_t size);
bool chr_md_send_normalized(chr_md_sink, void *, chr_pad_report);
bool chr_md_tick(chr_r09_receiver_gate *, uint64_t ms, chr_md_sink, void *);
#endif
