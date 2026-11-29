/* Offline graph witness mutation; all results require a full independent audit. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <inttypes.h>
#define N 8
#define E 28
#define MAXG 24
#define MAXT 128
#define MAXSEED 5000
#define NP 40320
typedef uint64_t U;
typedef struct {int op,a,b;} Gate;
typedef struct {uint32_t mask;uint16_t id,perm;} Entry;
typedef struct {int m;Gate g[MAXG];} Seed;
static int ei[N][N],ea[E],eb[E],pm[NP][E],np;
static uint32_t tmask[MAXT];
static int best[MAXT],nt,ns;
static Seed seeds[MAXSEED];
static Entry *tab;
static size_t cap,fill;
static U roots[N],fullroots[N][4];
static double end;
static U examined;
static int hits;
static double now(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec+s.tv_nsec*1e-9;}
static uint32_t mix(uint32_t x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;return x^(x>>16);}
static Entry *lookup(uint32_t m){size_t i=mix(m)&(cap-1);while(tab[i].mask&&tab[i].mask!=m)i=(i+1)&(cap-1);return tab+i;}
static void perms(int *p,int used,int k){
 if(k==N){for(int i=0;i<E;i++)pm[np][i]=ei[p[ea[i]]][p[eb[i]]];np++;return;}
 for(int i=0;i<N;i++)if(!(used>>i&1)){p[k]=i;perms(p,used|(1<<i),k+1);}
}
static uint32_t permute(uint32_t a,int j){
 uint32_t b=0;while(a){int i=__builtin_ctz(a);a&=a-1;b|=1U<<pm[j][i];}return b;
}
static int audit(const Gate *g,int m,uint32_t mask){
 U w[N+MAXG][4];memcpy(w,fullroots,sizeof fullroots);
 for(int j=0;j<m;j++)for(int k=0;k<4;k++)w[N+j][k]=g[j].op?(w[g[j].a][k]|w[g[j].b][k]):(w[g[j].a][k]&w[g[j].b][k]);
 for(int k=0;k<4;k++){U t=0;uint32_t x=mask;while(x){int i=__builtin_ctz(x);x&=x-1;t|=fullroots[ea[i]][k]&fullroots[eb[i]][k];}if(t!=w[N+m-1][k])return 0;}
 return 1;
}
static void check(int seed,Gate *g,int m){
 examined++;
 U w[N+MAXG];memcpy(w,roots,sizeof roots);
 for(int j=0;j<m;j++)w[N+j]=g[j].op?(w[g[j].a]|w[g[j].b]):(w[g[j].a]&w[g[j].b]);
 U q=w[N+m-1];if(!q||q>>E)return;
 Entry *x=lookup((uint32_t)q);if(x->mask!=q)return;
 U live=UINT64_C(1)<<(N+m-1);
 for(int j=m-1;j>=0;j--)if(live>>(N+j)&1){live|=UINT64_C(1)<<g[j].a;live|=UINT64_C(1)<<g[j].b;}
 int cost=__builtin_popcountll(live>>N);
 if(cost>=best[x->id]||!audit(g,m,(uint32_t)q))return;
 best[x->id]=cost;hits++;
 printf("%d %u %u %d %d",seed,x->id,x->perm,m,cost);
 for(int j=0;j<m;j++)printf(" %d %d %d",g[j].op,g[j].a,g[j].b);
 puts("");fflush(stdout);
}
static int edits(Gate orig,int j,Gate *v){
 int n=0;v[n++]=(Gate){orig.op^1,orig.a,orig.b};
 for(int i=0;i<N+j;i++){
  if(i!=orig.a)v[n++]=(Gate){orig.op,i,orig.b};
  if(i!=orig.b)v[n++]=(Gate){orig.op,orig.a,i};
 }
 return n;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;
 double seconds=atof(argv[3]);if(seconds<=0||seconds>600)return 2;
 int e=0;for(int a=0;a<N;a++)for(int b=a+1;b<N;b++){
  ei[a][b]=ei[b][a]=e;ea[e]=a;eb[e]=b;roots[a]|=UINT64_C(1)<<e;roots[b]|=UINT64_C(1)<<e;e++;
 }
 for(int i=0;i<N;i++){
  roots[i]|=UINT64_C(1)<<(E+i);
  for(int r=0;r<256;r++)if(r>>i&1)fullroots[i][r/64]|=UINT64_C(1)<<(r%64);
 }
 int p[N];perms(p,0,0);if(np!=NP)return 2;
 FILE *f=fopen(argv[1],"r");if(!f||fscanf(f,"%d",&nt)!=1||nt<1||nt>MAXT)return 2;
 cap=1024;while(cap<(size_t)nt*NP*2)cap*=2;
 tab=calloc(cap,sizeof *tab);if(!tab)return 2;
 int aliases=0;
 for(int i=0;i<nt;i++){
  if(fscanf(f,"%"SCNu32"%d",tmask+i,best+i)!=2||!tmask[i]||tmask[i]>>E||best[i]<1||best[i]>MAXG+1)return 2;
  for(int j=0;j<NP;j++){
   uint32_t a=permute(tmask[i],j);Entry *x=lookup(a);
   if(!x->mask){*x=(Entry){a,i,j};fill++;}
   else if(x->id!=i)aliases++;
  }
 }
 fclose(f);
 fprintf(stderr,"target classes=%d orbit=%zu aliases=%d\n",nt,fill,aliases);fflush(stderr);
 f=fopen(argv[2],"r");if(!f||fscanf(f,"%d",&ns)!=1||ns<1||ns>MAXSEED)return 2;
 for(int i=0;i<ns;i++){
  Seed *s=&seeds[i];if(fscanf(f,"%d",&s->m)!=1||s->m<1||s->m>MAXG)return 2;
  for(int j=0;j<s->m;j++){Gate *q=s->g+j;
   if(fscanf(f,"%d%d%d",&q->op,&q->a,&q->b)!=3||(q->op!=0&&q->op!=1)||q->a<0||q->b<0||q->a>=N+j||q->b>=N+j)return 2;
  }
 }
 fclose(f);end=now()+seconds;
 for(int depth=0;depth<=2;depth++){
  for(int s=0;s<ns;s++){
   Gate *g=seeds[s].g;int m=seeds[s].m;
   if(depth==0){check(s,g,m);continue;}
   for(int i=0;i<m;i++){
    Gate old=g[i],v[2*(N+MAXG)+1];int vn=edits(old,i,v);
    for(int a=0;a<vn;a++){
     g[i]=v[a];
     if(depth==1)check(s,g,m);
     else for(int j=i+1;j<m;j++){
      Gate orig=g[j],u[2*(N+MAXG)+1];int un=edits(orig,j,u);
      for(int b=0;b<un;b++){g[j]=u[b];check(s,g,m);}
      g[j]=orig;
     }
     if(now()>=end)goto done;
    }
    g[i]=old;
   }
  }
  fprintf(stderr,"completed depth=%d examined=%"PRIu64" hits=%d\n",depth,examined,hits);fflush(stderr);
 }
done:
 fprintf(stderr,"examined=%"PRIu64" hits=%d\n",examined,hits);free(tab);return 0;
}
