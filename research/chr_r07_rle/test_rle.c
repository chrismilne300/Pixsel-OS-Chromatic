#include "rle.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
/* Synthetic 5x2 RGB565 rows: 2+3, 4+1. */
static const uint8_t sample[]={ 'R','7','R','L',5,0,2,0,2,0,0,0,
  0,0,0,0,6,0,0,0,12,0,0,0,
  2,0x11,0x22,3,0x33,0x44,4,0x55,0x66,1,0x77,0x88};
static const uint8_t raw[]={0x11,0x22,0x11,0x22,0x33,0x44,0x33,0x44,0x33,0x44,
  0x55,0x66,0x55,0x66,0x55,0x66,0x55,0x66,0x77,0x88};
static unsigned seed=123456;
static unsigned rng(void){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;}
int main(void){
  chr_rle r;uint8_t out[14],bad[sizeof(sample)];unsigned clips=0,mutation=0;
  assert(chr_rle_info(&r,sample,sizeof(sample))&&chr_rle_validate(&r));
  for(unsigned y=0;y<2;y++)for(unsigned x=0;x<5;x++)for(unsigned len=1;len<=5-x;len++){
    memset(out,0xAB,sizeof(out));assert(chr_rle_read(&r,x,y,len,out+1,2*len));
    assert(!memcmp(out+1,raw+10*y+2*x,2*len)&&out[0]==0xAB&&out[2*len+1]==0xAB);clips++;
  }
  for(size_t k=0;k<sizeof(sample);k++)assert(!chr_rle_info(&r,sample,k));
  assert(chr_rle_info(&r,sample,sizeof(sample)));
  assert(!chr_rle_read(&r,5,0,1,out,sizeof(out)));assert(!chr_rle_read(&r,0,2,1,out,sizeof(out)));
  assert(!chr_rle_read(&r,0,0,6,out,sizeof(out)));assert(!chr_rle_read(&r,0,0,1,out,1));
  assert(!chr_rle_read(&r,0,0,0,out,sizeof(out)));assert(!chr_rle_read(&r,0,0,1,NULL,0));
  for(unsigned k=0;k<100000;k++){
    memcpy(bad,sample,sizeof(bad));bad[rng()%sizeof(bad)]=(uint8_t)rng();mutation++;
    if(chr_rle_info(&r,bad,sizeof(bad))){
      bool full=chr_rle_validate(&r);
      for(uint16_t y=0;y<r.h;y++){
        uint8_t dest[482];memset(dest,0xAB,sizeof(dest));
        bool ok=chr_rle_read(&r,0,y,r.w,dest+1,480);
        if(full)assert(ok);
        assert(dest[0]==0xAB&&dest[1+(size_t)r.w*r.bpp]==0xAB);
        if(!ok)for(size_t i=0;i<sizeof(dest);i++)assert(dest[i]==0xAB);
      }
    }
  }
  /* Explicit valid RGB565+alpha row, alpha bytes remain unchanged. */
  const uint8_t a[]={ 'R','7','R','L',3,0,1,0,3,0,0,0,0,0,0,0,8,0,0,0,
                      2,0x1f,0xf8,0,1,0xff,0xff,0x80 };
  const uint8_t alpha[]={0x1f,0xf8,0,0x1f,0xf8,0,0xff,0xff,0x80};
  assert(chr_rle_info(&r,a,sizeof(a))&&chr_rle_validate(&r));
  assert(chr_rle_read(&r,0,0,3,out,sizeof(out))&&!memcmp(out,alpha,9));
  printf("RLE_HOST_PASS clips=%u truncations=%zu mutation_cases=%u alpha_exact=1\n",clips,sizeof(sample),mutation);
}
