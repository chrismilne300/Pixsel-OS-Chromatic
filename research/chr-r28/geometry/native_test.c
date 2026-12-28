/* Standalone native tests. No title/UI/ROM export. */
#include <stdint.h>
#include <string.h>
#include "r17_catalogue.h"
#include "native_bridge.h"
#define RECORDS 24u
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
 r=r27_records[n++];r[0]=status;r[1]=r27_case;r[2]=r27_mode|(r28_gate<<4);r[3]=p;r[4]=r27_sticky;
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
 uint16_t prior;
 uint8_t i;
 const uint8_t ids[]={2,4,5,6,8,9};
 const uint8_t errors[]={4,2,3,4,3,5};
 TEST(sizeof(page)==119u);
 r27_session(0,1);
 TEST(page_call("",0)==R17_OK&&page.valid&&page.total==4&&r28_gate==1);
 TEST(named(0,"PXR15A.GB",R17_ROM,32768UL));
 TEST(page_call("GB",0)==R17_OK&&page.count==3&&named(2,"LONGNA~1.GBC",R17_ROM,65536UL));
 TEST(page_call("GB/NESTED",0)==R17_OK&&named(0,"TEST2.GB",R17_ROM,32768UL));
 TEST(page_call("GBC",0)==R17_OK&&page.total==12&&page.more&&named(0,"COLOUR.GBC",R17_ROM,32768UL));
 TEST(page_call("GBC",1)==R17_OK&&!page.more&&named(5,"ITEM0011.GB",R17_ROM,32779UL));
 r27_session(1,2);
 TEST(page_call("",0)==R17_OK&&page.valid&&page.total==4&&r28_gate==1);
 r27_session(3,3);
 TEST(page_call("GBC",0)==R17_OK&&named(0,"MILO.GBC",R17_ROM,262144UL));
 r27_session(7,4);
 TEST(page_call("GBC",0)==R17_OK&&page.valid&&named(0,"COLOUR.GBC",R17_ROM,32768UL));
 for(i=0;i<6;i++){
  r27_session(ids[i],i+5u);
  TEST(page_call("",0)==R17_NOT_READY&&cleared()&&r27_sticky&&r28_gate==errors[i]&&r27_raw<1024u);
  prior=r27_raw;
  TEST(page_call("GBC",0)==R17_NOT_READY&&cleared()&&r27_sticky&&r27_raw==prior);
 }
 r27_session(0,12);
 TEST(page_call("",0)==R17_OK&&r28_gate==1);
 r27_mode=4;
 TEST(page_call("GBC",0)==R17_IO&&cleared()&&r27_sticky);
 prior=r27_raw;
 TEST(page_call("",0)==R17_NOT_READY&&cleared()&&r27_raw==prior);
 r27_session(0,13);
 TEST(page_call("GBC",0)==R17_OK&&page.valid&&r28_gate==1);
}
void main(void){
 __asm di __endasm; /* No display/OAM or interrupts: shadow OAM aliases reserved fixture cursor. */
 r27_receipt[0]=r27_receipt[1]=r27_receipt[2]=r27_receipt[3]=0;
 test();
 r27_receipt[4]=1;r27_receipt[5]=n;put16(r27_receipt+6,failure);put16(r27_receipt+8,assertions);
 put16(r27_receipt+10,r27_max_raw);put16(r27_receipt+12,r27_max_pairs);
 r27_receipt[14]=sizeof(page);r27_receipt[15]=128;
 r27_receipt[0]='R';r27_receipt[1]='2';r27_receipt[2]='8';r27_receipt[3]='N';
 for(;;){}
}
