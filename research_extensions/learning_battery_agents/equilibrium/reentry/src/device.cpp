// Full counterfactuals on a reference controller, on the household edge.
// Build a standalone copy of the first physical routines from the previous release.
#include "physics.h"
#include <map>
constexpr int FIRST=119, T=D*48, K=6;
constexpr double top=1.18, cost=.23, low=.86, U=.95, L=1./6;
const char* label[K]={"upper","mid","queue","linear","envelope","floor_bound"};
double price(int t){t%=48;return t>=34&&t<42?1.:(t>=14&&t<34?.65:.4);}
double initial[N],control[N],margin[N],referenceU[N],preB[T][N],slot[T],tgt[T];
int grant[T][N];
double normal(int i,double& b,int left,int right){
    double c=0;
    for(int t=left;t<right;t++)charge(b,net[t/48][t%48][i],price(t),c);
    return c;
}
struct State{double b;array<double,K> payoff;};
struct Row{double x,b,c,g,R,px[K];int q[4];};
struct Tot{
    double paid=0,total=0,maxgain=0,peak=0,regret=0,one=0,worst=0;
    long positive=0,certfail=0;int who=-1;
} stats[K];
long profiles=0,events=0;int largest=0,many=0;double gapU=0;
long grid(double b){return llround(b*1e9);}
double clamp0(double v){return max(0.,v);}
struct Day{
    int w[4],stride[4],n=1,start,end;double size=0;
    Day(int d,int i){
        start=d*48+34;end=min(T,start+47);
        for(int j=0;j<4;j++){w[j]=grant[start+j][i];stride[j]=n;n*=w[j]+1;size+=.25*w[j];}
    }
    bool simulate(double b,int i,Row& z)const{
        double c=0;
        for(int j=0;j<4;j++){
            if(j)c+=normal(i,b,start+j,start+j+1);
            double x=.25*(w[j]-z.q[j]);
            if(x>b+EPS)return false;
            b=clamp(b-x,0.,E);
        }
        z.c=c+normal(i,b,start+4,end);z.b=b;return true;
    }
};
int year,seed,ranker;
double carry,fixedpay,credit,totPay;
void one(int i,ofstream& detail){
    double b=initial[i],twin=control[i],u0=0,bill=0,earned=0,wear=0;
    double k=.05+margin[i];
    double Q[5][5]={};
    vector<State> states(1);states[0].b=b;states[0].payoff.fill(0);
    double obey[K]={};
    int last=FIRST*48;
    for(int d=FIRST;d<D;d++){
        int pre=d*48+33,start=pre+1;
        bool buy=grant[pre][i]==-1;
        double c=normal(i,b,last,pre+1);bill+=c;
        if(buy){assert(abs(b-preB[pre][i])<EPS);b+=.9;earned-=.15;}
        double initB=b;
        double c1=normal(i,b,start,start+1);bill+=c1;
        Day h(d,i);
        if(!buy && h.n==1){
            int end=min(T,d*48+48+33);
            double r=normal(i,b,start+1,end);bill+=r;
            for(auto&st:states){
                double z=normal(i,st.b,last,end);
                for(auto&v:st.payoff)v-=z;
            }
            for(auto&v:obey)v-=c+c1+r;
            last=end;continue;
        }
        vector<Row> a(h.n);
        double ep=0,rate=low,pred[2]={},qprice[4]={};
        for(int j=0;j<4;j++)if(h.w[j]){
            double sz=h.w[j]*.25,v=preB[start+j][i];
            bool block=false;
            for(int r=1;r<=h.w[j];r++)block|=Q[h.w[j]][r]>1e-9;
            qprice[j]=block?top:low;
            for(int m=0;m<2;m++){
                double *p=value[d][j][i][m];
                pred[m]+=max(0.,val(p,v)-val(p,v-sz)+(cost-low)*sz);
            }
        }
        for(int code=0;code<h.n;code++){
            auto &z=a[code];
            for(int j=0;j<4;j++){z.q[j]=(code/h.stride[j])%(h.w[j]+1);z.x+=.25*z.q[j];}
            assert(h.simulate(b,i,z));
            // refusal savings plus upper value of remaining extra energy
            double bound=h.end==T?.4:U;
            z.g=a[0].c-z.c+bound*(z.b-a[0].b);
            assert(z.g>=L*z.x-1e-7&&z.g<=U*z.x+1e-7);
            z.R=max(0.,z.g+(cost-low)*z.x);
            for(int j=0;j<4;j++)if(z.q[j])z.R=max(z.R,a[code-h.stride[j]].R);
            if(z.x>0)rate=max(rate,cost+z.g/z.x);
        }
        ep=a.back().R;
        if(h.n>1){
            profiles+=h.n;events++;largest=max(largest,h.n);
            detail<<year<<','<<seed<<','<<ranker<<','<<d<<','<<i<<','<<h.size<<','<<ep<<','<<pred[0]<<','<<pred[1]<<','<<rate<<','<<h.n<<'\n';
        }
        for(auto &z:a){
            double x=h.size-z.x;
            z.px[0]=top*x;z.px[1]=1.10*x;z.px[2]=0;z.px[3]=rate*x;z.px[4]=low*x+ep-z.R;z.px[5]=low*x;
            for(int j=0;j<4;j++)z.px[2]+=.25*qprice[j]*(h.w[j]-z.q[j]);
            for(int m=0;m<K;m++){
                assert(z.px[m]>=low*x-1e-7&&z.px[m]<=top*h.size+1e-7);
                double gain=z.g+k*z.x+z.px[m]-a[0].px[m];
                stats[m].peak=max(stats[m].peak,gain);
                if(gain>1e-7)stats[m].certfail++;
                if(m==0||m==3||m==4)assert(z.g+cost*z.x+z.px[m]<=a[0].px[m]+1e-7);
            }
        }
        // End-of-block update, separate queues per recommended amount and smaller response.
        for(int j=0;j<4;j++)for(int r=1;r<=h.w[j];r++){
            auto &z=a[h.stride[j]*r];
            double g=z.g+(k-qprice[j])*.25*r;
            double &v=Q[h.w[j]][r];v=max(0.,v+g);
            for(int m=0;m<K;m++)stats[m].one=max(stats[m].one,z.g+k*z.x+z.px[m]-a[0].px[m]);
        }
        // Independent finite-horizon best response, retaining every reachable SoC.
        map<long,State> next;
        for(auto &st:states){
            double b0=st.b;double c0=normal(i,b0,last,pre+1);
            double before=st.b;
            normal(i,before,last,pre);
            for(int take=0;take<=int(buy&&before<EPS);take++){
                double b1=b0+take*.9;if(b1>E+EPS)continue;
                double direct=c0+.15*take+normal(i,b1,start,start+1);
                for(auto&z:a){
                    Row other=z;if(!h.simulate(b1,i,other))continue;
                    auto id=grid(other.b);bool fresh=!next.count(id);auto &dest=next[id];
                    if(fresh){dest.b=other.b;dest.payoff.fill(-1e99);}
                    assert(abs(dest.b-other.b)<1.1e-9);
                    double extra=direct+other.c+k*(h.size-z.x);
                    for(int m=0;m<K;m++)dest.payoff[m]=max(dest.payoff[m],st.payoff[m]+z.px[m]-extra-(m==5?(cost-k)*(h.size-z.x):0.));
                }
            }
        }
        states.clear();for(auto &el:next)states.push_back(el.second);
        many=max(many,(int)states.size());
        for(int m=0;m<K;m++){
            stats[m].paid+=a[0].px[m]+.5*buy;
            obey[m]+=a[0].px[m]-(m==5?cost:k)*h.size-c-.15*buy-c1-a[0].c;
        }
        b=a[0].b;bill+=a[0].c;earned+=top*h.size;wear+=k*h.size;last=h.end;
    }
    assert(last==T);
    double usual=normal(i,twin,FIRST*48,T);
    double income=earned-wear-bill+usual+.4*(b-twin-initial[i]+control[i]);
    gapU=max(gapU,abs(income-referenceU[i]));
    assert(abs(income-referenceU[i])<1e-6);
    assert(abs(earned-wear-bill-obey[0])<1e-6);
    for(int m=0;m<K;m++){
        double best=-1e99;
        for(auto &st:states)best=max(best,st.payoff[m]+.4*st.b);
        double gain=best-obey[m]-.4*b;
        assert(gain>=-1e-6);
        if(m==0||m==3||m==4)assert(gain<1e-6);
        stats[m].total+=max(0.,gain);stats[m].positive+=gain>1e-7;
        if(gain>stats[m].maxgain){stats[m].maxgain=gain;stats[m].who=i;}
    }
    for(int v=1;v<=4;v++)for(int r=1;r<=v;r++)stats[2].regret=max(stats[2].regret,Q[v][r]);
}
int main(int argc,char**argv){
    year=atoi(argv[1]);seed=atoi(argv[2]);ranker=atoi(argv[3]);
    init(year);string name=to_string(year)+"_"+to_string(seed)+"_"+to_string(ranker);
    int local=atoi(argv[4]);
    if(local)name+="_"+to_string(local)+"_0";
    ifstream f("cache/paths/"+name);assert(f);string tag;
    ofstream detail("cache/paths/"+name+".prices");detail<<setprecision(14);
    while(f>>tag){
        int i,t;double x;
        if(tag=="H")f>>i,f>>initial[i]>>control[i]>>margin[i];
        if(tag=="U")f>>i,f>>referenceU[i];
        if(tag=="E"){f>>t>>i>>x>>preB[t][i];grant[t][i]=x<0?-1:lround(x*4);}
        if(tag=="S"){f>>t;f>>tgt[t]>>slot[t];}
        if(tag=="F"){int a,r,v;f>>a>>r>>v>>credit>>fixedpay>>carry>>totPay;break;}
    }
    for(int i=0;i<N;i++)one(i,detail);
    assert(abs(stats[0].paid-totPay)<1e-5);assert(stats[4].paid+1e-6>=stats[5].paid+stats[5].total);
    cout<<setprecision(14);
    for(int m=0;m<K;m++){
        auto &v=stats[m];
        cout<<year<<','<<seed<<','<<ranker<<','<<local<<','<<label[m]<<','<<v.paid<<','<<v.positive<<','<<v.maxgain<<','<<v.total<<','<<v.who<<','<<v.peak<<','<<v.one<<','<<v.certfail<<','<<v.regret<<','<<profiles<<','<<events<<','<<largest<<','<<many<<','<<gapU<<'\n';
    }
}
