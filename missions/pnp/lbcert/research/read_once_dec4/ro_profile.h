/* Canonical care-domain compression (row order and duplicate rows irrelevant).
 * Exact cache for n<=8, stores only completed answers; all keys fully compared. */
#ifndef RO_PROFILE_H
#define RO_PROFILE_H
#include "ro_exact.h"
#define RO_PROFILE_SLOTS (1u<<15)
typedef struct {uint64_t p[4],q[4];unsigned char n,u; signed char result;unsigned char used;} ro_profile_entry;
static ro_profile_entry *ro_profiles;
static unsigned long long ro_profile_hits,ro_profile_compressed;
static int ro_profile(const uint64_t*x,unsigned n,unsigned rows,uint64_t p,uint64_t q,unsigned u,unsigned limit,unsigned *work){
    if(n>8||!n||!rows||rows>64||u>15)return ro_exact(x,n,rows,p,q,u,limit,work);
    uint64_t full=rows==64?UINT64_MAX:((UINT64_C(1)<<rows)-1);
    *work=0;
    if((p&q)||((p|q)&~full)||!limit)return -1;
    for(unsigned i=0;i<n;i++)if(x[i]&~full)return -1;
    uint64_t pos[4]={0},neg[4]={0};
    for(unsigned r=0;r<rows;r++){
        uint64_t bit=UINT64_C(1)<<r;
        if(!((p|q)&bit))continue;
        unsigned s=0;
        for(unsigned i=0;i<n;i++)if(x[i]&bit)s|=1u<<i;
        uint64_t v=UINT64_C(1)<<(s&63);
        if(p&bit)pos[s>>6]|=v;else neg[s>>6]|=v;
    }
    uint64_t h=n*31+u;
    for(unsigned j=0;j<4;j++){
        if(pos[j]&neg[j])return 0;
        h=(h^pos[j])*UINT64_C(1099511628211);
        h=(h^neg[j])*UINT64_C(1099511628211);
    }
    unsigned slot=(unsigned)(h^(h>>32))&(RO_PROFILE_SLOTS-1);
    if(!ro_profiles)ro_profiles=calloc(RO_PROFILE_SLOTS,sizeof *ro_profiles);
    ro_profile_entry *dst=NULL;
    if(ro_profiles){
        dst=&ro_profiles[slot];
        for(unsigned i=0;i<8;i++){
            ro_profile_entry *e=&ro_profiles[(slot+i)&(RO_PROFILE_SLOTS-1)];
            if(!e->used){dst=e;break;}
            if(e->n==n&&e->u==u&&!memcmp(e->p,pos,sizeof pos)&&!memcmp(e->q,neg,sizeof neg)){
                ro_profile_hits++;return e->result;
            }
        }
    }
    uint64_t y[8]={0},pp=0,qq=0;unsigned nr=0;
    for(unsigned j=0;j<4;j++)for(uint64_t v=pos[j]|neg[j];v;v&=v-1){
        unsigned bit=__builtin_ctzll(v),s=j*64+bit;
        uint64_t b=UINT64_C(1)<<nr++;
        if(pos[j]&(UINT64_C(1)<<bit))pp|=b;else qq|=b;
        for(unsigned i=0;i<n;i++)if(s&(1u<<i))y[i]|=b;
    }
    if(nr<rows)ro_profile_compressed++;
    /* Empty care domain: every tree satisfies it, all leaves may be used. */
    int ans=nr?ro_exact(y,n,nr,pp,qq,u,limit,work):1;
    if(ans>=0&&dst){
        memcpy(dst->p,pos,sizeof pos);memcpy(dst->q,neg,sizeof neg);
        dst->n=(unsigned char)n;dst->u=(unsigned char)u;dst->result=(signed char)ans;dst->used=1;
    }
    return ans;
}
#endif
