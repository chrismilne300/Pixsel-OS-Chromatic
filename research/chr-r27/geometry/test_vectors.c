#include <stdint.h>
#include <string.h>
#include "geometry.h"
#include "vectors.h"
#ifdef __SDCC
volatile uint8_t __at(0xd000) receipt[16];
#else
#include <stdio.h>
uint8_t receipt[16];
#endif
static const VV *cur;
static uint8_t calls,bad;
static uint8_t scratch[514];
static uint8_t read(uint32_t lba,uint8_t *b){
 uint8_t i;uint16_t j;
 if(calls>=cur->nreads||lba!=cur->reads[calls])bad=1;
 calls++;
 for(i=0;i<cur->n;i++)if(cur->s[i].lba==lba){
  memset(b,0,512);
  for(j=0;j<cur->s[i].n;j++)b[cur->s[i].p[j].off]=cur->s[i].p[j].val;
  return 1;
 }
 return 0;
}
static uint8_t run(void){
 uint8_t i,ok;
 R27Geometry g;
 for(i=0;i<NVECS;i++){
  cur=&vectors[i];calls=bad=0;scratch[0]=scratch[513]=0x5a;
  memset(&g,0xa5,sizeof(g));
  ok=r27_geometry(cur->kind,cur->cap,read,scratch+1,&g);
  if(ok!=cur->ok||bad||calls!=cur->nreads||memcmp(&g,&cur->g,sizeof(g))||
     scratch[0]!=0x5a||scratch[513]!=0x5a)return i+1u;
 }
 return 0;
}
#ifdef __SDCC
void main(void){
 receipt[4]=run();receipt[5]=NVECS;receipt[6]=sizeof(R27Geometry);
 receipt[0]='P';receipt[1]='X';receipt[2]='G';receipt[3]='7';
 for(;;){}
}
#else
int main(void){
 uint8_t failure=run();printf("derived exact R06 curated vectors=%u failure_index_1based=%u size=%u\n",(unsigned)NVECS,(unsigned)failure,(unsigned)sizeof(R27Geometry));return failure!=0;
}
#endif
