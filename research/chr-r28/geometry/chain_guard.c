/* Native narrow port of CHR-R06 next_cluster, CHR-R20 chain conflict checks.
 * Starts are supplied by synthetic fixture; R20 host oracle discovers real
 * fixture paths/allowlist separately. No file-chain validation or device IO. */
#include "chain_guard.h"
#include <string.h>
static uint32_t seen[64]; /* four known fixture starts times 16 clusters each */
static uint32_t le32(const uint8_t *p){
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
uint8_t r28_chain_guard(const R27Geometry *g,const uint32_t *roots,
                        R27VerifiedRead verified_read,uint8_t *scratch,uint8_t *mirror){
 uint8_t n=0,k,i,steps;
 uint32_t c,sector,lba,v,d;
 uint16_t off;
 if(roots[0]!=g->root)return 5;
 for(k=0;k<4u;k++){
  c=roots[k];steps=0;
  for(;;){
   if(c<2u||c>g->clusters+1u)return 5;
   if(steps++>=16u||n>=64u)return 4;
   for(i=0;i<n;i++)if(seen[i]==c)return 4;
   seen[n++]=c;
   /* Geometry validated total cluster range. Check complete cluster span
      via subtraction before addition to avoid end-exclusive overflow. */
   d=(c-2u)*g->spc;
   if(d>=g->end-g->data||g->spc>g->end-g->data-d)return 5;
   sector=c>>7;off=(uint16_t)(c&127u)*4u;
   if(sector>=g->fatsz)return 5;
   lba=g->start+g->reserved+sector;
   if(!verified_read(lba,mirror)||!verified_read(lba+g->fatsz,scratch))return 3;
   if(memcmp(mirror,scratch,512u)!=0)return 3;
   v=le32(scratch+off)&0x0fffffffUL;
   if(v>=0x0ffffff8UL)break;
   if(v<2u||v>g->clusters+1u)return 5;
   c=v;
  }
 }
 return 1;
}
