#define _POSIX_C_SOURCE 200809L
#define main engine_main
#include "paid36-fast.c"
#undef main
static uint64_t rng=123456789;
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
int main(void){
 setenv("CROSSCHECK_PARTITION","1",1);
 unsigned long long tests=0,blocked=0;
 for(int t=0;t<30000;t++){
  int rows=8+next()%29,n=3+next()%5;nr=1;nc=rows;
  full=(UINT64_C(1)<<rows)-1;goal=next()&full;
  if(!goal||goal==full)continue;
  W a[MAX];for(int j=0;j<n;j++)a[j]=next()&full;
  for(int m=0;m<3;m++){blocked+=no_read_once(a,n,m);tests++;}
 }
 printf("comparisons=%llu blocked=%llu\n",tests,blocked);
}
