/* Minimum formula costs on the 5x5 one-hot domain.
 * Each level contains newly realizable truth tables. No circuit lower
 * bound follows from failure to find a formula.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#define N (1u<<25)
#define FULL (N-1)
#define L 20
typedef struct{uint32_t *v;size_t n,cap;} Vec;
static Vec levels[L];static uint8_t *cost;static uint32_t *a,*b;static uint8_t *op;
static unsigned nt;static uint32_t targets[20000];
static double now(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec+s.tv_nsec*1e-9;}
static void add(uint32_t z,int k,int f,uint32_t x,uint32_t y){
 if(cost[z]!=255)return;
 Vec *v=&levels[k];if(v->n==v->cap){v->cap=v->cap?2*v->cap:1024;v->v=realloc(v->v,v->cap*sizeof(uint32_t));if(!v->v)exit(3);}
 cost[z]=k;v->v[v->n++]=z;a[z]=x;b[z]=y;op[z]=f;
}
static void emit(uint32_t z){
 if(cost[z]==0){printf("x%u",a[z]);return;}
 if(op[z]==2){printf("(!");emit(a[z]);printf(")");return;}
 printf("(");emit(a[z]);printf("%c",op[z]?'|':'&');emit(b[z]);printf(")");
}
static void report(int k){
 fprintf(stderr,"level %d new %zu\n",k,levels[k].n);fflush(stderr);
 for(unsigned i=0;i<nt;i++)if(cost[targets[i]]==k){printf("%u %d ",targets[i],k);emit(targets[i]);puts("");}
 fflush(stdout);
}
int main(int argc,char **argv){
 if(argc!=3||scanf("%u",&nt)!=1||nt>20000)return 2;
 for(unsigned i=0;i<nt;i++)if(scanf("%u",&targets[i])!=1||targets[i]>=N)return 2;
 int K=atoi(argv[1]);double end=now()+atof(argv[2]);if(K<0||K>=L)return 2;
 cost=malloc(N);a=malloc(N*sizeof(uint32_t));b=malloc(N*sizeof(uint32_t));op=malloc(N);
 if(!cost||!a||!b||!op)return 3;
 memset(cost,255,N);
 for(int i=0;i<10;i++){uint32_t z=0;for(int r=0;r<25;r++)if((i<5&&r/5==i)||(i>=5&&r%5==i-5))z|=1u<<r;add(z,0,3,i,0);}
 report(0);
 for(int k=1;k<=K;k++){
  for(size_t i=0;i<levels[k-1].n;i++){uint32_t z=levels[k-1].v[i];add(FULL^z,k,2,z,0);}
  for(int l=0;l<=(k-1)/2;l++){
   int r=k-1-l;
   for(size_t i=0;i<levels[l].n;i++){
    if((i&255)==0&&now()>end){report(k);fprintf(stderr,"partial level %d\n",k);return 4;}
    uint32_t x=levels[l].v[i];
    for(size_t j=(l==r?i:0);j<levels[r].n;j++){
     uint32_t y=levels[r].v[j];add(x&y,k,0,x,y);add(x|y,k,1,x,y);
    }
   }
  }
  report(k);
 }
 return 0;
}
