/* Untrusted upper-bound search; Python independently audits full truth tables.
 * Evaluate 28 two-hot rows first. Exact graph equality requires all 256 rows.
 * Build a hash index of target relabelings, then enumerate nearby gate DAGs.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 8
#define G 20
#define CAP (1u<<23)
typedef struct {uint32_t key,id,perm;} Entry;
typedef struct {int a,b,o;} Gate;
static Entry *table;
static uint32_t root[N], target[4096];
static int best[4096], m, seed, live, pi[N], edge[N][N];
static Gate g[G];
static uint64_t probes, hits, accepted;
static uint32_t mix(uint32_t x){x^=x>>16;x*=0x7feb352du;x^=x>>15;x*=0x846ca68bu;return x^(x>>16);}
static Entry *lookup(uint32_t x){
 uint32_t i=mix(x)&(CAP-1);
 while(table[i].key && table[i].key!=x)i=(i+1)&(CAP-1);
 return table+i;
}
static void permute(int k,unsigned used,int id){
 if(k==N){
  uint32_t v=0,p=0;
  for(int i=0;i<N;i++){
   p|=(uint32_t)pi[i]<<(3*i);
   for(int j=i+1;j<N;j++)
    if((target[id]>>edge[i][j])&1u)v|=1u<<edge[pi[i]][pi[j]];
  }
  Entry *e=lookup(v);
  if(!e->key)*e=(Entry){v,(uint32_t)id,p};
  return;
 }
 for(int i=0;i<N;i++)if(!(used>>i&1u)){pi[k]=i;permute(k+1,used|(1u<<i),id);}
}
static int audit(uint32_t x){
 // All 256 assignments, independent of the two-hot bitset calculation.
 uint64_t w[N+G][4]={{0}}, want[4]={0};
 for(int r=0;r<256;r++){
  for(int i=0;i<N;i++)if(r>>i&1)w[i][r>>6]|=UINT64_C(1)<<(r&63);
  int ok=0;
  for(int i=0;i<N&&!ok;i++)if(r>>i&1)
   for(int j=i+1;j<N;j++)if((r>>j&1)&&(x>>edge[i][j]&1u)){ok=1;break;}
  if(ok)want[r>>6]|=UINT64_C(1)<<(r&63);
 }
 for(int i=0;i<m;i++)for(int j=0;j<4;j++)
  w[N+i][j]=g[i].o?(w[g[i].a][j]|w[g[i].b][j]):(w[g[i].a][j]&w[g[i].b][j]);
 return memcmp(w[N+m-1],want,sizeof want)==0;
}
static void check(void){
 uint32_t w[N+G];
 memcpy(w,root,sizeof root);
 for(int i=0;i<m;i++)w[N+i]=g[i].o?(w[g[i].a]|w[g[i].b]):(w[g[i].a]&w[g[i].b]);
 uint32_t x=w[N+m-1];
 probes++;
 if(!x)return;
 Entry *e=lookup(x);
 if(e->key!=x||best[e->id]<=m)return;
 hits++;
 if(!audit(x))return;
 best[e->id]=m;accepted++;
 printf("%d %u %u %d",seed,e->id,e->perm,m);
 for(int i=0;i<m;i++)printf(" %d %d %d",g[i].a,g[i].b,g[i].o);
 puts("");fflush(stdout);
}
static int edits(int j,Gate *v){
 Gate old=g[j];int n=0;
 v[n++]=(Gate){old.a,old.b,old.o^1};
 for(int k=0;k<N+j;k++)if(k!=old.a&&k!=old.b){
  v[n++]=(Gate){k,old.b,old.o};v[n++]=(Gate){old.a,k,old.o};
 }
 return n;
}
int main(int argc,char **argv){
 if(argc!=4)return 2;
 int depth=atoi(argv[3]);if(depth<0||depth>2)return 2;
 FILE *f=fopen(argv[1],"r");if(!f)return 2;
 if(fscanf(f,"%d",&live)!=1||live<1||live>160){fclose(f);return 2;}
 for(int i=0;i<live;i++)if(fscanf(f,"%u",&target[i])!=1||!target[i]||target[i]>=(1u<<28)){fclose(f);return 2;}
 fclose(f);table=calloc(CAP,sizeof *table);if(!table)return 2;
 for(int i=0,k=0;i<N;i++)for(int j=i+1;j<N;j++,k++){edge[i][j]=edge[j][i]=k;root[i]|=1u<<k;root[j]|=1u<<k;}
 for(int i=0;i<live;i++){best[i]=G+1;permute(0,0,i);}
 f=fopen(argv[2],"r");if(!f)return 2;
 while(fscanf(f,"%d%d",&seed,&m)==2){
  if(m<1||m>G||seed<0)return 2;
  for(int i=0;i<m;i++)if(fscanf(f,"%d%d%d",&g[i].a,&g[i].b,&g[i].o)!=3||
   g[i].a<0||g[i].a>=N+i||g[i].b<0||g[i].b>=N+i||
   g[i].a==g[i].b||(g[i].o!=0&&g[i].o!=1))return 2;
  check();
  if(!depth)continue;
  for(int i=0;i<m;i++){
   Gate old=g[i],v[2*(N+G)+1];int vn=edits(i,v);
   for(int a=0;a<vn;a++){
    g[i]=v[a];check();
    if(depth<2)continue;
    for(int j=i+1;j<m;j++){
     Gate orig=g[j],u[2*(N+G)+1];int un=edits(j,u);
     for(int b=0;b<un;b++){g[j]=u[b];check();}
     g[j]=orig;
    }
   }
   g[i]=old;
  }
 }
 fprintf(stderr,"probes=%llu twohot_hits=%llu improvements=%llu\n",
 (unsigned long long)probes,(unsigned long long)hits,(unsigned long long)accepted);
 fclose(f);free(table);return 0;
}
