#define main baseline_main
#include "r17_fixture_test.c"
#undef main
#include "r24_titles.h"
#include "r24_manifest_cases.h"
#include <assert.h>
typedef struct { const uint8_t *data;uint32_t len,fail_offset,drift_offset;uint16_t calls;uint8_t clean; } MemoryManifest;
static uint8_t pull(void *ctx,uint32_t off,uint8_t *dst,uint8_t n){
 MemoryManifest *m=(MemoryManifest*)ctx;
 m->calls++;
 if(off==m->drift_offset)epoch++;
 if(!m->clean||!n||off>m->len||n>m->len-off||off==m->fail_offset){
  m->clean=0;return 0;
 }
 memcpy(dst,m->data+off,n);return 1;
}
static uint8_t stable(void *ctx){return ((MemoryManifest*)ctx)->clean;}
static uint16_t identity(void *ctx){(void)ctx;return epoch;}
static unsigned checks;
#define T(x) do {checks++;assert(x);}while(0)
static uint8_t full_unique(const char *path,const R17Page *initial,uint8_t selected){
 /* Fixture ONLY: page scanner traverses all pages. R17 fingerprint is not
    cryptographic; physical provider requires true verified snapshot and epoch. */
 R17Page scan;
 uint8_t found=0,p=0,j;
 do {
  if(r17_catalogue_page(path,p++,&scan)!=R17_OK||!scan.valid||
     scan.epoch!=initial->epoch||scan.fingerprint!=initial->fingerprint||
     scan.total!=initial->total)return 0;
  for(j=0;j<scan.count;j++)if(!strcmp(scan.entries[j].name,initial->entries[selected].name))found++;
 }while(scan.more);
 return found==1u;
}
static void case_test(const char *dir,const char *source,R17Page *p,uint8_t selected,uint8_t unique,
 const uint8_t *bytes,uint32_t n,uint8_t want,const char *value,uint32_t fail,uint32_t drift){
 MemoryManifest m={bytes,n,fail,drift,0,1};
 char title[33];R17Page copy=*p;uint8_t rc;uint8_t j;
 memset(title,0xaa,sizeof(title));
 rc=r24_title_lookup(p,selected,dir,source,unique,n,pull,stable,identity,&m,title);
 T(rc==want);T(!strcmp(title,value));T(!memcmp(&copy,p,sizeof(copy)));
 if(want!=R24_TITLE_OK)for(j=0;j<33;j++)T(title[j]==0);
 T(m.calls<=257u);if(want==R24_TITLE_SCOPE)T(m.calls==0u);
}
#define NEVER 0xffffffffUL
#define RUN(dir,src,idx,u,fixture,rc,v) case_test(dir,src,&page,idx,u,fixture,sizeof(fixture),rc,v,NEVER,NEVER)
int main(void){
 T(!baseline_main());
 active=3;online=1;inject_mode=0;epoch=42;
 T(r17_catalogue_page("GB",0,&page)==R17_OK);
 T(page.valid&&page.count==5&&page.total==5);
 T(named(1,"DEMO.GB",R17_ROM,32768UL));
 T(named(2,"DEMO.GBC",R17_ROM,32768UL));
 T(named(3,"LONGNA~1.GBC",R17_ROM,65536UL));
 T(named(4,"LONGNA~2.GBC",R17_ROM,65536UL));
 T(full_unique("GB",&page,1));T(full_unique("GB",&page,3));
 RUN("GB","GB",1,1,good,R24_TITLE_OK,"SAME BASE GB");
 RUN("GB","GB",2,1,good,R24_TITLE_OK,"SAME BASE GBC");
 RUN("GB","GB",3,1,good,R24_TITLE_OK,"LONG ONE");
 RUN("GB","GB",4,1,good,R24_TITLE_OK,"LONG TWO");
 RUN("GB","GBC",3,1,other,R24_TITLE_SCOPE,"");
 RUN("GB","GB",0,1,good,R24_TITLE_ABSENT,""); /* folder */
 RUN("GB","GB",1,0,good,R24_TITLE_SCOPE,""); /* unknown uniqueness */
 RUN("GB","GB",1,1,wrong_size,R24_TITLE_ABSENT,"");
 RUN("GB","GB",1,1,empty,R24_TITLE_ABSENT,"");
 RUN("GB","GB",1,1,max_title,R24_TITLE_OK,"ABCDEFGHIJKLMNOPQRSTUVWXYZ123456");
 RUN("GB","GB",1,1,max_count,R24_TITLE_ABSENT,"");
 RUN("GB","GB",1,1,bad_crc,R24_TITLE_INVALID,"");
 RUN("GB","GB",1,1,duplicate,R24_TITLE_INVALID,"");
 RUN("GB","GB",1,1,out_of_order,R24_TITLE_INVALID,"");
 RUN("GB","GB",1,1,bad_alias,R24_TITLE_INVALID,"");
 RUN("GB","GB",1,1,bad_padding,R24_TITLE_INVALID,"");
 RUN("GB","GB",1,1,bad_title,R24_TITLE_INVALID,"");
 case_test("GB","GB",&page,1,1,good,sizeof(good)-1,R24_TITLE_INVALID,"",NEVER,NEVER);
 case_test("GB","GB",&page,1,1,good,sizeof(good),R24_TITLE_IO,"",16+3*48,NEVER); /* after match */
 case_test("GB","GB",&page,1,1,good,sizeof(good),R24_TITLE_IO,"",NEVER,16+3*48); /* late epoch loss */
 T(r17_catalogue_page("GBC",0,&page)==R17_OK);
 T(page.count==1&&named(0,"LONGNA~1.GBC",R17_ROM,65536UL));T(full_unique("GBC",&page,0));
 RUN("GBC","GBC",0,1,other,R24_TITLE_OK,"OTHER PARENT");
 RUN("GBC","GB",0,1,good,R24_TITLE_SCOPE,"");
 active=4;epoch++;
 T(r17_catalogue_page("GB",0,&page)==R17_OK);
 T(page.valid&&page.more&&page.total==8&&named(3,"LONGNA~1.GBC",R17_ROM,65536UL));
 T(!full_unique("GB",&page,3)); /* duplicate alias on second page */
 RUN("GB","GB",3,0,good,R24_TITLE_SCOPE,"");
 printf("PXM1_HOST_CATALOGUE_PASS checks=%u original_R17_assertions=%u full_dir_duplicate_gate=PASS\n",checks,assertions);
 return 0;
}
