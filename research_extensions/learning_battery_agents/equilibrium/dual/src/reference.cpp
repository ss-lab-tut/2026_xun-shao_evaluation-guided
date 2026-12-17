// Joint edge decisions and communication-limited battery recruitment.
// Single-threaded, no external RNG state. Day d warm-up is real simulated operation.
#include <bits/stdc++.h>
using namespace std;
constexpr int N=256,D=364,H=4,A=2,P=18;
constexpr double E=5.692099788303083, EPS=1e-8;
double net[D][48][N],value[D][H][N][2][13],goal[D][H],sun[D][H];
int len[267];unsigned char bit[267][4485];
template<class T>void load(ifstream& f,T &v){f.read((char*)&v,sizeof(v));assert(f);}
void init(int y){
    ifstream f("cache/"+to_string(y)+".bin",ios::binary);
    load(f,net);load(f,value);load(f,goal);load(f,sun);load(f,len);load(f,bit);
    assert(f.peek()==EOF);
}
double charge(double &b,double raw,double price,double& bill,double floorSoc=0.){
    double draw=min({max(0.,b-floorSoc),1.5,max(0.,-raw)});
    double put=min({(E-b)/.9,1.5,max(raw,0.)});
    b+=.9*put-draw;
    assert(b>=-EPS&&b<=E+EPS);
    double grid=-raw-draw+put;
    bill+=max(0.,grid)*price+min(0.,grid)*.15+.05*draw;
    return grid;
}
double val(const double* y,double b){
    b=clamp(b,0.,E);int k=min(11,int(b*2));
    return y[k]+(y[k+1]-y[k])*(b-.5*k)/(k==11?E-5.5:.5);
}
struct Device{
    double b=E/2,ref=E/2,bill=0,normal=0,wear=0,earned=0;
    double margin,run=0,daily=0;
    double total=0,hits=0,clean=0,link=0,sold[2]={},seen[2]={},failDebt=0;
    double report=0,recent=0;int last=-200,charged=-1;
};
using Vec=array<double,P>;
struct Ridge{
    double inv[P][P]={}; Vec theta{};
    Ridge(){for(int i=0;i<P;i++)inv[i][i]=.05;}
    double eval(const Vec& x)const{return inner_product(x.begin(),x.end(),theta.begin(),0.);}
    void add(const Vec& x,double label){
        Vec z{};
        for(int i=0;i<P;i++)z[i]=inner_product(x.begin(),x.end(),inv[i],0.);
        double step=1/(1.+inner_product(z.begin(),z.end(),x.begin(),0.));
        double e=label-eval(x);
        for(int i=0;i<P;i++){
            theta[i]+=step*e*z[i];
            for(int j=0;j<P;j++)inv[i][j]-=step*z[i]*z[j];
        }
    }
};
struct Candidate {double rate,pred,prior;Vec x;};
struct Config {int year,seed,home,rank,slots,radio,scale,tariff,storage;};
struct World{
    int lnk[N],group[N],offset[D][4][N];
    bool fault[D][4][16]={};double margin[N],noise[D][4][N];
    void build(int seed){
        mt19937 gen(seed);
        vector<int> p(267),s(N);iota(p.begin(),p.end(),0);iota(s.begin(),s.end(),0);
        shuffle(p.begin(),p.end(),gen);shuffle(s.begin(),s.end(),gen);
        auto rnd=[&](){return gen()/4294967296.;};
        for(int i=0;i<N;i++){lnk[i]=p[i];group[i]=s[i]/16;margin[i]=.02+.16*rnd();}
        for(int d=0;d<D;d++){
            for(int i=0;i<N;i++){
                int start=gen()%(len[lnk[i]]-23);
                for(int j=0;j<4;j++){offset[d][j][i]=start+6*j;noise[d][j][i]=rnd();}
            }
            for(int j=0;j<4;j++)for(int g=0;g<16;g++)
                fault[d][j][g]=(rnd()<((j&&fault[d][j-1][g])?.68:.045));
        }
    }
} world;
double price(int t){return (t>=34&&t<42)?1.:((t>=14&&t<34)?.65:.4);}
const int ACOUNT=10;
int scheme,limitActions,whichRank;
double fee,ceiling;double rebate;
bool different[N][ACOUNT]={};
struct Log{int priority=0,ordinary=0;double hp=0,lp=0,benefit=0;};
Log baseLog[N];double baseU[N];int policies[N]={},focus=0;

int local=0,bufferQ=0,marked[N];double reported[N];
int count3=0,probes=0;double se=0;
double nextAmount(double b,double x){
    if(x>0)return 0;
    return .25*floor(4*max(0.,min({1.,b+x,1.5+x}))+EPS);
}
// Forecast the post-command next-slot deliverable amount. No future labels.
void sendReport(int d,int t,int i,double b,int packets,bool received){
    if(!local||t>=37||d<119||!packets)return;
    count3+=packets;
    if(!received)return;
    double pred=0;
    if(local==1)pred=nextAmount(b,net[d][t][i]);
    else{
        // Matched 28-day historical mean, or local ridge regression with 3 lags.
        double mu[4]={},data[28][4]={};
        for(int a=0;a<28;a++){
            auto &x=data[a];int day=d-a-1;
            for(int j=0;j<3;j++)x[j]=net[day][t-j][i];
            x[3]=nextAmount(b,net[day][t+1][i]);
            for(int j=0;j<4;j++)mu[j]+=x[j]/28;
        }
        pred=mu[3];
        if(local==3){
            double M[3][4]={};
            for(int j=0;j<3;j++){
                for(int k=0;k<4;k++)for(auto &x:data)M[j][k]+=(x[j]-mu[j])*(x[k]-mu[k]);
                M[j][j]+=.25;
            }
            for(int j=0;j<3;j++){
                double div=M[j][j];for(int k=j;k<4;k++)M[j][k]/=div;
                for(int r=0;r<3;r++)if(r!=j){
                    double tmp=M[r][j];for(int k=j;k<4;k++)M[r][k]-=tmp*M[j][k];
                }
            }
            for(int j=0;j<3;j++)pred+=(net[d][t-j][i]-mu[j])*M[j][3];
        }
    }
    marked[i]=d*48+t+1;reported[i]=.25*round(4*clamp(pred,0.,1.));
}
double alpha;int armMode;double hitsU[N],nU[N];
void run(Config cfg,int first,int second){
    Log audit[N]={};double deliveredQuote[N]={},possible[N]={};double cash=0,maxdiff=0,cumulative=0,worst=0;int extraDays=0;double maxUse=0;int blocked=0;double credited=0,whole=0,payout=0,profit=0,pre=0,port[2]={};
    int sends=0,failures=0;
    auto [y,seed,Ai,Mode,Slots,radio,Scale,Tariff,storage]=cfg;
    int feeLevel=Tariff/10;Tariff%=10;
    int policy=storage/1000, countPrep=(storage/100)%10*4;
    int trigger[D][18]={};
    if(policy){
        ifstream f("outputs/triggers"+to_string(y)+".txt");
        for(auto &row:trigger)for(auto &v:row){f>>v;assert(f);}
    }
    double resolution=storage==100?.05:.25;
    storage%=100;
    Device a[N]; Ridge reg[2];
    for(int i=0;i<N;i++)a[i].margin=world.margin[i];
    double Q=0, C=0; // accumulated event misses and excess polling opportunities
    double avgErr=0; int count=0;
    double initDiff[N];
    for(int d=0;d<D;d++){
        int ai=d<119?0:Ai,mode=d<119?1:Mode,slots=d<119?64:Slots,scale=d<119?100:Scale,tariff=d<119?0:Tariff;
        if(d==119){
            Q=C=0;
            for(int i=0;i<N;i++){
                auto &h=a[i];h.bill=h.normal=h.earned=h.wear=h.run=0;h.failDebt=0;
                initDiff[i]=h.b-h.ref;
                 cout<<"H "<<i<<" "<<h.b<<" "<<h.ref<<" "<<h.margin<<"\n";
            }
        }
        for(auto &h:a){h.daily=0;h.recent=0;}
        double total=0;
        for(int j=0;j<4;j++)total+=.5*goal[d][j]*scale/100.;
        double allot=1.65*total,bank=allot+cash,paid=0,escrow=0;
        // Code 4: keep room for an evening target at the high unit price.
        // This protects spending capacity, not delivery; rebound and retries still matter.
        int prepLimit=countPrep==16?min(12,int(floor((bank-1.21*total+EPS)/.65))):countPrep;
        int nmiss=0,asks=0;
        double extra=0;int prepTx=0;
        for(int t=0;t<48;t++){
            double ref=0,cur=0,available[N];
            double step=d<119?.25:resolution;
            double keep=(t>=28&&t<34)?.5*storage:0.;
            for(int i=0;i<N;i++){
                auto &h=a[i];
                // No simultaneous battery discharge and charging at 16:30.
                bool eligible=h.b<EPS && net[d][t][i]<=0;
                ref+=charge(h.ref,net[d][t][i],price(t),h.normal,keep);
                cur+=charge(h.b,net[d][t][i],price(t),h.bill,keep);
                if(t==33 && d>=119 && policy && (policy==19||trigger[d][policy-1]) &&
                   ((i+13*d+seed)%N)<prepLimit && escrow+rebate<=bank+EPS){
                    // A one-kWh purchase invitation, paid at cost. A missing receipt
                    // keeps its entire authorization until end-of-day reconciliation.
                    int L=len[world.lnk[i]], start=world.offset[d][0][i];
                    bool down=radio==2 && world.fault[d][0][world.group[i]];
                    auto pass=[&](int r){return !radio||(!down&&bit[world.lnk[i]][(start+L-r)%L]);};
                    prepTx++;
                    bool received=pass(2), yes=received&&eligible;
                    prepTx+=received;
                    if(yes||!(received&&pass(1)))escrow+=rebate;
                    if(yes){
                        // Received charging receipts reset the stale state estimate.
                        if((mode>=8)&&pass(1)){
                            h.report=.90; h.recent=0; h.last=d*4-1; h.charged=d;
                        }
                        cout<<"E "<<d*48+t<<" "<<i<<" -1 "<<h.b<<"\n";h.b+=.90; h.bill+=.65; h.earned+=rebate; paid+=rebate; extra++;
                    }
                }
                available[i]=net[d][t][i]>0?0.:min({1.,h.b,max(0.,1.5+net[d][t][i])});
            }
            if(t<34||t>=38||d<30)continue;
            int j=t-34, stamp=d*4+j;
            double target=.5*goal[d][j]*scale/100.;
            // Perfect aggregate baseline meter (no individual reports), held exogenous net power.
            double gap=cur-ref;
            double requirement=max(0.,target+gap+(d<119?0:.25*bufferQ));
            bool warm=d<119;
            Candidate choice[N][2]; bool asked[N]={};
            double offer[2]={.86,1.21};
            if(!warm && scheme==1){tariff=1;offer[1]=fee;}

            if(!warm && scheme==3){tariff=1;offer[1]=fee;}



            int cold[16]={};
            double phys=0;
            for(int i=0;i<N;i++){
                auto &h=a[i];phys+=available[i];
                double qual=(h.clean+4)/(h.link+5);
                double age=stamp-h.last;
                double fresh=exp(-age/4.);
                for(int k=0;k<2;k++){
                    double hist=(h.sold[k]+1.5*.36)/(h.seen[k]+1.5);
                    double blend=(h.hits+2)/(h.total+5);
                    double base=.7*hist+.3*blend;
                    double carry=clamp(h.report-h.recent,0.,1.);
                    if(mode!=0)base+=.5*fresh*(carry-base);
                    if(mode>=6){ // single-slot storage persistence with physical debit
                        double same=age<=j+int(h.charged==d)?exp(-(age-1)*.45):0.;
                        double expected=max(0.,h.report-h.recent-.25*age);
                        base=hist+same*(min(1.,expected)*(k?1.:hist)-hist);
                    }
                    double v=sun[d][j],phase=6.28318530718*d/365;
                    Vec x{1.,base,hist,blend,qual,fresh,carry,fresh*carry,v,v*blend,
                          sin(phase),cos(phase),j/3.,h.recent*.33,min(h.total/12.,1.),
                          min(h.seen[k]/8.,1.),double(age<=4),double(age<=1)};
                    double estimate=base;
                    if(mode==2||mode==3||mode==5||mode==7||mode==9)estimate+=reg[k].eval(x);
                    estimate=clamp(estimate,.01,1.);
                    if(local&&marked[i]==d*48+t&&k==1){
                        estimate=max(.01,reported[i]);
                        se+=pow(reported[i]-.25*floor(4*available[i]+EPS),2); probes++;
                    }
                    choice[i][k]={qual,estimate,base,x};
                }
            }
            int req=0,reply=0,grants=0,ack=0,negative=0,stale=0,high=0,black=0;
            double predSum=0,done=0,known=0,unseen=0,quote=0,paid_slot=0;
            for(int m=0;m<slots;m++){
                // Each unacknowledged grant is escrowed at full price.
                if(known>=requirement-EPS)break;
                if(!warm&&armMode==0&&predSum>requirement-.5)break;
                double best=-1e99;int id=-1,k=-1;
                double rem=requirement-known;
                bool flat=(mode==3||mode==4);
                double debt=flat?0.:min(2.,Q*.20);
                double tight=clamp(rem/max(1,slots-m),0.,1.);
                double shadow=flat?0.:min(1.,C/(slots*2.));
                double feePenalty=(d<119?.50:.50+.10*feeLevel)/(1+debt+3*tight+shadow);
                for(int z=0;z<2;z++){
                    if((tariff==1&&z==0)||(tariff==2&&z==1))continue;
                    if(bank-escrow<step*offer[z]-EPS)continue;
                    for(int i=0;i<N;i++)if(!asked[i]){
                        auto &h=a[i];auto &ch=choice[i][z];
                        double chance=ch.rate;
                        double utility=ch.pred*chance*chance*chance;
                        if(mode==10)utility=sqrt(ch.pred)*chance*chance*chance;
                        double exploration=.045/sqrt(1+h.seen[z]);
                        double score=utility*(1-z*feePenalty)+exploration;
                        if(mode!=5)score*=pow(.24,cold[world.group[i]]);
                        if(!flat)score/=1+.20*h.failDebt;
                        if(warm&&d<58)score=world.noise[d][j][i]+.1*(z==((stamp+i)%2));
                        if(!warm){
                            double m=nU[i]?hitsU[i]/nU[i]:0;
                            score=nU[i]?min(1.,m+sqrt(alpha*log(stamp-119*4+2)/(2*nU[i]))):2.;
                            if(armMode>=2){
                                if(marked[i]==d*48+t)score=reported[i]*chance;
                                score*=pow(.24,cold[world.group[i]]);
                            }
                        }
                        if(!warm && scheme==3)
                            score*=(1.+deliveredQuote[i])/(1.+possible[i]);
                        if(score>best){best=score;k=z;id=i;}
                    }
                }
                if(id<0)break;
                int i=id;auto &h=a[i];auto &ch=choice[i][k];
                asked[i]=true;req++;high+=k;asks++;
                bool down=radio==2&&world.fault[d][j][world.group[i]];
                auto link=[&](int r){return radio==0||(!down && bit[world.lnk[i]][world.offset[d][j][i]+r]);};
                bool in=link(0);reply+=in;
                bool heard=in&&link(1);
                if(!heard){cold[world.group[i]]++;black+=down;}
                // Local controller alone knows present energy and historical cost curve.
                double q=0,gain=0;
                const double *p=value[d][j][i][ai];
                if(in){
                    for(double u=step;u<=available[i]+EPS;u+=step){
                        double netGain=(offer[k]-.05-h.margin)*u-(val(p,h.b)-val(p,h.b-u));
                        if(netGain< -EPS)break; // the operator may grant a smaller block
                        if(netGain>=gain){q=u;gain=netGain;}
                    }
                }
                if(in && !warm){
                    if(k)audit[i].priority++;else audit[i].ordinary++;
                    int policyA=policies[i];
                    double cap=step*floor((available[i]+EPS)/step);
                    double opts[ACOUNT]={q,k==0?0.:q,cap,0.,j<2?0.:q,j>=2?0.:q,
                        min(q,step),h.b<1.?0.:q,(d%2==0)?q:0.,h.daily>0.?0.:q};
                    if(focus==-1 && heard)for(int b=0;b<limitActions;b++)
                        if(opts[b]!=opts[policyA])different[i][b]=true;
                    q=opts[policyA];
                    if(policyA==0)assert(abs(cap-q)<1e-8); if(heard && scheme==3){
                        // One 3-bit capacity field on replies only. Physical limit must be verifiable.
                        deliveredQuote[i]+=q;possible[i]+=cap;
                    }
                }
                if(heard){
                    negative+=q==0;quote+=q;
                    if(d>=119){avgErr+=pow(ch.pred-q,2);count++;}
                    reg[k].add(ch.x,q-ch.prior);
                    h.seen[k]++; h.sold[k]+=q;h.hits+=q;h.total++;
                    h.last=stamp;h.report=h.b;h.recent=0;
                }
                h.clean+=heard;h.link++;
                if(k){predSum+=nU[i]?hitsU[i]/nU[i]:0.;nU[i]++;hitsU[i]+=heard?q:0.;}
                if(!q)sendReport(d,t,i,h.b,in,heard);
                if(!heard||!q)continue;
                // Restrict grants to profitable prefixes. Curves need not be concave.
                double u=min({q,ceil((rem-EPS)/step)*step,floor((bank-escrow+EPS)/step/offer[k])*step});
                if(u<step)continue;
                grants++;escrow+=u*offer[k];
                bool got=link(2);
                bool ok=got&&link(3);
                if(!ok){grants++;got=got||link(4);ok=link(4)&&link(5);}
                // A duplicate command carries the same ID. Its only side effect is another ACK.
                ack+=int(link(2))+int(!(link(2)&&link(3))&&link(4));
                if(got){
                    if(!warm)cout<<"E "<<d*48+t<<" "<<i<<" "<<u<<" "<<h.b<<"\n";
                    h.b-=u;done+=u;h.daily+=u;h.run+=u;
                    if(k)audit[i].hp+=u;else audit[i].lp+=u;h.earned+=u*offer[k];paid+=u*offer[k];paid_slot+=u*offer[k];
                    h.wear+=u*(.05+h.margin);
                    assert(h.b>=-EPS&&u<=available[i]+EPS);
                }
                if(ok)known+=u;
                if(got&&!ok){unseen+=u;stale++;}
                // An operator pessimistically debits even unconfirmed capacity.
                sendReport(d,t,i,h.b,int(link(2))+int(!(link(2)&&link(3))&&link(4)),ok);
                h.recent=u;
            }
            if(!warm)cout<<"S "<<d*48+t<<" "<<target<<" "<<done-gap<<"\n";
            double reduction=done-gap,credit=clamp(reduction,0.,target);
            int fail=reduction+EPS<target;nmiss+=fail;
            assert(escrow<=bank+EPS&&paid<=escrow+EPS&&known<=done+EPS);
            if(!warm){credited+=credit;sends+=req+reply+grants+ack;}
        }
        if(d>=119){
            maxUse=max(maxUse,escrow/bank);
            extraDays+=paid>allot+EPS;
            maxdiff=max(maxdiff,paid-allot);
            cumulative+=allot-paid;worst=min(worst,cumulative);
            cash=min(ceiling,max(0.,bank-paid));
            assert(cumulative+EPS>=cash);blocked+=nmiss>0&&bank-escrow<.25*(scheme?fee:.86)-EPS;failures+=(nmiss>0);if(!nmiss)whole+=total;
            payout+=paid;pre+=extra;sends+=prepTx;
        }
        for(auto &h:a){
            h.failDebt=max(0.,h.failDebt+h.daily-.10);
            for(int k=0;k<2;k++){h.seen[k]*=.985;h.sold[k]*=.985;}
            h.hits*=.985;h.total*=.985;h.link*=.985;h.clean*=.985;
        }
        if(d>=119){Q=max(0.,Q+(nmiss>0)-.10);C=max(0.,C+asks-2.*slots);}
    }
    for(int i=0;i<N;i++){
        auto&h=a[i]; double end=h.b-h.ref;
        double ui=h.earned-h.wear-h.bill+h.normal+.4*(end-initDiff[i]);
        cout<<"U "<<i<<" "<<ui<<"\n";
        profit+=ui;
        if(i==focus)port[0]=ui; if(focus==-1){baseU[i]=ui;baseLog[i]=audit[i];}
    }
    cout<<"F "<<y<<" "<<seed<<" "<<Mode<<" "<<credited<<" "<<sends<<" "<<failures<<" "<<payout<<" "<<pre<<" "<<whole<<" "<<extraDays<<" "<<maxdiff<<" "<<worst<<" "<<profit<<" "<<local<<" "<<bufferQ<<" "<<count3<<" "<<probes<<" "<<se<<"\n";
}
int main(int argc,char**argv){
    armMode=atoi(argv[4]);alpha=atof(argv[5]);local=armMode==2?3:(armMode==4?1:(armMode==5?2:0));bufferQ=0;rebate=.50;ceiling=2.36;scheme=1;fee=1.18;limitActions=1;focus=-1;
    int y=atoi(argv[1]),seed=atoi(argv[2]);init(y);world.build(seed);cout<<setprecision(17);
    run({y,seed,0,atoi(argv[3]),128,2,100,0,2300},0,0);
}
