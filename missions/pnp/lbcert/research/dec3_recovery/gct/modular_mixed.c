/* Exact finite-field necessary conditions on two simple-root and one
 * double-root trinomials, with exponent residues allowed to repeat.
 * Projective (D,T) normalizes the two simple-arm initial moments.
 * Research only: no unrestricted theorem or Lean receipt. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
typedef struct {int a,b,c,s,e,f;} Arm;
typedef struct {uint64_t key;int a,b,c;} Item;
static int P,inv[128],ifact[15];
static int mod(int x){int a=x%P;return a<0?a+P:a;}
static void moments(Arm a,int D,int T,int double_root,int *r){
 int m[15]={0};m[1]=double_root?0:D;m[2]=double_root?1:T;
 for(int i=3;i<15;i++)m[i]=mod(a.s*m[i-1]-a.e*m[i-2]+a.f*m[i-3]);
 for(int i=0;i<15;i++)r[i]=mod(m[i]*ifact[i]);
}
static int cube(const int *a,int k,int start){
 int r=0;
 for(int i=start;i<=k-2*start;i++)
  for(int j=start;j<=k-i-start;j++)r+=a[i]*a[j]*a[k-i-j];
 return mod(r);
}
static uint64_t key(const int *a,int n){uint64_t z=0;for(int i=0;i<n;i++)z=z*(uint64_t)P+a[i];return z;}
static int compare(const void*a,const void*b){uint64_t x=((const Item*)a)->key,y=((const Item*)b)->key;return (x>y)-(x<y);}
static Item *db;static int N;
static unsigned long long pairs,projective,nonzero6,zero6,zero6_allzero,match3,match8,nonzeroD,nonzeroDmatch,degenerate;
static void test(Arm x,Arm y,int D,int T){
 projective++;int a[15],b[15],g[8];
 moments(x,D,T,0,a);moments(y,D,T,0,b);
 /* The two simple-root normalized arms must agree through m3. */
 if(a[3]!=b[3]){fprintf(stderr,"m3 mismatch\n");exit(3);}
 int f=mod(cube(a,6,1)-cube(b,6,1));
 if(!f){
  zero6++;
  for(int k=7;k<=14;k++)if(cube(a,k,1)!=cube(b,k,1))return;
  zero6_allzero++;return;
 }
 nonzero6++;if(D)nonzeroD++;
 for(int k=7;k<=9;k++)g[k-7]=mod((cube(a,k,1)-cube(b,k,1))*inv[f]);
 /* First three normalized jets uniquely determine the third arm's
  * elementary symmetric polynomials for P>14, including multiplicities.
  * The table is only used as an accelerator; all eight are compared. */
 uint64_t q=key(g,3);int l=0,r=N;
 while(l<r){int m=(l+r)/2;if(db[m].key<q)l=m+1;else r=m;}
 if(l==N||db[l].key!=q)return;
 match3++;
 for(int k=10;k<=14;k++)g[k-7]=mod((cube(a,k,1)-cube(b,k,1))*inv[f]);
 for(int i=l;i<N&&db[i].key==q;i++){
  Arm z={db[i].a,db[i].b,db[i].c,mod(db[i].a+db[i].b+db[i].c),mod(db[i].a*db[i].b+db[i].a*db[i].c+db[i].b*db[i].c),mod(db[i].a*db[i].b*db[i].c)};
  int c[15];moments(z,0,0,1,c);int lead=cube(c,6,2),ok=1;
  for(int k=7;k<=14;k++)if(g[k-7]!=mod(cube(c,k,2)*inv[lead])){ok=0;break;}
  if(ok){match8++;if(D)nonzeroDmatch++;
   if(match8<=30)printf("match %d %d %d | %d %d %d | %d %d %d | %d %d\n",x.a,x.b,x.c,y.a,y.b,y.c,z.a,z.b,z.c,D,T);
  }
 }
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 P=atoi(argv[1]);if(P<17||P>97)return 2;
 for(int i=1;i<P;i++){for(int j=1;j<P;j++)if(mod(i*j)==1){inv[i]=j;break;}if(!inv[i])return 2;}
 ifact[0]=1;for(int i=1;i<15;i++)ifact[i]=mod(ifact[i-1]*inv[i]);
 N=P*(P+1)*(P+2)/6;db=calloc((size_t)N,sizeof *db);Arm *arms=calloc((size_t)N,sizeof *arms);if(!db||!arms)return 2;
 int n=0;for(int a=0;a<P;a++)for(int b=a;b<P;b++)for(int c=b;c<P;c++){
  Arm z={a,b,c,mod(a+b+c),mod(a*b+a*c+b*c),mod(a*b*c)};arms[n]=z;
  int s[15],v[3];moments(z,0,0,1,s);int lead=cube(s,6,2);
  for(int k=7;k<=9;k++)v[k-7]=mod(cube(s,k,2)*inv[lead]);
  db[n++]=(Item){key(v,3),a,b,c};
 }
 if(n!=N)return 3;
 qsort(db,(size_t)N,sizeof *db,compare);
 /* Translate all arms together so some exponent of first arm is zero.
  * The normalized pair can be swapped; we don't need this symmetry. */
 for(int i=0;i<N&&arms[i].a==0;i++)for(int j=0;j<N;j++){
  Arm x=arms[i],y=arms[j];pairs++;
  int d=mod(x.s-y.s),t=mod(x.e-y.e);
  if(d)test(x,y,1,mod(t*inv[d]));
  else if(t)test(x,y,0,1);
  else{
   degenerate++;for(int T=0;T<P;T++)test(x,y,1,T);test(x,y,0,1);
  }
 }
 printf("P=%d pairs=%llu projective=%llu degenerate=%llu nonzero6=%llu zero6=%llu zero6_allzero=%llu match3=%llu match8=%llu nonzeroD=%llu nonzeroDmatch=%llu\n",P,pairs,projective,degenerate,nonzero6,zero6,zero6_allzero,match3,match8,nonzeroD,nonzeroDmatch);
 free(arms);free(db);return 0;
}
