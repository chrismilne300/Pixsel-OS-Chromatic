/* Native-only synthetic sector source; no physical device or ROM payload. */
#include <stdint.h>
#include <string.h>
#include "r19_provider.h"
#include "r17_fixture.h"
static uint8_t session(uint32_t *cap,uint16_t *identity){
    *cap=cases[1].cap;*identity=1;return 1;
}
static const Sector *find(uint32_t lba){
    const Case *c=cases+1;const Sector *s;uint8_t i;
    for(i=0;i<c->count;i++){s=c->sectors+i;if(s->lba==lba)return s;}
    return 0;
}
static uint8_t allowed(uint32_t lba){return find(lba)!=0;}
static uint8_t read_sector(uint32_t lba,uint8_t out[512]){
    const Sector *s=find(lba);const Patch *p;uint16_t j;
    if(!s)return 0;
    memset(out,0,512u);
    for(j=0;j<s->count;j++){
        p=s->patches+j;if(p->offset>=512u)return 0;out[p->offset]=p->value;
    }
    return 1;
}
const R19Transport paired_fixture={session,allowed,read_sector};
