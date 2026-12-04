/* Exact counted binary/unary live-wire search on a finite matrix promise.
 * Full collision-safe memoization. Directional separation when no NOT remains.
 * A found circuit is replayable; no result is a formal proof receipt.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 16
#define SLOTS (1u<<19)
typedef uint64_t W;
typedef struct { W a[MAX]; uint8_t n,b,u,used; } Entry;
static Entry *mem;
static W goal,full,in[12];
static int nin,nr,nc,maxnot,prune;
static unsigned long long partition_prunes,inversion_prunes;
static unsigned long long nodes,hits,limit,starts;
static int pathlen;
static struct {int op;W a,b,z;} path[16];
static int norm(W *a,int n){
 for(int i=1;i<n;i++)for(int j=i;j>0&&a[j]<a[j-1];j--){W t=a[j];a[j]=a[j-1];a[j-1]=t;}
 int j=0;for(int i=0;i<n;i++)if(a[i]&&a[i]!=full&&(!j||a[i]!=a[j-1]))a[j++]=a[i];return j;
}
static int mixed(const W *a,int n,W *out){
 W c[32]={full},d[32];int m=1;
 for(int i=0;i<n;i++){
  int z=0;for(int j=0;j<m;j++){
   W x=c[j]&a[i],y=c[j]&~a[i];
   if((x&goal)&&(x&~goal))d[z++]=x;
   if((y&goal)&&(y&~goal))d[z++]=y;
  }
  if(!z)return 0;
  m=z;memcpy(c,d,m*sizeof(W));
 }
 memcpy(out,c,m*sizeof(W));return m;
}
static void directional(const W *a,int n,W *on,W *off){
 W positives=goal,negatives=full^goal;
 *on=*off=0;
 while(positives){
  W p=positives&-positives;positives^=p;W q=negatives;
  for(int i=0;i<n&&q;i++)if(a[i]&p)q&=a[i];
  if(q){*on|=p;*off|=q;}
 }
}
static int covers(const W *a,int n,int u){
 if(u){W c[32];return mixed(a,n,c)==0;}
 W on,off;directional(a,n,&on,&off);return !on;
}
static int completes(const W *c,int n,W z){
 for(int j=0;j<n;j++){
  W p=c[j]&goal,q=c[j]&~goal;
  if(!((!(p&~z)&&!(q&z))||(!(q&~z)&&!(p&z))))return 0;
 }
 return 1;
}
static unsigned hash(const W*a,int n,int b,int u){
 uint64_t h=(uint64_t)(n*131+b*19+u);for(int i=0;i<n;i++)h=(h^a[i])*UINT64_C(0x100000001b3);return (unsigned)(h^(h>>32)^(h>>13))&(SLOTS-1);
}
static void remember(int op,W a,W b,W z){path[pathlen].op=op;path[pathlen].a=a;path[pathlen].b=b;path[pathlen++].z=z;}
static int partition_possible(unsigned *links,int n,unsigned *mask,int isor,int signed_leaves){
 unsigned all=(1u<<n)-1,remaining=all,components[MAX];int nc=0;
 while(remaining){
  unsigned seen=remaining&-remaining,old=0;
  while(seen!=old){old=seen;for(int i=0;i<n;i++)if(seen>>i&1)seen|=links[i];}
  components[nc++]=seen;remaining&=~seen;
 }
 if(nc==1)return 0;
 /* Components are indivisible. Use complement symmetry to keep
  * the first component on the left. */
 for(unsigned subset=1;subset<(1u<<nc)-1;subset+=2){
  unsigned left=0;
  for(int i=0;i<nc;i++)if(subset>>i&1)left|=components[i];
  unsigned right=all^left;int ok=1,left_mono=1,right_mono=1;
  W outer=isor?goal:full^goal;
  while(outer&&ok){
   int j=__builtin_ctzll(outer);outer&=outer-1;
   W inner=isor?full^goal:goal;int l=1,r=1,ld=1,rd=1;
   while(inner&&(l||r)){
    int i=__builtin_ctzll(inner);inner&=inner-1;
    unsigned dir=isor?mask[j]&~mask[i]:mask[i]&~mask[j];
    unsigned sep=signed_leaves?(mask[j]^mask[i]):dir;
    if(!(sep&left))l=0;
    if(!(sep&right))r=0;
    if(!(dir&left))ld=0;
    if(!(dir&right))rd=0;
   }
   if(!l&&!r)ok=0;
   if(!ld&&!r)left_mono=0;
   if(!l&&!rd)right_mono=0;
   if(signed_leaves==2&&!left_mono&&!right_mono)ok=0;
  }
  if(ok)return 1;
 }
 return 0;
}
/* For <=7 live signals, encode each possible unordered partition in
 * one bit.  A row pair eliminates every split whose specified side
 * lacks a separator. Keep the original component and signed-side
 * conditions exactly, rather than relaxing them. */
static uint64_t lnone[8][128],rnone[8][128],validpart[8];
static unsigned char prepped[8];
static void initpart(int n){
 unsigned all=(1u<<n)-1;
 for(unsigned l=1;l<(1u<<(n-1));l++){
  uint64_t bit=UINT64_C(1)<<l;validpart[n]|=bit;
  for(unsigned d=0;d<=all;d++){
   if(!(l&d))lnone[n][d]|=bit;
   if(!((all^l)&d))rnone[n][d]|=bit;
  }
 }
 prepped[n]=1;
}
static int fast_part(int n,unsigned *mask,unsigned *andlink,unsigned *orlink,int mode){
 if(!prepped[n])initpart(n);
 uint64_t va=validpart[n],vo=va;
 for(int i=0;i<n;i++){
  va&=lnone[n][andlink[i]]|rnone[n][andlink[i]];
  vo&=lnone[n][orlink[i]]|rnone[n][orlink[i]];
 }
 if(!va&&!vo)return 1;
 uint64_t qdl[36]={0},qdr[36]={0},pdl[36]={0},pdr[36]={0};
 uint64_t qal[36]={0},qar[36]={0},pal[36]={0},par[36]={0};
 W pos=goal;
 while(pos){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){
   unsigned q=__builtin_ctzll(neg);neg&=neg-1;
   unsigned d=mask[p]&~mask[q],a=mask[p]^mask[q];
   uint64_t l=lnone[n][d],r=rnone[n][d];
   qdl[q]|=l;qdr[q]|=r;pdl[p]|=l;pdr[p]|=r;
   if(mode){
    l=lnone[n][a];r=rnone[n][a];
    qal[q]|=l;qar[q]|=r;pal[p]|=l;par[p]|=r;
   }
  }
 }
 /* For each outer row, one side must separate it from all
  * opposite-labelled rows. If one NOT remains, choose ONE global
  * nonmonotone side, not a different side independently per row. */
 uint64_t vaL=va,vaR=va,voL=vo,voR=vo;
 W neg=full^goal;
 while(neg&&(vaL||vaR)){
  unsigned q=__builtin_ctzll(neg);neg&=neg-1;
  if(mode==2){
   vaL&=~(qal[q]&qdr[q]);vaR&=~(qdl[q]&qar[q]);
  }else if(mode){vaL&=~(qal[q]&qar[q]);vaR=vaL;}
  else{vaL&=~(qdl[q]&qdr[q]);vaR=vaL;}
 }
 if(vaL||vaR)return 0;
 pos=goal;
 while(pos&&(voL||voR)){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;
  if(mode==2){voL&=~(pal[p]&pdr[p]);voR&=~(pdl[p]&par[p]);}
  else if(mode){voL&=~(pal[p]&par[p]);voR=voL;}
  else{voL&=~(pdl[p]&pdr[p]);voR=voL;}
 }
 return !(voL||voR);
}

/* Bit-parallel partition feasibility for 8..12 live signals.
   Exact same unordered partition and one global signed-side condition
   as partition_possible. No approximate hashing or pruning. */
#define WIDE_MAX 32
static W *wide_l[13],*wide_r[13];
static int wide_nw[13];
static void wide_init(int n){
 unsigned all=(1u<<n)-1, count=1u<<(n-1);
 int nw=(count+63)/64;
 wide_nw[n]=nw;
 wide_l[n]=calloc((size_t)(all+1)*nw,sizeof(W));
 wide_r[n]=calloc((size_t)(all+1)*nw,sizeof(W));
 if(!wide_l[n]||!wide_r[n]){fprintf(stderr,"wide allocation\n");exit(3);}
 for(unsigned d=0;d<=all;d++)for(unsigned l=1;l<count;l++){
   W bit=UINT64_C(1)<<(l&63);
   if(!(l&d))wide_l[n][(size_t)d*nw+(l>>6)]|=bit;
   if(!((all^l)&d))wide_r[n][(size_t)d*nw+(l>>6)]|=bit;
 }
}
static int wide_part(int n,unsigned *mask,unsigned *andlink,unsigned *orlink,int mode){
 if(!wide_l[n])wide_init(n);
 int nw=wide_nw[n];
 W *L=wide_l[n],*R=wide_r[n];
 W va[WIDE_MAX],vo[WIDE_MAX],al[WIDE_MAX],ar[WIDE_MAX],ol[WIDE_MAX],orr[WIDE_MAX];
 for(int w=0;w<nw;w++){
  W a=~(W)0,b=a;
  if(!w)a=b=~(W)1;
  for(int i=0;i<n;i++){
   a&=L[(size_t)andlink[i]*nw+w]|R[(size_t)andlink[i]*nw+w];
   b&=L[(size_t)orlink[i]*nw+w]|R[(size_t)orlink[i]*nw+w];
  }
  va[w]=a;vo[w]=b;
 }
 int any=0;for(int w=0;w<nw;w++)if(va[w]||vo[w])any=1;
 if(!any)return 1;
 W qdl[36][WIDE_MAX]={{0}},qdr[36][WIDE_MAX]={{0}},pdl[36][WIDE_MAX]={{0}},pdr[36][WIDE_MAX]={{0}};
 W qal[36][WIDE_MAX]={{0}},qar[36][WIDE_MAX]={{0}},pal[36][WIDE_MAX]={{0}},par[36][WIDE_MAX]={{0}};
 W pos=goal;
 while(pos){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){
   unsigned q=__builtin_ctzll(neg);neg&=neg-1;
   unsigned d=mask[p]&~mask[q],a=mask[p]^mask[q];
   for(int w=0;w<nw;w++){
    W l=L[(size_t)d*nw+w],r=R[(size_t)d*nw+w];
    qdl[q][w]|=l;qdr[q][w]|=r;pdl[p][w]|=l;pdr[p][w]|=r;
    if(mode){
     l=L[(size_t)a*nw+w];r=R[(size_t)a*nw+w];
     qal[q][w]|=l;qar[q][w]|=r;pal[p][w]|=l;par[p][w]|=r;
    }
   }
  }
 }
 for(int w=0;w<nw;w++)al[w]=ar[w]=va[w],ol[w]=orr[w]=vo[w];
 W neg=full^goal;
 while(neg){
  unsigned q=__builtin_ctzll(neg);neg&=neg-1;
  for(int w=0;w<nw;w++){
   if(mode==2){al[w]&=~(qal[q][w]&qdr[q][w]);ar[w]&=~(qdl[q][w]&qar[q][w]);}
   else if(mode){al[w]&=~(qal[q][w]&qar[q][w]);ar[w]=al[w];}
   else{al[w]&=~(qdl[q][w]&qdr[q][w]);ar[w]=al[w];}
  }
 }
 for(int w=0;w<nw;w++)if(al[w]||ar[w])return 0;
 pos=goal;
 while(pos){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;
  for(int w=0;w<nw;w++){
   if(mode==2){ol[w]&=~(pal[p][w]&pdr[p][w]);orr[w]&=~(pdl[p][w]&par[p][w]);}
   else if(mode){ol[w]&=~(pal[p][w]&par[p][w]);orr[w]=ol[w];}
   else{ol[w]&=~(pdl[p][w]&pdr[p][w]);orr[w]=ol[w];}
  }
 }
 for(int w=0;w<nw;w++)if(ol[w]||orr[w])return 0;
 return 1;
}

static int no_read_once(W *a,int n,int signed_leaves){
 unsigned mask[36]={0},andlink[MAX]={0},orlink[MAX]={0},pforce[36]={0},qforce[36]={0};
 for(int i=0;i<n;i++){W v=a[i];while(v){int p=__builtin_ctzll(v);v&=v-1;mask[p]|=1u<<i;}}
 W pos=goal;
 while(pos){int p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){int q=__builtin_ctzll(neg);neg&=neg-1;unsigned sep=signed_leaves?(mask[p]^mask[q]):(mask[p]&~mask[q]);
   if(sep&&!(sep&(sep-1))){pforce[p]|=sep;qforce[q]|=sep;}
  }
 }
 for(int j=0;j<nr*nc;j++){
  unsigned x=pforce[j],y=qforce[j];
  while(x){int i=__builtin_ctz(x);x&=x-1;orlink[i]|=pforce[j];}
  while(y){int i=__builtin_ctz(y);y&=y-1;andlink[i]|=qforce[j];}
 }
 if(n<=7){
  int r=fast_part(n,mask,andlink,orlink,signed_leaves);
  if(getenv("CROSSCHECK_PARTITION")){
   int old=!partition_possible(andlink,n,mask,0,signed_leaves)&&!partition_possible(orlink,n,mask,1,signed_leaves);
   if(old!=r){fprintf(stderr,"partition mismatch n=%d mode=%d old=%d fast=%d\n",n,signed_leaves,old,r);exit(4);}
  }
  return r;
 }
 if(n<=12){
  int r=wide_part(n,mask,andlink,orlink,signed_leaves);
  if(getenv("CROSSCHECK_PARTITION")){
   int old=!partition_possible(andlink,n,mask,0,signed_leaves)&&!partition_possible(orlink,n,mask,1,signed_leaves);
   if(r!=old){fprintf(stderr,"wide partition mismatch n=%d mode=%d\n",n,signed_leaves);exit(4);}
  }
  return r;
 }
 return !partition_possible(andlink,n,mask,0,signed_leaves)&&!partition_possible(orlink,n,mask,1,signed_leaves);
}

static int critical(W*a,int n,W*one_on,W*one_off,W two_on[MAX][MAX],W two_off[MAX][MAX]){
 unsigned mask[36]={0};
 for(int i=0;i<n;i++){
  W v=a[i];while(v){int p=__builtin_ctzll(v);v&=v-1;mask[p]|=1u<<i;}
 }
 W pos=goal;
 while(pos){
  int p=__builtin_ctzll(pos);pos&=pos-1;
  W neg=full^goal;
  while(neg){
   int q=__builtin_ctzll(neg);neg&=neg-1;
   unsigned sep=mask[p]&~mask[q];
   if(!sep)return 0;
   int i=__builtin_ctz(sep);sep&=sep-1;
   if(!sep){one_on[i]|=UINT64_C(1)<<p;one_off[i]|=UINT64_C(1)<<q;}
   else if(!(sep&(sep-1))){
    int j=__builtin_ctz(sep);
    two_on[i][j]|=UINT64_C(1)<<p;two_off[i][j]|=UINT64_C(1)<<q;
   }
  }
 }
 return 1;
}

/* A single NOT can reverse a monotone signal only once on any chain.
 * For a positive/negative comparable pair p <= q the NOT input g must
 * satisfy g(p)=0,g(q)=1. A comparable q <= p' between any forced one and
 * forced zero contradicts monotonicity of g. No claim of sufficiency.
 */
static int one_not_possible(W *a,int n,W *g_on,W *g_off){
 unsigned mask[36]={0};*g_on=*g_off=0;
 for(int i=0;i<n;i++){W v=a[i];while(v){int p=__builtin_ctzll(v);v&=v-1;mask[p]|=1u<<i;}}
 W pos=goal;
 while(pos){
  int p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){
   int q=__builtin_ctzll(neg);neg&=neg-1;
   if(!(mask[p]&~mask[q])){*g_off|=UINT64_C(1)<<p;*g_on|=UINT64_C(1)<<q;}
  }
 }
 W on=*g_on;
 while(on){
  int q=__builtin_ctzll(on);on&=on-1;W off=*g_off;
  while(off){int p=__builtin_ctzll(off);off&=off-1;if(!(mask[q]&~mask[p]))return 0;}
 }
 return 1;
}
static int rec(W *a,int n,int b,int u){
 n=norm(a,n);
 for(int i=0;i<n;i++)if(a[i]==goal)return 1;
 if(!(b+u)||n>b+1||n<1)return 0;
 unsigned s=hash(a,n,b,u);
 for(unsigned i=0;i<16;i++){
  Entry *e=&mem[(s+i)&(SLOTS-1)];if(!e->used)break;
  if(e->n==n&&e->b==b&&e->u==u&&!memcmp(e->a,a,n*sizeof(W))){hits++;return 0;}
 }
 if(!covers(a,n,u))return 0;
 W forced_on=0,forced_off=0;
 if(prune>=3&&u==1&&!one_not_possible(a,n,&forced_on,&forced_off)){inversion_prunes++;return 0;}
 if(prune && n>=3 && n==b+1){
  int blocked=no_read_once(a,n,(prune>=2&&u==1)?2:(u>0));
  if(blocked && prune>=2 && u==1){
   /* The sole NOT may instead be at the root; its child is monotone
      and computes the complement. */
   goal^=full;blocked=no_read_once(a,n,0);goal^=full;
  }
  if(blocked){partition_prunes++;return 0;}
 }
 if(++nodes>limit){printf("limit %llu %llu %llu %llu\n",nodes,hits,starts,partition_prunes);fprintf(stderr,"inversion_prunes %llu\n",inversion_prunes);exit(0);}
 if(u){
  for(int i=0;i<n;i++){
   if(prune>=3&&u==1&&((forced_on&~a[i])||(forced_off&a[i])))continue;
   W w=full^a[i];int exists=0;for(int j=0;j<n;j++)if(a[j]==w)exists=1;
   if(exists)continue;
   W child[MAX];memcpy(child,a,n*sizeof(W));child[i]=w;
   if(rec(child,n,b,u-1)){remember(2,a[i],0,w);return 1;}
   if(n<=b){memcpy(child,a,n*sizeof(W));child[n]=w;if(rec(child,n+1,b,u-1)){remember(2,a[i],0,w);return 1;}}
  }
 }
 W one_on[MAX]={0},one_off[MAX]={0},two_on[MAX][MAX]={{0}},two_off[MAX][MAX]={{0}};
 if(!u&&!critical(a,n,one_on,one_off,two_on,two_off))return 0;
 if(b)for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],z[2]={x&y,x|y};
  for(int keep=0;keep<4;keep++){
   int m=0;W other[MAX],c[32],on=0,off=0;
   for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))other[m++]=a[l];
   if(m+1>b)continue;
   int mixedn=0;if(u)mixedn=mixed(other,m,c);
   else {
    if(!(keep&1)){on|=one_on[i];off|=one_off[i];}
    if(!(keep&2)){on|=one_on[j];off|=one_off[j];}
    if(!keep){on|=two_on[i][j];off|=two_off[i][j];}
   }
   for(int op=0;op<2;op++){
    W w=z[op];if(!w||w==full)continue;
    int exists=0;for(int l=0;l<n;l++)if(a[l]==w)exists=1;
    if(exists||(u?!completes(c,mixedn,w):((on&~w)||(off&w))))continue;
    W child[MAX];memcpy(child,other,m*sizeof(W));child[m]=w;
    if(rec(child,m+1,b-1,u)){remember(op,x,y,w);return 1;}
   }
  }
 }
 Entry *e=&mem[s];
 for(unsigned i=0;i<16;i++){Entry *v=&mem[(s+i)&(SLOTS-1)];if(!v->used){e=v;break;}}
 e->used=1;e->n=n;e->b=b;e->u=u;memcpy(e->a,a,n*sizeof(W));return 0;
}
int main(void){
 int k;unsigned long long t;
 if(scanf("%d%d%d%llu%llu%d%d",&nr,&nc,&k,&limit,&t,&maxnot,&prune)!=7||nr<1||nc<1||nr+nc>12||nr*nc>36||k<0||k>15||maxnot<0||maxnot>k||!limit)return 2;
 int allowed=-1; if(scanf("%d",&allowed)!=1) allowed=(1<<(nr+nc))-1; if(allowed<1||allowed>=(1<<(nr+nc)))return 2;
 int exact=0,only_not=-1; if(scanf("%d%d",&exact,&only_not)!=2)return 2;
 int rows=nr*nc;nin=nr+nc;full=(UINT64_C(1)<<rows)-1;goal=t;
 if(!goal||t==full||(t&~full))return 2;
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){in[i]|=UINT64_C(1)<<(i*nc+j);in[nr+j]|=UINT64_C(1)<<(i*nc+j);}
 // An at-most-K circuit has some b+u=K envelope. Unused budget is allowed.
 // Try one NOT first, then zero and increasing count. No exclusions lost.
 for(int z=0;z<=maxnot;z++){
  int u=(maxnot&&z<2)?1-z:z,b=k-u;
  if(only_not>=0 && u!=only_not)continue;
  for(int size=b+1;size>=1;size--)for(int m=1;m<(1<<nin);m++)if((exact?m==allowed:!(m&~allowed))&&__builtin_popcount((unsigned)m)==size){
   W a[MAX];int n=0;for(int i=0;i<nin;i++)if(m&(1<<i))a[n++]=in[i];
   if(!covers(a,n,u))continue;
   starts++;
   if(rec(a,n,b,u)){
    printf("found %llu %llu %llu %llu\n",nodes,hits,starts,partition_prunes);fprintf(stderr,"inversion_prunes %llu\n",inversion_prunes);
    for(int j=pathlen-1;j>=0;j--)printf("%d %llu %llu %llu\n",path[j].op,(unsigned long long)path[j].a,(unsigned long long)path[j].b,(unsigned long long)path[j].z);
    return 0;
   }
  }
 }
 printf("none %llu %llu %llu %llu\n",nodes,hits,starts,partition_prunes);fprintf(stderr,"inversion_prunes %llu\n",inversion_prunes);free(mem);return 0;
}
