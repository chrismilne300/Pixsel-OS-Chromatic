/* Host-fixture transport only: no safe physical interface claimed. R17 parser remains unchanged. */
#include <stdint.h>
#include <string.h>
#include "pff.h"
#include "diskio.h"
#include "native_bridge.h"
#include "r28_fixture.h"
#include "geometry.h"
#include "chain_guard.h"

volatile uint8_t __at(0xc020) r27_case;
volatile uint8_t __at(0xc021) r27_mode;
uint16_t r27_raw,r27_pairs,r27_max_raw,r27_max_pairs;
uint8_t r27_sticky;
static uint16_t epoch;
static uint8_t online,init;
uint8_t r28_gate;
static R27Geometry geometry;
static uint8_t mirror[512];
static uint8_t sectorbuf[512];
/* Explicit inherited stack ABI from R25. Zero is success. */
uint8_t r27_fetch(uint32_t lba,uint8_t *destination) __sdcccall(0);
#define RAW_MAX 1024u
void r27_session(uint8_t fixture_case,uint16_t e){
 r27_case=fixture_case;r27_mode=0;epoch=e;
 r27_raw=0;r27_pairs=0;r27_sticky=0;online=(fixture_case<10u);init=0;r28_gate=0;
}
uint8_t r30_close(void) __sdcccall(0);
static uint8_t paired_sector(uint32_t lba,uint8_t *dest);
uint8_t r17_provider_begin(void){
 /* Preflight once per immutable synthetic fixture session, before PFF mount. */
 init=0;
 if(!online||r27_sticky)return 0;
 if(!r28_gate){
  const Case *c=&cases[r27_case];
  if(!r27_geometry(c->kind,c->cap,paired_sector,sectorbuf,&geometry)){
   r30_close();r28_gate=2;r27_sticky=1;return 0;
  }
  r28_gate=r28_chain_guard(&geometry,c->roots,paired_sector,sectorbuf,mirror);
  if(r28_gate!=1){r30_close();r27_sticky=1;return 0;}
 }
 return 1;
}
uint8_t r17_provider_clean(void){if(r30_close())r27_sticky=1;return !r27_sticky;}
uint16_t r17_provider_epoch(void){return epoch;}
DSTATUS disk_initialize(void){if(!online||r27_sticky||init++){r27_sticky=1;return STA_NOINIT;}return 0;}
static DRESULT fault(void){if(!r27_sticky)r30_close();r27_sticky=1;return RES_ERROR;}
static const Sector *find(uint32_t lba){
 const Case *c;const Sector *s;uint8_t i;
 if(r27_case>=10u)return 0;
 c=&cases[r27_case];
 if(lba>=c->cap)return 0;
 for(i=0;i<c->count;i++){s=&c->sectors[i];if(lba==s->lba)return s;}
 return 0;
}
static uint8_t matches(const Sector *s){
 const uint8_t *q=sectorbuf;const uint8_t *e=sectorbuf+512u;
 const Patch *p=s->patches;uint16_t n=s->count;
 /* Complete reference comparison; sparse nonzero bytes plus every intervening zero byte. */
 while(n--){
  while(q<sectorbuf+p->offset)if(*q++)return 0;
  if(*q++!=p->value)return 0;p++;
 }
 while(q<e)if(*q++)return 0;
 return 1;
}
static uint8_t raw_fetch(const Sector *s){
 uint8_t status;
 /* Poison workspace before every request to detect incomplete copies; do not expose stale data. */
 memset(sectorbuf,0xa5,sizeof(sectorbuf));
 r27_raw++;if(r27_raw>r27_max_raw)r27_max_raw=r27_raw;
 status=r27_fetch(s->lba,sectorbuf);
 return !status&&matches(s);
}
/* Shared pair boundary. Both geometry and parser pass through same limits. */
static uint8_t paired_sector(uint32_t lba,uint8_t *dest){
 const Sector *s;
 if(r27_sticky||!online||!dest||r27_raw>RAW_MAX-2u){fault();return 0;}
 s=find(lba);if(!s||!raw_fetch(s)||!raw_fetch(s)){fault();return 0;}
 r27_pairs++;if(r27_pairs>r27_max_pairs)r27_max_pairs=r27_pairs;
 if(dest!=sectorbuf)memcpy(dest,sectorbuf,512u);
 return 1;
}
DRESULT disk_readp(uint8_t *dest,uint32_t lba,uint16_t offset,uint16_t count){
 if(!init||r28_gate!=1||!dest||!count||offset>=512u||count>512u-offset)return fault();
 if(!paired_sector(lba,sectorbuf))return RES_ERROR;
 memcpy(dest,sectorbuf+offset,count);
 return RES_OK;
}
#ifdef R27_DIRECT_FIXTURE
/* Direct synthetic regression only. Not the R25 driver, no hardware proof. */
uint8_t r27_fixture_fetch(uint32_t lba,uint8_t *dest){
 const Sector *s=find(lba);const Patch *p;uint16_t n;static uint8_t previous=0xff,hits;
 if(!s)return 1;
 if(previous!=r27_mode){hits=0;previous=r27_mode;}
 if(r27_mode&&lba==cases[r27_case].fault&&++hits==10u){
  if(r27_mode<4u)return 2;
  memset(dest,0,512u);return 0;
 }
 memset(dest,0,512u);p=s->patches;n=s->count;
 while(n--){dest[p->offset]=p->value;p++;}
 return 0;
}
uint8_t r27_fetch(uint32_t lba,uint8_t *destination) __sdcccall(0){return r27_fixture_fetch(lba,destination);}
#endif
