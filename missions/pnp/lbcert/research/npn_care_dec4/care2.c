/* Research: exact-observability circuit resynthesis on <=64 truth rows.
 * Only found witnesses, never a lower-bound or kernel proof. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <inttypes.h>
#define MAXK 24
#define POOL 32
typedef uint64_t U;
typedef struct { unsigned char op,a,b; } G;
typedef struct { G g[MAXK]; int err,live; } C;
static U in[8],target,full,rng;
static int n,k;
static unsigned rnd(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return (unsigned)rng;}
static unsigned pick(unsigned m){return rnd()%m;}
static double unit(void){return (rnd()+1.0)/4294967297.0;}
static G random_gate(int i){unsigned a=pick(n+i),b=pick(n+i);return (G){pick(3),a,b};}
static U eval(G g,const U*w){return g.op==0?w[g.a]&w[g.b]:g.op==1?w[g.a]|w[g.b]:full^w[g.a];}
static void wires(const C*c,U*w){memcpy(w,in,n*sizeof(U));for(int j=0;j<k;j++)w[n+j]=eval(c->g[j],w);}
static void score(C*c){
 U w[32];wires(c,w);c->err=__builtin_popcountll(w[n+k-1]^target);
 unsigned live=1u<<(n+k-1);
 for(int j=k-1;j>=0;j--)if(live>>(n+j)&1){G g=c->g[j];live|=1u<<g.a;if(g.op!=2)live|=1u<<g.b;}
 c->live=__builtin_popcount(live>>n);
}
static int objective(const C*c){return c->err*16+(k-c->live);}
static void randomize(C*c){for(int i=0;i<k;i++)c->g[i]=random_gate(i);score(c);}
static U forced(const C*c,const U*w,int i,U v){
 U ww[32];memcpy(ww,w,(n+i)*sizeof(U));ww[n+i]=v;
 for(int j=i+1;j<k;j++)ww[n+j]=eval(c->g[j],ww);
 return ww[n+k-1];
}
/* Exact one-gate observable cost under the other fixed gates. */
static G care_move(const C*c,int i,int temp){
 U w[32];wires(c,w);
 U f0=forced(c,w,i,0),f1=forced(c,w,i,full);
 U care=f0^f1,want=(target^f0)&care;
 if(!care)return random_gate(i);
 G best=c->g[i];
 int z=__builtin_popcountll((eval(best,w)^want)&care);
 /* Pick from a randomly ordered exhaustive local neighborhood. */
 int bestv=z*16+(int)pick(temp+1);
 unsigned tie=0;
 for(int a=0;a<n+i;a++){
  G g={2,a,a};int e=__builtin_popcountll((eval(g,w)^want)&care);
  int v=e*16+(int)pick(temp+1);
  if(v<bestv||(v==bestv&&pick(++tie+1)==0)){bestv=v;best=g;tie=0;}
  for(int b=a+1;b<n+i;b++)for(unsigned op=0;op<2;op++){
   G h={op,a,b};int e=__builtin_popcountll((eval(h,w)^want)&care);
   int v=e*16+(int)pick(temp+1);
   if(v<bestv||(v==bestv&&pick(++tie+1)==0)){bestv=v;best=h;tie=0;}
  }
 }
 return best;
}
/* Enumerate two-gate repairs exactly. The second gate is tested on its
 * observable care set after changing the first. No approximation of rows. */
static int exact_gate(C*c,int i) {
 U w[32];wires(c,w);U f0=forced(c,w,i,0),f1=forced(c,w,i,full);
 U care=f0^f1,want=(target^f0)&care;
 if(((target^f0)&~care)!=0)return 0;
 for(int a=0;a<n+i;a++){
  G g={2,a,a};
  if(((eval(g,w)^want)&care)==0){c->g[i]=g;score(c);return c->err==0;}
  for(int b=a+1;b<n+i;b++)for(unsigned op=0;op<2;op++){
   G h={op,a,b};
   if(((eval(h,w)^want)&care)==0){c->g[i]=h;score(c);return c->err==0;}
  }
 }
 return 0;
}
static int repair(C*c){
 for(int i=0;i<k-1;i++){
  G old=c->g[i];
  for(int a=0;a<n+i;a++)for(int b=a;b<n+i;b++)for(unsigned op=0;op<3;op++){
   if((op==2&&b!=a)||(op!=2&&a==b))continue;
   G g={op,a,b};if(g.op==old.op&&g.a==old.a&&g.b==old.b)continue;
   C z=*c;z.g[i]=g;
   for(int j=i+1;j<k;j++){
    G before=z.g[j];
    if(exact_gate(&z,j)){*c=z;return 1;}
    z.g[j]=before;
   }
  }
 }
 return 0;
}
static double now(void){struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return ts.tv_sec+ts.tv_nsec*1e-9;}
static void emit(const C*c){
 printf("{\"solution\":[[");
 for(int i=0;i<k;i++){G g=c->g[i];printf("%s[\"%s\",[%u",i?",":"",g.op==0?"and":g.op==1?"or":"not",g.a);if(g.op!=2)printf(",%u",g.b);printf("]]");}
 printf("],%d],\"live\":%d}\n",n+k-1,c->live);fflush(stdout);
}
int main(int argc,char**argv){
 if(argc!=3)return 2;
 double seconds=atof(argv[1]);rng=strtoull(argv[2],0,10);if(!rng)rng=1;
 if(scanf("%d%d%" SCNu64,&n,&k,&target)!=3||n<2||n>6||k<1||k>MAXK||n+k>=32||seconds<=0||seconds>120)return 2;
 int rows=1<<n;full=rows==64?UINT64_MAX:(UINT64_C(1)<<rows)-1;
 if(target&~full)return 2;
 for(int i=0;i<n;i++)for(int r=0;r<rows;r++)if(r>>i&1)in[i]|=UINT64_C(1)<<r;
 C pool[POOL],best;best.err=99;best.live=0;
 for(int j=0;j<POOL;j++){randomize(&pool[j]);if(pool[j].err<best.err)best=pool[j];}
 double end=now()+seconds;unsigned long long iters=0,last_repair=0;
 while(now()<end){
  C c=pool[pick(POOL)];if(pick(8)==0)randomize(&c);
  if(!c.err){emit(&c);return 0;}
  double T=10+pick(36);
  for(int j=0;j<7000;j++){
   C z=c;int idx=pick(k);
   unsigned m=pick(12);
   if(m<7)z.g[idx]=care_move(&z,idx,(int)T);
   else if(m<10)z.g[idx]=random_gate(idx);
   else if(m==10){z.g[idx]=random_gate(idx);int j2=pick(k);z.g[j2]=random_gate(j2);}
   else {C q=pool[pick(POOL)];int cut=pick(k);for(int l=cut;l<k;l++)z.g[l]=q.g[l];}
   score(&z);iters++;
   if(!z.err){emit(&z);fprintf(stderr,"found %llu\n",iters);return 0;}
   int delta=objective(&z)-objective(&c);
   if(delta<=0||unit()<exp(-delta/T))c=z;
   if(z.err<best.err||(z.err==best.err&&z.live>best.live))best=z;
   if(z.err<=2 && (last_repair==0||iters-last_repair>50000)){
    last_repair=iters;
    C q=z;if(repair(&q)){emit(&q);fprintf(stderr,"repair found %llu\n",iters);return 0;}
   }
   if((j&63)==0){
    int p=pick(POOL);if(objective(&c)<objective(&pool[p])||pick(64)==0)pool[p]=c;
    if(now()>=end)goto done;
   }
   T*=0.9995;if(T<2.0)T=2.0;
  }
 }
done:
 fprintf(stderr,"best_error %d live %d iterations %llu\n",best.err,best.live,iters);
 emit(&best);return 3;
}
