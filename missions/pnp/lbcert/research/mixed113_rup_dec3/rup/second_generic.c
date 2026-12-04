/* Complete second-step minimal RUP census, quotient only by stabilizer
 * of the first learned clause. No width restriction. Native research. */
#define main first_main
#include "minimal.c"
#undef main
static W fp,fq;
static int first[5],index0;
static unsigned long long redundant_count,nontrivial;
typedef uint64_t U64;
static U64 complement(U64 x){return ((x&1048575ULL)<<20)|(x>>20);}
static int up2(W p,W q){
 U64 known=p|((U64)q<<20);
 U64 db[46];int n0=0;
 for(int i=0;i<5;i++)db[n0++]=15ULL<<(4*i);
 for(int i=0;i<5;i++)for(int j=i+1;j<5;j++)for(int k=0;k<4;k++)db[n0++]=(1ULL<<(20+4*i+k))|(1ULL<<(20+4*j+k));
 db[n0++]=fq|((U64)fp<<20);
 while(1){U64 before=known;
  for(int i=0;i<n0;i++){U64 d=db[i];if(d&known)continue;U64 u=d&~complement(known);if(!u)return 1;if(!(u&(u-1)))known|=u;}
  if(known==before)return 0;
 }
}
static int min2(W p,W q){
 for(W r=p;r;r&=r-1)if(up2(p^(r&-r),q))return 0;
 for(W r=q;r;r&=r-1)if(up2(p,q^(r&-r)))return 0;
 return 1;
}
static int transform(int s,int k){
 int z=0,pow=1;for(int j=0;j<h;j++){z+=pow*tern[s][perms[k][j]];pow*=3;}return z;
}
static int can2(void){
 for(int k=0;k<np;k++){
  int a[5];
  for(int i=0;i<m;i++){
   a[i]=states*transform(first[i],k)+transform(cur[i],k);
   for(int j=i;j>0&&a[j]<a[j-1];j--){int t=a[j];a[j]=a[j-1];a[j-1]=t;}
  }
  int ok=1;for(int i=0;i<m;i++)if(a[i]/states!=first[i])ok=0;
  if(!ok)continue;
  for(int i=0;i<m;i++){int z=a[i]%states;if(z<cur[i])return 0;if(z>cur[i])break;}
 }
 return 1;
}
static void record2(W p,W q){
 if(!min2(p,q))return;
 mins++;
 if(is_axiom(p,q)||(p==fp&&q==fq)){redundant_count++;return;}
 if(can2()){
  nontrivial++;int k=__builtin_popcount(p|q);orbwidth[k]++;
  fprintf(out,"{\"first\":%d,\"p\":%u,\"q\":%u,\"width\":%d,\"base_rup\":%d}\n",index0,p,q,k,up(p,q));
 }
}
static void go2(int i,W p,W q){
 int lo=i&&first[i]==first[i-1]?cur[i-1]:0;
 for(int s=lo;s<states;s++){
  cur[i]=s;W a=p|(posrow[s]<<(i*h)),b=q|(negrow[s]<<(i*h));visited++;
  if(up2(a,b)){
   conflicts++;
   // Any extension with a nonzero assumption is nonminimal. An all-zero
   // suffix is canonical exactly when it respects the current row group.
   if(i+1==m||!s||first[i+1]!=first[i]){
    for(int j=i+1;j<m;j++)cur[j]=0;
    record2(a,b);
   }
  }else if(i+1<m)go2(i+1,a,b);
 }
}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 fp=(W)strtoul(argv[1],0,10);fq=(W)strtoul(argv[2],0,10);
 m=5;h=4;n=20;all=15;states=81;index0=atoi(argv[3]);
 for(int s=0;s<states;s++){int t=s;for(int j=0;j<h;j++){int z=t%3;t/=3;tern[s][j]=z;if(z==1)posrow[s]|=1U<<j;if(z==2)negrow[s]|=1U<<j;}}
 for(int j=0;j<h;j++)for(int i=0;i<m;i++)hm[j]|=1U<<(i*h+j);
 for(int i=0;i<m;i++){
  int z=0,pow=1;for(int j=0;j<h;j++){W b=1U<<(i*h+j);z+=pow*((fp&b)?1:(fq&b)?2:0);pow*=3;}first[i]=z;
  if(i&&first[i]<first[i-1])return 3;
 }
 if(!up(fp,fq)||!minimal(fp,fq)||is_axiom(fp,fq))return 4;
 int x[4];perm(0,0,x);char name[50];snprintf(name,sizeof name,"second-generic-%d.jsonl",index0);out=fopen(name,"w");if(!out)return 5;
 if(up2(0,0))return 6;
 go2(0,0,0);fclose(out);
 printf("first=%d visited=%llu conflicts=%llu minimal=%llu redundant=%llu second_orbits=%llu\n",index0,visited,conflicts,mins,redundant_count,nontrivial);
 for(int k=0;k<=20;k++)if(orbwidth[k])printf("width=%d count=%llu\n",k,orbwidth[k]);
 return 0;
}
