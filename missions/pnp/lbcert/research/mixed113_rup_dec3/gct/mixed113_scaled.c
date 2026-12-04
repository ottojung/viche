/* Exact finite-field necessary conditions for four-term root orders (1,1,3).
 * Allows repeated residue nodes, including in distinct rational supports.
 * Normalized difference H begins M7=1; no division by a vanishing residue.
 * Research certificate only, no Lean receipt. */
#define main triple_main
#define pairs triple_pairs
#define prefix triple_prefix
#define test triple_test
#include "triple_mod.c"
#undef main
#undef pairs
#undef prefix
#undef test
typedef struct {int q[5],e[4],basis[20][3];} Support;
static Support *ss;
static int *lookup;
static unsigned long long pairs,rank_counts[3],inconsistent,compatible,prefix,matches,unequal;
static int mv(const Support*x,int j,int T,int U){return mod(x->basis[j][0]+T*x->basis[j][1]+U*x->basis[j][2]);}
static void print_arm(int i){printf("[%d,%d,%d,%d]",ss[i].e[0],ss[i].e[1],ss[i].e[2],ss[i].e[3]);}
static void test(int x,int y,int T,int U){
 compatible++;
 const Support*a0=&ss[x],*b0=&ss[y];
 int a1[20]={0},b1[20]={0},q[9]={0},h[20]={0},Q[15]={0};
 for(int j=0;j<20;j++){a1[j]=mod(mv(a0,j,T,U)*fac[j]);b1[j]=mod(mv(b0,j,T,U)*fac[j]);}
 for(int j=0;j<=6;j++)if(a1[j]!=b1[j])exit(6);
 for(int i=0;i<=4;i++)for(int j=0;j<=4;j++)q[i+j]=mod(q[i+j]+a0->q[i]*b0->q[j]);
 h[7]=1;
 for(int j=8;j<20;j++){int v=0;for(int k=1;k<=8;k++)v-=q[k]*h[j-k];h[j]=mod(v);}
 for(int j=0;j<20;j++)h[j]=mod(h[j]*fac[j]);
 for(int j=2;j<=14;j++){int v=0;for(int k=1;k<j;k++)v+=a1[k]*a1[j-k]+a1[k]*b1[j-k]+b1[k]*b1[j-k];Q[j]=mod(v);}
 unsigned char z[13];z[0]=1;
 // Leading coefficient H*Q=3/7!=1/1680.
 for(int k=10;k<=13;k++){int v=0;for(int j=7;j<=k-2;j++)v+=h[j]*Q[k-j];z[k-9]=mod(mod(v)*mod(1680));}
 int idx=lookup[key(z)];if(idx<0)return;
 prefix++;
 for(int k=14;k<=21;k++){int v=0;for(int j=7;j<=k-2;j++)v+=h[j]*Q[k-j];z[k-9]=mod(mod(v)*mod(1680));}
 if(memcmp(z,a[idx].j,13))return;
 matches++;if(ss[idx].e[0]!=ss[idx].e[3])unequal++;
 if(matches<=40){printf("match ");print_arm(x);print_arm(y);print_arm(idx);printf(" T=%d U=%d\n",T,U);}
}
static void solve(int x,int y){
 pairs++;
 int m[3][3];for(int i=0;i<3;i++)for(int j=0;j<3;j++)m[i][j]=mod(ss[x].basis[i+4][j]-ss[y].basis[i+4][j]);
 // Columns: T, U, constant. Exact row elimination of 3x3.
 int r=0,piv[2]={-1,-1};
 for(int j=1;j<=2;j++){
  int i=r;while(i<3&&!m[i][j])i++;
  if(i==3)continue;
  for(int k=0;k<3;k++){int z=m[r][k];m[r][k]=m[i][k];m[i][k]=z;}
  int z=iv[m[r][j]];for(int k=0;k<3;k++)m[r][k]=mod(m[r][k]*z);
  for(int k=0;k<3;k++)if(k!=r){int z0=m[k][j];for(int l=0;l<3;l++)m[k][l]=mod(m[k][l]-z0*m[r][l]);}
  piv[r++]=j;
 }
 for(int i=r;i<3;i++)if(m[i][0]){inconsistent++;return;}
 rank_counts[r]++;
 if(r==2)test(x,y,mod(-m[0][0]),mod(-m[1][0]));
 else if(r==1){
  for(int t=0;t<p;t++){
   int T=piv[0]==1?mod(-m[0][0]-m[0][2]*t):t;
   int U=piv[0]==2?mod(-m[0][0]-m[0][1]*t):t;test(x,y,T,U);
  }
 }else for(int T=0;T<p;T++)for(int U=0;U<p;U++)test(x,y,T,U);
}
static int representative(const int*e){
 for(int f=2;f<p;f++){
  int z[4];for(int i=0;i<4;i++){z[i]=mod(e[i]*f);for(int j=i;j>0&&z[j]<z[j-1];j--){int t=z[j];z[j]=z[j-1];z[j-1]=t;}}
  for(int i=0;i<4;i++){if(z[i]<e[i])return 0;if(z[i]>e[i])break;}
 }
 return 1;
}
int main(int argc,char**argv){
 if(argc!=2)return 2;
 p=atoi(argv[1]);if(p<23||p>43)return 2;
 for(int i=1;i<p;i++){for(int j=1;j<p;j++)if(mod(i*j)==1){iv[i]=j;break;}if(!iv[i])return 2;}
 fac[0]=1;for(int i=1;i<22;i++)fac[i]=mod(fac[i-1]*iv[i]);
 n=p*(p+1)*(p+2)*(p+3)/24;a=calloc((size_t)n,sizeof*a);ss=calloc((size_t)n,sizeof*ss);
 int size=p*p*p*p;lookup=malloc((size_t)size*sizeof*lookup);if(!a||!ss||!lookup)return 3;for(int i=0;i<size;i++)lookup[i]=-1;
 int at=0;for(int i=0;i<p;i++)for(int j=i;j<p;j++)for(int k=j;k<p;k++)for(int l=k;l<p;l++){
  int e[4]={i,j,k,l};Support*s=&ss[at];s->q[0]=1;
  for(int h=0;h<4;h++){s->e[h]=e[h];for(int r=h+1;r>=1;r--)s->q[r]=mod(s->q[r]-e[h]*s->q[r-1]);}
  for(int j0=0;j0<3;j0++)s->basis[j0+1][j0]=1;
  for(int j0=4;j0<20;j0++)for(int z=0;z<3;z++){int v=0;for(int r=1;r<=4;r++)v-=s->q[r]*s->basis[j0-r][z];s->basis[j0][z]=mod(v);}
  series(e,a[at].j);uint64_t key0=key(a[at].j);if(lookup[key0]>=0)return 4;lookup[key0]=at;at++;
 }
 if(at!=n)return 5;
 unsigned bases=0;for(int x=0;x<n;x++)if(!ss[x].q[1]&&representative(ss[x].e)){
  bases++;
  for(int y=0;y<n;y++){
   if(ss[x].e[3]==0&&!representative(ss[y].e))continue;
   solve(x,y);
  }
 }
 printf("scale-orbit bases %u\n",bases);
 printf("p=%d supports=%d pairs=%llu inconsistent=%llu rank0=%llu rank1=%llu rank2=%llu compatible=%llu prefix=%llu matches=%llu nonconstant=%llu\n",p,n,pairs,inconsistent,rank_counts[0],rank_counts[1],rank_counts[2],compatible,prefix,matches,unequal);
 free(a);free(ss);free(lookup);return 0;
}
