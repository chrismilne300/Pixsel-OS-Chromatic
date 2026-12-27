/* Test executable only. NEVER substitute this synthetic provider for media. */
#include <stdint.h>
#include <string.h>
#ifndef NATIVE_TEST
#include <stdio.h>
#endif
#include "pff.h"
#include "diskio.h"
#include "r17_catalogue.h"
#include "r17_fixture.h"
#define MAX_READS 512u
static uint8_t active,online=1,sticky,inject_mode,init,drifted;
static uint16_t epoch,reads,maxreads;
static uint16_t assertions,failure;
static R17Page page;
uint8_t r17_provider_begin(void){reads=0;sticky=0;init=0;drifted=0;return online;}
uint8_t r17_provider_clean(void){return !sticky;}
uint16_t r17_provider_epoch(void){return epoch;}
DSTATUS disk_initialize(void){if(!online||init++) {sticky=1;return STA_NOINIT;}return 0;}
static DRESULT fault(void){sticky=1;return RES_ERROR;}
DRESULT disk_readp(uint8_t *dest,uint32_t lba,uint16_t offset,uint16_t count){
    const Case *c=cases+active;const Sector *s;const Patch *p;
    uint8_t i;uint16_t j;
    if(!init||!online||!dest||!count||offset>=512u||count>512u-offset||lba>=c->cap)return fault();
    if(reads>=MAX_READS)return fault();
    reads++;if(reads>maxreads)maxreads=reads;
    if(lba==c->fault&&offset>=256u){if(inject_mode==1u)return fault();if(inject_mode==2u&&!drifted){epoch++;drifted=1;}}
    for(i=0;i<c->count;i++){
        s=c->sectors+i;
        if(s->lba!=lba)continue;
        memset(dest,0,count);
        for(j=0;j<s->count;j++){
            p=s->patches+j;
            if(p->offset>=offset&&p->offset-offset<count)dest[p->offset-offset]=p->value;
        }
        return RES_OK;
    }
    return fault(); /* fail closed; file data not present */
}
static uint8_t clear_page(void){
    const uint8_t *p=(const uint8_t *)&page;
    uint8_t i;
    for(i=0;i<sizeof(page);i++)if(p[i])return 0;
    return 1;
}
#define CHECK(x) do {assertions++;if(!(x)){failure=__LINE__;return;}}while(0)
static uint8_t named(uint8_t i,const char *n,uint8_t k,uint32_t b){
    return page.entries[i].kind==k&&page.entries[i].bytes==b&&!strcmp(page.entries[i].name,n);
}
static void test(void){
    uint32_t fp;
    for(active=0;active<2;active++){
        epoch=(uint16_t)active+1u;inject_mode=0;online=1;
        CHECK(r17_catalogue_page("",0,&page)==R17_OK);
        CHECK(page.valid==1&&page.total==4&&page.count==4&&!page.more);
        CHECK(named(0,"PXR15A.GB",R17_ROM,32768UL));
        CHECK(named(1,"OTHER.GBC",R17_ROM,65536UL));
        CHECK(named(2,"GB",R17_DIR,0));
        CHECK(named(3,"GBC",R17_DIR,0));
        CHECK(r17_catalogue_page("GB",0,&page)==R17_OK);
        CHECK(page.valid==1&&page.total==3&&page.count==3&&!page.more);
        CHECK(named(0,"NESTED",R17_DIR,0));
        CHECK(named(1,"DEMO.GB",R17_ROM,32768UL));
        CHECK(named(2,"LONGNA~1.GBC",R17_ROM,65536UL));
        CHECK(r17_catalogue_page("GB/NESTED",0,&page)==R17_OK);
        CHECK(page.total==1&&page.count==1&&named(0,"TEST2.GB",R17_ROM,32768UL));
        CHECK(r17_catalogue_page("GBC",0,&page)==R17_OK);
        CHECK(page.valid&&page.total==12&&page.count==6&&page.more);
        CHECK(named(0,"COLOUR.GBC",R17_ROM,32768UL));
        CHECK(named(5,"ITEM0005.GB",R17_ROM,32773UL));
        fp=page.fingerprint;
        CHECK(r17_catalogue_page("GBC",1,&page)==R17_OK);
        CHECK(page.valid&&page.total==12&&page.count==6&&!page.more&&page.epoch==epoch&&page.fingerprint==fp);
        CHECK(named(0,"ITEM0006.GB",R17_ROM,32774UL));
        CHECK(named(5,"ITEM0011.GB",R17_ROM,32779UL));
        CHECK(r17_catalogue_page("GBC",2,&page)==R17_PAGE_RANGE&&clear_page());
        reads=0;CHECK(r17_catalogue_page("GB/../GBC",0,&page)==R17_PATH&&clear_page()&&!reads);
        reads=0;CHECK(r17_catalogue_page("GBC",43,&page)==R17_PAGE_RANGE&&clear_page()&&!reads);
        online=0;CHECK(r17_catalogue_page("",0,&page)==R17_NOT_READY&&clear_page()&&!reads);
        online=1;inject_mode=1;
        CHECK(r17_catalogue_page("GBC",0,&page)==R17_IO&&sticky&&clear_page());
        inject_mode=2;CHECK(r17_catalogue_page("GBC",0,&page)==R17_IO&&drifted&&clear_page());
    }
    active=2;inject_mode=0;epoch=3;
    CHECK(r17_catalogue_page("GB",0,&page)!=R17_OK&&clear_page());
    CHECK(reads<=MAX_READS);
}
#ifdef NATIVE_TEST
/* Receipt address reserved and map checked by emulator harness. Internal WRAM only. */
volatile uint8_t __at(0xd000) receipt[20];
void main(void){
    test();
    receipt[4]=(uint8_t)assertions;receipt[5]=(uint8_t)(assertions>>8);
    receipt[6]=(uint8_t)failure;receipt[7]=(uint8_t)(failure>>8);
    receipt[8]=(uint8_t)maxreads;receipt[9]=(uint8_t)(maxreads>>8);
    receipt[10]=sizeof(R17Page);receipt[11]=sizeof(FATFS);receipt[12]=sizeof(DIR);receipt[13]=sizeof(FILINFO);
    receipt[14]=(uint8_t)reads;receipt[15]=(uint8_t)(reads>>8);
    receipt[16]=failure?0x5a:0xa5;
    receipt[0]='R';receipt[1]='1';receipt[2]='7';receipt[3]='F';
    for(;;){}
}
#else
int main(void){
    test();
    printf("HOST assertions=%u failure_line=%u max_provider_calls=%u cycle_reads=%u page_bytes=%zu fatfs_bytes=%zu dir_bytes=%zu filinfo_bytes=%zu\n",assertions,failure,maxreads,reads,sizeof(R17Page),sizeof(FATFS),sizeof(DIR),sizeof(FILINFO));
    return failure!=0;
}
#endif
