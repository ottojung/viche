/* Independent exhaustive live-wire enumeration of a minimal complement cone.
 * All gates live, no duplicate truth masks or constants, all selectors used.
 * Every keep event accounts for one surplus outgoing edge.
 * Memo compares complete semantic history and live set (collision-safe).
 * A cap or interruption is not a completed enumeration. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
typedef uint16_t W;
#define T 1981
#define G (65535^T)
#define N 12
#define SLOTS (1u<<20)
static const W inputs[8]={15,240,3840,61440,4369,8738,17476,34952};
typedef struct { W live[N],hist[12]; unsigned char n,d,used; } Entry;
static Entry *memo;
static unsigned long long nodes,hits,limit,leaves;
static int budget;
extern int residual_check(const W*,int,int);
extern void residual_report(void);
static uint64_t sepG[65536],allG;
static void init_sep(void){
 int p[64],q[64],n=0;
 for(int i=0;i<16;i++)if(G>>i&1)for(int j=0;j<16;j++)if(T>>j&1){p[n]=i;q[n++]=j;}
 if(n!=63)exit(4);
 allG=(UINT64_C(1)<<n)-1;
 for(unsigned v=1;v<65536;v++)for(int i=0;i<n;i++)if((v>>p[i]&1)&&!(v>>q[i]&1))sepG[v]|=UINT64_C(1)<<i;
}

static int has(const W*a,int n,W x){for(int i=0;i<n;i++)if(a[i]==x)return 1;return 0;}
static void sort(W*a,int n){for(int i=1;i<n;i++)for(int j=i;j&&a[j]<a[j-1];j--){W z=a[j];a[j]=a[j-1];a[j-1]=z;}}
static int covers(const W*a,int n){
 uint64_t c=0;for(int i=0;i<n;i++)c|=sepG[a[i]];return c==allG;
}
static unsigned hash(const W*a,int n,const W*h,int d){
 uint64_t x=n*71+d;
 for(int i=0;i<n;i++)x=(x^a[i])*UINT64_C(1099511628211);
 for(int i=0;i<d;i++)x=(x^h[i])*UINT64_C(1099511628211);
 return (unsigned)(x^(x>>32)^(x>>17))&(SLOTS-1);
}
static void dfs(W*a,int n,W*h,int d){
 sort(a,n);sort(h,d);
 if(n==1){
  if(d==budget&&a[0]==G){
   leaves++;
   W bank[24];int m=8;memcpy(bank,inputs,sizeof(inputs));
   for(int i=0;i<d;i++)if((h[i]&T)&&(h[i]&G)!=G)bank[m++]=h[i];
   if(residual_check(bank,m,15-budget)){
    fprintf(stderr,"FOUND candidate bank (replay required)\n");
    for(int i=0;i<d;i++)printf("%u%c",h[i],i+1==d?'\n':' ');
    residual_report();exit(5);
   }
  }
  return;
 }
 if(d==budget||budget-d<n-1||!covers(a,n))return;
 unsigned z=hash(a,n,h,d);Entry*e=&memo[z];
 for(unsigned j=0;j<8;j++){
  Entry*f=&memo[(z+j)&(SLOTS-1)];
  if(!f->used){e=f;break;}
  if(f->n==n&&f->d==d&&!memcmp(a,f->live,n*sizeof(W))&&!memcmp(h,f->hist,d*sizeof(W))){hits++;return;}
 }
 if(++nodes>limit){residual_report();fprintf(stderr,"LIMIT nodes=%llu hits=%llu leaves=%llu\n",nodes,hits,leaves);exit(3);}
 e->n=n;e->d=d;e->used=1;memcpy(e->live,a,n*sizeof(W));memcpy(e->hist,h,d*sizeof(W));
 int slack=budget-d-(n-1);
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],v[2]={x&y,x|y};
  for(int op=0;op<2;op++){
   W w=v[op];if(!w||w==65535||w==T||has(inputs,8,w)||has(h,d,w))continue;
   for(unsigned keep=0;keep<4;keep++){
    int nk=__builtin_popcount(keep);if(nk>slack)continue;
    int m=0;W b[N],g[12];
    for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))b[m++]=a[l];
    b[m++]=w;if(w==G&&(m!=1||d+1!=budget))continue;
    memcpy(g,h,d*sizeof(W));g[d]=w;dfs(b,m,g,d+1);
   }
  }
 }
}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 int support=atoi(argv[1]);budget=atoi(argv[2]);limit=strtoull(argv[3],0,10);
 if((support!=239&&support!=255)||budget<9||budget>10||!limit)return 2;
 W a[N],h[12]={0};int n=0;
 for(int i=0;i<8;i++)if(support>>i&1)a[n++]=inputs[i];
 memo=calloc(SLOTS,sizeof(Entry));if(!memo)return 4;
 init_sep();dfs(a,n,h,0);residual_report();fprintf(stderr,"COMPLETE nodes=%llu hits=%llu leaves=%llu\n",nodes,hits,leaves);
 return 0;
}
