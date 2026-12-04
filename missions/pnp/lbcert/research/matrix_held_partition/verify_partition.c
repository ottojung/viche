/* Independent checker for a finite, closed exclusion-state certificate.
 * No solver or memo search implementation is called. Check every state
 * and every root, including all unary and binary operand-retention choices.
 * All states represent proper distinct 25-bit wire functions. We use a
 * sorted dictionary with collision-free 128-bit keys, checked on decode.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAX 12
#define MAXD 4096
#define MAXB 13
static uint64_t FULL;
typedef uint64_t W;
typedef unsigned __int128 Key;
typedef struct{Key *keys;uint32_t len;} Group;
static Group g[MAXB+1][MAXB+1][MAX+1];
static W dict[MAXD],in[MAX],goal;
static unsigned nd,K,nr,nc,nin;
static unsigned long long states,edges,lookups,roots,pruned;
static FILE *f;
static void fail(const char *s){fprintf(stderr,"invalid: %s\n",s);exit(1);}
static unsigned byte(void){int c=fgetc(f);if(c==EOF)fail("truncated");return (unsigned)c;}
static uint32_t uintle(unsigned n){uint32_t a=0;for(unsigned i=0;i<n;i++)a|=(uint32_t)byte()<<(8*i);return a;}
static uint64_t uint64le(void){uint64_t a=0;for(unsigned i=0;i<8;i++)a|=(uint64_t)byte()<<(8*i);return a;}
static Key varint(unsigned *left){
 Key a=0;unsigned shift=0,c;
 do{
  if(!*left||shift>=126)fail("varint length");
  (*left)--;c=byte();a|=(Key)(c&127)<<shift;shift+=7;
 }while(c&128);
 if(shift>7&&!(c&127))fail("noncanonical varint");
 return a;
}
static void decode(Key key,W *a,unsigned n){
 for(unsigned i=n;i>0;i--){a[i-1]=dict[key%nd];key/=nd;}
 if(key)fail("key overflow");
 for(unsigned i=0;i<n;i++)if(!a[i]||a[i]==FULL||(i&&a[i-1]>=a[i]))fail("state order");
}
static void load(void){
 if(byte()!='M'||byte()!='C'||byte()!='0'||byte()!='1')fail("magic");
 if(byte()!=nr||byte()!=nc||uint64le()!=goal||uintle(2)!=K)fail("target or budget");
 nd=uintle(2);unsigned groups=uintle(2);
 if(!nd||nd>MAXD||!groups||groups>(MAXB+1)*(MAXB+1)*MAX)fail("dictionary or group count");
 for(unsigned i=0;i<nd;i++){dict[i]=uint64le();if(!dict[i]||dict[i]>=FULL||(i&&dict[i-1]>=dict[i]))fail("dictionary order");}
 for(unsigned j=0;j<groups;j++){
  unsigned b=byte(),u=byte(),n=byte();uint32_t len=uintle(4),left=uintle(4);
  if(u||b>K||!n||n>MAX||n>b+1||!len||len>1000000||!left||left>16000000)fail("group header");
  Group *s=&g[b][u][n];if(s->keys)fail("duplicate group");
  s->len=len;s->keys=malloc((size_t)len*sizeof(Key));if(!s->keys)fail("memory");
  Key last=0;
  for(unsigned i=0;i<len;i++){
   Key delta=varint(&left),key=last+delta;
   if((i&&key<=last)||key<last)fail("key order");
   W a[MAX];decode(key,a,n);s->keys[i]=key;last=key;
  }
  if(left)fail("group length");
  states+=len;if(states>2000000)fail("state count");
 }
 if(fgetc(f)!=EOF)fail("trailing bytes");
}
static int id(W x){
 unsigned l=0,r=nd;
 while(l<r){unsigned m=l+(r-l)/2;if(dict[m]<x)l=m+1;else r=m;}
 return l<nd&&dict[l]==x?(int)l:-1;
}
static int has(W *a,unsigned n,unsigned b,unsigned u){
 if(n>MAX)return 0;
 Group *s=&g[b][u][n];if(!s->len)return 0;
 W w[MAX];memcpy(w,a,n*sizeof(W));
 for(unsigned i=1;i<n;i++)for(unsigned j=i;j&&w[j]<w[j-1];j--){W x=w[j];w[j]=w[j-1];w[j-1]=x;}
 Key k=0;
 for(unsigned i=0;i<n;i++){int j=id(w[i]);if(j<0)return 0;if(k>(~(Key)0-(unsigned)j)/nd)return 0;k=k*nd+(unsigned)j;}
 unsigned l=0,r=s->len;
 while(l<r){unsigned m=l+(r-l)/2;if(s->keys[m]<k)l=m+1;else r=m;}
 lookups++;
 return l<s->len&&s->keys[l]==k;
}
/* Independent all-pair check: for each positive row intersect the sets
 * of negative rows not yet separated by the live signals. */
static int covered(W *a,unsigned n,unsigned u){
 W pos=goal;
 while(pos){
  W p=pos&-pos;pos^=p;W remaining=FULL^goal;
  for(unsigned i=0;i<n&&remaining;i++){
   if(a[i]&p)remaining&=a[i];
   else if(u)remaining&=~a[i];
  }
  if(remaining)return 0;
 }
 return 1;
}
static int contains(W *a,unsigned n,W x){for(unsigned i=0;i<n;i++)if(a[i]==x)return 1;return 0;}
/* Independent check: enumerate every bipartition of the n live
 * inputs. No component optimization or search code is used. */
static int tree_impossible(W*a,unsigned n){
 unsigned row[36]={0};
 for(unsigned i=0;i<nr*nc;i++)for(unsigned j=0;j<n;j++)if(a[j]>>i&1)row[i]|=1u<<j;
 unsigned all=(1u<<n)-1;
 for(unsigned l=1;l<all;l+=2){
  unsigned r=all^l;int andok=1,orok=1;
  for(unsigned q=0;q<nr*nc&&andok;q++)if(!(goal>>q&1)){
   int sl=1,sr=1;
   for(unsigned p=0;p<nr*nc&&(sl||sr);p++)if(goal>>p&1){
    unsigned sep=row[p]&~row[q];if(!(sep&l))sl=0;if(!(sep&r))sr=0;
   }
   if(!sl&&!sr)andok=0;
  }
  if(andok)return 0;
  for(unsigned p=0;p<nr*nc&&orok;p++)if(goal>>p&1){
   int sl=1,sr=1;
   for(unsigned q=0;q<nr*nc&&(sl||sr);q++)if(!(goal>>q&1)){
    unsigned sep=row[p]&~row[q];if(!(sep&l))sl=0;if(!(sep&r))sr=0;
   }
   if(!sl&&!sr)orok=0;
  }
  if(orok)return 0;
 }
 return 1;
}
static int reject(W *a,unsigned n,unsigned b,unsigned u){
 if(n>b+1){pruned++;return 1;}
 if(contains(a,n,goal))return 0;
 if(!b||n<2){pruned++;return 1;}
 if(!covered(a,n,u)){pruned++;return 1;}
 if(has(a,n,b,u))return 1;
 if(!u&&n==b+1&&tree_impossible(a,n)){pruned++;return 1;}
 return 0;
}
static void verify(W *a,unsigned n,unsigned b,unsigned u){
 if(contains(a,n,goal))fail("goal in listed state");
 if(!b&&!u)return;
 if(u)for(unsigned i=0;i<n;i++){
  W z=FULL^a[i];if(contains(a,n,z))continue;
  for(unsigned keep=0;keep<2;keep++){
   W child[MAX+2];unsigned m=0;child[m++]=z;
   for(unsigned l=0;l<n;l++)if(l!=i||keep)child[m++]=a[l];
   edges++;if(!reject(child,m,b,u-1))fail("uncovered unary transition");
  }
 }
 if(b)for(unsigned i=0;i<n;i++)for(unsigned j=i+1;j<n;j++){
  W z[2]={a[i]&a[j],a[i]|a[j]};
  for(unsigned op=0;op<2;op++){
   if(!z[op]||z[op]==FULL||contains(a,n,z[op]))continue;
   for(unsigned keep=0;keep<4;keep++){
    W child[MAX+2];unsigned m=0;child[m++]=z[op];
    for(unsigned l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))child[m++]=a[l];
    edges++;if(!reject(child,m,b-1,u))fail("uncovered binary transition");
   }
  }
 }
}
int main(int argc,char **argv){
 if(argc!=6)return 2;
 nr=(unsigned)strtoul(argv[1],NULL,10);nc=(unsigned)strtoul(argv[2],NULL,10);
 if(nr<2||nc<2||nr+nc>MAX||nr*nc>36)return 2;
 nin=nr+nc;FULL=(UINT64_C(1)<<(nr*nc))-1;
 goal=(W)strtoull(argv[3],NULL,10);K=(unsigned)strtoul(argv[4],NULL,10);
 if(!goal||goal>=FULL||K>MAXB)return 2;
 f=fopen(argv[5],"rb");if(!f)return 2;
 load();fclose(f);
 for(unsigned i=0;i<nr;i++)for(unsigned j=0;j<nc;j++){in[i]|=UINT64_C(1)<<(nc*i+j);in[nr+j]|=UINT64_C(1)<<(nc*i+j);}
 unsigned u=0;
 for(unsigned b=0;b<=K;b++){
  for(unsigned n=1;n<=MAX;n++){
   Group *s=&g[b][u][n];
   for(unsigned i=0;i<s->len;i++){
    W a[MAX];decode(s->keys[i],a,n);
    verify(a,n,b,u);
   }
  }
  for(unsigned mask=1;mask<(1u<<nin);mask++){
   W a[MAX];unsigned n=0;for(unsigned i=0;i<nin;i++)if(mask>>i&1)a[n++]=in[i];
   roots++;if(!reject(a,n,b,u))fail("uncovered root");
  }
 }
 printf("verified states=%llu edges=%llu roots=%llu lookups=%llu pruned=%llu\n",states,edges,roots,lookups,pruned);
 return 0;
}
