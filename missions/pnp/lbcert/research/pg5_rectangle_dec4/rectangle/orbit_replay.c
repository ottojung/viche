/* Independent C replay of the finite geometry census. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
typedef uint32_t U;
#define N 31
#define MASK ((1u<<N)-1)
#define CAP (1u<<22)
static U keys[CAP],q[1000000],line[N],gen[3][N],triangle;
static unsigned char owner[CAP];
static unsigned ns, cnt[32][32], anchors[14];
static unsigned slot(U x){
 unsigned h=(x*2654435761u)>>(32-22);
 while(keys[h]&&keys[h]!=x)h=(h+1)&(CAP-1);
 return h;
}
static U perp(U a){
 U b=MASK;
 while(a){unsigned i=__builtin_ctz(a);a&=a-1;b&=~line[i];}
 return b;
}
static U move(U a,unsigned g){
 U b=0;for(unsigned i=0;i<N;i++)if(a&(1u<<i))b|=1u<<gen[g][i];
 return b;
}
static void combinations(unsigned from,unsigned left,U a){
 if(!left){
  U b=perp(a);
  unsigned x=__builtin_popcount(a),y=__builtin_popcount(b);
  if(x>y||perp(b)!=a)return;
  cnt[x][y]++;
  if(x*y>=46){
   unsigned h=slot(a);
   assert(keys[h]==a&&owner[h]);
   anchors[owner[h]]++;ns++;
  }
  return;
 }
 for(unsigned i=from;i<N;i++)if(!(triangle&(1u<<i)))combinations(i+1,left-1,a|(1u<<i));
}
int main(void){
 unsigned r;
 for(unsigned i=0;i<N;i++)assert(scanf("%u",&line[i])==1);
 for(unsigned g=0;g<3;g++)for(unsigned i=0;i<N;i++)assert(scanf("%u",&gen[g][i])==1);
 assert(scanf("%u%u",&triangle,&r)==2&&r==13);
 unsigned total=0,expected[14]={0};
 for(unsigned j=1;j<=r;j++){
  U a,b;unsigned size;assert(scanf("%u%u%u%u",&a,&b,&size,&expected[j])==4);
  assert(perp(a)==b&&perp(b)==a);
  unsigned h=slot(a);assert(!keys[h]);keys[h]=a;owner[h]=j;q[0]=a;
  unsigned end=1;
  for(unsigned i=0;i<end;i++)for(unsigned g=0;g<3;g++){
   U x=move(q[i],g);h=slot(x);
   if(!keys[h]){assert(end<1000000);keys[h]=x;owner[h]=j;q[end++]=x;}
   else assert(owner[h]==j);
  }
  assert(end==size);total+=end;
 }
 for(unsigned i=0;i<=5;i++)combinations(0,i,triangle);
 assert(ns==4137);
 for(unsigned i=1;i<=r;i++)assert(anchors[i]==expected[i]);
 printf("independent C replay: %u disjoint orbits, %u masks, %u anchors\n",r,total,ns);
 unsigned closed=0;for(unsigned i=0;i<32;i++)for(unsigned j=0;j<32;j++)closed+=cnt[i][j];
 assert(closed==4715);printf("closed triangle-anchored masks %u\n",closed);
 return 0;
}
