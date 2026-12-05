/* Bounded exact read-once tree feasibility, all leaves used once.
 * 1: exists, 0: excluded, -1: unknown (work/allocation limit).
 * No global circuit lower bound follows without the zero-slack premise. */
#ifndef RO_EXACT_H
#define RO_EXACT_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

typedef struct { uint64_t value; unsigned char cost; } ro_form;
typedef struct { ro_form *v; unsigned n,cap; int done; } ro_bucket;
typedef struct {
    const uint64_t *x; uint64_t full;
    unsigned n,rows,umax,work,limit;
    int unknown;
    ro_bucket *b;
    unsigned sig[64];
    uint64_t *up,*down,*eq;
    unsigned char *valid;
} ro_ctx;

static int ro_tick(ro_ctx *c) {
    if (c->unknown || c->work>=c->limit) { c->unknown=1; return 0; }
    c->work++; return 1;
}
static int ro_add(ro_ctx *c,ro_bucket *b,uint64_t v,unsigned cost) {
    if(cost>c->umax) return 1;
    for(unsigned i=0;i<b->n;i++){
        if(!ro_tick(c))return 0;
        if(b->v[i].value==v){if(cost<b->v[i].cost)b->v[i].cost=(unsigned char)cost;return 1;}
    }
    if(b->n==b->cap){
        unsigned cap=b->cap?b->cap*2:8;
        ro_form *p=realloc(b->v,cap*sizeof *p);
        if(!p){c->unknown=1;return 0;}
        b->v=p;b->cap=cap;
    }
    b->v[b->n++]=(ro_form){v,(unsigned char)cost};return 1;
}
static int ro_forms(ro_ctx *c,unsigned s) {
    ro_bucket *d=&c->b[s];
    if(d->done)return 1;
    if(!ro_tick(c))return 0;
    if(!(s&(s-1))){
        if(!ro_add(c,d,c->x[__builtin_ctz(s)],0))return 0;
    } else {
        for(unsigned a=(s-1)&s;a;a=(a-1)&s){
            unsigned b=s^a;if(a>b)continue;
            if(!ro_forms(c,a)||!ro_forms(c,b))return 0;
            ro_bucket *l=&c->b[a],*r=&c->b[b];
            for(unsigned i=0;i<l->n;i++)for(unsigned j=0;j<r->n;j++){
                if(!ro_tick(c))return 0;
                unsigned k=l->v[i].cost+r->v[j].cost;
                if(!ro_add(c,d,l->v[i].value&r->v[j].value,k)||
                   !ro_add(c,d,l->v[i].value|r->v[j].value,k))return 0;
            }
        }
    }
    unsigned n=d->n;
    for(unsigned i=0;i<n;i++){
        if(!ro_tick(c))return 0;
        uint64_t v=d->v[i].value;unsigned k=d->v[i].cost;
        if(k<c->umax&&!ro_add(c,d,v^c->full,k+1))return 0;
    }
    d->done=1;return 1;
}
static int ro_classes(ro_ctx *c,unsigned s) {
    if(c->valid[s])return 1;
    for(unsigned i=0;i<c->rows;i++){
        if(!ro_tick(c))return 0;
        unsigned a=c->sig[i]&s;
        uint64_t up=c->full,down=c->full;
        for(unsigned t=a;t;t&=t-1)up&=c->x[__builtin_ctz(t)];
        for(unsigned t=s^a;t;t&=t-1)down&=~c->x[__builtin_ctz(t)];
        size_t k=(size_t)s*c->rows+i;
        c->up[k]=up;c->down[k]=down;c->eq[k]=up&down;
    }
    c->valid[s]=1;return 1;
}
static uint64_t ro_cover(ro_ctx*c,unsigned s,uint64_t p,uint64_t q,unsigned u,int reject) {
    if(!ro_classes(c,s))return 0;
    uint64_t r=0;
    uint64_t *m=(u?c->eq:reject?c->down:c->up)+(size_t)s*c->rows;
    for(uint64_t x=p;x;x&=x-1){
        if(!ro_tick(c))return 0;
        unsigned i=__builtin_ctzll(x);
        if(!(m[i]&q))r|=UINT64_C(1)<<i;
    }
    return r;
}
static int ro_solve(ro_ctx*c,unsigned s,uint64_t p,uint64_t q,unsigned u) {
    if(!ro_tick(c))return -1;
    uint64_t acc=ro_cover(c,s,p,q,u,0);
    if(c->unknown)return -1;
    if(acc!=p)return 0;
    if(__builtin_popcount(s)<=2){
        if(!ro_forms(c,s))return -1;
        ro_bucket *d=&c->b[s];
        for(unsigned i=0;i<d->n;i++){
            if(!ro_tick(c))return -1;
            if(d->v[i].cost<=u && !(p&~d->v[i].value) && !(q&d->v[i].value))return 1;
        }
        return 0;
    }
    if(u){int z=ro_solve(c,s,q,p,u-1);if(z)return z;}
    unsigned ns=__builtin_popcount(s);
    for(unsigned sz=1;sz<=ns/2;sz++)for(unsigned a=(s-1)&s;a;a=(a-1)&s){
        if(!ro_tick(c))return -1;
        unsigned b=s^a;
        if((unsigned)__builtin_popcount(a)!=sz||(sz*2==ns&&a>b))continue;
        uint64_t al=ro_cover(c,a,p,q,u,0),bl=ro_cover(c,b,p,q,u,0);
        uint64_t ar=ro_cover(c,a,q,p,u,1),br=ro_cover(c,b,q,p,u,1);
        if(c->unknown)return -1;
        int use_or=(al|bl)==p,use_and=(ar|br)==q;
        if(!use_or&&!use_and)continue;
        if(!ro_forms(c,a))return -1;
        ro_bucket *d=&c->b[a];
        for(unsigned i=0;i<d->n;i++){
            if(!ro_tick(c))return -1;
            uint64_t v=d->v[i].value;unsigned k=d->v[i].cost;
            if(k>u)continue;
            if(use_or&&!(v&q)&&!((p&~bl)&~v)){
                int z=ro_solve(c,b,p&~v,q,u-k);if(z)return z;
            }
            if(use_and&&!(p&~v)&&!((q&~br)&v)){
                int z=ro_solve(c,b,p,q&v,u-k);if(z)return z;
            }
        }
    }
    return 0;
}
static int ro_exact(const uint64_t*x,unsigned n,unsigned rows,uint64_t p,uint64_t q,unsigned u,unsigned limit,unsigned *work){
    *work=0;
    if(!n||n>12||!rows||rows>64||u>15||!limit)return -1;
    uint64_t full=rows==64?UINT64_MAX:((UINT64_C(1)<<rows)-1);
    if((p&q)||((p|q)&~full))return -1;
    for(unsigned i=0;i<n;i++)if(x[i]&~full)return -1;
    ro_ctx c={.x=x,.full=full,.n=n,.rows=rows,.umax=u,.limit=limit};
    unsigned sz=1u<<n;size_t cells=(size_t)sz*rows;
    c.b=calloc(sz,sizeof *c.b);c.valid=calloc(sz,1);
    c.up=malloc(cells*sizeof *c.up);c.down=malloc(cells*sizeof *c.down);c.eq=malloc(cells*sizeof *c.eq);
    int ans=-1;
    if(c.b&&c.valid&&c.up&&c.down&&c.eq){
        for(unsigned r=0;r<rows;r++)for(unsigned i=0;i<n;i++)if((x[i]>>r)&1)c.sig[r]|=1u<<i;
        ans=ro_solve(&c,sz-1,p,q,u);
    }
    if(c.b)for(unsigned i=0;i<sz;i++)free(c.b[i].v);
    free(c.b);free(c.valid);free(c.up);free(c.down);free(c.eq);
    *work=c.work;return ans;
}
#endif
