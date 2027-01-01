/* SPDX-License-Identifier: GPL-3.0-only
 * Pixsel OS cartridge manager — validate a staged GB/GBC transfer before
 * handing it to Shiny Relay's existing X7 transaction and recovery controller.
 * Upstream f38b41dc689741e7a51eb4917077999e754c0600. No independent SD writer.
 */
#include <stddef.h>
#include <string.h>
#include "pixsel_x7.h"
#include "cf_x7.h"
#include "cf_rc_dev.h"

static int alnum_ascii(unsigned c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
}

static int valid_name(const char *s, int colour) {
    size_t i = 0;
    if (!s || !alnum_ascii((unsigned char)*s)) return 0;
    for (; i <= 40 && s[i] && s[i] != '.'; ++i) {
        unsigned c = (unsigned char)s[i];
        if (!alnum_ascii(c) && c != '-' && c != '_' && c != ' ') return 0;
    }
    return i >= 12 && i <= 40 && s[i-1] != ' ' && !strcmp(s+i, colour ? ".gbc" : ".gb");
}

static int valid_mapper(unsigned type, unsigned code, unsigned ram, uint32_t save) {
    static const uint32_t bytes[] = {0, 2048, 8192, 32768, 131072, 65536};
    if (ram >= sizeof bytes / sizeof bytes[0]) return 0;
    uint32_t capacity = bytes[ram];
    switch (type) {
    case 0: return !code && !ram && !save;
    case 5: case 6: return !ram && code <= 3 && (!save || save == 512);
    case 1: case 15: case 17: return code <= 6 && !ram && !save;
    case 2: case 3: case 16: case 18: case 19:
        if (!ram || capacity > 32768 || code > 6) return 0;
        break;
    case 0x19: case 0x1c: return !ram && !save;
    case 0x1a: case 0x1b: case 0x1d: case 0x1e:
        if (!ram || (type >= 0x1c && capacity > 65536)) return 0;
        break;
    default: return 0;
    }
    return save == 0 || save == capacity;
}

const char *pixsel_x7_install(const char *filename, uint32_t rom_size,
                              uint32_t save_size, uint32_t crc, const uint8_t sha[32]) {
    if (X7_Active()) return "X7 IS BUSY";
    if (X7_RecoveryPending()) return "X7 RECOVERY REQUIRED";
    if (!sha || rom_size < 32768u || (uint64_t)rom_size + save_size > CF_RC_ROM_MAX)
        return "CHECK PAIR SIZE";
    uint8_t h[0x50];
    if (CfRc_PsramRead(CF_RC_ROM_BASE + 0x100u, h, sizeof h)) return "HEADER READ FAILED";
    uint8_t sum = 0;
    for (unsigned i = 0x34; i < 0x4d; i++) sum = (uint8_t)(sum - h[i] - 1);
    if (memcmp(h+4, "\xce\xed\x66\x66", 4) || sum != h[0x4d] ||
        h[0x48] > 7 || (32768u << h[0x48]) != rom_size) return "INVALID ROM HEADER";
    if (!valid_name(filename, h[0x43] & 128)) return "CHECK X7 GAME NAME";
    if (!valid_mapper(h[0x47], h[0x48], h[0x49], save_size)) return "CHECK MAPPER AND SAVE";
    return X7_Save(filename, rom_size, save_size, 0, crc, sha);
}
