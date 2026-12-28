/* CHR-R19 storage adapter: fail closed until a qualified Kaico backend exists.
 * No hardware register operations. Reuses R17 catalogue provider ABI. */
#include <stdint.h>
#include "diskio.h"
static uint8_t fault;
static uint16_t epoch;
uint8_t r17_provider_begin(void) { fault=1; ++epoch; return 0; }
uint8_t r17_provider_clean(void) { return !fault; }
uint16_t r17_provider_epoch(void) { return epoch; }
DSTATUS disk_initialize(void) { fault=1; return STA_NOINIT; }
DRESULT disk_readp(uint8_t *dst,uint32_t lba,uint16_t off,uint16_t count) {
    (void)dst; (void)lba; (void)off; (void)count;
    fault=1; return RES_NOTRDY;
}
