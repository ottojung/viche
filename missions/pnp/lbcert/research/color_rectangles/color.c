/* Biclique cover as conflict graph coloring. PartialCol + TabuCol.
 * Pure constructive research; no proof of impossibility from a failed run. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define INT_MAX 2147483647
#define N 1024
#define K 64
static int nr,nc,k,n,nseed,rr[N],cc[N],deg[N],adj[N][N];
static uint32_t rows[32],sr[K],sc[K];
static short cnt[N][K],col[N],best[N];
static unsigned long tabu[N][K];
static uint64_t rng=20261201;
static unsigned rnd(unsigned m){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return (unsigned)(rng%m);}
static double now(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec+s.tv_nsec*1e-9;}
static int score;
static void set(int v,int c){
 int old=col[v];if(old==c)return;
 if(old>=0){score-=cnt[v][old];for(int i=0;i<deg[v];i++)cnt[adj[v][i]][old]--;}
 col[v]=c;
 if(c>=0){score+=cnt[v][c];for(int i=0;i<deg[v];i++)cnt[adj[v][i]][c]++;}
}
static void clear(void){memset(cnt,0,sizeof cnt);memset(tabu,0,sizeof tabu);for(int v=0;v<n;v++)col[v]=-1;score=0;}
static int seed(int drop,int mode){
 clear();int order[K],keep=0;
 for(int j=0;j<nseed;j++)order[j]=j;
 for(int j=nseed-1;j>0;j--){int l=rnd(j+1),t=order[l];order[l]=order[j];order[j]=t;}
 if(drop>=0){int z=0;for(int j=0;j<nseed;j++)if(j!=drop)order[z++]=j;keep=z;}else keep=nseed;
 if(keep>k)keep=k;
 int vs[N];for(int v=0;v<n;v++)vs[v]=v;
 for(int v=n-1;v>0;v--){int z=rnd(v+1),t=vs[v];vs[v]=vs[z];vs[z]=t;}
 for(int a=0;a<n;a++){
  int v=vs[a],chosen=-1,num=0;
  for(int c=0;c<keep;c++)if((sr[order[c]]>>rr[v]&1)&&(sc[order[c]]>>cc[v]&1)){if(rnd(++num)==0)chosen=c;}
  if(chosen<0&&mode){
   int bc=INT_MAX;num=0;
   for(int c=0;c<k;c++){int z=cnt[v][c];if(z<bc){bc=z;num=0;}if(z==bc&&rnd(++num)==0)chosen=c;}
  }
  if(chosen>=0)set(v,chosen);
 }
 int miss=0;for(int v=0;v<n;v++)if(col[v]<0)miss++;return miss;
}
static void greedy(int partial){
 int vs[N];for(int v=0;v<n;v++)vs[v]=v;
 for(int v=n-1;v>0;v--){int z=rnd(v+1),t=vs[v];vs[v]=vs[z];vs[z]=t;}
 for(int a=0;a<n;a++){int v=vs[a];if(col[v]>=0)continue;
  int bc=INT_MAX,c0=-1,num=0;
  for(int c=0;c<k;c++){int z=cnt[v][c];if(z<bc){bc=z;num=0;}if(z==bc&&rnd(++num)==0)c0=c;}
  if(bc==0||!partial)set(v,c0);
 }
}
static void boxes(uint32_t *a,uint32_t *b,int close);
static void report(int val,unsigned long it,const char *kind){
 fprintf(stderr,"%s iteration=%lu best=%d\n",kind,it,val);fflush(stderr);
 memcpy(best,col,n*sizeof(short));
 uint32_t a[K]={0},b[K]={0};boxes(a,b,score==0);
 fprintf(stderr,"boxes");
 for(int c=0;c<k;c++)fprintf(stderr," %u,%u",a[c],b[c]);
 fprintf(stderr,"\n");fflush(stderr);
}
static void boxes(uint32_t *a,uint32_t *b,int close){
 for(int v=0;v<n;v++)if(col[v]>=0){a[col[v]]|=1u<<rr[v];b[col[v]]|=1u<<cc[v];}
 if(!close)return;
 uint32_t full=nc==32?~0u:(1u<<nc)-1;
 for(int c=0;c<k;c++){
  b[c]=full;for(int i=0;i<nr;i++)if(a[c]>>i&1)b[c]&=~rows[i];
  a[c]=0;for(int i=0;i<nr;i++)if(!(rows[i]&b[c]))a[c]|=1u<<i;
 }
}
static int output(void){
 uint32_t a[K]={0},b[K]={0};boxes(a,b,score==0);
 for(int c=0;c<k;c++)for(int i=0;i<nr;i++)if(a[c]>>i&1)if(rows[i]&b[c])return 0;
 int miss=0;for(int v=0;v<n;v++){int hit=0;for(int c=0;c<k;c++)if((a[c]>>rr[v]&1)&&(b[c]>>cc[v]&1))hit=1;miss+=!hit;}
 if(miss)return 0;
 for(int c=0;c<k;c++){if(a[c]&&b[c])printf("%u %u\n",a[c],b[c]);}
 fflush(stdout);return 1;
}
static int partial(double end){
 unsigned long it=0;int global=n,age=0;
 while(now()<end){
  if(nseed&&rnd(3))seed(rnd(nseed),0);else clear();
  greedy(1);
  int miss=0;for(int v=0;v<n;v++)miss+=col[v]<0;
  int local=miss;age=0;
  memset(tabu,0,sizeof tabu);
  for(int q=0;q<400000&&now()<end;q++,it++){
   if(miss<global){global=miss;report(global,it,"partial");if(output())return 1;}
   if(miss<local){local=miss;age=0;}else age++;
   if(age>60000)break;
   int bestv=-1,bestc=-1,bestd=INT_MAX,ties=0;
   for(int v=0;v<n;v++)if(col[v]<0)for(int c=0;c<k;c++){
    int d=cnt[v][c]-1;
    if(tabu[v][c]>it&&miss+d>=global)continue;
    if(d<bestd){bestd=d;ties=0;}if(d==bestd&&rnd(++ties)==0){bestv=v;bestc=c;}
   }
   if(bestv<0){memset(tabu,0,sizeof tabu);continue;}
   int v=bestv,c=bestc,ten=3+rnd(12)+(miss*6)/10;
   for(int j=0;j<deg[v];j++){int u=adj[v][j];if(col[u]==c){set(u,-1);tabu[u][c]=it+ten;miss++;}}
   set(v,c);miss--;
   if(score!=0){fprintf(stderr,"internal invariant failed\n");exit(4);}
   if(q%4096==0&&output())return 1;
   if(age&&age%10000==0){/* ejection perturbation */
    for(int j=0;j<3;j++){int u=rnd(n);if(col[u]>=0){set(u,-1);miss++;}}
   }
  }
 }
 fprintf(stderr,"partial best %d\n",global);return 0;
}
static int tabu_col(double end){
 unsigned long it=0;int global=INT_MAX;
 while(now()<end){
  if(nseed&&rnd(3))seed(rnd(nseed),1);else clear();
  greedy(0);
  int local=score,age=0;
  memset(tabu,0,sizeof tabu);
  for(int q=0;q<300000&&now()<end;q++,it++){
   if(score<global){global=score;report(global,it,"tabu");if(!score)return output();}
   if(score<local){local=score;age=0;}else age++;
   if(age>50000)break;
   int bestv=-1,bestc=-1,bestd=INT_MAX,ties=0,bad=0;
   for(int v=0;v<n;v++)if(cnt[v][col[v]]){
    bad++;int old=col[v];
    for(int c=0;c<k;c++)if(c!=old){
     int d=cnt[v][c]-cnt[v][old];
     if(tabu[v][c]>it&&score+d>=global)continue;
     if(d<bestd){bestd=d;ties=0;}if(d==bestd&&rnd(++ties)==0){bestv=v;bestc=c;}
    }
   }
   if(bestv<0){memset(tabu,0,sizeof tabu);continue;}
   int old=col[bestv];set(bestv,bestc);tabu[bestv][old]=it+3+rnd(10)+bad/5;
   if(age&&age%12000==0)for(int j=0;j<3;j++)set(rnd(n),rnd(k));
  }
 }
 fprintf(stderr,"tabu best %d\n",global);return 0;
}
int main(int argc,char**argv){
 if(argc!=4||scanf("%d%d%d%d",&nr,&nc,&k,&nseed)!=4||nr<1||nr>32||nc<1||nc>32||k<1||k>=K||nseed<0||nseed>=K)return 2;
 double secs=atof(argv[1]);rng=strtoull(argv[2],0,10);int mode=atoi(argv[3]);if(!rng||secs<=0)return 2;
 for(int i=0;i<nr;i++)if(scanf("%u",&rows[i])!=1)return 2;
 for(int i=0;i<nseed;i++)if(scanf("%u%u",&sr[i],&sc[i])!=2)return 2;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++)if(!(rows[i]>>j&1)){rr[n]=i;cc[n++]=j;}
 for(int v=0;v<n;v++)for(int u=v+1;u<n;u++)if((rows[rr[v]]>>cc[u]&1)||(rows[rr[u]]>>cc[v]&1)){adj[v][deg[v]++]=u;adj[u][deg[u]++]=v;}
 fprintf(stderr,"vertices=%d k=%d seed=%d mode=%d\n",n,k,nseed,mode);
 return (mode?tabu_col(now()+secs):partial(now()+secs))?0:3;
}
