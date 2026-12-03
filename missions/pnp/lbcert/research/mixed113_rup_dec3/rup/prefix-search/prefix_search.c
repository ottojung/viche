#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef uint64_t U;
enum { N=20, B=45, CAP=100, MAXOPT=10000 };
static const U mask=(1ULL<<N)-1;
#include "prefixes.h"
static U base[B], opts[4][MAXOPT]; static int nn[4];
static U rng=192039;
static U rnd(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static int cnt(U a){return __builtin_popcountll(a);}
static U neg(U a){return ((a&mask)<<N)|(a>>N);}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static void shuffle(U *a,int n){for(int i=n-1;i>0;i--){int j=rnd()%(i+1);U t=a[i];a[i]=a[j];a[j]=t;}}
static int rup(const U*d,int n,U c){
 U known=neg(c);
 while(1){U before=known;
  for(int i=0;i<n;i++){U a=d[i];if(a&known)continue;U u=a&~neg(known);if(!u)return 1;if(!(u&(u-1)))known|=u;}
  if(known==before)return 0;
 }
}
static int redundant(const U*d,int n,U c){for(int i=0;i<n;i++)if((c&d[i])==d[i])return 1;return 0;}
static U minimize(const U*d,int n,U c){U a[40];int k=0;for(U q=c;q;q&=q-1)a[k++]=q&-q;shuffle(a,k);for(int i=0;i<k;i++)if(rup(d,n,c^a[i]))c^=a[i];return c;}
static int replay(const U*g,int n){U d[CAP];memcpy(d,base,sizeof base);for(int i=0;i<n;i++){if(!rup(d,B+i,g[i]))return 0;d[B+i]=g[i];}return n&&g[n-1]==0;}
static int prune(U*g,int n){int change=1;while(change){change=0;U ids[CAP];for(int i=0;i<n-1;i++)ids[i]=i;shuffle(ids,n-1);
 for(int i=0;i<n-1;i++){int k=ids[i];U h[CAP];memcpy(h,g,k*sizeof(U));memcpy(h+k,g+k+1,(n-k-1)*sizeof(U));if(replay(h,n-1)){memcpy(g,h,(--n)*sizeof(U));change=1;break;}}}return n;}
static void save(const U*g,int n,int trial){FILE*f=fopen("best.tmp.json","w");if(!f)exit(3);
 fprintf(f,"{\"trial\":%d,\"pigeons\":5,\"holes\":4,\"clauses\":[",trial);
 for(int i=0;i<n;i++){fprintf(f,"%s[",i?",":"");int first=1;for(int j=0;j<2*N;j++)if(g[i]>>j&1){fprintf(f,"%s%d",first?"":",",j<N?j+1:-(j-N+1));first=0;}fprintf(f,"]");}
 fprintf(f,"]}\n");fclose(f);rename("best.tmp.json","best.json");}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 int seconds=atoi(argv[1]);rng=strtoull(argv[2],0,10);int n=0;
 for(int i=0;i<5;i++)base[n++]=15ULL<<(4*i);
 for(int i=0;i<5;i++)for(int j=i+1;j<5;j++)for(int h=0;h<4;h++)base[n++]=(1ULL<<(N+4*i+h))|(1ULL<<(N+4*j+h));
 if(n!=B)return 3;
 for(int a=0;a<40;a++){opts[1][nn[1]++]=1ULL<<a;for(int b=a+1;b<40;b++)if(a%N!=b%N){U c=(1ULL<<a)|(1ULL<<b);if(!redundant(base,B,c))opts[2][nn[2]++]=c;for(int e=b+1;e<40;e++)if(a%N!=e%N&&b%N!=e%N){U q=c|(1ULL<<e);if(!redundant(base,B,q))opts[3][nn[3]++]=q;}}}
 // Control: independently replay the known 20-line public witness.
 int seed[][3]={{7,-1,-16},{-11,-16,0},{-16,-18,0},{-16,-17,0},{-16,0,0},{-9,-18,0},{-3,-6,0},{-1,-7,0},{-3,-5,0},{4,-5,0},{4,-6,0},{-20,0,0},{-9,0,0},{-12,0,0},{-19,0,0},{-10,0,0},{-13,0,0},{0,0,0}};
 U bestg[CAP]={0};int best=18,trial=0;
 for(int i=0;i<best;i++)for(int j=0;j<3;j++){int x=seed[i][j];if(x)bestg[i]|=1ULL<<(x>0?x-1:N-x-1);}
 if(!replay(bestg,best))return 4;
 save(bestg,best,0);
 double end=now()+seconds;
 while(now()<end){trial++;U d[CAP],g[CAP];memcpy(d,base,sizeof base);int k=0;
  int mode=rnd()%5; U suffix[CAP];int ns=0;
  if(mode==4){
   const U *row=pref[rnd()%(sizeof(pref)/sizeof(pref[0]))];k=2;g[0]=d[B]=row[0];g[1]=d[B+1]=row[1];
   if(!rup(base,B,g[0])||!rup(d,B+1,g[1]))return 7;
  }else if(mode!=0){
   // Apply a random independent pigeon/hole permutation to the seed,
   // remove a random block and keep its suffix as a replay candidate.
   U pp[5]={0,1,2,3,4},hh[4]={0,1,2,3};shuffle(pp,5);shuffle(hh,4);
   for(int i=0;i<best;i++){U q=0;for(int j=0;j<40;j++)if(bestg[i]>>j&1){int a=j%20;int b=4*pp[a/4]+hh[a%4];q|=1ULL<<(b+20*(j/20));}suffix[ns++]=q;}
   if(!replay(suffix,ns))return 6;
   k=rnd()%best;memcpy(g,suffix,k*sizeof(U));memcpy(d+B,g,k*sizeof(U));
   int skip=1+rnd()%4;int from=k+skip;if(from>ns)from=ns;
   memmove(suffix,suffix+from,(ns-from)*sizeof(U));ns-=from;
  }
  for(;k<best+3&&k<24&&now()<end;k++){
   if(rup(d,B+k,0)){g[k]=0;int z=prune(g,k+1);if(z<best){if(!replay(g,z))return 5;best=z;memcpy(bestg,g,z*sizeof(U));save(g,z,trial);printf("best %d trial %d\n",best,trial);fflush(stdout);}break;}
   U cand[256];int nc=0;
   for(int w=1;w<=3;w++){shuffle(opts[w],nn[w]);for(int j=0;j<nn[w];j++){U c=opts[w][j];if(redundant(d,B+k,c)||!rup(d,B+k,c))continue;c=minimize(d,B+k,c);if(redundant(d,B+k,c))continue;int seen=0;for(int i=0;i<nc;i++)seen|=cand[i]==c;if(!seen)cand[nc++]=c;if(nc==32)break;}if(nc)break;}
   // Allow the surviving seed suffix to compete with new clauses.
   for(int j=0;j<ns;j++){U c=suffix[j];if(c&&!redundant(d,B+k,c)&&rup(d,B+k,c)&&nc<200)cand[nc++]=minimize(d,B+k,c);}
   if(rnd()%4==0||!nc){
    for(int z=0;z<24&&nc<200;z++){
     U c=0;for(int j=0;j<8;j++){int v=rnd()%20;U bit=1ULL<<(v+20*(rnd()%2));if(c&neg(bit))continue;c|=bit;if(rup(d,B+k,c)){c=minimize(d,B+k,c);if(!redundant(d,B+k,c))cand[nc++]=c;break;}}
    }
   }
   if(!nc)break;
   U pick=cand[0];int top=-100000;shuffle(cand,nc);
   for(int i=0;i<nc&&i<16;i++){U c=cand[i];d[B+k]=c;int s=-8*cnt(c)-2*cnt(c&mask)+(int)(rnd()%21); for(int j=0;j<ns;j++)if(suffix[j]&&!redundant(d,B+k+1,suffix[j])&&rup(d,B+k+1,suffix[j]))s+=8;
    for(int j=0;j<nn[1];j++){U q=opts[1][j];if(!redundant(d,B+k+1,q)&&rup(d,B+k+1,q))s+=30;}
    if(cnt(c)>=2){int h=0;for(int j=0;j<nn[2];j++){U q=opts[2][j];if((q&(c|neg(c)))&&!redundant(d,B+k+1,q)&&rup(d,B+k+1,q))h++;}s+=3*(h<20?h:20);}
    if(s>top){top=s;pick=c;}
   }g[k]=d[B+k]=pick;
  }
  if(trial%100==0){printf("progress %d best %d\n",trial,best);fflush(stdout);}
 }
 printf("FINAL %d best %d\n",trial,best);return 0;
}
