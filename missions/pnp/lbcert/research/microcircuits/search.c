/* Untrusted exact monotone circuit search over full truth tables, n<=5.
 * Exact-key failure cache; directional separation over all opposite-label
 * pairs. Record a concrete gate path only on constructive success. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 16
#define NS 8192
#define MAP (1u<<15)
#define SLOTS (1u<<19)
typedef uint32_t W;
typedef uint16_t Id;
typedef struct{Id a[MAX];uint8_t n,k,used;} Entry;
static Entry *mem;
static W vals[NS],goal,full,inputs[5];
static uint64_t sep[NS][4],all[4];
static Id map[MAP],gidx;
static int nv,n,nb;
static unsigned long long nodes,hits,limit;
static struct {W a,b,z;char op;} path[MAX];
static unsigned htable(W t){return (t*0x9e3779b1u^(t>>16))&(MAP-1);}
static Id lookup(W t){
 unsigned h=htable(t);while(map[h]&&vals[map[h]-1]!=t)h=(h+1)&(MAP-1);
 if(!map[h]){fprintf(stderr,"nonmonotone generated signal\n");exit(2);}
 return map[h]-1;
}
static void gen(int m,W *dest,int *len){
 if(m==0){dest[0]=0;dest[1]=1;*len=2;return;}
 W *lo=malloc(NS*sizeof(W));int l;gen(m-1,lo,&l);*len=0;
 for(int i=0;i<l;i++)for(int j=0;j<l;j++)if((lo[i]&lo[j])==lo[i])dest[(*len)++]=lo[i]|(lo[j]<<(1<<(m-1)));
 free(lo);
}
static unsigned hash(Id*a,int m,int k){
 uint32_t h=(uint32_t)(m*131+k);for(int i=0;i<m;i++)h=(h^a[i])*16777619u;h^=h>>16;return h&(SLOTS-1);
}
static int cut(Id*a,int m){
 uint64_t c[4]={0};
 for(int j=0;j<m;j++)for(int i=0;i<nb;i++)c[i]|=sep[a[j]][i];
 for(int i=0;i<nb;i++)if(c[i]!=all[i])return 0;
 return 1;
}
static int rec(Id*a,int m,int k,int depth){
 for(int i=1;i<m;i++){Id v=a[i];int j=i;while(j&&a[j-1]>v){a[j]=a[j-1];j--;}a[j]=v;}
 for(int i=0;i<m;i++)if(a[i]==gidx)return 1;
 if(!k||m>k+1||m<2||!cut(a,m))return 0;
 unsigned s=hash(a,m,k);
 for(unsigned i=0;i<16;i++){
  Entry*e=&mem[(s+i)&(SLOTS-1)];if(!e->used)break;
  if(e->n==m&&e->k==k&&!memcmp(e->a,a,m*sizeof(Id))){hits++;return 0;}
 }
 if(++nodes>limit){printf("limit %llu %llu\n",nodes,hits);exit(0);}
 for(int i=0;i<m;i++)for(int j=i+1;j<m;j++){
  W x=vals[a[i]],y=vals[a[j]],zs[2]={x&y,x|y};
  for(int op=0;op<2;op++){
   Id z=lookup(zs[op]);if(!zs[op]||zs[op]==full)continue;
   int exists=0;for(int l=0;l<m;l++)if(a[l]==z)exists=1;
   if(exists)continue;
   for(int keep=0;keep<4;keep++){
    Id child[MAX];int sz=1;child[0]=z;
    for(int l=0;l<m;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))child[sz++]=a[l];
    if(sz<=k&&rec(child,sz,k-1,depth+1)){
     path[depth].a=x;path[depth].b=y;path[depth].z=zs[op];path[depth].op=op?'o':'a';
     return 1;
    }
   }
  }
 }
 Entry*e=&mem[s];for(unsigned i=0;i<16;i++){Entry*v=&mem[(s+i)&(SLOTS-1)];if(!v->used){e=v;break;}}
 e->used=1;e->n=m;e->k=k;memcpy(e->a,a,m*sizeof(Id));return 0;
}
int main(void){
 int k;
 if(scanf("%d %d %llu %x",&n,&k,&limit,&goal)!=4||n<1||n>5||k<0||k>14||!limit)return 2;
 int rows=1<<n;full=rows==32?UINT32_MAX:((1u<<rows)-1);
 if(!goal||goal==full||(goal&~full))return 2;
 gen(n,vals,&nv);for(int i=0;i<nv;i++){unsigned s=htable(vals[i]);while(map[s])s=(s+1)&(MAP-1);map[s]=i+1;}
 gidx=lookup(goal);
 int np=0;
 for(int p=0;p<rows;p++)if(goal>>p&1)for(int q=0;q<rows;q++)if(!(goal>>q&1)){
  uint64_t bit=1ull<<(np%64);int word=np/64;
  all[word]|=bit;for(int i=0;i<nv;i++)if((vals[i]>>p&1)&&!(vals[i]>>q&1))sep[i][word]|=bit;np++;
 }
 nb=(np+63)/64;mem=calloc(SLOTS,sizeof(Entry));if(!mem)return 3;
 for(int i=0;i<n;i++)for(int r=0;r<rows;r++)if(r>>i&1)inputs[i]|=1u<<r;
 for(int m=1;m<(1<<n);m++){
  Id a[MAX];int sz=0;for(int i=0;i<n;i++)if(m>>i&1)a[sz++]=lookup(inputs[i]);
  if(sz<=k+1&&rec(a,sz,k,0)){
   printf("found %llu %llu\n",nodes,hits);
   for(int j=0;j<k&&path[j].op;j++){printf("%c %x %x %x\n",path[j].op,path[j].a,path[j].b,path[j].z);if(path[j].z==goal)break;}
   return 0;
  }
 }
 printf("none %llu %llu\n",nodes,hits);free(mem);return 0;
}
