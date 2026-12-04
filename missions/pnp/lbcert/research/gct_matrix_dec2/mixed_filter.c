/* Two simple-root trinomials and one double-root arm, bounded exponent
 * difference. Exact first-moment screen; no floating arithmetic. */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef int64_t I;
typedef struct {int a,b,c,S,E,F;} Arm;
static I step(Arm a,I x,I y,I z){return a.S*x-a.E*y+a.F*z;}
int main(int argc,char **argv){
 if(argc!=2)return 2;
 int D=atoi(argv[1]);if(D<3||D>100)return 2;
 int N=(D+1)*D*(D-1)/6,n=0;Arm *a=calloc((size_t)N,sizeof *a);if(!a)return 3;
 for(int i=0;i<=D;i++)for(int j=i+1;j<=D;j++)for(int k=j+1;k<=D;k++)a[n++]=(Arm){i,j,k,i+j+k,i*j+i*k+j*k,i*j*k};
 if(n!=N)return 4;
 unsigned long long pairs=0,degenerate=0,zero=0,meanpass=0;
 for(int i=0;i<n&&a[i].a==0;i++)for(int j=i+1;j<n;j++){
  Arm x=a[i],y=a[j];pairs++;
  I d=x.S-y.S,t=x.E-y.E;
  if(!d){
   if(t)continue;
   if(x.F==y.F)return 4;
   degenerate++;
   /* Equal S,E: Δm4=ΔF; Δm5=(S+T)ΔF.
    * m=(S+6T)/5, so T=(5m-S)/6. */
   for(int m=-3*D;m<=3*D;m++){
    printf("%d %d %d %d %d %d %d %d %d\n",x.a,x.b,x.c,y.a,y.b,y.c,5*m-x.S,6,m);meanpass++;
   }
   continue;
  }
  I m3=x.S*t-x.E*d;
  I x4=step(x,m3,t,d),y4=step(y,m3,t,d),f4=x4-y4;
  if(!f4){zero++;continue;} /* must be exactly order four in A-B */
  I f5=step(x,x4,m3,t)-step(y,y4,m3,t);
  I den=5*f4*d,num=5*f4*t+d*f5;
  if(num%den)continue;
  I m=num/den;
  if(m < -3*D || m > 3*D)continue;
  printf("%d %d %d %d %d %d %lld %lld %lld\n",x.a,x.b,x.c,y.a,y.b,y.c,(long long)t,(long long)d,(long long)m);meanpass++;
 }
 fprintf(stderr,"pairs=%llu degenerate=%llu zero=%llu meanpass=%llu\n",pairs,degenerate,zero,meanpass);
 free(a);return 0;
}
