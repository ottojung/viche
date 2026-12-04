/* Exact-key memoized, live-wire gate screen for one-hot matrix promises.
 * Mode 0: counted AND/OR/NOT. Mode 1: free complement relaxation.
 * No unchecked numerical result may be treated as a Lean receipt.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 16
#define SLOTS (1u<<19)
typedef uint32_t W;
typedef struct { W a[MAX]; uint8_t n,k,used; } Entry;
static Entry *mem;
static W goal,full,in[12];
static int nin,nr,nc,relax;
static int pathlen;
static struct {int op;W a,b,z;} path[16];
static unsigned long long nodes,hits,limit,starts;
static W canonical(W a){if(!relax)return a;W b=a^full;return a<b?a:b;}
static int norm(W *a,int n){
 for(int i=0;i<n;i++){a[i]=canonical(a[i]);for(int j=i;j>0&&a[j]<a[j-1];j--){W t=a[j];a[j]=a[j-1];a[j-1]=t;}}
 int j=0;for(int i=0;i<n;i++)if(a[i]&&a[i]!=full&&(!j||a[i]!=a[j-1]))a[j++]=a[i];return j;
}
static int mixed(const W *a,int n,W *out){
 W c[32]={full},d[32];int m=1;
 for(int i=0;i<n;i++){
  int z=0;for(int j=0;j<m;j++){
   W x=c[j]&a[i],y=c[j]&~a[i];
   if((x&goal)&&(x&~goal))d[z++]=x;
   if((y&goal)&&(y&~goal))d[z++]=y;
  }
  if(!z)return 0;
  m=z;memcpy(c,d,m*sizeof(W));
 }
 memcpy(out,c,m*sizeof(W));return m;
}
static int separates(const W *a,int n){W c[32];return mixed(a,n,c)==0;}
static int completes(const W *c,int n,W z){
 for(int j=0;j<n;j++){
  W p=c[j]&goal,q=c[j]&~goal;
  if(!((!(p&~z)&&!(q&z))||(!(q&~z)&&!(p&z))))return 0;
 }
 return 1;
}
static unsigned hash(const W*a,int n,int k){
 uint32_t h=(uint32_t)(n*131+k);for(int i=0;i<n;i++)h=(h^a[i])*16777619u;h^=h>>16;return h&(SLOTS-1);
}
static int rec(W *a,int n,int k){
 n=norm(a,n);
 for(int i=0;i<n;i++)if(a[i]==goal)return 1;
 if(!k||n>k+1||n<1||!separates(a,n))return 0;
 unsigned s=hash(a,n,k);
 for(unsigned i=0;i<16;i++){
  Entry *e=&mem[(s+i)&(SLOTS-1)];if(!e->used)break;
  if(e->n==n&&e->k==k&&!memcmp(e->a,a,n*sizeof(W))){hits++;return 0;}
 }
 if(++nodes>limit){printf("limit %llu %llu %llu\n",nodes,hits,starts);exit(0);}
 /* Counted NOT, if there is a slack gate. A NOT on an existing
  * signal may retain the old polarity; include both branches. */
 if(!relax&&n<=k){
  for(int i=0;i<n;i++){
   W w=full^a[i];int exists=0;for(int j=0;j<n;j++)if(a[j]==w)exists=1;
   if(exists)continue;
   W child[MAX];memcpy(child,a,n*sizeof(W));child[i]=w;
   if(rec(child,n,k-1)){path[pathlen].op=2;path[pathlen].a=a[i];path[pathlen].b=0;path[pathlen++].z=w;return 1;}
   if(n<k){memcpy(child,a,n*sizeof(W));child[n]=w;if(rec(child,n+1,k-1)){path[pathlen].op=2;path[pathlen].a=a[i];path[pathlen].b=0;path[pathlen++].z=w;return 1;}}
  }
 }
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],z[4]={x&y,x|y,x&~y,y&~x};
  for(int keep=0;keep<4;keep++){
   int m=0;W other[MAX],c[32];
   for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))other[m++]=a[l];
   if(m+1>k)continue;
   int mixedn=mixed(other,m,c);
   for(int op=0;op<(relax?4:2);op++){
    W w=canonical(z[op]);if(!w||w==full)continue;
    int exists=0;for(int l=0;l<n;l++)if(a[l]==w)exists=1;
    if(exists||!completes(c,mixedn,w))continue;
    W child[MAX];memcpy(child,other,m*sizeof(W));child[m]=w;
    if(rec(child,m+1,k-1)){path[pathlen].op=op;path[pathlen].a=x;path[pathlen].b=y;path[pathlen++].z=w;return 1;}
   }
  }
 }
 Entry *e=&mem[s];
 for(unsigned i=0;i<16;i++){Entry *v=&mem[(s+i)&(SLOTS-1)];if(!v->used){e=v;break;}}
 e->used=1;e->n=n;e->k=k;memcpy(e->a,a,n*sizeof(W));return 0;
}
int main(void){
 int k;unsigned t;
 if(scanf("%d%d%d%d%llu%u",&nr,&nc,&k,&relax,&limit,&t)!=6||nr<1||nc<1||nr+nc>12||nr*nc>31||k<0||k>13||!limit||relax<0||relax>1)return 2;
 int rows=nr*nc;nin=nr+nc;full=(1u<<rows)-1;goal=canonical(t);
 if(!goal||t==full||(t&~full))return 2;
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){in[i]|=1u<<(i*nc+j);in[nr+j]|=1u<<(i*nc+j);}
 // Only support subsets distinguishing all positive and negative rows.
 // Start with largest supports first: if k+1, no unary/retain slack.
 for(int size=k+1;size>=1;size--)for(int m=1;m<(1<<nin);m++)if(__builtin_popcount((unsigned)m)==size){
  W a[MAX];int sz=0;for(int i=0;i<nin;i++)if(m&(1<<i))a[sz++]=in[i];
  if(!separates(a,sz))continue;
  starts++;
  if(rec(a,sz,k)){
   printf("found %llu %llu %llu\n",nodes,hits,starts);
   if(!relax)for(int j=pathlen-1;j>=0;j--)printf("%d %u %u %u\n",path[j].op,path[j].a,path[j].b,path[j].z);
   return 0;
  }
 }
 printf("none %llu %llu %llu\n",nodes,hits,starts);free(mem);return 0;
}
