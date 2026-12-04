#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define W 7
#define K 64
#define MAXN 50000
typedef struct {uint64_t w[W];} Mask;
static Mask m[MAXN],target;
static int n,k,seed[K],cur[K],best[K];
static uint64_t rng=47;
static unsigned rnd(unsigned q){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng%q;}
static double now(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec+s.tv_nsec*1e-9;}
static Mask missing(int *a){Mask x=target;for(int i=0;i<k;i++)if(a[i]>=0)for(int j=0;j<W;j++)x.w[j]&=~m[a[i]].w[j];return x;}
static int pop(Mask a){int z=0;for(int j=0;j<W;j++)z+=__builtin_popcountll(a.w[j]);return z;}
static int gain(Mask a,int v){int z=0;for(int j=0;j<W;j++)z+=__builtin_popcountll(a.w[j]&m[v].w[j]);return z;}
static int choose(Mask u,int slack){int bg=-1,b=-1,t=0;for(int v=0;v<n;v++){int g=gain(u,v);if(g>bg){bg=g;b=v;t=1;}else if(g==bg&&rnd(++t)==0)b=v;}if(slack&&rnd(4)==0){for(int j=0;j<256;j++){int v=rnd(n);if(gain(u,v)>=bg-slack)return v;}}return b;}
static void report(int score,unsigned long it){fprintf(stderr,"best %d iteration %lu\n",score,it);for(int i=0;i<k;i++)fprintf(stderr,"%d ",best[i]);fprintf(stderr,"\n");fflush(stderr);}
int main(int argc,char **argv){
 if(argc!=3||scanf("%d%d",&n,&k)!=2||n<1||n>MAXN||k<1||k>K)return 2;
 double end=now()+atof(argv[1]);rng=strtoull(argv[2],0,10);if(!rng)return 2;
 for(int j=0;j<W;j++){unsigned long long x;if(scanf("%llu",&x)!=1)return 2;target.w[j]=x;}
 for(int i=0;i<n;i++)for(int j=0;j<W;j++){unsigned long long x;if(scanf("%llu",&x)!=1)return 2;m[i].w[j]=x;}
 for(int i=0;i<k;i++)if(scanf("%d",&seed[i])!=1||seed[i]<0||seed[i]>=n)return 2;
 for(int i=0;i<k;i++)cur[i]=best[i]=seed[i];
 int bs=pop(missing(cur)),cs=bs;unsigned long it=0,age=0;report(bs,it);
 while(now()<end&&bs){
  int next[K];for(int i=0;i<k;i++)next[i]=cur[i];
  int drop=1+rnd(5);if(drop>k)drop=k;
  for(int j=0;j<drop;j++){int i=rnd(k);while(next[i]<0)i=rnd(k);next[i]=-1;}
  for(int j=0;j<k;j++)if(next[j]<0)next[j]=choose(missing(next),1+(age>500));
  int score=pop(missing(next));
  if(score<=cs||((score-cs)<=2&&rnd(30)==0)){for(int i=0;i<k;i++)cur[i]=next[i];cs=score;}
  if(score<bs){bs=score;for(int i=0;i<k;i++)best[i]=next[i];report(bs,it);age=0;}else age++;
  if(age%1000==0){for(int i=0;i<k;i++)cur[i]=best[i];cs=bs;}
  it++;
 }
 for(int i=0;i<k;i++)printf("%d\n",best[i]);
 fprintf(stderr,"final %d iterations %lu\n",bs,it);return bs?3:0;
}
