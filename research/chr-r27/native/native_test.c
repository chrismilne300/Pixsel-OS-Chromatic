/* Standalone native tests. No title/UI/ROM export. */
#include <stdint.h>
#include <string.h>
#include "r17_catalogue.h"
#include "native_bridge.h"
#define RECORDS 23u
volatile uint8_t __at(0xd000) r27_receipt[32];
volatile uint8_t __at(0xd020) r27_records[RECORDS][128];
static uint8_t n;
static uint16_t failure,assertions;
static R17Page page;
static void put16(volatile uint8_t *p,uint16_t x){p[0]=x;p[1]=x>>8;}
static uint8_t page_call(const char *path,uint8_t p){
 uint8_t status=r17_catalogue_page(path,p,&page),i;
 volatile uint8_t *r;
 if(n>=RECORDS)return 0xff;
 r=r27_records[n++];r[0]=status;r[1]=r27_case;r[2]=r27_mode;r[3]=p;r[4]=r27_sticky;
 put16(r+5,r27_raw);put16(r+7,r27_pairs);
 for(i=0;i<sizeof(page);i++)r[9+i]=((const uint8_t *)&page)[i];
 return status;
}
static uint8_t cleared(void){
 uint8_t i;for(i=0;i<sizeof(page);i++)if(((const uint8_t *)&page)[i])return 0;return 1;
}
static uint8_t named(uint8_t i,const char *name,uint8_t kind,uint32_t bytes){
 return page.entries[i].kind==kind&&page.entries[i].bytes==bytes&&!strcmp(page.entries[i].name,name);
}
#define TEST(x) do{assertions++;if(!(x)){failure=__LINE__;return;}}while(0)
static void test(void){
 uint8_t mode;uint16_t prior;uint32_t fp;
 TEST(sizeof(page)==119u);
 r27_session(0,1);
 TEST(page_call("",0)==R17_OK&&page.valid&&page.total==4&&page.count==4);
 TEST(named(0,"PXR15A.GB",R17_ROM,32768UL)&&named(1,"OTHER.GBC",R17_ROM,65536UL)&&named(2,"GB",R17_DIR,0)&&named(3,"GBC",R17_DIR,0));
 TEST(page_call("GB",0)==R17_OK&&page.valid&&page.total==3&&page.count==3);
 TEST(named(0,"NESTED",R17_DIR,0)&&named(1,"DEMO.GB",R17_ROM,32768UL)&&named(2,"LONGNA~1.GBC",R17_ROM,65536UL));
 TEST(page_call("GB/NESTED",0)==R17_OK&&page.total==1&&page.count==1&&named(0,"TEST2.GB",R17_ROM,32768UL));
 TEST(page_call("GBC",0)==R17_OK&&page.valid&&page.total==12&&page.count==6&&page.more&&named(0,"COLOUR.GBC",R17_ROM,32768UL)&&named(5,"ITEM0005.GB",R17_ROM,32773UL));fp=page.fingerprint;
 TEST(page_call("GBC",1)==R17_OK&&page.valid&&page.total==12&&page.count==6&&!page.more&&page.fingerprint==fp&&named(0,"ITEM0006.GB",R17_ROM,32774UL)&&named(5,"ITEM0011.GB",R17_ROM,32779UL));
 TEST(page_call("GBC",2)==R17_PAGE_RANGE&&cleared());
 r27_session(1,2);TEST(page_call("",0)==R17_OK&&page.valid&&page.total==4&&named(0,"PXR15A.GB",R17_ROM,32768UL));
 r27_session(3,3);
 TEST(page_call("GBC",0)==R17_OK&&page.valid&&page.total==12&&page.more&&named(0,"MILO.GBC",R17_ROM,262144UL)&&named(1,"POCKET.GB",R17_ROM,32769UL));
 TEST(page_call("GBC",1)==R17_OK&&page.valid&&page.total==12&&!page.more&&named(5,"PIXSEL.GB",R17_ROM,32779UL));
 for(mode=1;mode<=4;mode++){
  r27_session(0,mode+3u);
  TEST(page_call("",0)==R17_OK&&page.valid);
  r27_mode=mode;
  TEST(page_call("GBC",0)==R17_IO&&cleared()&&r27_sticky);
  prior=r27_raw;
  TEST(page_call("",0)==R17_NOT_READY&&cleared()&&r27_raw==prior&&r27_sticky);
 }
 r27_session(0,8);TEST(page_call("GBC",0)==R17_OK&&page.valid&&page.total==12&&named(0,"COLOUR.GBC",R17_ROM,32768UL));
#ifdef R27_CYCLE_TEST
 r27_session(2,9);TEST(page_call("GB",0)!=R17_OK&&cleared()&&r27_sticky&&r27_raw==1024u);
#endif
}
void main(void){
 __asm di __endasm; /* No display/OAM or interrupts: shadow OAM aliases reserved fixture cursor. */
 r27_receipt[0]=r27_receipt[1]=r27_receipt[2]=r27_receipt[3]=0;
 test();
 r27_receipt[4]=1;r27_receipt[5]=n;put16(r27_receipt+6,failure);put16(r27_receipt+8,assertions);
 put16(r27_receipt+10,r27_max_raw);put16(r27_receipt+12,r27_max_pairs);
 r27_receipt[14]=sizeof(page);r27_receipt[15]=128;
 r27_receipt[0]='R';r27_receipt[1]='2';r27_receipt[2]='7';r27_receipt[3]='N';
 for(;;){}
}
