/* Bit-parallel partition feasibility for 8..12 live signals.
   Exact same unordered partition and one global signed-side condition
   as partition_possible. No approximate hashing or pruning. */
#define WIDE_MAX 32
static W *wide_l[13],*wide_r[13];
static int wide_nw[13];
static void wide_init(int n){
 unsigned all=(1u<<n)-1, count=1u<<(n-1);
 int nw=(count+63)/64;
 wide_nw[n]=nw;
 wide_l[n]=calloc((size_t)(all+1)*nw,sizeof(W));
 wide_r[n]=calloc((size_t)(all+1)*nw,sizeof(W));
 if(!wide_l[n]||!wide_r[n]){fprintf(stderr,"wide allocation\n");exit(3);}
 for(unsigned d=0;d<=all;d++)for(unsigned l=1;l<count;l++){
   W bit=UINT64_C(1)<<(l&63);
   if(!(l&d))wide_l[n][(size_t)d*nw+(l>>6)]|=bit;
   if(!((all^l)&d))wide_r[n][(size_t)d*nw+(l>>6)]|=bit;
 }
}
static int wide_part(int n,unsigned *mask,unsigned *andlink,unsigned *orlink,int mode){
 if(!wide_l[n])wide_init(n);
 int nw=wide_nw[n];
 W *L=wide_l[n],*R=wide_r[n];
 W va[WIDE_MAX],vo[WIDE_MAX],al[WIDE_MAX],ar[WIDE_MAX],ol[WIDE_MAX],orr[WIDE_MAX];
 for(int w=0;w<nw;w++){
  W a=~(W)0,b=a;
  if(!w)a=b=~(W)1;
  for(int i=0;i<n;i++){
   a&=L[(size_t)andlink[i]*nw+w]|R[(size_t)andlink[i]*nw+w];
   b&=L[(size_t)orlink[i]*nw+w]|R[(size_t)orlink[i]*nw+w];
  }
  va[w]=a;vo[w]=b;
 }
 int any=0;for(int w=0;w<nw;w++)if(va[w]||vo[w])any=1;
 if(!any)return 1;
 W qdl[36][WIDE_MAX]={{0}},qdr[36][WIDE_MAX]={{0}},pdl[36][WIDE_MAX]={{0}},pdr[36][WIDE_MAX]={{0}};
 W qal[36][WIDE_MAX]={{0}},qar[36][WIDE_MAX]={{0}},pal[36][WIDE_MAX]={{0}},par[36][WIDE_MAX]={{0}};
 W pos=goal;
 while(pos){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){
   unsigned q=__builtin_ctzll(neg);neg&=neg-1;
   unsigned d=mask[p]&~mask[q],a=mask[p]^mask[q];
   for(int w=0;w<nw;w++){
    W l=L[(size_t)d*nw+w],r=R[(size_t)d*nw+w];
    qdl[q][w]|=l;qdr[q][w]|=r;pdl[p][w]|=l;pdr[p][w]|=r;
    if(mode){
     l=L[(size_t)a*nw+w];r=R[(size_t)a*nw+w];
     qal[q][w]|=l;qar[q][w]|=r;pal[p][w]|=l;par[p][w]|=r;
    }
   }
  }
 }
 for(int w=0;w<nw;w++)al[w]=ar[w]=va[w],ol[w]=orr[w]=vo[w];
 W neg=full^goal;
 while(neg){
  unsigned q=__builtin_ctzll(neg);neg&=neg-1;
  for(int w=0;w<nw;w++){
   if(mode==2){al[w]&=~(qal[q][w]&qdr[q][w]);ar[w]&=~(qdl[q][w]&qar[q][w]);}
   else if(mode){al[w]&=~(qal[q][w]&qar[q][w]);ar[w]=al[w];}
   else{al[w]&=~(qdl[q][w]&qdr[q][w]);ar[w]=al[w];}
  }
 }
 for(int w=0;w<nw;w++)if(al[w]||ar[w])return 0;
 pos=goal;
 while(pos){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;
  for(int w=0;w<nw;w++){
   if(mode==2){ol[w]&=~(pal[p][w]&pdr[p][w]);orr[w]&=~(pdl[p][w]&par[p][w]);}
   else if(mode){ol[w]&=~(pal[p][w]&par[p][w]);orr[w]=ol[w];}
   else{ol[w]&=~(pdl[p][w]&pdr[p][w]);orr[w]=ol[w];}
  }
 }
 for(int w=0;w<nw;w++)if(ol[w]||orr[w])return 0;
 return 1;
}
