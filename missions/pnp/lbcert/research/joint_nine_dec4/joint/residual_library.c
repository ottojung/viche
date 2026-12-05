/* Independent free-bank search: no read-once partition pruning.
 * Reuse collision-safe exact live-state memo across all allowed banks.
 * Exhaust all subsets of <=b+1 signals with directional separation. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint16_t W;typedef uint64_t U;
#define T 1981
#define G (65535^T)
#define CAP (1u<<20)
typedef struct{W a[8];unsigned char n,b,used;}Entry;
static Entry *memo;static U sep[65536],all;
static unsigned long long nodes,hits,starts,limit=12000000;
static void sort(W*a,int n){for(int i=1;i<n;i++)for(int j=i;j&&a[j]<a[j-1];j--){W t=a[j];a[j]=a[j-1];a[j-1]=t;}}
static int rec(W*a,int n,int b){
 sort(a,n);U c=0;for(int i=0;i<n;i++){if(a[i]==T)return 1;c|=sep[a[i]];}
 if(c!=all||n>b+1||n<2||!b)return 0;
 U h=n*101+b;for(int i=0;i<n;i++)h=(h^a[i])*UINT64_C(1099511628211);
 unsigned z=(unsigned)(h^(h>>32))&(CAP-1);Entry*e=&memo[z];
 for(unsigned j=0;j<8;j++){Entry*q=&memo[(z+j)&(CAP-1)];if(!q->used){e=q;break;}
 if(q->n==n&&q->b==b&&!memcmp(q->a,a,n*sizeof(W))){hits++;return 0;}}
 if(++nodes>limit){fprintf(stderr,"LIMIT %llu\n",nodes);exit(3);}
 int slack=b+1-n;
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],v[2]={x&y,x|y};
  for(int op=0;op<2;op++){
   W w=v[op];if(!w||w==65535)continue;if(w==T)return 1;
   int dupe=0;for(int l=0;l<n;l++)if(a[l]==w)dupe=1;if(dupe)continue;
   for(unsigned keep=0;keep<4;keep++){
    if(__builtin_popcount(keep)>slack)continue;
    W s[8];int m=0;
    for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))s[m++]=a[l];
    s[m++]=w;if(rec(s,m,b-1))return 1;
   }
  }
 }
 e->used=1;e->n=n;e->b=b;memcpy(e->a,a,n*sizeof(W));return 0;
}
static W bank[24],sel[8];static U suff[25];static int nbank,budget;
static int subsets(int i,int n,U c){
 if(c==all&&n){W a[8];memcpy(a,sel,n*sizeof(W));starts++;if(rec(a,n,budget))return 1;}
 if(i==nbank||n==budget+1||(c|suff[i])!=all)return 0;
 for(int j=i;j<nbank;j++){sel[n]=bank[j];if(subsets(j+1,n+1,c|sep[bank[j]]))return 1;}
 return 0;
}
int residual_init(void){
 int p[64],q[64],l=0;for(int i=0;i<16;i++)if(T>>i&1)for(int j=0;j<16;j++)if(G>>j&1){p[l]=i;q[l++]=j;}
 if(l!=63)return 2;
 all=(UINT64_C(1)<<l)-1;
 for(unsigned v=0;v<65536;v++)for(int i=0;i<l;i++)if((v>>p[i]&1)&&!(v>>q[i]&1))sep[v]|=UINT64_C(1)<<i;
 memo=calloc(CAP,sizeof(Entry));if(!memo)return 4;
 return 0;
}

typedef struct{W a[24];unsigned char n,b,used;} Bank;
#define BCAP (1u<<20)
static Bank *bm;
static unsigned long long bank_calls,bank_hits;
static W pm[6][65536];
static int initialized;
int residual_check(const W *a,int n,int b){
 if(!initialized){
  if(residual_init())exit(4);
  bm=calloc(BCAP,sizeof(Bank));if(!bm)exit(4);
  int k=0;
  for(int i=0;i<3;i++)for(int j=0;j<3;j++)if(i!=j){
   int r[4]={i,j,3-i-j,3},c[4]={0,i+1,j+1,4-i-j};
   for(unsigned v=1;v<65536;v++){
    int x=__builtin_ctz(v);pm[k][v]=pm[k][v&(v-1)]|(1u<<(4*r[x/4]+c[x%4]));
   }
   if(pm[k][T]!=T||pm[k][G]!=G)exit(4);
   k++;
  }
  initialized=1;
 }
 W q[24],v[24];memcpy(q,a,n*sizeof(W));sort(q,n);
 for(int k=1;k<6;k++){
  for(int i=0;i<n;i++)v[i]=pm[k][a[i]];
  sort(v,n);
  for(int i=0;i<n;i++)if(v[i]!=q[i]){
   if(v[i]<q[i])memcpy(q,v,n*sizeof(W));
   break;
  }
 }
 U h=n*101+b;for(int i=0;i<n;i++)h=(h^q[i])*UINT64_C(1099511628211);
 unsigned z=(unsigned)(h^(h>>32))&(BCAP-1);Bank*e=&bm[z];
 for(unsigned j=0;j<8;j++){
  Bank*f=&bm[(z+j)&(BCAP-1)];if(!f->used){e=f;break;}
  if(f->n==n&&f->b==b&&!memcmp(q,f->a,n*sizeof(W))){bank_hits++;return 0;}
 }
 bank_calls++;nbank=n;budget=b;memcpy(bank,q,n*sizeof(W));
 suff[n]=0;for(int i=n-1;i>=0;i--)suff[i]=suff[i+1]|sep[bank[i]];
 if(subsets(0,0,0))return 1;
 e->used=1;e->n=n;e->b=b;memcpy(e->a,q,n*sizeof(W));return 0;
}
void residual_report(void){fprintf(stderr,"residual banks=%llu bank_hits=%llu nodes=%llu hits=%llu starts=%llu\n",bank_calls,bank_hits,nodes,hits,starts);}
