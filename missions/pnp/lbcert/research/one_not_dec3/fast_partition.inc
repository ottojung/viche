/* For <=7 live signals, encode each possible unordered partition in
 * one bit.  A row pair eliminates every split whose specified side
 * lacks a separator. Keep the original component and signed-side
 * conditions exactly, rather than relaxing them. */
static uint64_t lnone[8][128],rnone[8][128],validpart[8];
static unsigned char prepped[8];
static void initpart(int n){
 unsigned all=(1u<<n)-1;
 for(unsigned l=1;l<(1u<<(n-1));l++){
  uint64_t bit=UINT64_C(1)<<l;validpart[n]|=bit;
  for(unsigned d=0;d<=all;d++){
   if(!(l&d))lnone[n][d]|=bit;
   if(!((all^l)&d))rnone[n][d]|=bit;
  }
 }
 prepped[n]=1;
}
static int fast_part(int n,unsigned *mask,unsigned *andlink,unsigned *orlink,int mode){
 if(!prepped[n])initpart(n);
 uint64_t va=validpart[n],vo=va;
 for(int i=0;i<n;i++){
  va&=lnone[n][andlink[i]]|rnone[n][andlink[i]];
  vo&=lnone[n][orlink[i]]|rnone[n][orlink[i]];
 }
 if(!va&&!vo)return 1;
 uint64_t qdl[36]={0},qdr[36]={0},pdl[36]={0},pdr[36]={0};
 uint64_t qal[36]={0},qar[36]={0},pal[36]={0},par[36]={0};
 W pos=goal;
 while(pos){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;W neg=full^goal;
  while(neg){
   unsigned q=__builtin_ctzll(neg);neg&=neg-1;
   unsigned d=mask[p]&~mask[q],a=mask[p]^mask[q];
   uint64_t l=lnone[n][d],r=rnone[n][d];
   qdl[q]|=l;qdr[q]|=r;pdl[p]|=l;pdr[p]|=r;
   if(mode){
    l=lnone[n][a];r=rnone[n][a];
    qal[q]|=l;qar[q]|=r;pal[p]|=l;par[p]|=r;
   }
  }
 }
 /* For each outer row, one side must separate it from all
  * opposite-labelled rows. If one NOT remains, choose ONE global
  * nonmonotone side, not a different side independently per row. */
 uint64_t vaL=va,vaR=va,voL=vo,voR=vo;
 W neg=full^goal;
 while(neg&&(vaL||vaR)){
  unsigned q=__builtin_ctzll(neg);neg&=neg-1;
  if(mode==2){
   vaL&=~(qal[q]&qdr[q]);vaR&=~(qdl[q]&qar[q]);
  }else if(mode){vaL&=~(qal[q]&qar[q]);vaR=vaL;}
  else{vaL&=~(qdl[q]&qdr[q]);vaR=vaL;}
 }
 if(vaL||vaR)return 0;
 pos=goal;
 while(pos&&(voL||voR)){
  unsigned p=__builtin_ctzll(pos);pos&=pos-1;
  if(mode==2){voL&=~(pal[p]&pdr[p]);voR&=~(pdl[p]&par[p]);}
  else if(mode){voL&=~(pal[p]&par[p]);voR=voL;}
  else{voL&=~(pdl[p]&pdr[p]);voR=voL;}
 }
 return !(voL||voR);
}
