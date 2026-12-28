/* Strict C port of geometry() from pinned CHR-R06 synthetic policy.
 * No new filesystem parser or physical media attachment. */
#include <stdint.h>
#include <string.h>
#include "geometry.h"
static uint16_t u16(const uint8_t *p){
 return (uint16_t)p[0]|((uint16_t)p[1]<<8);
}
static uint32_t u32(const uint8_t *p){
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
uint8_t r27_geometry(uint8_t kind,uint32_t capacity,R27VerifiedRead verified_read,
                     uint8_t *b,R27Geometry *out){
 uint32_t start,limit,count,total,reserved,fatsz,data,clusters,root;
 uint8_t i,j,used,nonzero,spc;
 const uint8_t *e;
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(!b||!verified_read||!capacity|| (kind!=R27_SUPERFLOPPY&&kind!=R27_MBR))return 0;
 if(!verified_read(0,b)||b[510]!=0x55||b[511]!=0xaa)return 0;
 start=0;limit=capacity;
 if(kind==R27_MBR){
  used=0;e=0;
  for(i=0;i<4;i++){
   nonzero=0;
   for(j=0;j<16;j++)nonzero|=b[446u+(uint16_t)i*16u+j];
   if(nonzero){if(++used>1u)return 0;e=b+446u+(uint16_t)i*16u;}
  }
  if(used!=1u||!e||(e[0]!=0&&e[0]!=0x80)||(e[4]!=0x0b&&e[4]!=0x0c))return 0;
  start=u32(e+8);count=u32(e+12);
  /* Reorder all arithmetic into checked subtraction to avoid uint32 wrap. */
  if(!start||!count||start>=capacity||count>capacity-start)return 0;
  limit=start+count;
  if(!verified_read(start,b))return 0;
 }
 if(b[510]!=0x55||b[511]!=0xaa||(b[0]!=0xeb&&b[0]!=0xe9))return 0;
 spc=b[13];reserved=u16(b+14);total=u32(b+32);fatsz=u32(b+36);root=u32(b+44);
 if(u16(b+11)!=512u||!spc||spc>64u||(spc&(spc-1u))||!reserved||b[16]!=2u||
    u16(b+17)||u16(b+19)||u16(b+22)||!total||!fatsz||u16(b+40)||u16(b+42))return 0;
 if(u32(b+28)!=start)return 0;
 /* Equivalent to total<=reserved+2*fatsz; ensure sum representable via total. */
 if(total<=reserved||fatsz>(total-reserved-1u)/2u||total>limit-start)return 0;
 data=reserved+2u*fatsz;
 clusters=(total-data)/spc;
 if(clusters<65525UL||clusters>0x0fffffeeUL)return 0;
 /* Equivalent to FAT sectors*128 >= clusters+2, but no multiplication overflow. */
 if(fatsz<(clusters+129UL)/128UL||root<2u||root>clusters+1u)return 0;
 out->start=start;out->end=start+total;out->reserved=reserved;
 out->fatsz=fatsz;out->spc=spc;out->root=root;out->clusters=clusters;
 out->data=start+data;
 return 1;
}
