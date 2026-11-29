// Witness-only stochastic search; every result must be independently replayed.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>

struct Gate { int op,a,b; };
using Gates=std::vector<Gate>;
struct Result { int loss,a,b; };
constexpr uint16_t raw[8]={15,240,3840,61440,4369,8738,17476,34952};

Result eval(const Gates& g,uint16_t target) {
    uint16_t w[64];
    std::copy(raw,raw+8,w);
    for (size_t i=0;i<g.size();i++){
        const auto &x=g[i];
        w[8+i]=x.op ? w[x.a]|w[x.b] : w[x.a]&w[x.b];
    }
    int ma=17,mb=17,ia=0,ib=0;
    for (int i=0;i<int(8+g.size());i++){
        int a=__builtin_popcount(unsigned(w[i]^target)),b=16-a;
        if(a<ma){ma=a;ia=i;}
        if(b<mb){mb=b;ib=i;}
    }
    return {ma+mb,ia,ib};
}

int main(int argc,char**argv){
    if(argc!=5)return 2;
    unsigned mask=std::stoul(argv[1]),k=std::stoul(argv[2]);
    int seconds=std::stoi(argv[3]); unsigned seed=std::stoul(argv[4]);
    if(mask>65535||k<1||k>30||seconds<1||seconds>600)return 2;
    std::mt19937 gen(seed);
    auto rnd=[&](int n){return int(gen()%n);};
    std::vector<Gates> seeds;
    int n;
    while(std::cin>>n){
        if(n<0||n>30)return 2;
        Gates g;
        for(int i=0;i<n;i++){
            Gate q; if(!(std::cin>>q.op>>q.a>>q.b))return 2;
            if(q.op<0||q.op>1||q.a<0||q.b<0||q.a>=8+i||q.b>=8+i)return 2;
            g.push_back(q);
        }
        // Remove excess trailing gates; dead gates are allowed in search.
        if(g.size()>k)g.resize(k);
        while(g.size()<k){int i=8+g.size();g.push_back({rnd(2),rnd(i),rnd(i)});}
        seeds.push_back(g);
    }
    auto stop=std::chrono::steady_clock::now()+std::chrono::seconds(seconds);
    int best=100; uint64_t trials=0,restarts=0;
    std::uniform_real_distribution<double> uni(0,1);
    while(std::chrono::steady_clock::now()<stop){
        Gates g;
        if(!seeds.empty()&&rnd(5)!=0)g=seeds[rnd(seeds.size())];
        else for(unsigned i=0;i<k;i++)g.push_back({rnd(2),rnd(8+i),rnd(8+i)});
        auto cur=eval(g,mask);restarts++;
        for(int t=0;t<12000;t++){
            int i=rnd(k);Gate prev=g[i];
            switch(rnd(5)){
                case 0:g[i].op^=1;break;
                case 1:g[i].a=rnd(8+i);break;
                case 2:g[i].b=rnd(8+i);break;
                default:g[i]={rnd(2),rnd(8+i),rnd(8+i)};break;
            }
            auto q=eval(g,mask);trials++;
            double temp=0.12+1.4*(1.-t/12000.);
            if(q.loss<=cur.loss||uni(gen)<std::exp((cur.loss-q.loss)/temp))cur=q;
            else g[i]=prev;
            if(cur.loss<best){
                best=cur.loss;
                std::cerr<<"best "<<best<<" evaluations "<<trials<<" restarts "<<restarts<<"\n";
                if(best==0){
                    std::cout<<"{\"mask\":"<<mask<<",\"gates\":[";
                    for(unsigned j=0;j<k;j++){if(j)std::cout<<",";auto z=g[j];
                        std::cout<<"["<<z.op<<","<<z.a<<","<<z.b<<"]";}
                    std::cout<<"],\"outputs\":["<<cur.a<<","<<cur.b<<"]}\n";
                    return 0;
                }
            }
        }
    }
    std::cerr<<"done loss "<<best<<" evaluations "<<trials<<" restarts "<<restarts<<"\n";
    return 1;
}
