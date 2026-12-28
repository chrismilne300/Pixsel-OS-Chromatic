/* Standalone original offline sample provider. No bus, SD, save, or serial I/O. */
#include "r17_catalogue.h"
#include <string.h>
typedef struct {const char *folder;const char *name;uint8_t kind;uint32_t bytes;} Item;
static const Item items[]={
 {"","GB",R17_DIR,0},{"","GBC",R17_DIR,0},{"","EXAMPLES",R17_DIR,0},{"","PIXSEL.GB",R17_ROM,32768UL},
 {"GB","DEMO01.GB",R17_ROM,32768UL},{"GB","DEMO02.GB",R17_ROM,65536UL},{"GB","DEMO03.GB",R17_ROM,131072UL},
 {"GBC","DEMO01.GBC",R17_ROM,32768UL},{"GBC","DEMO02.GBC",R17_ROM,65536UL},{"GBC","DEMO03.GBC",R17_ROM,131072UL},
 {"EXAMPLES","NESTED",R17_DIR,0},{"EXAMPLES","SAMPLE01.GB",R17_ROM,32768UL},{"EXAMPLES","SAMPLE02.GB",R17_ROM,32768UL},{"EXAMPLES","SAMPLE03.GB",R17_ROM,32768UL},{"EXAMPLES","SAMPLE04.GB",R17_ROM,32768UL},{"EXAMPLES","SAMPLE05.GB",R17_ROM,32768UL},{"EXAMPLES","SAMPLE06.GB",R17_ROM,32768UL},{"EXAMPLES","SAMPLE07.GB",R17_ROM,32768UL},
 {"EXAMPLES/NESTED","HELLO.GB",R17_ROM,32768UL}
};
uint8_t r17_provider_begin(void){return 1;}
uint8_t r17_provider_clean(void){return 1;}
uint16_t r17_provider_epoch(void){return 1;}
uint8_t r17_catalogue_page(const char *path,uint8_t page,R17Page *out){
 uint8_t i;uint16_t start=(uint16_t)page*R17_PAGE;
 memset(out,0,sizeof(*out));
 for(i=0;i<sizeof(items)/sizeof(items[0]);i++) {
  const Item *item=&items[i];R17Entry *e;
  if(strcmp(item->folder,path))continue;
  if(out->total>=start && out->count<R17_PAGE){e=&out->entries[out->count++];strcpy(e->name,item->name);e->kind=item->kind;e->bytes=item->bytes;}
  out->total++;
 }
 if(!out->total && *path)return R17_PATH;
 if(start && start>=out->total)return R17_PAGE_RANGE;
 out->more=out->total>start+out->count;out->valid=1;out->epoch=1;return R17_OK;
}
