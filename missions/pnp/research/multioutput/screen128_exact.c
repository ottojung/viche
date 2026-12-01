/* Exact full-truth-table screening with free input/output complementation.
 * Cache keys are compared in full. A bounded refusal is not a lower bound. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 14
#define SLOTS (1u<<19)
typedef __uint128_t W;
typedef struct { W a[MAX]; uint8_t n,k,used; } Entry;
static Entry *mem;
static W goal,full,in[7];
static unsigned long long nodes,hits,limit;
static W canonical(W a){W b=a^full;return a<b?a:b;}
static int norm(W *a,int n){
 for(int i=0;i<n;i++){a[i]=canonical(a[i]);for(int j=i;j>0&&a[j]<a[j-1];j--){W t=a[j];a[j]=a[j-1];a[j-1]=t;}}
 int j=0;for(int i=0;i<n;i++)if(a[i]&&(!j||a[i]!=a[j-1]))a[j++]=a[i];return j;
}
static int separates(const W *a,int n){
 W c[128]={full},d[128];int m=1;
 for(int i=0;i<n;i++){
  int z=0;for(int j=0;j<m;j++){
   W x=c[j]&a[i],y=c[j]&~a[i];
   if((x&goal)&&(x&~goal))d[z++]=x;
   if((y&goal)&&(y&~goal))d[z++]=y;
  }
  if(!z)return 1;
  m=z;memcpy(c,d,m*sizeof(W));
 }
 return 0;
}
static unsigned hash(const W*a,int n,int k){
 uint32_t h=(uint32_t)(n*131+k);for(int i=0;i<n;i++)h=(h^(uint32_t)a[i]^(uint32_t)(a[i]>>32)^(uint32_t)(a[i]>>64)^(uint32_t)(a[i]>>96))*16777619u;h^=h>>16;return h&(SLOTS-1);
}
static int rec(W *a,int n,int k){
 n=norm(a,n);
 for(int i=0;i<n;i++)if(a[i]==goal)return 1;
 if(!k||n>k+1||n<2||!separates(a,n))return 0;
 unsigned s=hash(a,n,k);
 for(unsigned i=0;i<16;i++){
  Entry *e=&mem[(s+i)&(SLOTS-1)];
  if(!e->used)break;
  if(e->n==n&&e->k==k&&!memcmp(e->a,a,n*sizeof(W))){hits++;return 0;}
 }
 if(++nodes>limit){printf("limit %llu %llu\n",nodes,hits);exit(0);}
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],z[4]={x&y,x|y,x&~y,y&~x};
  for(int op=0;op<4;op++){
   W w=canonical(z[op]);if(!w)continue;
   int exists=0;for(int l=0;l<n;l++)if(a[l]==w)exists=1;
   if(exists)continue;
   for(int keep=0;keep<4;keep++){
    W child[MAX];int m=0;
    child[m++]=w;
    for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))child[m++]=a[l];
    if(m<=k&&rec(child,m,k-1))return 1;
   }
  }
 }
 Entry *e=&mem[s];
 for(unsigned i=0;i<16;i++){Entry *v=&mem[(s+i)&(SLOTS-1)];if(!v->used){e=v;break;}}
 e->used=1;e->n=n;e->k=k;memcpy(e->a,a,n*sizeof(W));
 return 0;
}
int main(void){
 int n,k;char t[40];
 if(scanf("%d %d %llu %39s",&n,&k,&limit,t)!=4||n<1||n>7||k<0||k>12||!limit)return 2;
 W v=0;for(char *p=t;*p;p++){int d=*p>='0'&&*p<='9'?*p-'0':*p>='a'&&*p<='f'?*p-'a'+10:-1;if(d<0)return 2;v=(v<<4)|d;}
 int rows=1<<n;full=rows==128?~(W)0:(((W)1<<rows)-1);goal=canonical(v);
 if(!goal||(v&~full))return 2;
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int i=0;i<n;i++)for(int j=0;j<rows;j++)if(j&(1<<i))in[i]|=(W)1<<j;
 /* Caller passes a full-support target, hence all original variables must
    be used by any circuit. Check support before omitting smaller starts. */
 for(int i=0;i<n;i++)if(((v^(v>>(1<<i)))&~in[i])==0)return 2;
 W a[MAX];memcpy(a,in,n*sizeof(W));
 if(rec(a,n,k))printf("found %llu %llu\n",nodes,hits);
 else printf("none %llu %llu\n",nodes,hits);
 free(mem);return 0;
}
