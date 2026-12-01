/* Exact counted binary/unary live-wire search on a finite matrix promise.
 * Full collision-safe memoization. Directional separation when no NOT remains.
 * A found circuit is replayable; no result is a formal proof receipt.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 16
#define SLOTS (1u<<20)
typedef uint32_t W;
typedef struct { W a[MAX]; uint8_t n,b,u,used; } Entry;
static Entry *mem; static FILE *dump;
static W goal,full,in[12];
static int nin,nr,nc;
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
 uint32_t h=(uint32_t)(n*131+b*19+u);for(int i=0;i<n;i++)h=(h^a[i])*16777619u;h^=h>>16;return h&(SLOTS-1);
}
static void remember(int op,W a,W b,W z){path[pathlen].op=op;path[pathlen].a=a;path[pathlen].b=b;path[pathlen++].z=z;}
static int rec(W *a,int n,int b,int u){
 n=norm(a,n);
 for(int i=0;i<n;i++)if(a[i]==goal)return 1;
 if(!(b+u)||n>b+1||n<1||!covers(a,n,u))return 0;
 unsigned s=hash(a,n,b,u);
 for(unsigned i=0;i<16;i++){
  Entry *e=&mem[(s+i)&(SLOTS-1)];if(!e->used)break;
  if(e->n==n&&e->b==b&&e->u==u&&!memcmp(e->a,a,n*sizeof(W))){hits++;return 0;}
 }
 if(++nodes>limit){printf("limit %llu %llu %llu\n",nodes,hits,starts);exit(0);}
 if(u){
  for(int i=0;i<n;i++){
   W w=full^a[i];int exists=0;for(int j=0;j<n;j++)if(a[j]==w)exists=1;
   if(exists)continue;
   W child[MAX];memcpy(child,a,n*sizeof(W));child[i]=w;
   if(rec(child,n,b,u-1)){remember(2,a[i],0,w);return 1;}
   if(n<=b){memcpy(child,a,n*sizeof(W));child[n]=w;if(rec(child,n+1,b,u-1)){remember(2,a[i],0,w);return 1;}}
  }
 }
 if(b)for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],z[2]={x&y,x|y};
  for(int keep=0;keep<4;keep++){
   int m=0;W other[MAX],c[32],on=0,off=0;
   for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))other[m++]=a[l];
   if(m+1>b)continue;
   int mixedn=0;if(u)mixedn=mixed(other,m,c);else directional(other,m,&on,&off);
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
 e->used=1;e->n=n;e->b=b;e->u=u;memcpy(e->a,a,n*sizeof(W));
 fprintf(dump,"%d %d %d",b,u,n);for(int j=0;j<n;j++)fprintf(dump," %u",a[j]);fputc('\n',dump);
 return 0;
}
int main(int argc,char **argv){
 if(argc!=2||(dump=fopen(argv[1],"w"))==NULL)return 2;
 int k;unsigned t;
 if(scanf("%d%d%d%llu%u",&nr,&nc,&k,&limit,&t)!=5||nr<1||nc<1||nr+nc>12||nr*nc>31||k<0||k>13||!limit)return 2;
 int rows=nr*nc;nin=nr+nc;full=(1u<<rows)-1;goal=t;
 if(!goal||t==full||(t&~full))return 2;
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){in[i]|=1u<<(i*nc+j);in[nr+j]|=1u<<(i*nc+j);}
 // An at-most-K circuit has some b+u=K envelope. Unused budget is allowed.
 // Try one NOT first, then zero and increasing count. No exclusions lost.
 for(int u=0;u<=k;u++)for(int b=0;b+u<=k;b++){
  for(int size=b+1;size>=1;size--)for(int m=1;m<(1<<nin);m++)if(__builtin_popcount((unsigned)m)==size){
   W a[MAX];int n=0;for(int i=0;i<nin;i++)if(m&(1<<i))a[n++]=in[i];
   if(!covers(a,n,u))continue;
   starts++;
   if(rec(a,n,b,u)){
    printf("found %llu %llu %llu\n",nodes,hits,starts);
    for(int j=pathlen-1;j>=0;j--)printf("%d %u %u %u\n",path[j].op,path[j].a,path[j].b,path[j].z);
    return 0;
   }
  }
 }
 printf("none %llu %llu %llu\n",nodes,hits,starts);free(mem);fclose(dump);return 0;
}
