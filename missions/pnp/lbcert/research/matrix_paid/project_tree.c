/* Untrusted screen shaped like the public paid-gate Lean search.
 * Directional separation when no NOT remains; no memoization.
 * All positive/negative pairs are explicitly supplied.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define MAX 16
typedef uint32_t W;
static W goal,full,in[12];static int nin,P,pp[256],qq[256];
static unsigned long long nodes,expanded,limit,starts;
static int proper(W w){return w&&w!=full;}
static int contains(W *a,int n,W w){for(int i=0;i<n;i++)if(a[i]==w)return 1;return 0;}
static int cover(W *a,int n,int u){
 for(int j=0;j<P;j++){
  int hit=0;
  for(int i=0;i<n;i++){
   int p=(a[i]>>pp[j])&1,q=(a[i]>>qq[j])&1;
   if(u?p!=q:p&&!q){hit=1;break;}
  }
  if(!hit)return 0;
 }
 return 1;
}
static int search(W *a,int n,int b,int u){
 if(++nodes>limit){printf("limit %llu %llu %llu\n",nodes,expanded,starts);exit(0);}
 if(n>b+1)return 0;
 if(contains(a,n,goal))return 1;
 if(!cover(a,n,u))return 0;
 expanded++;
 if(u)for(int i=0;i<n;i++){
  W w=full^a[i];if(!proper(w)||contains(a,n,w))continue;
  W t[MAX];int z=1;t[0]=w;for(int j=0;j<n;j++)if(j!=i)t[z++]=a[j];
  if(search(t,z,b,u-1))return 1;
  t[z++]=a[i];if(search(t,z,b,u-1))return 1;
 }
 if(b)for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W c[2]={a[i]&a[j],a[i]|a[j]};
  for(int op=0;op<2;op++){
   W w=c[op];if(!proper(w)||contains(a,n,w))continue;
   for(int keep=0;keep<4;keep++){
    W t[MAX];int z=1;t[0]=w;
    for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))t[z++]=a[l];
    if(search(t,z,b-1,u))return 1;
   }
  }
 }
 return 0;
}
int main(void){
 int k,rows,n;unsigned t;
 if(scanf("%d%d%d%llu%u%d",&n,&rows,&k,&limit,&t,&P)!=6||n<1||n>12||rows<1||rows>31||k<0||k>13||!limit||P<1||P>256)return 2;
 full=(1u<<rows)-1;goal=t;
 if(!proper(t)||(t&~full))return 2;
 for(int j=0;j<P;j++)if(scanf("%d%d",&pp[j],&qq[j])!=2||pp[j]<0||qq[j]<0||pp[j]>=rows||qq[j]>=rows||!(goal>>pp[j]&1)||(goal>>qq[j]&1))return 2;
 for(int i=0;i<n;i++){
  W w;if(scanf("%u",&w)!=1||(w&~full))return 2;
  if(proper(w)&&!contains(in,nin,w))in[nin++]=w;
 }
 for(int u=0;u<=k;u++)for(int b=0;b+u<=k;b++){
  for(int m=1;m<(1<<nin);m++){
   int n=__builtin_popcount((unsigned)m);
   if(n>b+1)continue;
   W a[MAX];int z=0;for(int i=0;i<nin;i++)if(m>>i&1)a[z++]=in[i];
   if(!cover(a,n,u))continue;
   starts++;if(search(a,n,b,u)){printf("found %llu %llu %llu\n",nodes,expanded,starts);return 0;}
  }
 }
 printf("none %llu %llu %llu\n",nodes,expanded,starts);return 0;
}
