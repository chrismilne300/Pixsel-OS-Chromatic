/* Host-only scripted mock of MIT source. No hardware, register or file I/O. */
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "upstream/x_diskio.c"
static uint8_t script[600];
static size_t cursor, len;
static unsigned starts, finishes, tx;
void CS_HIGH(void) {}
void CS_LOW(void) {}
uint8_t rcv_spi(void) { assert(cursor < len); return script[cursor++]; }
void xmit_spi(uint8_t x) { (void)x; ++tx; }
void disk_access_start(void) { ++starts; }
void disk_access_finish(void) { ++finishes; }
void init_spi(void) { assert(!"init not exercised"); }
void on_disk_init(void) { assert(!"init not exercised"); }
void dly_100us(void) { assert(!"init not exercised"); }

static void response(uint8_t token, uint8_t fill) {
    len=cursor=0;
    script[len++]=0xff; /* synthetic pre-response clocks */
    script[len++]=0xff;
    script[len++]=0x00; /* abstract success response */
    script[len++]=token;
    if (token==0xfe) {
        for (unsigned i=0; i<512; ++i) script[len++]=fill;
        script[len++]=0;script[len++]=0; /* intentionally wrong CRC for fill 0x5a */
    }
    script[len++]=0xff;
}
static uint16_t crc16(const uint8_t *data,size_t n) {
    uint16_t crc=0;
    while (n--) { crc ^= (uint16_t)*data++<<8; for (int j=0;j<8;j++) crc=(uint16_t)((crc<<1)^((crc&0x8000)?0x1021:0)); }
    return crc;
}
int main(void) {
    uint8_t out[512];
    /* Set private cache and synthetic mode for deterministic testing of read function.
       This intentionally does NOT execute physical init or model any mapper. */
    CardType=CT_SD2|CT_BLOCK;CachedSector=0xffffffff;
    memset(SectorCache,0,512);
    response(0xfe,0x5a);
    assert(disk_readp(out,7,0,512)==RES_OK && cursor==len && starts==1 && finishes==1);
    assert(out[0]==0x5a && crc16(out,512)!=0);
    printf("CRC_FAILURE_ACCEPTED upstream_result=RES_OK calculated_crc=%04x supplied_crc=0000\n",crc16(out,512));
    response(0x01,0x00);
    memset(out,0,512);
    assert(disk_readp(out,8,0,512)==RES_ERROR && cursor==len && starts==2 && finishes==2);
    assert(CachedSector==8 && out[0]==0);
    printf("INVALID_TOKEN_FIRST_RESULT=RES_ERROR_CACHE_MARKED_LBA_8\n");
    assert(disk_readp(out,8,0,512)==RES_OK);
    assert(out[0]==0x5a && starts==2 && finishes==2);
    printf("STALE_CACHE_ACCEPTED retry=RES_OK retained_LBA_7_first_byte=%02x independent_reads=0\n",out[0]);
    CardType=CT_SD1;CachedSector=0xffffffff;
    response(0xfe,0xa6);
    assert(disk_readp(out,2,0,512)==RES_OK && CachedSector==1024);
    assert(starts==3 && finishes==3);
    assert(disk_readp(out,1024,0,512)==RES_OK && starts==3 && finishes==3 && out[0]==0xa6);
    printf("LOGICAL_CACHE_KEY_ALIAS_ACCEPTED seed_LBA=2 requested_LBA=1024 physical_reads_on_alias=0\n");
    printf("MOCK_REGRESSION_3_OF_3_UNSAFE_BEHAVIORS_REPRODUCED no_hardware_actions\n");
    return 0;
}
