#include "pl_photo.h"
int pl_photo_gbc_to_lab10(const uint8_t *tiles,size_t n,uint8_t *packed,size_t capacity){
 if(!tiles||!packed||tiles==packed||n!=PL_PHOTO_BYTES||capacity<PL_PHOTO_BYTES)return 0;
 for(unsigned y=0;y<112;y++)for(unsigned tx=0;tx<16;tx++){
  unsigned off=((y/8)*16+tx)*16+(y%8)*2;uint8_t lo=tiles[off],hi=tiles[off+1];
  for(unsigned half=0;half<2;half++){
   uint8_t v=0;for(unsigned x=half*4;x<half*4+4;x++){unsigned sh=7-x;v=(uint8_t)((v<<2)|((lo>>sh)&1)|(((hi>>sh)&1)<<1));}
   packed[y*32+tx*2+half]=v;
  }
 }
 return 1;
}
int pl_photo_lab10_to_gbc(const uint8_t *packed,size_t n,uint8_t *tiles,size_t capacity){
 if(!tiles||!packed||tiles==packed||n!=PL_PHOTO_BYTES||capacity<PL_PHOTO_BYTES)return 0;
 for(unsigned y=0;y<112;y++)for(unsigned tx=0;tx<16;tx++){
  uint8_t lo=0,hi=0;for(unsigned x=0;x<8;x++){
   unsigned v=(packed[y*32+tx*2+x/4]>>(6-2*(x%4)))&3;
   lo=(uint8_t)((lo<<1)|(v&1));hi=(uint8_t)((hi<<1)|(v>>1));
  }
  unsigned off=((y/8)*16+tx)*16+(y%8)*2;tiles[off]=lo;tiles[off+1]=hi;
 }
 return 1;
}
