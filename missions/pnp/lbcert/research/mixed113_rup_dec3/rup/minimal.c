/* Exhaustive inclusion-minimal non-tautological RUP clauses of PHP(m,h)
 * before any learned clauses. Row sorting quotients pigeon permutations;
 * canonical column permutation quotients hole permutations.
 * No width bound. Exact native evidence, not Lean verification. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint32_t W;
static int m,h,n,states;
static W posrow[81],negrow[81],hm[4],all;
static int tern[81][4],cur[5],perms[24][4],np;
static unsigned long long visited,conflicts,leaves,mins,orbits,bywidth[41],orbwidth[41],axioms;
static FILE*out;
static int up(W pos,W neg){
 while(1){
  W prev=pos;
  for(int j=0;j<h;j++){
   W p=pos&hm[j];if(p&&(p&(p-1)))return 1;
   if(p)neg|=hm[j]^p;
  }
  if(pos&neg)return 1;
  for(int i=0;i<m;i++){
   W r=all<<(h*i),u=r&~neg;
   if(!u)return 1;
   if(!(u&(u-1)))pos|=u;
  }
  if(pos==prev)return 0;
 }
}
static int minimal(W p,W q){
 for(W r=p;r;r&=r-1)if(up(p^(r&-r),q))return 0;
 for(W r=q;r;r&=r-1)if(up(p,q^(r&-r)))return 0;
 return 1;
}
static void perm(int at,int used,int *x){
 if(at==h){memcpy(perms[np++],x,h*sizeof(int));return;}
 for(int j=0;j<h;j++)if(!(used>>j&1)){x[at]=j;perm(at+1,used|(1<<j),x);}
}
static int canonical(void){
 for(int k=0;k<np;k++){
  int a[5];
  for(int i=0;i<m;i++){
   int z=0,pow=1;for(int j=0;j<h;j++){z+=pow*tern[cur[i]][perms[k][j]];pow*=3;}
   a[i]=z;for(int j=i;j>0&&a[j]<a[j-1];j--){int t=a[j];a[j]=a[j-1];a[j-1]=t;}
  }
  for(int i=0;i<m;i++){if(a[i]<cur[i])return 0;if(a[i]>cur[i])break;}
 }
 return 1;
}
static int is_axiom(W p,W q){
 if(!p&&__builtin_popcount(q)==h)for(int i=0;i<m;i++)if(q==(all<<(h*i)))return 1;
 if(!q&&__builtin_popcount(p)==2)for(int j=0;j<h;j++)if((p&hm[j])==p)return 1;
 return 0;
}
static void rec(int i,int lo,W p,W q){
 for(int s=lo;s<states;s++){
  cur[i]=s;W p1=p|(posrow[s]<<(i*h)),q1=q|(negrow[s]<<(i*h));visited++;
  int c=up(p1,q1);
  if(c){
   conflicts++;
   if(i+1==m){
    leaves++;
    if(minimal(p1,q1)){
     int k=__builtin_popcount(p1|q1);mins++;bywidth[k]++;
     if(canonical()){
      orbits++;orbwidth[k]++;int a=is_axiom(p1,q1);axioms+=a;
      fprintf(out,"{\"p\":%u,\"q\":%u,\"width\":%d,\"axiom\":%d}\n",p1,q1,k,a);
     }
    }
   }
   // All completions would contain a strictly smaller conflict.
  }else if(i+1<m)rec(i+1,s,p1,q1);
  else leaves++;
 }
}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 m=atoi(argv[1]);h=atoi(argv[2]);n=m*h;
 if(m<2||m>5||h<1||h>4||m!=h+1)return 2;
 all=(1U<<h)-1;states=1;for(int j=0;j<h;j++)states*=3;
 for(int s=0;s<states;s++){int t=s;for(int j=0;j<h;j++){int z=t%3;t/=3;tern[s][j]=z;if(z==1)posrow[s]|=1U<<j;if(z==2)negrow[s]|=1U<<j;}}
 for(int j=0;j<h;j++)for(int i=0;i<m;i++)hm[j]|=1U<<(i*h+j);
 int x[4];perm(0,0,x);out=fopen(argv[3],"w");if(!out)return 3;
 if(up(0,0)){fprintf(out,"{\"p\":0,\"q\":0,\"width\":0,\"axiom\":0}\n");mins=orbits=bywidth[0]=orbwidth[0]=1;}else rec(0,0,0,0);fclose(out);
 printf("m=%d h=%d visited=%llu conflicts=%llu leaves=%llu row_minimal=%llu orbits=%llu axiom_orbits=%llu\n",m,h,visited,conflicts,leaves,mins,orbits,axioms);
 for(int k=0;k<=n;k++)if(bywidth[k])printf("width=%d row_minimal=%llu orbits=%llu\n",k,bywidth[k],orbwidth[k]);
 return 0;
}
