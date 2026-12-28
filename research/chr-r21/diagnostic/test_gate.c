/* Host tests for exact native gate/transport/catalogue source. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "r21_gate.h"
static unsigned checks;
#define CHECK(x) do{checks++;assert(x);}while(0)
static void failed(uint8_t mode,uint8_t status,uint16_t probes,uint16_t catalogue,uint32_t crc){
 R17Page page;R21Receipt stats;R17Page zero;
 r21_set_mode(mode);
 memset(&zero,0,sizeof(zero));memset(&page,0xa5,sizeof(page));
 CHECK(r21_gate_page("",0,&page)!=R17_OK);
 r21_receipt(&stats);
 CHECK(memcmp(&page,&zero,sizeof(page))==0);CHECK(stats.mode==mode&&stats.status==status);
 CHECK(stats.probe_attempts==probes);
 if(catalogue!=0xffffu)CHECK(stats.catalogue_attempts==catalogue);
 CHECK(stats.gate_count==1u);if(crc!=0xffffffffUL)CHECK(stats.observed_crc==crc);
 printf("REJECT mode=%u status=%u probe=%u catalogue=%u crc=%08lx valid=%u\n",mode,status,
 stats.probe_attempts,stats.catalogue_attempts,(unsigned long)stats.observed_crc,page.valid);
 memset(&page,0xa5,sizeof(page));CHECK(r21_gate_page("",0,&page)!=R17_OK);
 CHECK(memcmp(&page,&zero,sizeof(page))==0);r21_receipt(&stats);
 CHECK(stats.gate_count==2u&&stats.status==status);
}
int main(void){
 R17Page p;R21Receipt r;
 failed(R21_UNBOUND,R21_BLOCKED,0,0,0);
 failed(255,R21_BLOCKED,0,0,0);
 failed(R21_DRIFT,R21_PAIR_FAIL,2,0,0);
 failed(R21_WRONG_REF,R21_REF_FAIL,2,0,0xffffffffUL);
 failed(R21_REJECT,R21_PAIR_FAIL,2,0,0);
 failed(R21_ID_CHANGE,R21_CATALOGUE_FAIL,2,0,0xd14828f1UL);
 failed(R21_LATE_READ,R21_CATALOGUE_FAIL,2,3,0xd14828f1UL);
 r21_set_mode(R21_GOOD);
 CHECK(r21_gate_page("",0,&p)==0);CHECK(p.valid&&p.count==4&&p.total==4);
 CHECK(!strcmp(p.entries[0].name,"PXR15A.GB"));
 r21_receipt(&r);CHECK(r.status==R21_PASS&&r.probe_attempts==2&&r.catalogue_attempts>0&&r.observed_crc==r.reference_crc);
 printf("ROOT PASS rows=%u probe_reads=%u catalogue_reads=%u crc=%08lx\n",p.count,r.probe_attempts,r.catalogue_attempts,(unsigned long)r.observed_crc);
 CHECK(r21_gate_page("GB",0,&p)==0&&p.count==3);
 CHECK(r21_gate_page("GB/NESTED",0,&p)==0&&p.count==1&&!strcmp(p.entries[0].name,"TEST2.GB"));
 CHECK(r21_gate_page("GBC",1,&p)==0&&p.count==6&&p.total==12);
 r21_receipt(&r);CHECK(r.gate_count==4);
 r21_set_mode(R21_UNBOUND);CHECK(r21_gate_page("",0,&p)!=R17_OK&&!p.valid&&!p.count);
 printf("PASS %u checks\n",checks);
}
