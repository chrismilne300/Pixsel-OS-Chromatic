/* Host-only R42 bridge. Reuses R40 catalogue, geometry, and chain modules.
 * Provider MUST be a separately qualified, immutable snapshot reader.
 * No controller access or storage-write operations implemented. */
#include "catalogue.h"
#include <stdlib.h>
#include <string.h>
#define MAX_FILE (8UL*1024*1024)
typedef struct { PxCatalogue s; PxExtent root[PX_CHAIN_RUNS],directory[PX_CHAIN_RUNS]; uint8_t root_count,dir_count,ready; } Reader;
void *px42_new(void){return calloc(1,sizeof(Reader));}
void px42_free(void *p){free(p);}
static int refuse(Reader *r){r->ready=0;px_chain_abort(&r->s.chain);px_abort(&r->s.catalogue);return 0;}
int px42_mount(Reader *r,PxSectorRead read,void *ctx,uint32_t last){
 if(!r||r->ready||r->s.catalogue.failed)return 0;
 if(!px_catalogue_root(&r->s,read,ctx,last))return refuse(r);
 r->root_count=r->s.chain.count;
 memcpy(r->root,r->s.chain.extents,r->root_count*sizeof(PxExtent));
 r->ready=1;return 1;
}
unsigned px42_count(Reader *r){return r&&r->ready?r->s.catalogue.count:0;}
int px42_row(Reader *r,unsigned i,px_row *out){
 if(!r||!out||!r->ready||i>=r->s.catalogue.count)return 0;
 *out=r->s.catalogue.rows[i];return 1;
}
static int overlaps(PxExtent a,PxExtent b){
 return (a.lba>=b.lba && a.lba-b.lba<b.count)||(b.lba>=a.lba && b.lba-a.lba<a.count);
}
/* Bounded one-level navigation: exact padded FAT short alias, no path traversal.
 * Keep root plan as immutable range set; mint a new directory token. */
int px42_enter_sfn(Reader *r,const uint8_t *alias){
 uint8_t i,j,k,found=0,ended=0;uint32_t q,cluster=0,token;
 PxChain *c;const uint8_t *a;
 if(!r||!r->ready||r->dir_count||!alias||alias[0]=='.'||alias[0]==' ')return 0;
 for(j=0;j<11;j++)if(!((alias[j]>='A'&&alias[j]<='Z')||(alias[j]>='0'&&alias[j]<='9')||alias[j]==' '||alias[j]=='_'||alias[j]=='~'))return 0;
 c=&r->s.chain;
 /* Revalidate root chain from current reader, not from stale display data. */
 if(px_chain_plan(c,r->s.geometry.root_cluster,0,0,&token))return refuse(r);
 if(c->count!=r->root_count)return refuse(r);
 for(i=0;i<c->count;i++)if(c->extents[i].lba!=r->root[i].lba||c->extents[i].count!=r->root[i].count)return refuse(r);
 for(i=0;i<c->count&&!ended;i++)for(q=0;q<c->extents[i].count&&!ended;q++){
  uint32_t lba=c->extents[i].lba+q;
  if(!px_chain_authorize(c,token,lba,1)||c->read(c->ctx,lba,c->sector))return refuse(r);
  for(j=0;j<16;j++){
   a=c->sector+(unsigned)j*32;
   if(!a[0]){ended=1;break;}
   if(a[0]==0xe5||a[0]=='.'||a[11]!=0x10||memcmp(a,alias,11))continue;
   if(found++)return refuse(r);
   cluster=(((uint32_t)a[20]|((uint32_t)a[21]<<8))<<16)|(uint32_t)a[26]|((uint32_t)a[27]<<8);
   cluster&=0x0fffffffUL;
  }
 }
 if(!found)return 0;
 if(px_chain_plan(c,cluster,0,0,&token))return refuse(r);
 for(i=0;i<c->count;i++)for(k=0;k<r->root_count;k++)if(overlaps(c->extents[i],r->root[k]))return refuse(r);
 r->dir_count=c->count;memcpy(r->directory,c->extents,c->count*sizeof(PxExtent));
 px_init(&r->s.catalogue);
 for(i=0;i<c->count&&!r->s.catalogue.ended;i++)for(q=0;q<c->extents[i].count&&!r->s.catalogue.ended;q++){
  uint32_t lba=c->extents[i].lba+q;
  if(!px_chain_authorize(c,token,lba,1)||c->read(c->ctx,lba,c->sector)||!px_feed(&r->s.catalogue,c->sector))return refuse(r);
 }
 return 1;
}
int px42_read(Reader *r,unsigned i,uint8_t *out,uint32_t capacity){
 px_row *row;uint32_t token,pos=0,j,left,amount;uint8_t k,h;PxChain *c;
 if(!r||!r->ready||!out||i>=r->s.catalogue.count)return 0;
 row=&r->s.catalogue.rows[i];c=&r->s.chain;
 if(!row->size||row->size>MAX_FILE||capacity!=row->size)return 0;
 memset(out,0,capacity);
 if(px_chain_plan(c,row->cluster,1,row->size,&token))return refuse(r);
 for(k=0;k<c->count;k++)for(h=0;h<r->root_count;h++)
  if(overlaps(c->extents[k],r->root[h]))return refuse(r);
 for(k=0;k<c->count;k++)for(h=0;h<r->dir_count;h++)
  if(overlaps(c->extents[k],r->directory[h]))return refuse(r);
 for(k=0;k<c->count;k++)for(j=0;j<c->extents[k].count;j++){
   uint32_t lba=c->extents[k].lba+j;
   if(!px_chain_authorize(c,token,lba,1)||c->read(c->ctx,lba,c->sector))goto failed;
   left=capacity-pos;amount=left<512?left:512;
   if(!amount)goto failed;
   memcpy(out+pos,c->sector,amount);pos+=amount;
 }
 if(pos==capacity)return 1;
failed:
 memset(out,0,capacity);return refuse(r);
}
