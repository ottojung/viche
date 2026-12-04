#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define N 100000
typedef struct {uint64_t lo,hi;int s;} M;
static M m[N];static int n;
static double now(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec+s.tv_nsec*1e-9;}
static int pop(uint64_t a,uint64_t b){return __builtin_popcountll(a)+__builtin_popcountll(b);}
int main(int argc,char **argv){
 unsigned long long lo,hi; if(argc!=2||scanf("%d",&n)!=1||n<1||n>N||scanf("%llu%llu",&lo,&hi)!=2)return 2;
 uint64_t tl=lo,th=hi;int size=pop(tl,th);
 for(int i=0;i<n;i++){if(scanf("%llu%llu",&lo,&hi)!=2)return 2;m[i]=(M){lo,hi,pop(lo,hi)};if(i&&m[i].s>m[i-1].s)return 2;if((lo&~tl)||(hi&~th))return 2;}
 double end=now()+atof(argv[1]);unsigned long long pairs=0,viable=0,checks=0;
 for(int a=0;a<n&&3*m[a].s>=size;a++){
  if(now()>end){printf("timeout %d %llu %llu %llu\n",a,pairs,viable,checks);return 3;}
  for(int b=a;b<n&&m[a].s+2*m[b].s>=size;b++){
   pairs++;uint64_t r=tl&~(m[a].lo|m[b].lo),s=th&~(m[a].hi|m[b].hi);int need=pop(r,s);
   if(need>m[b].s)continue;
   viable++;
   for(int c=b;c<n&&m[c].s>=need;c++){
    checks++;
    if(!(r&~m[c].lo)&&!(s&~m[c].hi)){printf("found %d %d %d %llu %llu %llu\n",a,b,c,pairs,viable,checks);return 0;}
   }
  }
  if(a%1000==0){fprintf(stderr,"a %d pairs %llu viable %llu checks %llu\n",a,pairs,viable,checks);fflush(stderr);}
 }
 printf("none %llu %llu %llu\n",pairs,viable,checks);return 0;
}
