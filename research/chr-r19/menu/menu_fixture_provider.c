/* CHR-R19 catalogue demonstration provider. Strictly ROM-resident synthetic sector records.
 * No physical controller or serial commands. Reuses R17 fixture geometry. */
#include <stdint.h>
#include <string.h>
#include "diskio.h"
#include "r17_catalogue.h"
#include "r17_fixture.h"
static uint8_t sticky, init;
static uint16_t reads;
uint8_t r17_provider_begin(void){reads=0;sticky=0;init=0;return 1;}
uint8_t r17_provider_clean(void){return !sticky;}
uint16_t r17_provider_epoch(void){return 1;}
DSTATUS disk_initialize(void){if(init++){sticky=1;return STA_NOINIT;}return 0;}
static DRESULT fault(void){sticky=1;return RES_ERROR;}
DRESULT disk_readp(uint8_t *dest,uint32_t lba,uint16_t off,uint16_t count){
    const Case *c=cases+1;const Sector *s;const Patch *p;
    uint8_t i;uint16_t j;
    if(!init||sticky||!dest||!count||off>=512u||count>512u-off||lba>=c->cap||reads>=512u)return fault();
    reads++;
    for(i=0;i<c->count;i++){
        s=c->sectors+i;
        if(s->lba!=lba)continue;
        memset(dest,0,count);
        for(j=0;j<s->count;j++){
            p=s->patches+j;
            if(p->offset>=off&&p->offset-off<count)dest[p->offset-off]=p->value;
        }
        return RES_OK;
    }
    return fault(); /* strict metadata allowlist; no file contents */
}
