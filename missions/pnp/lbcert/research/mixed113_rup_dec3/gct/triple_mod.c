/* Affine-line test for the normalized cubes of triple-root tetranomials.
 * All exponent residues (including repeats) are retained. No formal claim. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef struct {unsigned char exp[4],j[13];} Arm;
typedef struct {uint64_t key;unsigned idx;} Entry;
static int p,iv[128],fac[22];
static Arm *a;static Entry *db;static int n;
static int mod(int x){int r=x%p;return r<0?r+p:r;}
static void series(int *x,unsigned char*j){
 int ch[5]={1,0,0,0,0},m[16]={0},s[16]={0};m[3]=1;
 for(int i=0;i<4;i++)for(int k=i+1;k>=1;k--)ch[k]=mod(ch[k]-x[i]*ch[k-1]);
 for(int k=4;k<16;k++){int z=0;for(int i=1;i<=4;i++)z-=ch[i]*m[k-i];m[k]=mod(z);}
 for(int k=3;k<16;k++)s[k]=mod(m[k]*fac[k]);
 for(int k=9;k<=21;k++){
  int v=0;
  for(int i=3;i<=k-6;i++)for(int h=3;h<=k-i-3;h++)v+=s[i]*s[h]*s[k-i-h];
  j[k-9]=mod(216*mod(v));
 }
}
static uint64_t key(const unsigned char *x){uint64_t k=0;for(int i=1;i<=4;i++)k=k*(unsigned)p+x[i];return k;}
static int cmp(const void*x,const void*y){uint64_t a0=((const Entry*)x)->key,b0=((const Entry*)y)->key;return(a0>b0)-(a0<b0);}
static unsigned long long pairs[2],tries[2],prefix[2],match[2],equalkey;
static void test(int i,int j,int kind){
 pairs[kind]++;
 for(int l=2;l<p;l++){
  tries[kind]++;
  unsigned char v[13];v[0]=1;
  for(int k=1;k<=4;k++)v[k]=mod(a[i].j[k]+l*(a[j].j[k]-a[i].j[k]));
  uint64_t z=key(v);int lo=0,hi=n;
  while(lo<hi){int k=(lo+hi)/2;if(db[k].key<z)lo=k+1;else hi=k;}
  if(lo==n||db[lo].key!=z)continue;
  prefix[kind]++;
  for(int k=5;k<13;k++)v[k]=mod(a[i].j[k]+l*(a[j].j[k]-a[i].j[k]));
  for(int k=lo;k<n&&db[k].key==z;k++)if(!memcmp(v,a[db[k].idx].j,13)){
   match[kind]++;
   if(match[kind]<=12){printf("match kind=%d lambda=%d ",kind,l);int b[3]={i,j,(int)db[k].idx};for(int q=0;q<3;q++)printf("[%d,%d,%d,%d]",a[b[q]].exp[0],a[b[q]].exp[1],a[b[q]].exp[2],a[b[q]].exp[3]);puts("");}
  }
 }
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 p=atoi(argv[1]);if(p<23||p>97)return 2;
 for(int i=1;i<p;i++){for(int k=1;k<p;k++)if(mod(i*k)==1){iv[i]=k;break;}if(!iv[i])return 2;}
 fac[0]=1;for(int i=1;i<22;i++)fac[i]=mod(fac[i-1]*iv[i]);
 n=p*(p+1)*(p+2)*(p+3)/24;a=calloc((size_t)n,sizeof *a);db=calloc((size_t)n,sizeof *db);if(!a||!db)return 3;
 int t=0;
 for(int i=0;i<p;i++)for(int j=i;j<p;j++)for(int k=j;k<p;k++)for(int l=k;l<p;l++){
  int x[4]={i,j,k,l};for(int q=0;q<4;q++)a[t].exp[q]=(unsigned char)x[q];
  series(x,a[t].j);if(a[t].j[0]!=1||a[t].j[1]!=mod(3*(i+j+k+l)*iv[4]))return 4;
  db[t]=(Entry){key(a[t].j),(unsigned)t};t++;
 }
 if(t!=n)return 5;
 qsort(db,(size_t)n,sizeof *db,cmp);
 for(int i=1;i<n;i++)if(db[i].key==db[i-1].key)equalkey++;
 /* Any affine dependence among distinct normalized jets can be mapped
  * by common exponent translation to mean=0 for the first. If some
  * pair of means differs, scale so the second first-jet is 1. Else all
  * first-jets vanish, and an arbitrary pair suffices. */
 for(int i=0;i<n;i++)if(a[i].j[1]==0)for(int j=0;j<n;j++){
  if(a[j].j[1]==1)test(i,j,1);
  else if(a[j].j[1]==0&&j>i)test(i,j,0);
 }
 printf("p=%d arms=%d equalkey=%llu same_pairs=%llu same_tries=%llu same_prefix=%llu same_matches=%llu diff_pairs=%llu diff_tries=%llu diff_prefix=%llu diff_matches=%llu\n",p,n,equalkey,pairs[0],tries[0],prefix[0],match[0],pairs[1],tries[1],prefix[1],match[1]);
 free(db);free(a);return 0;
}
