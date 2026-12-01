/* Exact-key monotone circuit search, promised one-hot matrices.
 * Search only. A numeric exclusion is not a Lean proof receipt.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 14
#define SLOTS (1u<<19)
typedef uint64_t W;
typedef struct{W a[MAX];uint8_t n,b,used;} Entry;
static Entry *mem; static FILE *dump;
static W goal,full,in[12];static int nr,nc,nin;
static unsigned long long nodes,hits,starts,limit,tree_prunes;
static struct {int op; W a,b,z;} path[MAX+10];static int plen;
static int contains(W*a,int n,W w){for(int i=0;i<n;i++)if(a[i]==w)return 1;return 0;}
static void sort(W*a,int n){for(int i=1;i<n;i++)for(int j=i;j&&a[j]<a[j-1];j--){W t=a[j];a[j]=a[j-1];a[j-1]=t;}}
/* For every positive row, compute the negative rows not separated by
 * the remaining inputs. Every such pair must be separated by z. */
static void missing(W*a,int n,W*on,W*off){
 W pos=goal;*on=*off=0;
 while(pos){W p=pos&-pos;pos^=p;W neg=full^goal;for(int i=0;i<n&&neg;i++)if(a[i]&p)neg&=a[i];
 if(neg){*on|=p;*off|=neg;}}
}
/* Every missing pair after deleting at most two wires had exactly
 * one or two separating wires before deletion. Accumulate those
 * constraints once per live state. */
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
/* Zero slack implies a read-once tree. For a root AND, all
 * singleton separators associated with a fixed negative row must
 * belong to the same child: that child must reject that row while
 * accepting every positive row. Root OR is dual. If both connectivity
 * graphs force one component, neither binary root can partition leaves. */
static int partition_possible(unsigned *links,int n,unsigned *mask,int isor){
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
  unsigned right=all^left;int ok=1;
  W outer=isor?goal:full^goal;
  while(outer&&ok){
   int j=__builtin_ctzll(outer);outer&=outer-1;
   W inner=isor?full^goal:goal;int l=1,r=1;
   while(inner&&(l||r)){
    int i=__builtin_ctzll(inner);inner&=inner-1;
    unsigned sep=isor?mask[j]&~mask[i]:mask[i]&~mask[j];
    if(!(sep&left))l=0;
    if(!(sep&right))r=0;
   }
   if(!l&&!r)ok=0;
  }
  if(ok)return 1;
 }
 return 0;
}
static int no_read_once(W *a,int n){
 unsigned mask[36]={0},andlink[MAX]={0},orlink[MAX]={0},pforce[36]={0},qforce[36]={0};
 for(int i=0;i<n;i++){W v=a[i];while(v){int p=__builtin_ctzll(v);v&=v-1;mask[p]|=1u<<i;}}
 W pos=goal;
 while(pos){int p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){int q=__builtin_ctzll(neg);neg&=neg-1;unsigned sep=mask[p]&~mask[q];
   if(sep&&!(sep&(sep-1))){pforce[p]|=sep;qforce[q]|=sep;}
  }
 }
 for(int j=0;j<nr*nc;j++){
  unsigned x=pforce[j],y=qforce[j];
  while(x){int i=__builtin_ctz(x);x&=x-1;orlink[i]|=pforce[j];}
  while(y){int i=__builtin_ctz(y);y&=y-1;andlink[i]|=qforce[j];}
 }
 return !partition_possible(andlink,n,mask,0)&&!partition_possible(orlink,n,mask,1);
}
static unsigned hash(W*a,int n,int b){uint64_t h=(uint64_t)(n*131+b);for(int i=0;i<n;i++)h=(h^a[i])*UINT64_C(0x100000001b3);return (unsigned)(h^(h>>32)^(h>>13))&(SLOTS-1);}
static int search(W*a,int n,int b){
 if(n>b+1)return 0;
 if(contains(a,n,goal))return 1;
 if(!b||n<2)return 0;
 if(n==b+1&&no_read_once(a,n)){tree_prunes++;return 0;}

 sort(a,n);unsigned h=hash(a,n,b);
 for(int j=0;j<16;j++){Entry *e=&mem[(h+j)&(SLOTS-1)];if(!e->used)break;if(e->n==n&&e->b==b&&!memcmp(e->a,a,n*sizeof(W))){hits++;return 0;}}
 W one_on[MAX]={0},one_off[MAX]={0},two_on[MAX][MAX]={{0}},two_off[MAX][MAX]={{0}};
 if(!critical(a,n,one_on,one_off,two_on,two_off))return 0;
 if(++nodes>limit){printf("limit %llu %llu %llu\n",nodes,hits,starts);exit(0);}
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
  W x=a[i],y=a[j],zs[2]={x&y,x|y};
  if(zs[0]==goal||zs[1]==goal){int op=zs[0]!=goal;path[plen].op=op;path[plen].a=x;path[plen].b=y;path[plen++].z=goal;return 1;}
  for(int keep=0;keep<4;keep++){
   W q[MAX+1];int m=0;
   for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))q[m++]=a[l];
   if(m+1>b)continue;
   W on=0,off=0;
   if(!(keep&1)){on|=one_on[i];off|=one_off[i];}
   if(!(keep&2)){on|=one_on[j];off|=one_off[j];}
   if(!keep){on|=two_on[i][j];off|=two_off[i][j];}
   for(int op=0;op<2;op++){W z=zs[op];if(!z||z==full||contains(a,n,z)||(on&~z)||(off&z))continue;
    W c[MAX+1];memcpy(c,q,m*sizeof(W));c[m]=z;
    if(search(c,m+1,b-1)){path[plen].op=op;path[plen].a=x;path[plen].b=y;path[plen++].z=z;return 1;}
   }
  }
 }
 Entry*e=&mem[h];for(int j=0;j<16;j++){Entry *f=&mem[(h+j)&(SLOTS-1)];if(!f->used){e=f;break;}}
 e->used=1;e->n=n;e->b=b;memcpy(e->a,a,n*sizeof(W));
 fprintf(dump,"%d %d",b,n);for(int j=0;j<n;j++)fprintf(dump," %llu",(unsigned long long)a[j]);fputc('\n',dump);return 0;
}
int main(int argc,char **argv){
 if(argc!=2||(dump=fopen(argv[1],"w"))==NULL)return 2;
 int k;unsigned long long t;
 if(scanf("%d%d%d%llu%llu",&nr,&nc,&k,&limit,&t)!=5||nr<1||nc<1||nr+nc>12||nr*nc>36||k<0||k>20||!limit)return 2;
 nin=nr+nc;full=(UINT64_C(1)<<(nr*nc))-1;goal=t;if(!goal||goal>=full)return 2;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){in[i]|=UINT64_C(1)<<(i*nc+j);in[nr+j]|=UINT64_C(1)<<(i*nc+j);}
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int b=0;b<=k;b++)for(int m=1;m<(1<<nin);m++){
  int n=__builtin_popcount((unsigned)m);if(n>b+1)continue;
  W a[MAX],on,off;int sz=0;for(int i=0;i<nin;i++)if(m>>i&1)a[sz++]=in[i];
  missing(a,n,&on,&off);if(on)continue;
  starts++;
  if(search(a,n,b)){printf("found %llu %llu %llu\n",nodes,hits,starts);for(int j=plen-1;j>=0;j--)printf("%d %llu %llu %llu\n",path[j].op,(unsigned long long)path[j].a,(unsigned long long)path[j].b,(unsigned long long)path[j].z);return 0;}
 }
 printf("none %llu %llu %llu %llu\n",nodes,hits,starts,tree_prunes);free(mem);fclose(dump);return 0;
}
