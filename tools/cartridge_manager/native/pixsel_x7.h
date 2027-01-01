/* SPDX-License-Identifier: GPL-3.0-only */
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Call on the owning transfer task with [ROM][optional raw RAM] staged at
 * CF_RC_ROM_BASE. CRC32 and SHA-256 cover the entire staged pair.
 * A null result is success. Any error stops processing; never auto-retry. */
const char *pixsel_x7_install(const char *filename, uint32_t rom_size,
                              uint32_t save_size, uint32_t crc, const uint8_t sha[32]);
#ifdef __cplusplus
}
#endif
