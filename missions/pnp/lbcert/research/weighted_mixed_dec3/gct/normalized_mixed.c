/* Mixed-root normalized difference certificate, valid at primes p>14
 * where the normalized simple-arm second moment is integral.
 * Allows repeated exponent residues; never discards coincident supports.
 * Computational obstruction, not formal Lean receipt. */
#define main original_main
#include "modular_mixed.c"
#undef main
static unsigned long long compatible, normalized_trials, normalized_matches, normalized_prefix, unequal_z;
static void convolution(const int *a,const int *b,int *c) {
 for(int i=0;i<15;i++){int r=0;for(int j=0;j<=i;j++)r+=a[j]*b[i-j];c[i]=mod(r);}
}
static void normalized(Arm x,Arm y,int T){
 int a[15],b[15],aa[15],ab[15],bb[15],q[15],prod[7]={0},ax[4]={1,-x.s,x.e,-x.f},ay[4]={1,-y.s,y.e,-y.f};
 moments(x,1,T,0,a); moments(y,1,T,0,b);
 if(a[3]!=b[3])exit(3);
 /* Unnormalized congruence implies the two simple-arm series coincide
  * through order 12 since their t^1 leading coefficient is a unit. */
 for(int j=0;j<=12;j++)if(a[j]!=b[j])return;
 compatible++;
 convolution(a,a,aa);convolution(a,b,ab);convolution(b,b,bb);
 for(int i=0;i<15;i++)q[i]=mod(aa[i]+ab[i]+bb[i]);
 for(int i=0;i<4;i++)for(int j=0;j<4;j++)prod[i+j]=mod(prod[i+j]+ax[i]*ay[j]);
 for(int R=0;R<P;R++){
  normalized_trials++;
  int m[15]={0},k[15],v[15],r[8];m[4]=1;m[5]=R;
  for(int i=6;i<15;i++){int s=0;for(int j=1;j<=6;j++)s-=prod[j]*m[i-j];m[i]=mod(s);}
  for(int i=0;i<15;i++)k[i]=mod(m[i]*ifact[i]);
  convolution(k,q,v);
  if(v[6]!=inv[8])exit(4);
  for(int i=0;i<8;i++)r[i]=mod(8*v[i+7]);
  uint64_t key3=key(r,3);int l=0,h=N;
  while(l<h){int j=(l+h)/2;if(db[j].key<key3)l=j+1;else h=j;}
  if(l==N||db[l].key!=key3)continue;
  normalized_prefix++;
  for(int j=l;j<N&&db[j].key==key3;j++){
   int a0=db[j].a,b0=db[j].b,c0=db[j].c;
   Arm z={a0,b0,c0,mod(a0+b0+c0),mod(a0*b0+a0*c0+b0*c0),mod(a0*b0*c0)};
   int g[15];moments(z,0,0,1,g);int ok=1;
   for(int i=7;i<=14;i++)if(v[i]!=cube(g,i,2)){ok=0;break;}
   if(ok){normalized_matches++;if(a0!=b0||b0!=c0)unequal_z++;
    if(normalized_matches<=50)printf("match %d %d %d | %d %d %d | %d %d %d | T=%d R=%d\n",x.a,x.b,x.c,y.a,y.b,y.c,z.a,z.b,z.c,T,R);
   }
  }
 }
}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 P=atoi(argv[1]);if(P<17||P>97)return 2;
 for(int i=1;i<P;i++){for(int j=1;j<P;j++)if(mod(i*j)==1){inv[i]=j;break;}if(!inv[i])return 2;}
 ifact[0]=1;for(int i=1;i<15;i++)ifact[i]=mod(ifact[i-1]*inv[i]);
 N=P*(P+1)*(P+2)/6;db=calloc((size_t)N,sizeof *db);Arm *arms=calloc((size_t)N,sizeof *arms);if(!db||!arms)return 2;
 int n=0;for(int a=0;a<P;a++)for(int b=a;b<P;b++)for(int c=b;c<P;c++){
  Arm z={a,b,c,mod(a+b+c),mod(a*b+a*c+b*c),mod(a*b*c)};arms[n]=z;
  int s[15],v[3];moments(z,0,0,1,s);
  for(int j=0;j<3;j++)v[j]=mod(8*cube(s,j+7,2));
  db[n++]=(Item){key(v,3),a,b,c};
 }
 qsort(db,(size_t)N,sizeof *db,compare);
 for(int i=0;i<N&&arms[i].a==0;i++)for(int j=0;j<N;j++){
  Arm x=arms[i],y=arms[j];int d=mod(x.s-y.s),t=mod(x.e-y.e);
  if(d)normalized(x,y,mod(t*inv[d]));
  else if(!t)for(int T=0;T<P;T++)normalized(x,y,T);
 }
 printf("P=%d compatible=%llu normalized_trials=%llu prefix=%llu matches=%llu unequal_z=%llu\n",P,compatible,normalized_trials,normalized_prefix,normalized_matches,unequal_z);
 free(arms);free(db);return 0;
}
