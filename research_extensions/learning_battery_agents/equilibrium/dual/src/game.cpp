// Full-information follower oracle. State is the household's usable energy.
// All price multipliers share every physical transition, but not their Bellman decisions.
#include "common.h"
constexpr int M=7;
const double factor[M]={0,.5,.75,.9,.95,.99,1};
struct Back {int parent,code;bool buy;};
struct Node {double soc;array<double,M> score;array<Back,M> prev;};
struct Answer{
    int good=0,changed=0,ndropped=0;
    double pay=0,held=0,gain=0,worst=0,devsum=0,actual=0;
    double physical[T]={};
} ans[M];
double gfix=0,costSE[2]={},costAE[2]={},costBias[2]={};int costN=0;
struct Block{
    int day,start,end,pre,prev;
    bool buy;
    double old;
    Day h;
    vector<Row> actions;
    Block(int d,int i,int earlier,double b):day(d),start(d*48+34),end(min(T,start+47)),pre(start-1),prev(earlier),buy(grant[pre][i]<0),old(b),h(d,i),actions(h.n){}
};
void runHome(int i){
    double k=.05+margin[i],ref=initial[i];
    vector<Block> all;all.reserve(D);
    vector<vector<Node>> nodes(1);
    nodes[0].push_back({ref,{},{}});
    int last=FIRST*48;
    array<double,M> obey{};
    for(int d=FIRST;d<D;d++){
        int pre=d*48+33,start=pre+1;
        if(grant[pre][i]>=0 && !grant[start][i] && !grant[start+1][i] && !grant[start+2][i] && !grant[start+3][i])continue;
        all.emplace_back(d,i,last,ref);auto &blk=all.back();auto &h=blk.h;auto &a=blk.actions;
        double c=normal(i,ref,last,start);if(blk.buy){assert(ref<EPS);ref+=.9;c+=.15;}
        c+=normal(i,ref,start,start+1);
        for(int code=0;code<h.n;code++){
            auto& z=a[code];
            for(int j=0;j<4;j++){z.q[j]=(code/h.stride[j])%(h.w[j]+1);z.x+=.25*z.q[j];}
            assert(h.simulate(ref,i,z));
            z.g=a[0].c-z.c+(h.end==T?.4:U)*(z.b-a[0].b);
            z.R=max(0.,z.g+(cost-low)*z.x);
            for(int j=0;j<4;j++)if(z.q[j])z.R=max(z.R,a[code-h.stride[j]].R);
        }
        for(int j=0;j<4;j++)if(h.w[j] && d<D-1){
            // Realized 24h opportunity cost, no new activations, same pre-grant state.
            double b=preB[start+j][i],u=h.w[j]*.25,high=b,small=b-u;
            double label=normal(i,small,start+j+1,start+j+49)-normal(i,high,start+j+1,start+j+49);
            for(int r=0;r<2;r++){
                auto *p=value[d][j][i][r];double e=val(p,b)-val(p,b-u)-label;
                costSE[r]+=e*e;costAE[r]+=abs(e);costBias[r]+=e;
            }
            costN++;
        }
        for(int m=0;m<M;m++)obey[m]+=(low-k)*h.size+factor[m]*a.back().R-c-a[0].c;
        vector<Node> nxt;map<long,int> index;
        int id=-1;
        for(auto &v:nodes.back()){
            id++;double b=v.soc;
            double c0=normal(i,b,last,pre);bool can=blk.buy&&b<EPS;
            c0+=normal(i,b,pre,start);
            for(int take=int(can);take>=0;take--){
                double b1=b+.9*take;
                double c1=c0+.15*take+normal(i,b1,start,start+1);
                for(int code=0;code<h.n;code++){
                    Row z=a[code];if(!h.simulate(b1,i,z))continue;
                    auto [it,added]=index.emplace(grid(z.b),(int)nxt.size());
                    if(added){nxt.push_back({z.b,{},{}});nxt.back().score.fill(-1e99);}
                    Node &w=nxt[it->second];assert(abs(w.soc-z.b)<1.1e-9);
                    double diff=(low-k)*(h.size-z.x)-c1-z.c,bonus=a.back().R-z.R;
                    for(int m=0;m<M;m++){
                        double valueNow=v.score[m]+diff+factor[m]*bonus;
                        if(valueNow>w.score[m]+1e-11){
                            w.score[m]=valueNow;w.prev[m]={id,code,bool(take)};
                        }
                    }
                }
            }
        }
        nodes.push_back(move(nxt));last=h.end;ref=a[0].b;
    }
    if(all.empty())return;
    double cLast=normal(i,ref,last,T);
    for(auto& v:nodes.back()){
        double b=v.soc,z=normal(i,b,last,T);
        for(auto &p:v.score)p+=.4*b-z;
    }
    for(int m=0;m<M;m++){
        auto &A=ans[m];int id=0;
        for(int s=1;s<(int)nodes.back().size();s++)if(nodes.back()[s].score[m]>nodes.back()[id].score[m])id=s;
        double base=obey[m]-cLast+.4*ref,adv=nodes.back()[id].score[m]-base;
        assert(adv>=-1e-7); if(m==M-1)assert(adv<1e-7);
        A.good+=adv>1e-7;A.gain+=max(0.,adv);A.worst=max(A.worst,adv);
        // Explicit tie rule: use full compliance whenever it is a best reply to tolerance.
        vector<Back> choice(all.size());
        for(int t=(int)all.size()-1;t>=0;t--){
            auto w=nodes[t+1][id].prev[m];id=w.parent;choice[t]=adv<=1e-9?Back{0,0,all[t].buy}:w;
        }
        double B=initial[i],paid=0,expense=0;int slot=FIRST*48;
        for(int t=0;t<(int)all.size();t++){
            auto &blk=all[t];auto &act=blk.actions;auto &opt=choice[t];auto &z=act[opt.code];
            double R=factor[m]*act.back().R,x=blk.h.size;
            A.held+=.5*blk.buy+low*x+R;
            paid+=.50*opt.buy+low*(x-z.x)+R-factor[m]*z.R;
            A.devsum+=z.x;A.ndropped+=blk.buy&&!opt.buy;
            expense+=.65*opt.buy+k*(x-z.x);
            double S=blk.old;
            for(;slot<blk.end;slot++){
                int d=slot/48,j=slot%48;double dummy=0;
                double x0=net[d][j][i],refGrid=charge(S,x0,price(j),dummy),gridNow=charge(B,x0,price(j),expense);
                if(slot==blk.pre){S+=.9*blk.buy;B+=.9*opt.buy;}
                if(slot>=blk.start && slot<blk.start+4){
                    double e=.25*grant[slot][i],f=.25*z.q[slot-blk.start];S-=e;B-=e-f;
                    assert(B>-EPS);A.physical[slot]+=refGrid-gridNow-f;
                }else if(j>=34&&j<38)A.physical[slot]+=refGrid-gridNow;
            }
        }
        double S=all.back().actions[0].b;
        for(;slot<T;slot++){
            int d=slot/48,j=slot%48;double tmp=0,x=net[d][j][i];
            double diff=charge(S,x,price(j),tmp)-charge(B,x,price(j),expense);
            if(j>=34&&j<38)A.physical[slot]+=diff;
        }
        double check=paid-expense+.4*B;
        gfix=max(gfix,abs(check-nodes.back()[std::distance(nodes.back().begin(),max_element(nodes.back().begin(),nodes.back().end(),[m](auto &a,auto &b){return a.score[m]<b.score[m];}))].score[m]));
        assert(gfix<1e-6);A.pay+=paid;
    }
}
int main(int argc,char**argv){
    year=atoi(argv[1]);init(year);cout<<setprecision(14);
    while(cin>>seed>>ranker){
        fill(ans,ans+M,Answer());memset(grant,0,sizeof grant);costN=0;gfix=0;
        for(int j=0;j<2;j++)costSE[j]=costAE[j]=costBias[j]=0;
        string path="cache/paths/"+to_string(year)+"_"+to_string(seed)+"_"+to_string(ranker);
        ifstream f(path);assert(f);string tag;double expected=0,origmiss=0,tx=0;
        while(f>>tag){
            int t,i;double x;
            if(tag=="H")f>>i>>initial[i]>>control[i]>>margin[i];
            if(tag=="S")f>>t>>tgt[t]>>slot[t];
            if(tag=="E"){f>>t>>i>>x>>preB[t][i];grant[t][i]=x<0?-1:lround(x*4);}
            if(tag=="U")f>>i>>referenceU[i];
            if(tag=="F"){int a,r,v;f>>a>>r>>v>>expected>>tx>>origmiss;break;}
        }
        for(int i=0;i<N;i++)runHome(i);
        for(int m=0;m<M;m++){
            auto &A=ans[m];double amount=0,whole=0;int miss=0;
            for(int d=FIRST;d<D;d++){
                bool fail=false;double total=0;
                for(int j=34;j<38;j++){
                    int t=d*48+j;double k=slot[t]+A.physical[t];
                    amount+=clamp(k,0.,tgt[t]);fail|=k+EPS<tgt[t];total+=tgt[t];
                }
                miss+=fail;if(!fail)whole+=total;
            }
            if(m==M-1)assert(abs(amount-expected)<1e-6&&miss==origmiss);
            cout<<year<<','<<seed<<','<<ranker<<','<<factor[m]<<','<<A.good<<','<<A.gain<<','<<A.worst<<','<<A.held<<','<<A.pay<<','<<A.devsum<<','<<A.ndropped<<','<<amount<<','<<whole<<','<<miss<<','<<tx<<','<<gfix<<','<<costN;
            for(int j=0;j<2;j++)cout<<','<<costSE[j]<<','<<costAE[j]<<','<<costBias[j];
            cout<<'\n';
        }
        cout<<flush;
    }
}
