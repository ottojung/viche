#include <stdio.h>
#include <inttypes.h>
#include "ro_profile.h"
int main(void){
 unsigned n,r,u,lim,w;uint64_t p,q,x[12];
 while(scanf("%u %u %u %u %"SCNu64" %"SCNu64,&n,&r,&u,&lim,&p,&q)==6){
 if(n>12)return 2;
 for(unsigned i=0;i<n;i++)if(scanf("%"SCNu64,&x[i])!=1)return 2;
 int z=ro_profile(x,n,r,p,q,u,lim,&w);
 printf("%d %u\n",z,w);fflush(stdout);
 }
 return 0;
}
