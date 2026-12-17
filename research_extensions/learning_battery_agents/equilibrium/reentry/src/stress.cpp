#include "physics.h"
double refB[N],startB[N],target[D*48],base[D*48]; double price(int t){return t>=34&&t<42?1.:(t>=14&&t<34?.65:.4);}
double qty[D*48][N];
int main(int argc,char**argv){
    int year=atoi(argv[1]),seed=atoi(argv[2]),reserve=atoi(argv[3]),loc=atoi(argv[4]),order=atoi(argv[5]);
    init(year);cout<<setprecision(15);
    string name=to_string(year)+"_"+to_string(seed)+"_"+to_string(order);
    if(reserve||loc)name+="_"+to_string(loc)+"_"+to_string(reserve);
    ifstream f("cache/paths/"+name);assert(f);string tag;double expect=0,prevMiss;
    while(f>>tag){
        int i,t;double tmp;
        if(tag=="H"){f>>i;f>>startB[i]>>refB[i]>>tmp;}
        if(tag=="U")f>>i>>tmp;
        if(tag=="E"){f>>t>>i;f>>qty[t][i]>>tmp;}
        if(tag=="S"){f>>t;f>>target[t]>>base[t];}
        if(tag=="F"){int a,r,v;f>>a>>r>>v>>expect>>tmp>>prevMiss;break;}
    }
    for(int perc:{0,1,5,10}){
        mt19937 g(seed+319777);
        double b[N],ref[N],c=0,credit=0,full=0,lost=0;
        copy(startB,startB+N,b);copy(refB,refB+N,ref);
        int fails=0,declines=0;
        for(int d=119;d<D;d++){
            bool skip[N];for(bool &v:skip)v=g()/4294967296.<perc*.01;
            bool miss=false;double goalday=0;
            for(int t=0;t<48;t++){
                int t0=d*48+t;double signedKwh=0;
                for(int i=0;i<N;i++){
                    double x=net[d][t][i],u=qty[t0][i];
                    signedKwh+=charge(ref[i],x,price(t),c)-charge(b[i],x,price(t),c);
                    // Withhold discretionary discharge today; keep previously authorized top-ups only if feasible.
                    if(u<0&&b[i]+.9<=E+EPS&&b[i]<EPS)b[i]+=.9;
                    if(u>0){
                        double amount=skip[i]?0.:min(u,.25*floor((b[i]+EPS)*4));
                        b[i]-=amount;signedKwh+=amount;
                        if(amount<u-EPS){declines++;lost+=u-amount;}
                    }
                }
                if(target[t0]>0){
                    if(!perc)assert(abs(signedKwh-base[t0])<1e-7);
                    credit+=clamp(signedKwh,0.,target[t0]);
                    goalday+=target[t0];miss|=signedKwh+EPS<target[t0];
                }
            }
            fails+=miss;if(!miss)full+=goalday;
        }
        if(!perc)assert(abs(credit-expect)<1e-7&&fails==prevMiss);
        cout<<year<<','<<seed<<','<<order<<','<<loc<<','<<reserve<<','<<perc<<','<<fails<<','<<credit<<','<<full<<','<<declines<<','<<lost<<'\n';
    }
}
