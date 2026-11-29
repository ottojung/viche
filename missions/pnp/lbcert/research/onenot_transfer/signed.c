// Offline signed live-signal search, with exact state comparisons.
// The result is research evidence, never a Lean receipt.
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MAX 20
#define PROJ 8
typedef uint64_t U;
typedef struct { U a[MAX]; unsigned n,b; unsigned char saved[PROJ]; } State;
typedef struct { State s; unsigned g; } Entry;
static U full,target;
static uint64_t limit,visits,hits,sepcut,projcut;
static U projection[PROJ];
static unsigned floors[PROJ],nproj,total;
static uint32_t *table,mask,used;
static Entry *entries;
static int stopped,directional;
static double deadline;

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec+1e-9*t.tv_nsec;
}
static U mix(U x) {
    x^=x>>30; x*=UINT64_C(0xbf58476d1ce4e5b9);
    x^=x>>27; x*=UINT64_C(0x94d049bb133111eb);
    return x^(x>>31);
}
static U hash(const State *s) {
    U h=mix(s->b+1+4*s->n);
    for(unsigned i=0;i<s->n;i++)h=mix(h^s->a[i]);
    for(unsigned i=0;i<nproj;i++)h=mix(h^s->saved[i]);
    return h;
}
static int equal(const State*a,const State*b) {
    return a->n==b->n && a->b==b->b &&
           !memcmp(a->a,b->a,a->n*sizeof(U)) &&
           !memcmp(a->saved,b->saved,nproj);
}
static uint32_t slot(const State*s) {
    uint32_t i=(uint32_t)hash(s)&mask;
    while(table[i]&&!equal(s,&entries[table[i]-1].s))i=(i+1)&mask;
    return i;
}
static int has(const State*s,U x) {
    for(unsigned i=0;i<s->n;i++)if(s->a[i]==x)return 1;
    return 0;
}
static void insert(State*s,U x) {
    unsigned i=s->n++;
    while(i&&s->a[i-1]>x){s->a[i]=s->a[i-1];i--;}
    s->a[i]=x;
}
static void remember(const State*s,unsigned g) {
    uint32_t i=slot(s);
    if(table[i]){
        Entry*e=&entries[table[i]-1];
        if(e->g<g)e->g=g;
    } else if(used<limit){
        entries[used]=(Entry){.s=*s,.g=g};
        table[i]=++used;
    }
}
static int separated(const State*s) {
    // With no NOT remaining, target-positive rows must not be
    // componentwise dominated by a target-negative row.
    for(U p=target;p;p&=p-1){
        U bit=p&(-p),bad=full^target;
        for(unsigned i=0;i<s->n&&bad;i++){
            U v=s->a[i];
            if(v&bit)bad&=v;
            else if(s->b||!directional)bad&=~v;
        }
        if(bad)return 0;
    }
    return 1;
}
static State child(const State*s,unsigned i,unsigned j,unsigned keep,U z,int neg){
    State r={.b=s->b-(unsigned)neg};
    memcpy(r.saved,s->saved,nproj);
    for(unsigned t=0;t<nproj;t++){
        U m=projection[t],a=s->a[i]&m,b=neg?0:s->a[j]&m,w=z&m;
        int redundant=!a||a==m||(!neg&&(!b||b==m||a==b));
        // If the new projected wire already exists, reuse it.
        for(unsigned k=0;k<s->n&&!redundant;k++)
            if((s->a[k]&m)==w)redundant=1;
        if(redundant)r.saved[t]++;
    }
    for(unsigned k=0;k<s->n;k++){
        if(k==i&&!(keep&1))continue;
        if(!neg&&k==j&&!(keep&2))continue;
        r.a[r.n++]=s->a[k];
    }
    insert(&r,z);
    return r;
}
static int projection_ok(const State*s){
    for(unsigned t=0;t<nproj;t++){
        U m=projection[t];
        unsigned constants=0;
        for(unsigned i=0;i<s->n;i++){
            U w=s->a[i]&m;
            constants+=(!w||w==m);
        }
        if(floors[t]+s->saved[t]+constants>total)return 0;
    }
    return 1;
}
static int exists(const State*s,unsigned g) {
    if(stopped)return 0;
    if(has(s,target))return 1;
    if(!g||!s->n||s->n-1>g)return 0;
    uint32_t i=slot(s);
    if(table[i]&&entries[table[i]-1].g>=g){hits++;return 0;}
    if(++visits>limit||((visits&1023)==0&&now()>=deadline)){
        stopped=1;return 0;
    }
    if(!separated(s)){sepcut++;remember(s,g);return 0;}
    if(!projection_ok(s)){projcut++;remember(s,g);return 0;}
    if(s->b)for(unsigned a=0;a<s->n;a++){
        U z=full^s->a[a];
        if(!z||z==full||has(s,z))continue;
        for(unsigned keep=0;keep<2;keep++){
            if(s->n+keep>MAX)continue;
            State r=child(s,a,MAX,keep,z,1);
            if(exists(&r,g-1))return 1;
            if(stopped)return 0;
        }
    }
    for(unsigned a=0;a<s->n;a++)for(unsigned b=a+1;b<s->n;b++){
        U zs[]={s->a[a]&s->a[b],s->a[a]|s->a[b]};
        for(unsigned op=0;op<2;op++){
            U z=zs[op];
            if(!z||z==full||has(s,z))continue;
            for(unsigned keep=0;keep<4;keep++){
                if(s->n+1-(unsigned)(!(keep&1))-(unsigned)(!(keep&2))>MAX)continue;
                State r=child(s,a,b,keep,z,0);
                if(exists(&r,g-1))return 1;
                if(stopped)return 0;
            }
        }
    }
    remember(s,g);
    return 0;
}
int main(void){
    unsigned n,rows,g,b,seconds,dir;
    if(scanf("%u %u %u %u %" SCNu64 " %u %u %" SCNx64,
       &n,&rows,&g,&b,&limit,&seconds,&dir,&target)!=8
       ||n<1||n>12||rows<2||rows>64||g>18||b>1
       ||!limit||limit>500000||!seconds||seconds>120||dir>1)return 2;
    full=rows==64?UINT64_MAX:(UINT64_C(1)<<rows)-1;
    if(!target||target==full||(target&~full))return 2;
    U vars[12];
    for(unsigned i=0;i<n;i++)
        if(scanf("%" SCNx64,&vars[i])!=1||(vars[i]&~full))return 2;
    // Optional floor hints, each for the same projected sample rows.
    // Caller must independently establish each floor before supplying it.
    // No input after the variables is equivalent to no restrictions.
    if(scanf("%u",&nproj)==1){
        if(nproj>PROJ)return 2;
        for(unsigned i=0;i<nproj;i++){
            if(scanf("%" SCNx64 " %u",&projection[i],&floors[i])!=2
              || !projection[i] || projection[i]&~full
              || !(projection[i]&target) || (projection[i]&target)==projection[i]
              || floors[i]>18)return 2;
        }
    }
    total=g;
    uint32_t cap=16;
    while(cap<2*limit)cap*=2;
    mask=cap-1;
    table=calloc(cap,sizeof(*table));
    entries=calloc(limit,sizeof(*entries));
    if(!table||!entries){free(table);free(entries);return 2;}
    deadline=now()+seconds;directional=dir;
    int found=0;
    for(unsigned m=1;m<(1u<<n)&&!stopped&&!found;m++){
        State s={.b=b};
        for(unsigned i=0;i<n;i++)
            if((m>>i&1)&&vars[i]&&vars[i]!=full&&!has(&s,vars[i]))
                insert(&s,vars[i]);
        found=exists(&s,g);
    }
    printf("%s states=%" PRIu64 " cache=%u hits=%" PRIu64 " separation=%" PRIu64 " projection=%" PRIu64 "\n",
       found?"found":stopped?"limit":"none",visits,used,hits,sepcut,projcut);
    free(table);free(entries);
    return 0;
}
