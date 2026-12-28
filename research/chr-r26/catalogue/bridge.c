/* Host-only R17 catalogue adapter. Never link to native ROM or physical media. */
#include <stdint.h>
#include <string.h>
#include "pff.h"
#include "diskio.h"
#include "r17_catalogue.h"
#define MAX_READS 512u
typedef int (*read_sector_fn)(uint32_t, uint8_t *);
static read_sector_fn sector_reader;
static uint32_t capacity;
static uint16_t epoch, reads;
static uint8_t sticky, initialized;
uint8_t r17_provider_begin(void) {
    reads=0; sticky=0; initialized=0;
    return sector_reader != 0 && capacity != 0;
}
uint8_t r17_provider_clean(void) { return !sticky; }
uint16_t r17_provider_epoch(void) { return epoch; }
DSTATUS disk_initialize(void) {
    if(!sector_reader || !capacity || initialized++) { sticky=1; return STA_NOINIT; }
    return 0;
}
static DRESULT fault(void) { sticky=1; return RES_ERROR; }
DRESULT disk_readp(uint8_t *dest,uint32_t lba,uint16_t offset,uint16_t count) {
    uint8_t full[512];
    if(sticky || !initialized || !sector_reader || !dest || !count || offset>=512u ||
       count>512u-offset || lba>=capacity || reads>=MAX_READS) return fault();
    reads++;
    /* Caller must establish complete-sector integrity/identity before success. */
    memset(full,0,sizeof full);
    if(sector_reader(lba,full)!=1) return fault();
    memcpy(dest,full+offset,count);
    return RES_OK;
}
uint8_t r26_page(const char *path,uint8_t n,uint32_t cap,uint16_t ep,
                 read_sector_fn reader,R17Page *out) {
    uint8_t status;
    sector_reader=reader; capacity=cap; epoch=ep;
    reads=0; sticky=0; initialized=0;
    status=r17_catalogue_page(path,n,out);
    sector_reader=0; capacity=0;
    return status;
}
uint16_t r26_read_count(void) { return reads; }
uint8_t r26_sticky(void) { return sticky; }
size_t r26_page_size(void) { return sizeof(R17Page); }
size_t r26_entry_size(void) { return sizeof(R17Entry); }
