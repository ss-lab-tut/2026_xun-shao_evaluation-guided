"""Instrument the policy audit with posted prices and a larger deviation menu."""
from pathlib import Path
import subprocess
# Build the original path instrumentation, keeping warmup and battery updates.
src=Path('src/fleet.py').read_text().split('def run(y):')[0]
src=src[:src.index('stage=int')]+'stage=2\n'+src[src.index('assert stage in'):]
src=src[:src.index("Path('cache/fleet.cpp')")]
import sys
sys.path.insert(0,'src')
exec(src)
def sub(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
sub('bool different[N][4]={};','''const int ACOUNT=10;
int scheme,limitActions,whichRank;
double fee;
bool different[N][ACOUNT]={};
struct Log{int priority=0,ordinary=0;double hp=0,lp=0,benefit=0;};
Log baseLog[N];''')
sub('double credited=0,','Log audit[N]={};double deliveredQuote[N]={},possible[N]={};double maxUse=0;int blocked=0;double credited=0,')
sub('double offer[2]={.86,1.21};','''double offer[2]={.86,1.21};
            if(!warm && scheme==1){tariff=1;offer[1]=fee;}

            if(!warm && scheme==3){tariff=1;offer[1]=fee;}


''')
sub('if(score>best)', """if(!warm && scheme==3)
                            score*=(1.+deliveredQuote[i])/(1.+possible[i]);
                        if(score>best)""")

sub('if(in && !warm && true){' ,'''if(in && !warm){
                    if(k)audit[i].priority++;else audit[i].ordinary++;''')
l=s.index('                    if(focus==-1 && heard)')
r=s.index('                if(heard){',l)
s=s[:l]+'''                    double cap=step*floor((available[i]+EPS)/step);
                    double opts[ACOUNT]={q,k==0?0.:q,cap,0.,j<2?0.:q,j>=2?0.:q,
                        min(q,step),h.b<1.?0.:q,(d%2==0)?q:0.,h.daily>0.?0.:q};
                    if(focus==-1 && heard)for(int b=0;b<limitActions;b++)
                        if(opts[b]!=opts[policyA])different[i][b]=true;
                    q=opts[policyA];
                    if(heard && scheme==3){
                        // One 3-bit capacity field on replies only. Physical limit must be verifiable.
                        deliveredQuote[i]+=q;possible[i]+=cap;
                    }
                }
'''+s[r:]
sub('h.earned+=u*offer[k];','if(k)audit[i].hp+=u;else audit[i].lp+=u;h.earned+=u*offer[k];')
sub('failures+=(nmiss>0);','maxUse=max(maxUse,escrow/bank);blocked+=nmiss>0&&bank-escrow<.25*(scheme?fee:.86)-EPS;failures+=(nmiss>0);')
sub('if(focus==-1)baseU[i]=ui;', 'if(focus==-1){baseU[i]=ui;baseLog[i]=audit[i];}')
l=s.index('    if(focus==-1){\n        for(int i=0;i<N;i++)for(int b=0;b<4;b++)')
s=s[:l]+r'''    auto output=[&](int i,int b,double u){
        auto t=audit[i];
        cout<<y<<','<<seed<<','<<scheme<<','<<fee<<','<<Mode<<','<<i<<','<<b<<','<<u<<','<<t.priority<<','<<t.ordinary<<','<<t.hp<<','<<t.lp<<','<<credited<<','<<sends<<','<<failures<<','<<payout<<','<<pre<<','<<maxUse<<','<<blocked<<','<<whole<<','<<profit<<'\n';
    };
    if(focus==-1){
        for(int i=0;i<N;i++)for(int b=0;b<limitActions;b++)if(!different[i][b])
            output(i,b,baseU[i]);
        return;
    }
    output(focus,policies[focus],port[0]);
}
int main(int argc,char**argv){
 assert(argc==11);
 int y=atoi(argv[1]),seed=atoi(argv[2]);int start=atoi(argv[3]),end=atoi(argv[4]);
 init(y);world.build(seed);cout<<setprecision(14);
 string profile=argv[5];assert(profile.size()==N);
 for(int i=0;i<N;i++)policies[i]=profile[i]-'0';
 scheme=atoi(argv[6]); fee=atof(argv[7]); limitActions=atoi(argv[8]);whichRank=atoi(argv[9]);
 int prep=atoi(argv[10]);assert(limitActions<=ACOUNT);
 auto play=[&](){run({y,seed,0,whichRank,128,2,100,0,prep},0,0);};
 focus=-1;play();
 for(focus=start;focus<end;focus++){
   int old=policies[focus];
   for(int a=0;a<limitActions;a++)if(different[focus][a]){policies[focus]=a;play();}
   policies[focus]=old;
 }
}
'''
s=s.replace('scheme=atoi(argv[6]);','scheme=atoi(argv[6]);assert(scheme==0||scheme==1||scheme==3);')
Path('cache/post.cpp').write_text(s)
subprocess.run(['g++','-std=c++17','-O3','cache/post.cpp','-o','cache/post.next'],check=True)

Path('cache/post.next').replace('cache/post')
