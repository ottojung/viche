/* Bounded exhaustive live-signal search. Exact state keys, paid unary NOT.
 * No proof authority; output is a numerical screen and replayable witness.
 * Truth tables are LSB-first. Supports n <= 6. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 14
#define SLOTS (1u<<19)
typedef uint64_t W;
typedef struct {W a[MAX];uint8_t m,k,h,used;} Entry;
static Entry *memo;
static W full,goal,in[6],ones[64],zeros;
static int n,np,monotone;
static int rank_on=1,pairs_on=1;
static unsigned long long nodes,hits,cap,rank_prunes,pair_prunes;
static struct {W a,b,z;char op;} path[MAX];
static unsigned hash(W*a,int m,int k,int h){
 uint32_t q=(uint32_t)(m*131+k*7+h);
 for(int i=0;i<m;i++)q=(q^(uint32_t)a[i]^(uint32_t)(a[i]>>32))*16777619u;
 return (q^(q>>16))&(SLOTS-1);
}
static int norm(W*a,int m){
 for(int i=1;i<m;i++){W v=a[i];int j=i;while(j&&a[j-1]>v){a[j]=a[j-1];j--;}a[j]=v;}
 int j=0;for(int i=0;i<m;i++)if(a[i]&&a[i]!=full&&(!j||a[i]!=a[j-1]))a[j++]=a[i];
 return j;
}
/* If no NOT remains, every positive/negative pair must be separated
 * directionally. With a remaining NOT, any difference suffices.
 * For monotone wires and target it is enough to check boundary rows. */
static int separates(W*a,int m,int h,int past){
 W pos=goal,neg=full^goal;
 if(!past&&monotone&&!h){pos=0;for(int i=0;i<np;i++)pos|=ones[i];neg=zeros;}
 while(pos){
  W b=pos&(-pos);pos^=b;W covered=0;
  for(int i=0;i<m;i++){
   if(a[i]&b)covered|=full^a[i];
   else if(h)covered|=a[i];
  }
  if((covered&neg)!=neg)return 0;
 }
 return 1;
}
/* Coordinatewise order induced by the current live wires. For any
 * monotone continuation with one NOT, every increasing chain has <=1
 * output descent, even when the current wires are not original inputs.
 * If a 1->0 pair precedes a 1->0 pair, two NOTs are necessary.
 * This is a necessary condition only; row equality already excluded. */
static W successors(const W*a,int m,W p,W candidates){
 for(int i=0;i<m && candidates;i++)if(a[i]&p)candidates&=a[i];
 return candidates;
}
static int two_drops(const W*a,int m){
 W pos=goal,neg=full^goal,ends=0,starts=0;
 while(pos){
  W p=pos&-pos;pos^=p;
  W q=successors(a,m,p,neg);
  if(q){ends|=q;starts|=p;}
 }
 while(ends){
  W q=ends&-ends;ends^=q;
  if(successors(a,m,q,starts))return 1;
 }
 return 0;
}
/* All opposite-labelled rows not distinguished by the surviving
 * wires must be distinguished by the new wire. For h==0 the direction
 * must be positive to negative; for h>0 either direction is allowed.
 * Precompute survivors' unresolved pairs once for each drop choice. */
typedef struct {W p,q;} Pair;
static int unresolved(const W*a,int m,int i,int j,int h,Pair*pairs){
 int n=0;W pos=goal,neg=full^goal;
 while(pos){
  W p=pos&-pos;pos^=p;W q=neg;
  for(int l=0;l<m&&q;l++)if(l!=i&&l!=j){
   if(a[l]&p)q&=a[l];else if(h)q&=~a[l];
  }
  if(q)pairs[n++]=(Pair){p,q};
 }
 return n;
}
static int resolves(const Pair*p,int n,W z,int h){
 for(int i=0;i<n;i++){
  if(z&p[i].p){if(z&p[i].q)return 0;}
  else if(!h || (z&p[i].q)!=p[i].q)return 0;
 }
 return 1;
}
static int rec(W*a,int m,int k,int h,int past,int depth){
 m=norm(a,m);
 for(int i=0;i<m;i++)if(a[i]==goal)return 1;
 if(!m||m>k+1||(!k&&!h)||!separates(a,m,h,past))return 0;
 unsigned s=hash(a,m,k,h);
 for(unsigned i=0;i<16;i++){
  Entry*e=&memo[(s+i)&(SLOTS-1)];if(!e->used)break;
  if(e->m==m&&e->k==k&&e->h==h&&!memcmp(e->a,a,m*sizeof(W))){hits++;return 0;}
 }
 if(++nodes>cap){printf("limit %llu %llu\n",nodes,hits);fprintf(stderr,"rank=%llu pair=%llu\n",rank_prunes,pair_prunes);exit(0);}
 if(rank_on&&h==1&&two_drops(a,m)){rank_prunes++;goto dead;}
 if(h)for(int i=0;i<m;i++){
  W z=full^a[i];int present=0;
  for(int j=0;j<m;j++)if(a[j]==z)present=1;
  if(present)continue;
  for(int keep=0;keep<2;keep++){
   W b[MAX];int l=1;b[0]=z;
   for(int j=0;j<m;j++)if(j!=i||keep)b[l++]=a[j];
   if(l<=k+1&&rec(b,l,k,h-1,1,depth+1)){
    path[depth].a=a[i];path[depth].b=0;path[depth].z=z;path[depth].op='n';return 1;
   }
  }
 }
 if(k)for(int i=0;i<m;i++)for(int j=i+1;j<m;j++){
  W x=a[i],y=a[j],z[2]={x&y,x|y};
  for(int keep=0;keep<4;keep++){
   int count=m-1+!!(keep&1)+!!(keep&2);if(count>k)continue;
   Pair p[64];int q=pairs_on?unresolved(a,m,keep&1?-1:i,keep&2?-1:j,h,p):0;
   for(int op=0;op<2;op++){
    int present=!z[op]||z[op]==full;
    for(int l=0;l<m;l++)if(a[l]==z[op])present=1;
    if(present)continue;
    if(pairs_on&&!resolves(p,q,z[op],h)){pair_prunes++;continue;}
    W b[MAX];int l=1;b[0]=z[op];
    for(int a1=0;a1<m;a1++)if((a1!=i&&a1!=j)||(a1==i&&(keep&1))||(a1==j&&(keep&2)))b[l++]=a[a1];
    if(rec(b,l,k-1,h,past,depth+1)){
     path[depth].a=x;path[depth].b=y;path[depth].z=z[op];path[depth].op=op?'o':'a';return 1;
    }
   }
  }
 }
 dead: ;
 Entry*e=&memo[s];for(unsigned i=0;i<16;i++){Entry*v=&memo[(s+i)&(SLOTS-1)];if(!v->used){e=v;break;}}
 e->used=1;e->m=m;e->k=k;e->h=h;memcpy(e->a,a,m*sizeof(W));return 0;
}
int main(void){
 int k,h;unsigned long long t;
 const char*r=getenv("RANK_PRUNE");if(r)rank_on=atoi(r);
 const char*p=getenv("PAIR_PRUNE");if(p)pairs_on=atoi(p);
 if(scanf("%d %d %d %llu %llx",&n,&k,&h,&cap,&t)!=5||n<1||n>6||k<0||k>11||h<0||h>2||k+h>MAX||!cap)return 2;
 int rows=1<<n;full=rows==64?UINT64_MAX:((UINT64_C(1)<<rows)-1);goal=t;
 if(!goal||goal==full||(goal&~full))return 2;
 monotone=1;
 for(int x=0;x<rows;x++)if(goal>>x&1)
  for(int i=0;i<n;i++)if(!(goal>>(x|1<<i)&1))monotone=0;
 for(int x=0;x<rows;x++){
  int v=(goal>>x)&1,min=1;
  for(int i=0;i<n;i++){
   if(v&&(x>>i&1)&&(goal>>(x^(1<<i))&1))min=0;
   if(!v&&!(x>>i&1)&&!(goal>>(x|1<<i)&1))min=0;
  }
  if(min){if(v)ones[np++]=UINT64_C(1)<<x;else zeros|=UINT64_C(1)<<x;}
 }
 memo=calloc(SLOTS,sizeof(Entry));if(!memo)return 3;
 for(int i=0;i<n;i++)for(int x=0;x<rows;x++)if(x>>i&1)in[i]|=UINT64_C(1)<<x;
 for(int m=1;m<(1<<n);m++){
  W a[MAX];int l=0;for(int i=0;i<n;i++)if(m>>i&1)a[l++]=in[i];
  if(l<=k+1&&rec(a,l,k,h,0,0)){
   printf("found %llu %llu\n",nodes,hits);fprintf(stderr,"rank=%llu pair=%llu\n",rank_prunes,pair_prunes);
   for(int j=0;j<k+h&&path[j].op;j++){printf("%c %llx %llx %llx\n",path[j].op,(unsigned long long)path[j].a,(unsigned long long)path[j].b,(unsigned long long)path[j].z);if(path[j].z==goal)break;}
   return 0;
  }
 }
 printf("none %llu %llu\n",nodes,hits);fprintf(stderr,"rank=%llu pair=%llu\n",rank_prunes,pair_prunes);free(memo);return 0;
}
