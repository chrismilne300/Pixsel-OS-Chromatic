/* R21 fixture-only gate. Reuses R19 paired provider and R17 catalogue.
 * No hardware controller I/O, no vendor/GBOS code, no file payload reads/writes. */
#include <stdint.h>
#include <string.h>
#include "r19_provider.h"
#include "r21_gate.h"
#include "diskio.h"
#include "r21_reference.h"
#ifndef R19_OFFLINE_TEST
#error Fixture diagnostic only
#endif
extern const R19Transport paired_fixture;
static R21Receipt stats;
static uint8_t phase; /* 0=pinned probe,1=catalogue */
static uint8_t buffer[512];
static uint32_t cap_pin;
static uint16_t id_pin;
static uint8_t session(uint32_t *cap,uint16_t *id){
 if(!paired_fixture.session(cap,id))return 0;
 if(stats.mode==R21_ID_CHANGE && phase)*id=(uint16_t)(*id+1u);
 return *cap==cap_pin&&*id==id_pin;
}
static uint8_t allowed(uint32_t lba){return paired_fixture.allowed(lba);}
static uint8_t read_sector(uint32_t lba,uint8_t out[512]){
 if(!phase)stats.probe_attempts++;
 else stats.catalogue_attempts++;
 if(stats.mode==R21_REJECT&&!phase&&stats.probe_attempts==2u)return 0;
 if(stats.mode==R21_LATE_READ&&phase&&stats.catalogue_attempts==3u)return 0;
 if(!paired_fixture.read_sector(lba,out))return 0;
 if(!phase&&(stats.mode==R21_WRONG_REF||(stats.mode==R21_DRIFT&&stats.probe_attempts==2u)))out[64]^=1u;
 return 1;
}
static const R19Transport transport={session,allowed,read_sector};
static uint32_t crc32(const uint8_t *b){
 uint8_t j;uint16_t i;uint32_t crc=0xffffffffUL;
 for(i=0;i<512u;i++){
   crc^=b[i];
   for(j=0;j<8u;j++)crc=(crc>>1)^((crc&1u)?0xedb88320UL:0u);
 }
 return crc^0xffffffffUL;
}
void r21_set_mode(uint8_t mode){
 memset(&stats,0,sizeof(stats));stats.mode=mode;
 stats.reference_crc=R21_REF_CRC;
 r19_attach_test(0);
}
void r21_receipt(R21Receipt *out){if(out)*out=stats;}
static uint8_t fail(R17Page *out,uint8_t result,uint8_t status){
 if(out)memset(out,0,sizeof(*out));
 stats.status=status;
 r19_attach_test(0); /* detach on all failures; no stale backend or rows */
 return result;
}
uint8_t r21_gate_page(const char *path,uint8_t page,R17Page *out){
 uint8_t r;uint16_t epoch;
 stats.gate_count++;stats.probe_attempts=stats.catalogue_attempts=0;
 stats.observed_crc=0;stats.status=R21_IDLE;phase=0;
 if(!out)return fail(out,R17_PATH,R21_BLOCKED);
 memset(out,0,sizeof(*out));
 if(!stats.mode||stats.mode>=R21_MODES)return fail(out,R17_NOT_READY,R21_BLOCKED);
 if(!paired_fixture.session(&cap_pin,&id_pin)||cap_pin!=R21_REF_CAP||id_pin!=1u)return fail(out,R17_NOT_READY,R21_BLOCKED);
 r19_attach_test(&transport);
 if(!r17_provider_begin())return fail(out,R17_NOT_READY,R21_PAIR_FAIL);
 epoch=r17_provider_epoch();
 if(disk_initialize()||disk_readp(buffer,0UL,0u,512u)!=RES_OK||
    !r17_provider_clean()||r17_provider_epoch()!=epoch||
    stats.probe_attempts!=2u||r19_sector_reads()!=2u)
   return fail(out,R17_IO,R21_PAIR_FAIL);
 stats.observed_crc=crc32(buffer);
 if(stats.observed_crc!=R21_REF_CRC||memcmp(buffer,reference,512u))
   return fail(out,R17_IO,R21_REF_FAIL);
 memset(buffer,0,sizeof(buffer));
 /* R19 will reopen before mount; guarded phase keeps cap+identity unchanged.
  * This tests nominal session pinning, not authenticity of physical media identity. */
 phase=1;
 r=r17_catalogue_page(path,page,out);
 if(r!=R17_OK||!out->valid||!r17_provider_clean())return fail(out,r==R17_OK?R17_IO:r,R21_CATALOGUE_FAIL);
 stats.status=R21_PASS;
 r19_attach_test(0);
 return R17_OK;
}
