/* Four-term mixed root-order (2,2,3) raw and normalized modular screen.
 * All exponent residue multisets and projective initial moments included.
 * Exact finite-field research; no Lean proof. */
#define main triple_main
#include "triple_mod.c"
#undef main
typedef struct {int q[5],e[4];} Support;
typedef struct {unsigned char m[18],c[13];} Pre;
static Support *s;
static Pre *pre;
static int *lookup;
static unsigned long long raw_pairs,raw_trials,raw_zero,raw_matches,raw_prefix,compat,normal_trials,normal_prefix,normal_matches,normal_unequal,invalid_shape;
static void moments223(Support x,int D,int T,Pre*r){
 int m[18]={0},v[18]={0};m[2]=D;m[3]=T;
 for(int i=4;i<18;i++){int z=0;for(int j=1;j<=4;j++)z-=x.q[j]*m[i-j];m[i]=mod(z);}
 for(int i=0;i<18;i++){r->m[i]=m[i];v[i]=mod(m[i]*fac[i]);}
 for(int k=9;k<=21;k++){int z=0;for(int i=2;i<=k-4;i++)for(int j=2;j<=k-i-2;j++)z+=v[i]*v[j]*v[k-i-j];r->c[k-9]=mod(z);}
}
static int ix(int i,int t){return i*(p+1)+t;}
static void print_arm(int i){printf("[%d,%d,%d,%d]",s[i].e[0],s[i].e[1],s[i].e[2],s[i].e[3]);}
static int check_raw(int x,int y,int t){
 raw_trials++;
 Pre *a0=&pre[ix(x,t)],*b0=&pre[ix(y,t)];
 int lead=mod(a0->c[0]-b0->c[0]);
 if(!lead){raw_zero++;return 0;}
 unsigned char r[13];r[0]=1;int z=iv[lead];
 for(int k=1;k<=4;k++)r[k]=mod(z*(a0->c[k]-b0->c[k]));
 int j=lookup[key(r)];
 if(j<0)return 0;
 raw_prefix++;
 for(int k=5;k<13;k++)if(mod(z*(a0->c[k]-b0->c[k]))!=a[j].j[k])return 0;
 raw_matches++;
 if(raw_matches<=30){printf("raw match ");print_arm(x);print_arm(y);print_arm(j);printf(" T=%d\n",t);}
 return 1;
}
static void normal(int x,int y,int t){
 if(t==p)return;
 Pre *a0=&pre[ix(x,t)],*b0=&pre[ix(y,t)];
 if(memcmp(a0->m,b0->m,18))return;
 compat++;
 int q[9]={0};for(int i=0;i<=4;i++)for(int j=0;j<=4;j++)q[i+j]=mod(q[i+j]+s[x].q[i]*s[y].q[j]);
 int Q[17]={0};for(int k=4;k<=16;k++){
  int z=0;for(int i=2;i<=k-2;i++)z+=mod(a0->m[i]*fac[i])*mod(a0->m[k-i]*fac[k-i]);
  Q[k]=mod(3*mod(z));
 }
 /* H=(A-B)/delta M5: moments m5=1,m6=R,m7=S.
  * Product with Q is normalized by multiplying by 160. */
 int jets[3][13]={{0}};
 for(int z=0;z<3;z++){
  int m[18]={0};m[5+z]=1;
  for(int k=8;k<=17;k++){int r=0;for(int j=1;j<=8;j++)r-=q[j]*m[k-j];m[k]=mod(r);}
  for(int k=9;k<=21;k++){int r=0;for(int j=5;j<=k-4;j++)r+=mod(m[j]*fac[j])*Q[k-j];jets[z][k-9]=mod(160*mod(r));}
 }
 if(jets[0][0]!=1||jets[1][0]||jets[2][0])exit(6);
 for(int R=0;R<p;R++)for(int S=0;S<p;S++){
  normal_trials++;
  unsigned char v[13];v[0]=1;
  for(int k=1;k<=4;k++)v[k]=mod(jets[0][k]+R*jets[1][k]+S*jets[2][k]);
  int j=lookup[key(v)];if(j<0)continue;
  normal_prefix++;
  int ok=1;for(int k=5;k<13;k++)if(mod(jets[0][k]+R*jets[1][k]+S*jets[2][k])!=a[j].j[k]){ok=0;break;}
  if(ok){normal_matches++;if(s[j].e[0]!=s[j].e[3])normal_unequal++;
   int z=s[j].e[0],cx=0,cy=0;
   for(int h=0;h<4;h++){cx+=s[x].e[h]==z;cy+=s[y].e[h]==z;}
   if(cx<3||cy<3||s[j].e[3]!=z||mod(t-3*z)||mod(R-6*z)||mod(S-21*z*z))invalid_shape++;

   if(normal_matches<=40){printf("normal match ");print_arm(x);print_arm(y);print_arm(j);printf(" T=%d R=%d S=%d\n",t,R,S);}
  }
 }
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 p=atoi(argv[1]);if(p<23||p>43)return 2;
 for(int i=1;i<p;i++){for(int j=1;j<p;j++)if(mod(i*j)==1){iv[i]=j;break;}if(!iv[i])return 2;}
 fac[0]=1;for(int i=1;i<22;i++)fac[i]=mod(fac[i-1]*iv[i]);
 n=p*(p+1)*(p+2)*(p+3)/24;
 a=calloc((size_t)n,sizeof *a);s=calloc((size_t)n,sizeof*s);pre=calloc((size_t)n*(p+1),sizeof*pre);int size=p*p*p*p;lookup=malloc((size_t)size*sizeof*lookup);if(!a||!s||!pre||!lookup)return 3;
 for(int i=0;i<size;i++)lookup[i]=-1;
 int v=0;for(int i=0;i<p;i++)for(int j=i;j<p;j++)for(int k=j;k<p;k++)for(int l=k;l<p;l++){
  int e[4]={i,j,k,l};s[v].q[0]=1;
  for(int h=0;h<4;h++){s[v].e[h]=e[h];for(int r=h+1;r>=1;r--)s[v].q[r]=mod(s[v].q[r]-e[h]*s[v].q[r-1]);}
  series(e,a[v].j);uint64_t key0=key(a[v].j);if(lookup[key0]>=0)return 4;lookup[key0]=v;
  for(int t=0;t<=p;t++)moments223(s[v],t!=p,t==p?1:t,&pre[ix(v,t)]);
  v++;
 }
 for(int x=0;x<n;x++)if(!s[x].q[1])for(int y=0;y<n;y++){
  raw_pairs++;int ds=mod(s[y].q[1]-s[x].q[1]),de=mod(s[x].q[2]-s[y].q[2]);
  if(ds){int t=mod(de*iv[ds]);check_raw(x,y,t);normal(x,y,t);}
  else if(de)check_raw(x,y,p);
  else{for(int t=0;t<p;t++){check_raw(x,y,t);normal(x,y,t);}check_raw(x,y,p);}
 }
 printf("p=%d supports=%d pairs=%llu raw_trials=%llu raw_zero=%llu raw_prefix=%llu raw_matches=%llu compatible=%llu normalized_trials=%llu normalized_prefix=%llu normalized_matches=%llu normalized_nonconstant=%llu invalid_shape=%llu\n",p,n,raw_pairs,raw_trials,raw_zero,raw_prefix,raw_matches,compat,normal_trials,normal_prefix,normal_matches,normal_unequal,invalid_shape);
 free(a);free(s);free(pre);free(lookup);return 0;
}
