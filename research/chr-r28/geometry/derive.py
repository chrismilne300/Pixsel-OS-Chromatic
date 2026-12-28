"""Create derived source from pinned R27 native files (asserted source hashes)."""
import hashlib,sys
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2])
def read(name,sha):
 p=src/name; assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
 return p.read_text()
s=read('native_bridge.c','71c74557854deee741dbbc07c9a6f60827d26552d5a0c02be1adf527c79751c1')
s=s.replace('#include "r27_fixture.h"','#include "r28_fixture.h"\n#include "geometry.h"\n#include "chain_guard.h"')
s=s.replace('static uint8_t online,init;', 'static uint8_t online,init;\nuint8_t r28_gate;\nstatic R27Geometry geometry;\nstatic uint8_t mirror[512];')
s=s.replace('online=(fixture_case<4u);init=0;', 'online=(fixture_case<10u);init=0;r28_gate=0;')
s=s.replace('uint8_t r17_provider_begin(void){\n /* Reset per-page PFF initialization only. Sticky failure and budgets are session-wide. */\n init=0;return online&&!r27_sticky;\n}', '''static uint8_t paired_sector(uint32_t lba,uint8_t *dest);
uint8_t r17_provider_begin(void){
 /* Preflight once per immutable synthetic fixture session, before PFF mount. */
 init=0;
 if(!online||r27_sticky)return 0;
 if(!r28_gate){
  const Case *c=&cases[r27_case];
  if(!r27_geometry(c->kind,c->cap,paired_sector,sectorbuf,&geometry)){
   r28_gate=2;r27_sticky=1;return 0;
  }
  r28_gate=r28_chain_guard(&geometry,c->roots,paired_sector,sectorbuf,mirror);
  if(r28_gate!=1){r27_sticky=1;return 0;}
 }
 return 1;
}''')
s=s.replace('if(r27_case>=4u)return 0;','if(r27_case>=10u)return 0;')
a=s.index('DRESULT disk_readp'); b=s.index('#ifdef R27_DIRECT_FIXTURE',a)
s=s[:a]+'''/* Shared pair boundary. Both geometry and parser pass through same limits. */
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
'''+s[b:]
(out/'native_bridge.c').write_text(s)
h=read('native_bridge.h','9d687403ee6c5ad3bf0c7a2c66c23265d8ee8994db2ae48eacc874946790019b')
(out/'native_bridge.h').write_text(h.replace('extern uint8_t r27_sticky;','extern uint8_t r27_sticky;\nextern uint8_t r28_gate;'))
s=read('native_test.c','c989edf3a99a311fac832b3f107829093f6820358977ed85f53ade81f6c068e5')
s=s.replace('#define RECORDS 23u','#define RECORDS 24u')
s=s.replace('r[2]=r27_mode;', 'r[2]=r27_mode|(r28_gate<<4);')
a=s.index('static void test(void)'); b=s.index('void main(void)',a)
s=s[:a]+'''static void test(void){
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
'''+s[b:]
s=s.replace("r27_receipt[2]='7'","r27_receipt[2]='8'")
(out/'native_test.c').write_text(s)
