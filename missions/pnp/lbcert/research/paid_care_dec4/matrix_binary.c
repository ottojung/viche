/* Free-complement AND basis, exact live state search. Research only.
 * The returned gate masks are independently replayable. No formal receipt. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 16
#define SLOTS (1u<<19)
typedef uint64_t W;
typedef struct { W a[MAX]; uint8_t n,k,used; } Entry;
typedef struct { W x,y,z; int op; } Step;
static Entry *mem;
static W goal,full,in[12];
static Step path[MAX];
static unsigned depth,plen;
static unsigned long long nodes,hits,limit;
static W canonical(W a){a &= full; W b=a^full;return a<b?a:b;}
static int norm(W *a,int n){
 for(int i=0;i<n;i++){a[i]=canonical(a[i]);for(int j=i;j>0&&a[j]<a[j-1];j--){W t=a[j];a[j]=a[j-1];a[j-1]=t;}}
 int j=0;for(int i=0;i<n;i++)if(a[i]&&(!j||a[i]!=a[j-1]))a[j++]=a[i];return j;
}
/* Preserve only equivalence classes containing both target labels. */
static int mixed(const W *a,int n,int r,int s,W *c){
 W d[64]; c[0]=full;int m=1;
 for(int i=0;i<n;i++)if(i!=r&&i!=s){
  int z=0;for(int j=0;j<m;j++){
   W x=c[j]&a[i],y=c[j]&~a[i];
   if((x&goal)&&(x&~goal))d[z++]=x;
   if((y&goal)&&(y&~goal))d[z++]=y;
  }
  if(!z)return 0;
  m=z;memcpy(c,d,m*sizeof(W));
 }
 return m;
}
/* Within each still mixed class, the new wire must distinguish all
 * target-positive rows from all target-negative rows. */
static int resolves(const W *c,int n,W w){
 for(int i=0;i<n;i++){
  W z=c[i]&w,y=c[i]&goal;
  if(z!=y && (c[i]^z)!=y)return 0;
 }return 1;
}
static unsigned hash(const W*a,int n,int k){
 uint32_t h=(uint32_t)(n*131+k);
 for(int i=0;i<n;i++)h=(h^(uint32_t)a[i]^(uint32_t)(a[i]>>32))*16777619u;
 h^=h>>16;return h&(SLOTS-1);
}
static int rec(W *a,int n,int k){
 n=norm(a,n);
 for(int i=0;i<n;i++)if(a[i]==goal){plen=depth;return 1;}
 if(!k||n>k+1||n<2)return 0;
 W c[64];if(mixed(a,n,-1,-1,c))return 0;
 unsigned s=hash(a,n,k);
 for(unsigned i=0;i<16;i++){
  Entry *e=&mem[(s+i)&(SLOTS-1)];if(!e->used)break;
  if(e->n==n&&e->k==k&&!memcmp(e->a,a,n*sizeof(W))){hits++;return 0;}
 }
 if(++nodes>limit){printf("limit %llu %llu\n",nodes,hits);exit(0);}
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],z[4]={x&y,x|y,x&~y,y&~x};
  for(int keep=0;keep<4;keep++){
   int m=n-1+!!(keep&1)+!!(keep&2);
   if(m>k)continue;
   int cm=mixed(a,n,keep&1?-1:i,keep&2?-1:j,c);
   for(int op=0;op<4;op++){
    W w=canonical(z[op]);if(!w||!resolves(c,cm,w))continue;
    int exists=0;for(int l=0;l<n;l++)if(a[l]==w)exists=1;
    if(exists)continue;
    W child[MAX];int q=0;child[q++]=w;
    for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))child[q++]=a[l];
    path[depth++]=(Step){x,y,w,op};
    if(rec(child,q,k-1))return 1;
    depth--;
   }
  }
 }
 Entry *e=&mem[s];
 for(unsigned i=0;i<16;i++){Entry *v=&mem[(s+i)&(SLOTS-1)];if(!v->used){e=v;break;}}
 e->used=1;e->n=n;e->k=k;memcpy(e->a,a,n*sizeof(W));return 0;
}
/* Matrix one-hot promise; all initial supports are considered independently. */
int main(void){
 int nr,nc,k;unsigned allowed;unsigned long long t;
 if(scanf("%d %d %d %llu %llx %u",&nr,&nc,&k,&limit,&t,&allowed)!=6||nr<1||nr>6||nc<1||nc>6||k<0||k>14||!limit||allowed>=(1u<<(nr+nc)))return 2;
 int rows=nr*nc,n=nr+nc;full=(1ULL<<rows)-1;goal=canonical(t);
 if(!goal||(t&~full))return 2;
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){W bit=1ULL<<(i*nc+j);in[i]|=bit;in[nr+j]|=bit;}
 for(unsigned mask=allowed;mask;mask=(mask-1)&allowed){
  if(__builtin_popcount(mask)>k+1)continue;
  W a[MAX];int sz=0;for(int i=0;i<n;i++)if(mask&(1u<<i))a[sz++]=in[i];
  depth=0;
  if(rec(a,sz,k)){
   printf("found %llu %llu %u\n",nodes,hits,mask);
   for(unsigned i=0;i<plen;i++)printf("%llx %llx %d %llx\n",(unsigned long long)path[i].x,(unsigned long long)path[i].y,path[i].op,(unsigned long long)path[i].z);
   return 0;
  }
 }
 printf("none %llu %llu\n",nodes,hits);free(mem);return 0;
}
