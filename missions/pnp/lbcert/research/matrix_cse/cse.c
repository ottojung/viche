/* Heuristic CSE over a fixed rectangle cover. Output gates require independent audit. */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include <time.h>
#define M 320
#define C 64
typedef struct {uint32_t x,y;} Rect;
typedef struct {int a,b;} Pair;
typedef struct {int o,a,b;} Gate;
static Rect r[C];
static Pair orig[C],cur[C],tmp[C];
static Gate g[M];
static int nr,np,ng;
static int sets[C][64],len[C];
static unsigned short cnt[M*M];
static int keys[M*M];
static uint64_t state=7174363873ULL;
static uint32_t rnd(void){state^=state<<13;state^=state>>7;state^=state<<17;return (uint32_t)state;}
static int pick(int n){return rnd()%(unsigned)n;}
static double unit(void){return rnd()/4294967296.0;}
static int compatible(int a,int b){return a<0||b<0||!(r[a].x&r[b].x||r[a].y&r[b].y);}
static void clause(int i,uint32_t x,uint32_t y){
 len[i]=0;
 for(int j=0;j<32;j++){if(x>>j&1u)sets[i][len[i]++]=j;}
 for(int j=0;j<32;j++){if(y>>j&1u)sets[i][len[i]++]=j+32;}
}
static int gate(int o,int a,int b){if(ng>=M-64)exit(2);g[ng]=(Gate){o,a,b};return 64+ng++;}
static void merge(int a,int b){
 int w=gate(1,a,b);
 for(int i=0;i<2*np;i++){
  int x=-1,y=-1;
  for(int j=0;j<len[i];j++){if(sets[i][j]==a)x=j;if(sets[i][j]==b)y=j;}
  if(x<0||y<0)continue;
  if(x>y){int t=x;x=y;y=t;}
  sets[i][x]=w;sets[i][y]=sets[i][--len[i]];
 }
}
static int build(Pair *p,double noise){
 ng=0;
 for(int i=0;i<np;i++){
  Rect a=r[p[i].a],b=p[i].b>=0?r[p[i].b]:(Rect){0,0};
  clause(2*i,a.x,b.y);clause(2*i+1,b.x,a.y);
 }
 for(;;){
  int nkeys=0;
  for(int i=0;i<2*np;i++)for(int j=0;j<len[i];j++)for(int k=j+1;k<len[i];k++){
   int a=sets[i][j],b=sets[i][k];if(a>b){int t=a;a=b;b=t;}
   int q=a*M+b;if(!cnt[q]++)keys[nkeys++]=q;
  }
  int best=-1;double score=0;
  for(int i=0;i<nkeys;i++){
   int q=keys[i];
   if(cnt[q]>1){double v=cnt[q]+noise*unit();if(v>score){score=v;best=q;}}
   cnt[q]=0;
  }
  if(best<0)break;
  merge(best/M,best%M);
 }
 for(int i=0;i<2*np;i++)while(len[i]>1)merge(sets[i][0],sets[i][1]);
 int z=-1;
 for(int i=0;i<np;i++){int w=gate(0,sets[2*i][0],sets[2*i+1][0]);z=z<0?w:gate(1,z,w);}
 return ng;
}
static void mutate(void){
 memcpy(tmp,cur,sizeof cur);int i=pick(np),j=pick(np);if(i==j)return;
 int a=tmp[i].a,b=tmp[i].b,c=tmp[j].a,d=tmp[j].b;
 if(b<0&&d<0)return;
 if(b<0){int t=a;a=c;c=t;t=b;b=d;d=t;}
 if(d>=0&&pick(2)){int t=c;c=d;d=t;}
 if(compatible(a,c)&&compatible(b,d)){tmp[i]=(Pair){a,c};tmp[j]=(Pair){b,d};}
}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9;}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 double seconds=atof(argv[1]);state=strtoull(argv[2],0,10);if(!state||seconds<=0||seconds>600)return 2;
 if(scanf("%d%d",&nr,&np)!=2||nr<1||nr>C||np<1||np>C/2)return 2;
 for(int i=0;i<nr;i++)if(scanf("%u%u",&r[i].x,&r[i].y)!=2||!r[i].x||!r[i].y)return 2;
 for(int i=0;i<np;i++)if(scanf("%d%d",&orig[i].a,&orig[i].b)!=2||orig[i].a<0||orig[i].a>=nr||orig[i].b< -1||orig[i].b>=nr||!compatible(orig[i].a,orig[i].b))return 2;
 int best=180,cost=180;double end=now()+seconds;long steps=0;
 while(now()<end){
  if(steps%300==0){memcpy(cur,orig,sizeof cur);cost=180;}
  mutate();int v=build(tmp,(pick(5)+1)*.55);steps++;
  if(v<best){best=v;fprintf(stderr,"best %d step %ld\n",best,steps);printf("%d",v);for(int i=0;i<v;i++)printf(" %d %d %d",g[i].o,g[i].a,g[i].b);puts("");fflush(stdout);if(best<=170)break;}
  if(v<=cost||unit()<exp((cost-v)/(1.2+3.8*(300-steps%300)/300.0))){memcpy(cur,tmp,sizeof cur);cost=v;}
 }
 fprintf(stderr,"finished best %d steps %ld\n",best,steps);return 0;
}
