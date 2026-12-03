/* Independently check root-reachable closure of a positive-slack certificate.
 * Zero-slack tails are recomputed, not trusted. Research, no Lean receipt. */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#define N 16
#define H (1u<<20)
typedef uint32_t W;
typedef struct {W a[N];unsigned char n,k,kind;} E;
static E *bank;static W target,mask;
static unsigned long long visits,tails,hits;
static W canon(W w){w &=mask;return w<(w^mask)?w:w^mask;}
static int cmp(const void*a,const void*b){W x=*(const W*)a,y=*(const W*)b;return (x>y)-(x<y);}
static E *slot(W*a,int n,int k){
 uint32_t h=2166136261u^(unsigned)(k*31+n);
 for(int i=0;i<n;i++)h=(h^a[i])*16777619u;
 for(unsigned i=0;i<H;i++){
 E *e=&bank[(h+i)&(H-1)];
 if(!e->kind||(e->n==n&&e->k==k&&!memcmp(e->a,a,(size_t)n*sizeof(W))))return e;
 }fprintf(stderr,"bank full\n");exit(3);
}
static void put(E*e,W*a,int n,int k,int kind){e->n=n;e->k=k;e->kind=kind;memcpy(e->a,a,(size_t)n*sizeof(W));}
static int distinguish(W*a,int n){
 /* For each positive row, eliminate negative rows which differ on any wire. */
 W pos=target,neg=mask^target;
 while(pos){W bit=pos&-pos;pos-=bit;W match=neg;
 for(int j=0;j<n&&match;j++)match&=(a[j]&bit)?a[j]:~a[j];
 if(match)return 0;}
 return 1;
}
static int verify(W*a,int n,int k){
 qsort(a,n,sizeof(W),cmp);
 for(int i=0;i<n;i++)if(a[i]==target)return 0;
 if(n<2||n>k+1||k==0||!distinguish(a,n))return 1;
 E*e=slot(a,n,k);
 if(e->kind==2){hits++;return 1;}
 int slack=k+1-n;
 if(slack>0 && e->kind!=1)return 0;
 visits++;if(slack==0)tails++;
 for(int i=0;i<n;i++)for(int j=i+1;j<n;j++){
 W x=a[i],y=a[j],ops[4]={x&y,x|y,x&~y,y&~x};
 for(int op=0;op<4;op++){
 W w=canon(ops[op]);if(!w)continue;
 int duplicate=0;for(int l=0;l<n;l++)if(a[l]==w)duplicate=1;
 if(duplicate)continue;
 for(int keep=0;keep<4;keep++){
 int m=n-1+!!(keep&1)+!!(keep&2);if(m>k)continue;
 W b[N];int z=0;b[z++]=w;
 for(int l=0;l<n;l++)if((l!=i&&l!=j)||(l==i&&(keep&1))||(l==j&&(keep&2)))b[z++]=a[l];
 if(!verify(b,z,k-1))return 0;
 }
 }}
 e=slot(a,n,k);put(e,a,n,k,2);return 1;
}
int main(int argc,char**argv){
 if(argc!=4)return 2;
 int n=atoi(argv[1]),k=atoi(argv[2]);if(n<2||n>5||k<1||k>12)return 2;
 mask=n==5?UINT32_MAX:(1u<<(1u<<n))-1;
 target=canon((W)strtoul(argv[3],NULL,10));if(!target)return 2;
 bank=calloc(H,sizeof(E));if(!bank)return 3;
 int c;unsigned count=0;
 while((c=getchar())!=EOF){
 int m=getchar();W a[N];if(m<2||m>N||c>k||c+1-m<1||fread(a,4,m,stdin)!=(size_t)m)return 2;
 for(int i=0;i<m;i++)if(!a[i]||a[i]!=canon(a[i])||(i&&a[i-1]>=a[i]))return 2;
 E*e=slot(a,m,c);if(e->kind)return 2;put(e,a,m,c,1);count++;
 }
 W root[N];for(int i=0;i<n;i++){W w=0;for(int j=0;j<(1<<n);j++)if(j&(1<<i))w|=1u<<j;root[i]=canon(w);}
 int ok=verify(root,n,k);
 printf("verified=%d stored=%u visited=%llu tails=%llu hits=%llu\n",ok,count,visits,tails,hits);
 return ok?0:1;
}
