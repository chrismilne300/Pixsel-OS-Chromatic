#include "rle.h"
#include <string.h>
enum { HEAD=12, MAXW=160, MAXH=144, MAXSIZE=HEAD+4*(MAXH+1)+MAXW*MAXH*4 };
static uint16_t u16(const uint8_t *p){return (uint16_t)(p[0]|((uint16_t)p[1]<<8));}
static uint32_t u32(const uint8_t *p){return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);}
bool chr_rle_info(chr_rle *r,const uint8_t *b,size_t n)
{
    if(!r||!b||n<HEAD||n>MAXSIZE||memcmp(b,"R7RL",4)||b[9]||b[10]||b[11])return false;
    uint16_t w=u16(b+4),h=u16(b+6);uint8_t p=b[8];
    if(!w||w>MAXW||!h||h>MAXH||(p!=2&&p!=3))return false;
    size_t base=HEAD+4u*(h+1u);
    if(n<=base||u32(b+HEAD)!=0||u32(b+HEAD+4u*h)!=n-base)return false;
    *r=(chr_rle){b,n,w,h,p};return true;
}
static bool row(const chr_rle *r,uint16_t y,size_t *a,size_t *z)
{
    if(!r||!r->bytes||y>=r->h)return false;
    size_t base=HEAD+4u*(r->h+1u),stride=(size_t)r->bpp+1u;
    if(base>=r->size)return false;
    uint32_t lo=u32(r->bytes+HEAD+4u*y),hi=u32(r->bytes+HEAD+4u*(y+1u));
    if(lo>=hi||hi>r->size-base||(hi-lo)%stride)return false;
    size_t pixels=0;
    for(size_t i=base+lo;i<base+hi;i+=stride){
        uint8_t count=r->bytes[i];
        if(!count||count>r->w-pixels)return false;
        pixels+=count;
    }
    if(pixels!=r->w)return false;
    *a=base+lo;*z=base+hi;return true;
}
static bool recheck(const chr_rle *r,chr_rle *q)
{
    return r&&chr_rle_info(q,r->bytes,r->size)&&q->w==r->w&&q->h==r->h&&q->bpp==r->bpp;
}
bool chr_rle_validate(const chr_rle *r)
{
    chr_rle q;
    if(!recheck(r,&q))return false;
    for(uint16_t y=0;y<q.h;y++){size_t a,z;if(!row(&q,y,&a,&z))return false;}
    return true;
}
bool chr_rle_read(const chr_rle *r,uint16_t x,uint16_t y,uint16_t len,uint8_t *out,size_t cap)
{
    chr_rle q;size_t a,z;
    if(!recheck(r,&q)||!out||!len||x>=q.w||len>q.w-x||cap<(size_t)len*q.bpp||!row(&q,y,&a,&z))return false;
    size_t at=0,stop=(size_t)x+len,write=0;
    for(size_t i=a;i<z;i+=q.bpp+1u){
        size_t next=at+q.bytes[i];
        size_t from=at>x?at:x,to=next<stop?next:stop;
        for(size_t j=from;j<to;j++){memcpy(out+write,q.bytes+i+1,q.bpp);write+=q.bpp;}
        at=next;if(at>=stop)break;
    }
    return write==(size_t)len*q.bpp;
}
