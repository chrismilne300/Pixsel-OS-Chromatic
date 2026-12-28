#ifndef R19_PROVIDER_H
#define R19_PROVIDER_H
#include <stdint.h>
/* Offline transport contract: independent bounded reads, validated geometry,
 * metadata allowlist and identity change on disconnect/replacement. */
typedef struct {
 uint8_t (*session)(uint32_t *capacity,uint16_t *identity);
 uint8_t (*allowed)(uint32_t lba);
 uint8_t (*read_sector)(uint32_t lba,uint8_t out[512]);
} R19Transport;
#ifdef R19_OFFLINE_TEST
void r19_attach_test(const R19Transport *t);
uint16_t r19_sector_reads(void);
#endif
#endif
