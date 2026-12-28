#include <string.h>
#include "r24_titles.h"
static uint8_t alias_letter(uint8_t c) {
 return (c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='~'||
 c=='$'||c=='!'||c=='#'||c=='%'||c=='&'||c==39||c=='('||c==')'||
 c=='@'||c=='^'||c==96||c=='{'||c=='}';
}
static uint8_t valid_key(const uint8_t *key) {
 uint8_t i,space=0;
 if(!alias_letter(key[0]))return 0;
 for(i=0;i<8;i++){
  if(key[i]==' '){space=1;continue;}
  if(space||!alias_letter(key[i]))return 0;
 }
 return key[8]=='G'&&key[9]=='B'&&(key[10]==' '||key[10]=='C');
}
static uint8_t alias_key(const char *name,uint8_t *key) {
 uint8_t i=0,b=0,e=0,dot=0,c;
 memset(key,' ',11u);
 for(;i<13u;i++){
  c=(uint8_t)name[i];
  if(!c)return dot&&valid_key(key);
  if(c=='.'){if(!b||dot)return 0;dot=1;continue;}
  if(!alias_letter(c))return 0;
  if(dot){if(e==3u)return 0;key[8u+e++]=c;}
  else {if(b==8u)return 0;key[b++]=c;}
 }
 return 0;
}
static uint32_t le32(const uint8_t *p){
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static uint32_t crc_add(uint32_t crc,const uint8_t *p,uint8_t n){
 uint8_t j,i;
 for(i=0;i<n;i++){crc^=p[i];for(j=0;j<8;j++)crc=(crc>>1)^((crc&1u)?0xEDB88320UL:0);}
 return crc;
}
static uint8_t scope_ok(const R17Page *page,R24Clean clean,R24Epoch epoch,void *ctx){
 return clean(ctx)&&epoch(ctx)==page->epoch;
}
uint8_t r24_title_lookup(const R17Page *page,uint8_t selected,
 const char *page_parent,const char *manifest_parent,uint8_t unique_key_verified,uint32_t manifest_len,
 R24Read read,R24Clean clean,R24Epoch epoch,void *ctx,
 char title[R24_TITLE_MAX+1u]) {
 uint8_t key[11],prev[11],r[R24_REC],candidate[R24_TITLE_MAX+1u];
 uint16_t i,count;uint8_t j,n,found=0;uint32_t expected,crc=0xffffffffUL,off;
 if(!title)return R24_TITLE_SCOPE;
 memset(title,0,R24_TITLE_MAX+1u);
 if(!page||!page->valid||page->count>R17_PAGE||selected>=page->count||selected>=R17_PAGE||
    !page_parent||!manifest_parent||strcmp(page_parent,manifest_parent)||
    !read||!clean||!epoch)return R24_TITLE_SCOPE;
 if(!scope_ok(page,clean,epoch,ctx))return R24_TITLE_IO;
 if(page->entries[selected].kind!=R17_ROM)return R24_TITLE_ABSENT;
 if(!unique_key_verified||!alias_key(page->entries[selected].name,key))return R24_TITLE_SCOPE;
 for(j=0;j<page->count;j++){if(j!=selected&&!memcmp(page->entries[selected].name,page->entries[j].name,13u))return R24_TITLE_SCOPE;}
 if(manifest_len<R24_HEADER||manifest_len>R24_HEADER+(uint32_t)R24_MAX_RECORDS*R24_REC)
   return R24_TITLE_INVALID;
 if(!read(ctx,0,r,R24_HEADER)||!scope_ok(page,clean,epoch,ctx))return R24_TITLE_IO;
 if(memcmp(r,"PXM1",4u)||r[4]!=1u||r[5]!=R24_REC)return R24_TITLE_INVALID;
 count=(uint16_t)(r[6]|((uint16_t)r[7]<<8));
 if(count>R24_MAX_RECORDS||le32(r+8)!=(uint32_t)count*R24_REC||
    manifest_len!=R24_HEADER+(uint32_t)count*R24_REC)return R24_TITLE_INVALID;
 expected=le32(r+12);
 memset(candidate,0,sizeof(candidate));
 for(i=0;i<count;i++){
  off=R24_HEADER+(uint32_t)i*R24_REC;
  if(!read(ctx,off,r,R24_REC)||!scope_ok(page,clean,epoch,ctx))return R24_TITLE_IO;
  crc=crc_add(crc,r,R24_REC);
  if(!valid_key(r)||!le32(r+11)||(i&&memcmp(prev,r,11u)>=0))return R24_TITLE_INVALID;
  memcpy(prev,r,11u);
  n=r[15];if(!n||n>R24_TITLE_MAX||r[16]==' '||r[15u+n]==' ')return R24_TITLE_INVALID;
  for(j=0;j<n;j++)if(r[16u+j]!=' '&&r[16u+j]!='.'&&!alias_letter(r[16u+j]))return R24_TITLE_INVALID;
  for(;j<R24_TITLE_MAX;j++)if(r[16u+j])return R24_TITLE_INVALID;
  if(!memcmp(key,r,11u)&&le32(r+11)==page->entries[selected].bytes){
   memcpy(candidate,r+16,n);found=1;
  }
 }
 if(!scope_ok(page,clean,epoch,ctx))return R24_TITLE_IO;
 if((crc^0xffffffffUL)!=expected)return R24_TITLE_INVALID;
 if(!found)return R24_TITLE_ABSENT;
 memcpy(title,candidate,sizeof(candidate));
 return R24_TITLE_OK;
}
