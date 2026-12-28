#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <unistd.h>
#include "r19_provider.h"
#include "r17_catalogue.h"
#include "diskio.h"
#include "fixtures.h"
static const struct fixture_case *c;
static FILE *f;static uint16_t id=1;
static unsigned calls, mode, online=1, tests;
static uint8_t session(uint32_t *cap,uint16_t *identity){*cap=c->capacity;*identity=id;return online;}
static uint8_t allowed(uint32_t lba){unsigned i;for(i=0;i<c->count;i++)if(c->sectors[i].lba==lba)return 1;return 0;}
static uint8_t read_sector(uint32_t lba,uint8_t *out){
 calls++;if(!allowed(lba)||pread(fileno(f),out,512,(off_t)lba*512)!=512)return 0;
 if(lba==c->fault_lba&&mode==1&&!(calls&1))out[256]^=1;
 if(lba==c->fault_lba&&mode==2)id++;
 if(lba==c->fault_lba&&mode==3)return 0;
 return 1;
}
static const R19Transport ops={session,allowed,read_sector};
#define CHECK(x) do {tests++;if(!(x)){fprintf(stderr,"FAIL %u line %d\n",tests,__LINE__);return 1;}}while(0)
static int clear(const R17Page *p){const uint8_t *b=(const uint8_t *)p;size_t i;for(i=0;i<sizeof(*p);i++)if(b[i])return 0;return 1;}
static int named(const R17Page *p,unsigned i,const char *s,uint8_t k){return !strcmp(p->entries[i].name,s)&&p->entries[i].kind==k;}
static void stage(unsigned index){unsigned i;c=&cases[index];f=tmpfile();assert(f);assert(ftruncate(fileno(f),(off_t)c->capacity*512)==0);for(i=0;i<c->count;i++)assert(pwrite(fileno(f),c->sectors[i].bytes,512,(off_t)c->sectors[i].lba*512)==512);r19_attach_test(&ops);}
int main(void){R17Page p;uint8_t dst[32];unsigned i;uint16_t before;uint32_t fp;
 CHECK(r17_catalogue_page("",0,&p)==R17_NOT_READY&&clear(&p));
 for(i=2;i<4;i++){
 stage(i);mode=0;calls=0;
 CHECK(r17_catalogue_page("",0,&p)==R17_OK&&p.valid&&p.count==4&&p.total==4);
 CHECK(named(&p,0,"PXR15A.GB",R17_ROM)&&named(&p,1,"OTHER.GBC",R17_ROM)&&named(&p,2,"GB",R17_DIR)&&named(&p,3,"GBC",R17_DIR));
 CHECK(calls==r19_sector_reads()&&calls>0&&!(calls&1));printf("%s root entries=%u paired_reads=%u\n",c->name,p.count,calls/2);
 CHECK(r17_catalogue_page("GB",0,&p)==R17_OK&&p.count==3&&named(&p,1,"DEMO.GB",R17_ROM)&&named(&p,2,"LONGNA~1.GBC",R17_ROM));
 CHECK(r17_catalogue_page("GB/NESTED",0,&p)==R17_OK&&p.count==1&&named(&p,0,"TEST2.GB",R17_ROM));
 CHECK(r17_catalogue_page("GBC",0,&p)==R17_OK&&p.count==1&&named(&p,0,"COLOUR.GBC",R17_ROM));fp=p.fingerprint;before=p.epoch;
 CHECK(r17_catalogue_page("GBC",0,&p)==R17_OK&&p.fingerprint==fp&&p.epoch==before);
 for(mode=1;mode<=3;mode++){calls=0;CHECK(r17_catalogue_page("GBC",0,&p)==R17_IO&&clear(&p));CHECK(!r17_provider_clean());}
 mode=0;online=0;CHECK(r17_catalogue_page("",0,&p)==R17_NOT_READY&&clear(&p));online=1;
 CHECK(r17_provider_begin()&&disk_initialize()==0);calls=0;memset(dst,0x5a,sizeof(dst));
 CHECK(disk_readp(dst,c->capacity,0,32)==RES_PARERR&&!calls&&dst[0]==0x5a);CHECK(disk_readp(dst,0,0,32)==RES_NOTRDY&&!calls);
 CHECK(r17_provider_begin()&&disk_initialize()==0);calls=0;CHECK(disk_readp(dst,c->capacity-1,0,32)==RES_PARERR&&!calls);
 CHECK(r17_provider_begin()&&disk_initialize()==0);calls=0;CHECK(disk_readp(dst,c->sectors[0].lba,511,2)==RES_PARERR&&!calls);
 CHECK(r17_provider_begin()&&disk_initialize()==0);calls=0;for(unsigned j=0;j<512;j++)CHECK(disk_readp(dst,c->sectors[0].lba,0,32)==RES_OK);
 CHECK(calls==1024&&r19_sector_reads()==1024);CHECK(disk_readp(dst,c->sectors[0].lba,0,32)==RES_ERROR&&calls==1024);fclose(f);
 }
 stage(4);mode=0;CHECK(r17_catalogue_page("GB",0,&p)!=R17_OK&&clear(&p));CHECK(r19_sector_reads()<=1024);fclose(f);
 r19_attach_test(0);CHECK(r17_catalogue_page("",0,&p)==R17_NOT_READY&&clear(&p));printf("PASS %u assertions; paired regular-file sector reads; no physical devices\n",tests);return 0;
}
