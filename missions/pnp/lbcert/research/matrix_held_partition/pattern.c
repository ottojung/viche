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
typedef struct{uint16_t rows[36];uint8_t n,b,np,nn,used;} Entry;
static Entry *mem;
static W goal,full,in[12];static int nr,nc,nin;
static unsigned long long nodes,hits,starts,limit;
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
/* A key contains exactly the positive and negative row-pattern
 * sets, after a common permutation of the live wire coordinates.
 * Duplicated rows cannot be distinguished by any subsequent gate.
 * Equal keys imply isomorphism, even if tied-wire ordering is not
 * fully canonical. The original transition semantics are unchanged. */
static int sort_unique(uint16_t *a,int n){
 for(int i=1;i<n;i++)for(int j=i;j&&a[j]<a[j-1];j--){uint16_t t=a[j];a[j]=a[j-1];a[j-1]=t;}
 int k=0;for(int i=0;i<n;i++)if(!i||a[i]!=a[i-1])a[k++]=a[i];return k;
}
static void rowkey(W*a,int n,int b,Entry *out){
 uint16_t rows[36]={0},pos[36],neg[36];int np=0,nn=0;
 for(int i=0;i<n;i++){
  W v=a[i];while(v){int p=__builtin_ctzll(v);v&=v-1;rows[p]|=1u<<i;}
 }
 for(int i=0;i<nr*nc;i++){
  if(goal>>i&1)pos[np++]=rows[i];else neg[nn++]=rows[i];
 }
 np=sort_unique(pos,np);nn=sort_unique(neg,nn);
 uint8_t sig[MAX][2*(MAX+1)]={{0}};int perm[MAX];
 for(int i=0;i<n;i++){
  perm[i]=i;
  for(int j=0;j<np;j++)if(pos[j]>>i&1)sig[i][__builtin_popcount(pos[j])]++;
  for(int j=0;j<nn;j++)if(neg[j]>>i&1)sig[i][MAX+1+__builtin_popcount(neg[j])]++;
 }
 for(int i=1;i<n;i++)for(int j=i;j&&memcmp(sig[perm[j]],sig[perm[j-1]],sizeof(sig[0]))<0;j--){int t=perm[j];perm[j]=perm[j-1];perm[j-1]=t;}
 for(int k=0;k<np+nn;k++){
  uint16_t old=k<np?pos[k]:neg[k-np],v=0;
  for(int i=0;i<n;i++)if(old>>perm[i]&1)v|=1u<<i;
  out->rows[k]=v;
 }
 sort_unique(out->rows,np);sort_unique(out->rows+np,nn);
 out->n=n;out->b=b;out->np=np;out->nn=nn;out->used=1;
}
static unsigned hash(Entry *a){
 uint64_t h=(uint64_t)(a->n*131+a->b*31+a->np*17+a->nn);
 for(int i=0;i<a->np+a->nn;i++)h=(h^a->rows[i])*UINT64_C(0x100000001b3);
 return (unsigned)(h^(h>>32)^(h>>13))&(SLOTS-1);
}
static int eq(Entry *a,Entry *b){
 return a->n==b->n&&a->b==b->b&&a->np==b->np&&a->nn==b->nn&&!memcmp(a->rows,b->rows,(a->np+a->nn)*sizeof(uint16_t));
}
static int search(W*a,int n,int b){
 if(n>b+1)return 0;
 if(contains(a,n,goal))return 1;
 if(!b||n<2)return 0;

 sort(a,n);Entry key={0};rowkey(a,n,b,&key);unsigned h=hash(&key);
 for(int j=0;j<16;j++){Entry *e=&mem[(h+j)&(SLOTS-1)];if(!e->used)break;if(eq(e,&key)){hits++;return 0;}}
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
 *e=key;return 0;
}
int main(void){
 int k;unsigned long long t;
 if(scanf("%d%d%d%llu%llu",&nr,&nc,&k,&limit,&t)!=5||nr<1||nc<1||nr+nc>12||nr*nc>36||k<0||k>20||!limit)return 2;
 nin=nr+nc;full=(UINT64_C(1)<<(nr*nc))-1;goal=t;if(!goal||goal>=full)return 2;
 for(int i=0;i<nr;i++)for(int j=0;j<nc;j++){in[i]|=UINT64_C(1)<<(i*nc+j);in[nr+j]|=UINT64_C(1)<<(i*nc+j);}
 mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int m=1;m<(1<<nin);m++){
  int n=__builtin_popcount((unsigned)m);if(n>k+1)continue;
  W a[MAX],on,off;int sz=0;for(int i=0;i<nin;i++)if(m>>i&1)a[sz++]=in[i];
  missing(a,n,&on,&off);if(on)continue;
  starts++;
  if(search(a,n,k)){printf("found %llu %llu %llu\n",nodes,hits,starts);for(int j=plen-1;j>=0;j--)printf("%d %llu %llu %llu\n",path[j].op,(unsigned long long)path[j].a,(unsigned long long)path[j].b,(unsigned long long)path[j].z);return 0;}
 }
 printf("none %llu %llu %llu\n",nodes,hits,starts);free(mem);return 0;
}
