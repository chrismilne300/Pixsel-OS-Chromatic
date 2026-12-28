#include <stdint.h>
#include <string.h>
#include "diskio.h"
#include "r19_provider.h"
/* No production attach route. */
static const R19Transport *transport;
static uint8_t fault=1, initialized, active;
static uint16_t epoch, identity, reads;
static uint32_t capacity;
static uint8_t first[512],second[512];
#ifdef R19_OFFLINE_TEST
void r19_attach_test(const R19Transport *t){transport=t;fault=1;active=0;epoch++;}
uint16_t r19_sector_reads(void){return reads;}
#endif
static uint8_t check_identity(void){
 uint32_t cap;uint16_t id;
 if(!active||!transport||!transport->session(&cap,&id)||cap!=capacity||id!=identity){if(!fault)epoch++;fault=1;active=0;return 0;}
 return 1;
}
uint8_t r17_provider_begin(void){
 uint32_t cap;uint16_t id;reads=0;initialized=0;active=0;fault=1;
 if(!transport||!transport->session||!transport->allowed||!transport->read_sector||!transport->session(&cap,&id)||!cap){epoch++;return 0;}
 if(cap!=capacity||id!=identity){epoch++;capacity=cap;identity=id;}
 active=1;fault=0;return 1;
}
uint8_t r17_provider_clean(void){return !fault&&check_identity();}
uint16_t r17_provider_epoch(void){return epoch;}
DSTATUS disk_initialize(void){if(fault||initialized||!check_identity()){fault=1;return STA_NOINIT;}initialized=1;return 0;}
static DRESULT fail(DRESULT result){fault=1;return result;}
DRESULT disk_readp(uint8_t *dst,uint32_t lba,uint16_t off,uint16_t count){
 if(fault||!initialized||!check_identity())return fail(RES_NOTRDY);
 if(!dst||!count||off>=512u||count>512u-off||lba>=capacity||!transport->allowed(lba))return fail(RES_PARERR);
 if(reads>1022u)return fail(RES_ERROR);
 reads++;if(!transport->read_sector(lba,first)||!check_identity())return fail(RES_ERROR);
 reads++;if(!transport->read_sector(lba,second)||!check_identity()||memcmp(first,second,512))return fail(RES_ERROR);
 memcpy(dst,first+off,count);return RES_OK;
}
