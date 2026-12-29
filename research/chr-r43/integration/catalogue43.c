/* Host-only adapter, exact R40 geometry/chain + static LFN helpers.
 * No physical transport; immutable qualified fixture provider required. */
#include "chain.h"
#include "list.c"
#include <stdlib.h>
#include <string.h>
#define ROWS 4096u
#define DEPTH 8u
#define MAX_FILE (8UL*1024*1024)
typedef struct {char name[256];uint32_t cluster,size;uint8_t directory;} Row43;
typedef struct {PxExtent extents[PX_CHAIN_RUNS];uint8_t count;} Plan43;
typedef struct {PxGeom g;PxChain c;px_list lfn_state;Plan43 dirs[DEPTH];Row43 rows[ROWS];unsigned count,depth;uint8_t ready,failed;} Reader43;
void *px43_new(void){return calloc(1,sizeof(Reader43));}
void px43_free(void *r){free(r);}
static int refuse(Reader43 *r){r->failed=1;r->ready=0;r->count=0;px_chain_abort(&r->c);return 0;}
static int eqname(const char *a,const char *b){while(*a&&*b&&upper((uint8_t)*a)==upper((uint8_t)*b)){a++;b++;}return *a==*b;}
static int safe(uint8_t v){return printable(v)&&v!='/'&&v!=92&&v!=':'&&v!='*'&&v!='?'&&v!='"'&&v!='<'&&v!='>'&&v!='|';}
static int validname(const char *s){size_t n=strlen(s);return n&&s[0]!='.'&&s[n-1]!=' '&&s[n-1]!='.';}
static int long43(px_list *p,const uint8_t *a,char *out){
 uint16_t i,n=0,limit=(uint16_t)p->total*13,u;uint8_t ended=0;
 if(!p->valid||p->expected||p->checksum!=sum(a))return 0;
 for(i=0;i<limit;i++){u=p->units[i];if(ended){if(u!=0xffff)return 0;continue;}if(!u){ended=1;continue;}if(u>127||!safe((uint8_t)u)||n==255)return 0;out[n++]=(char)u;}
 out[n]=0;return validname(out);
}
static int short43(const uint8_t *a,char *out){
 unsigned i,j=0;for(i=0;i<8&&a[i]!=' ';i++){if(!safe(a[i])||a[i]=='.')return 0;out[j++]=(char)a[i];}
 for(;i<8;i++)if(a[i]!=' ')return 0;
 if(!j)return 0;
 if(a[8]!=' '){out[j++]='.';for(i=8;i<11&&a[i]!=' ';i++){if(!safe(a[i])||a[i]=='.')return 0;out[j++]=(char)a[i];}}
 else i=8;
 for(;i<11;i++)if(a[i]!=' ')return 0;
 out[j]=0;return validname(out);
}
static int isrom(const char *s){size_t n=strlen(s);return (n>=3&&eqname(s+n-3,".gb"))||(n>=4&&eqname(s+n-4,".gbc"));}
static int overlap(PxExtent a,PxExtent b){return (a.lba>=b.lba&&a.lba-b.lba<b.count)||(b.lba>=a.lba&&b.lba-a.lba<a.count);}
static int clear_of_ancestors(Reader43 *r){unsigned i,j,k;for(i=0;i<r->c.count;i++)for(j=0;j<r->depth;j++)for(k=0;k<r->dirs[j].count;k++)if(overlap(r->c.extents[i],r->dirs[j].extents[k]))return 0;return 1;}
static int scan(Reader43 *r,uint32_t cl){
 uint32_t token,j;unsigned i,k,index;uint8_t ended=0;const uint8_t *a;Row43 row;px_list *p=&r->lfn_state;
 if(r->depth>=DEPTH||px_chain_plan(&r->c,cl,0,0,&token)||!clear_of_ancestors(r))return refuse(r);
 r->dirs[r->depth].count=r->c.count;memcpy(r->dirs[r->depth++].extents,r->c.extents,r->c.count*sizeof(PxExtent));
 r->count=0;px_init(p);
 for(i=0;i<r->c.count&&!ended;i++)for(j=0;j<r->c.extents[i].count&&!ended;j++){
  uint32_t lba=r->c.extents[i].lba+j;
  if(!px_chain_authorize(&r->c,token,lba,1)||r->c.read(r->c.ctx,lba,r->c.sector))return refuse(r);
  for(k=0;k<16;k++){
   a=r->c.sector+k*32;if(!a[0]){ended=1;break;}
   if(a[0]==0xe5){p->valid=0;continue;}
   if(a[11]==15){lfn(p,a);continue;}
   if(a[0]=='.'||a[0]==' '||(a[11]&0xce)){p->valid=0;continue;}
   memset(&row,0,sizeof(row));row.directory=(a[11]&16)!=0;
   if(!row.directory&&!rom(a)){p->valid=0;continue;}
   if(!long43(p,a,row.name)||(!row.directory&&!isrom(row.name)))if(!short43(a,row.name))return refuse(r);
   p->valid=0;
   row.cluster=(((uint32_t)a[20]|((uint32_t)a[21]<<8))<<16)|(uint32_t)a[26]|((uint32_t)a[27]<<8);
   row.cluster&=0x0fffffffUL;row.size=le32(a+28);
   if(row.directory&&row.size)return refuse(r);
   for(index=0;index<r->count;index++)if(eqname(row.name,r->rows[index].name))return refuse(r);
   if(r->count==ROWS)return refuse(r);
   r->rows[r->count++]=row;
  }
 }
 r->ready=1;return 1;
}
int px43_mount(Reader43 *r,PxSectorRead read,void *ctx,uint32_t last){
 uint8_t mbr[512],boot[512];PxPartition part;
 if(!r||r->failed||r->ready)return 0;
 if(!read||read(ctx,0,mbr)||!px_partition(mbr,last,0,&part)||read(ctx,part.start,boot)||!px_validate(mbr,boot,last,0,&r->g)||px_chain_init(&r->c,&r->g,read,ctx,2048))return refuse(r);
 return scan(r,r->g.root_cluster);
}
unsigned px43_count(Reader43 *r){return r&&r->ready?r->count:0;}
int px43_row(Reader43 *r,unsigned i,Row43 *out){if(!r||!out||!r->ready||i>=r->count)return 0;*out=r->rows[i];return 1;}
int px43_enter(Reader43 *r,const char *name){unsigned i;if(!r||!r->ready||!name)return 0;for(i=0;i<r->count;i++)if(r->rows[i].directory&&!strcmp(name,r->rows[i].name))return scan(r,r->rows[i].cluster);return 0;}
int px43_read(Reader43 *r,unsigned i,uint8_t *out,uint32_t cap){
 uint32_t token,pos=0,j,amount;unsigned k;Row43 *row;
 if(!r||!r->ready||!out||i>=r->count)return 0;
 row=&r->rows[i];if(row->directory||!row->size||row->size>MAX_FILE||row->size!=cap)return 0;
 memset(out,0,cap);
 if(px_chain_plan(&r->c,row->cluster,1,row->size,&token)||!clear_of_ancestors(r))return refuse(r);
 for(k=0;k<r->c.count;k++)for(j=0;j<r->c.extents[k].count;j++){
  uint32_t lba=r->c.extents[k].lba+j;if(pos>=cap||!px_chain_authorize(&r->c,token,lba,1)||r->c.read(r->c.ctx,lba,r->c.sector))goto bad;
  amount=cap-pos<512?cap-pos:512;memcpy(out+pos,r->c.sector,amount);pos+=amount;
 }
 if(pos==cap)return 1;
bad:memset(out,0,cap);return refuse(r);
}
