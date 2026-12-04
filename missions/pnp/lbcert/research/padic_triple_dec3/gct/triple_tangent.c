/* Finite-field tangent and quadratic obstruction for the graph of
 * normalized cube jets of a triple-root tetranomial.
 * Treats first four jets as independent affine coordinates. */
#define main triple_main
#include "triple_mod.c"
#undef main
typedef struct {int v[3];} Jet;
static Jet add(Jet a,Jet b){Jet z;for(int i=0;i<3;i++)z.v[i]=mod(a.v[i]+b.v[i]);return z;}
static Jet neg(Jet a){Jet z;for(int i=0;i<3;i++)z.v[i]=mod(-a.v[i]);return z;}
static Jet scale(Jet a,int b){Jet z;for(int i=0;i<3;i++)z.v[i]=mod(a.v[i]*b);return z;}
static Jet mul(Jet a,Jet b){Jet z;for(int i=0;i<3;i++){int r=0;for(int j=0;j<=i;j++)r+=a.v[j]*b.v[i-j];z.v[i]=mod(r);}return z;}
static Jet cubej(Jet *a,int k){Jet r={{0,0,0}};for(int i=0;i<=k;i++)for(int j=0;j<=k-i;j++)r=add(r,mul(mul(a[i],a[j]),a[k-i-j]));return r;}
static int fact[22];
static void graph(const unsigned char*base,const int*d,Jet*out){
 Jet a[13]={0},h[13]={0},q[5]={0};a[0].v[0]=h[0].v[0]=q[0].v[0]=1;
 for(int k=1;k<=4;k++){
  Jet v={{base[k],d[k-1],0}};a[k]=scale(add(v,neg(cubej(a,k))),iv[3]);
  h[k]=scale(a[k],mod(fact[k+3]*iv[6]));
  Jet s={{0,0,0}};for(int i=1;i<=k;i++)s=add(s,mul(h[i],q[k-i]));q[k]=neg(s);
 }
 for(int k=5;k<13;k++){
  Jet r={{0,0,0}};for(int i=1;i<=4;i++)r=add(r,mul(q[i],h[k-i]));h[k]=neg(r);
  a[k]=scale(h[k],mod(6*fac[k+3]));
 }
 for(int k=0;k<13;k++){out[k]=cubej(a,k);if(out[k].v[0]!=base[k]){fprintf(stderr,"base reconstruction failed %d\n",k);exit(4);}}
 for(int k=1;k<=4;k++)if(out[k].v[1]!=d[k-1]||out[k].v[2]!=0)exit(5);
}
typedef struct {int jac[8][4],quad[8][10];} Deriv;
static void deriv(const Arm*x,Deriv*r){
 int d[4]={0};Jet j[13];
 for(int i=0;i<4;i++){
  d[i]=1;graph(x->j,d,j);d[i]=0;
  for(int k=0;k<8;k++){r->jac[k][i]=j[k+5].v[1];r->quad[k][i]=j[k+5].v[2];}
 }
 int at=4;for(int i=0;i<4;i++)for(int l=i+1;l<4;l++){
  d[i]=d[l]=1;graph(x->j,d,j);d[i]=d[l]=0;
  for(int k=0;k<8;k++)r->quad[k][at]=mod(j[k+5].v[2]-r->quad[k][i]-r->quad[k][l]);
  at++;
 }
}
static int direction(const Deriv*r,const int*d){
 int v[10];for(int i=0;i<4;i++)v[i]=mod(d[i]*d[i]);
 int z=4;for(int i=0;i<4;i++)for(int j=i+1;j<4;j++)v[z++]=mod(d[i]*d[j]);
 for(int k=0;k<8;k++){int s=0;for(int i=0;i<10;i++)s+=v[i]*r->quad[k][i];if(mod(s))return 0;}return 1;
}
static int tangent(const Arm*x,const Arm*y,const Deriv*r){
 int d[4];for(int i=0;i<4;i++)d[i]=mod(y->j[i+1]-x->j[i+1]);
 for(int k=0;k<8;k++){int s=0;for(int i=0;i<4;i++)s+=d[i]*r->jac[k][i];if(mod(s-y->j[k+5]+x->j[k+5]))return 0;}
 return 1;
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 p=atoi(argv[1]);if(p<23||p>97)return 2;
 for(int i=1;i<p;i++){for(int k=1;k<p;k++)if(mod(i*k)==1){iv[i]=k;break;}if(!iv[i])return 2;}
 fac[0]=fact[0]=1;for(int i=1;i<22;i++){fac[i]=mod(fac[i-1]*iv[i]);fact[i]=mod(fact[i-1]*i);}
 n=p*(p+1)*(p+2)*(p+3)/24;a=calloc((size_t)n,sizeof *a);if(!a)return 3;
 int t=0;for(int i=0;i<p;i++)for(int j=i;j<p;j++)for(int k=j;k<p;k++)for(int l=k;l<p;l++){
  int x[4]={i,j,k,l};for(int q=0;q<4;q++)a[t].exp[q]=x[q];series(x,a[t].j);t++;
 }
 unsigned long long pairs=0,secants=0,secants_nonconstant=0,dirs=0,iso=0,iso_nonconstant=0,bases=0;
 for(int i=0;i<n;i++)if(a[i].j[1]==0){
  Deriv r;deriv(&a[i],&r);bases++;
  for(int j=0;j<n;j++)if(i!=j&&(a[j].j[1]==0||a[j].j[1]==1)){
   pairs++;
   if(tangent(&a[i],&a[j],&r)){
    secants++;
    int constant=a[i].exp[0]==a[i].exp[3]&&a[j].exp[0]==a[j].exp[3]&&a[i].exp[0]==a[j].exp[0];
    if(!constant)secants_nonconstant++;
    if(secants<=20)printf("secant [%d,%d,%d,%d] [%d,%d,%d,%d]\n",a[i].exp[0],a[i].exp[1],a[i].exp[2],a[i].exp[3],a[j].exp[0],a[j].exp[1],a[j].exp[2],a[j].exp[3]);
   }
  }
  /* Projective directions: first nonzero component=1. */
  for(int k=0;k<4;k++){
   int m=1;for(int j=k+1;j<4;j++)m*=p;
   for(int j=0;j<m;j++){
    int d[4]={0},q=j;d[k]=1;for(int l=k+1;l<4;l++){d[l]=q%p;q/=p;}
    dirs++;
    if(direction(&r,d)){
     iso++;if(a[i].exp[0]!=a[i].exp[3])iso_nonconstant++;
     if(iso<=50)printf("iso [%d,%d,%d,%d] [%d,%d,%d,%d]\n",a[i].exp[0],a[i].exp[1],a[i].exp[2],a[i].exp[3],d[0],d[1],d[2],d[3]);
    }
   }
  }
 }
 printf("p=%d bases=%llu pairs=%llu secants=%llu secants_nonconstant=%llu directions=%llu isotropic=%llu isotropic_nonconstant=%llu\n",p,bases,pairs,secants,secants_nonconstant,dirs,iso,iso_nonconstant);
 free(a);return 0;
}
