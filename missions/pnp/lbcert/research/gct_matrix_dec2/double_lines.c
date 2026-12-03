#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define P 1000000007u
#define H (1u<<20)
typedef struct {int a,b,c;uint32_t j[8];} Arm;
typedef struct {uint32_t d[8];int idx,epoch;} Entry;
static uint32_t mul(uint32_t a,uint32_t b){return (uint64_t)a*b%P;}
static uint32_t inv(uint32_t x){uint32_t r=1;for(uint32_t k=P-2;k;k>>=1,x=mul(x,x))if(k&1)r=mul(r,x);return r;}
int main(void){
 int n;if(scanf("%d",&n)!=1||n<1||(unsigned)n>H/4)return 2;
 Arm*a=calloc(n,sizeof* a);Entry*m=calloc(H,sizeof*m);if(!a||!m)return 3;
 for(int i=0;i<n;i++){if(scanf("%d%d%d",&a[i].a,&a[i].b,&a[i].c)!=3)return 2;for(int j=0;j<8;j++)if(scanf("%u",&a[i].j[j])!=1)return 2;}
 unsigned long long comparisons=0, matches=0;int anchors=0;
 for(int i=0;i<n&&a[i].a==0;i++){
  anchors++;
  for(int j=i+1;j<n;j++){
   comparisons++;uint32_t d[8];int k=0;
   for(int t=0;t<8;t++)d[t]=(a[j].j[t]+P-a[i].j[t])%P;
   while(k<8&&!d[k])k++;
   if(k==8){printf("match %d %d %d\n",i,j,j);matches++;continue;}
   uint32_t q=inv(d[k]);uint32_t h=2166136261u;
   for(int t=k;t<8;t++)d[t]=mul(d[t],q);
   for(int t=0;t<8;t++)h=(h^d[t])*16777619u;
   h&=H-1;
   while(m[h].epoch==i+1 && memcmp(m[h].d,d,sizeof d))h=(h+1)&(H-1);
   if(m[h].epoch==i+1){printf("match %d %d %d\n",i,m[h].idx,j);matches++;}
   else {m[h].epoch=i+1;m[h].idx=j;memcpy(m[h].d,d,sizeof d);}
  }
 }
 printf("anchors=%d comparisons=%llu matches=%llu\n",anchors,comparisons,matches);
 return 0;
}
