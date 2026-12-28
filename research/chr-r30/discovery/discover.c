#include "discover.h"
#include <string.h>
/* R28 bounded directory chain preflight, discovering child short entries.
 * Non-reentrant; caller supplies verified geometry/read. No file payloads. */
static uint32_t seen[64], roots[16];
static uint32_t le32(const uint8_t *p){
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static uint8_t dot(const uint8_t *p){
 uint8_t i;
 if(p[0]!='.')return 0;
 i=(p[1]=='.')?2u:1u;
 for(;i<11u;i++)if(p[i]!=' ')return 0;
 return 1;
}
uint8_t r30_discover(const R27Geometry *g,R27VerifiedRead read,uint8_t *scratch,uint8_t *mirror){
 uint8_t n=0,tail=1,k,i,steps,ended,j;
 uint16_t off;
 uint32_t c,sector,lba,v,d,child;
 const uint8_t *p;
 if(!g||!read||!scratch||!mirror||scratch==mirror)return 5;
 roots[0]=g->root;
 for(k=0;k<tail;k++){
  c=roots[k];steps=0;ended=0;
  for(;;){
   if(c<2u||c>g->clusters+1u)return 5;
   if(steps++>=16u||n>=64u)return 4;
   for(i=0;i<n;i++)if(seen[i]==c)return 4;
   seen[n++]=c;
   d=(c-2u)*g->spc;
   if(d>=g->end-g->data||g->spc>g->end-g->data-d)return 5;
   /* Stop entry scans at end marker, but continue checking FAT chains. */
   for(j=0;!ended&&j<g->spc;j++){
    if(!read(g->data+d+j,scratch))return 3;
    for(off=0;off<512u;off+=32u){
     p=scratch+off;
     if(!p[0]){ended=1;break;}
     if(p[0]==0xe5u||p[11]==0x0fu)continue;
     if((p[11]&0x18u)!=0x10u)continue;
     if(dot(p))continue;
     child=((uint32_t)p[20]<<16)|((uint32_t)p[21]<<24)|p[26]|((uint32_t)p[27]<<8);
     child&=0x0fffffffUL;
     if(child<2u||child>g->clusters+1u)return 5;
     for(i=0;i<tail;i++)if(roots[i]==child)return 4;
     for(i=0;i<n;i++)if(seen[i]==child)return 4;
     if(tail>=16u)return 4;
     roots[tail++]=child;
    }
   }
   sector=c>>7;off=(uint16_t)(c&127u)*4u;
   if(sector>=g->fatsz)return 5;
   lba=g->start+g->reserved+sector;
   if(!read(lba,mirror)||!read(lba+g->fatsz,scratch))return 3;
   if(memcmp(mirror,scratch,512u))return 3;
   v=le32(scratch+off)&0x0fffffffUL;
   if(v>=0x0ffffff8UL)break;
   if(v<2u||v>g->clusters+1u)return 5;
   c=v;
  }
 }
 return 1;
}
