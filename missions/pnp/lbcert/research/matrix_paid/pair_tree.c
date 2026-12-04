/* Untrusted screen shaped like the public paid-gate Lean search.
 * Directional separation when no NOT remains; no memoization.
 * All positive/negative pairs are explicitly supplied.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define MAX 16
typedef uint32_t W;
static W goal,full,in[12];static int nin,nr,nc,P,pp[256],qq[256];
static unsigned long long nodes,expanded,limit,starts,tests,wires,fails;
static int proper(W w){return w&&w!=full;}
static int contains(W *a,int n,W w){for(int i=0;i<n;i++)if(a[i]==w)return 1;return 0;}
static int cover(W *a,int n,int u){
 for(int j=0;j<P;j++){
  tests++;int hit=0;
  for(int i=0;i<n;i++){
   wires++;int p=(a[i]>>pp[j])&1,q=(a[i]>>qq[j])&1;
   if(u?p!=q:p&&!q){hit=1;break;}
  }
  if(!hit){
   if((fails++%257)==0){
    uint64_t mask[4]={0,0,0,0};
    for(int l=0;l<P;l++){
     int ok=0;
     for(int i=0;i<n;i++){int p=(a[i]>>pp[l])&1,q=(a[i]>>qq[l])&1;if(u?p!=q:p&&!q){ok=1;break;}}
     if(!ok)mask[l/64]|=UINT64_C(1)<<(l%64);
    }
    fprintf(stderr,"sample %016llx%016llx%016llx%016llx\n",(unsigned long long)mask[3],(unsigned long long)mask[2],(unsigned long long)mask[1],(unsigned long long)mask[0]);
   }
   return 0;
  }
 }
 return 1;
}
static int search(W *a,int n,int b,int u){
 if(++nodes>limit){printf("limit %llu %llu %llu %llu %llu\n",nodes,expanded,starts,tests,wires);exit(0);}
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
 int k;unsigned t;
 if(scanf("%d%d%d%llu%u%d",&nr,&nc,&k,&limit,&t,&P)!=6||nr<1||nc<1||nr+nc>12||nr*nc>31||k<0||k>13||!limit||P<1||P>256)return 2;
 int rows=nr*nc;nin=nr+nc;full=(1u<<rows)-1;goal=t;
 if(!proper(t)||(t&~full))return 2;
 for(int j=0;j<P;j++)if(scanf("%d%d",&pp[j],&qq[j])!=2||pp[j]<0||qq[j]<0||pp[j]>=rows||qq[j]>=rows||!(goal>>pp[j]&1)||(goal>>qq[j]&1))return 2;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){in[i]|=1u<<(i*nc+j);in[nr+j]|=1u<<(i*nc+j);}
 for(int u=0;u<=k;u++)for(int b=0;b+u<=k;b++){
  for(int m=1;m<(1<<nin);m++){
   int n=__builtin_popcount((unsigned)m);
   if(n>b+1)continue;
   W a[MAX];int z=0;for(int i=0;i<nin;i++)if(m>>i&1)a[z++]=in[i];
   if(!cover(a,n,u))continue;
   starts++;if(search(a,n,b,u)){printf("found %llu %llu %llu %llu %llu\n",nodes,expanded,starts,tests,wires);return 0;}
  }
 }
 printf("none %llu %llu %llu %llu %llu\n",nodes,expanded,starts,tests,wires);return 0;
}
