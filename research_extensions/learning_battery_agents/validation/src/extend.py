"""Generate a local test binary from the submitted candidate, preserving the original arms."""
from pathlib import Path
from sys import argv
s=Path('../src/restore.cpp').read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('struct Device{','''
int victim=-1,alt=0;
struct OptionQ{
    double V[32][4]={},lastScore=0;
    int n[32][4]={},pos=-1,act=-1,changed=0;
    int choose(int st,int count,double score,double rng,double pick,double gamma,bool explore){
        if(pos>=0){
            double y=score-lastScore+gamma**max_element(V[st],V[st]+count);
            double &w=V[pos][act];
            w+=(y-w)/pow(3+(++n[pos][act]),.62);
        }
        lastScore=score;pos=st;
        act=max_element(V[st],V[st]+count)-V[st];
        if(explore&&rng<.12)act=min(count-1,(int)(count*pick));
        changed+=act!=0;
        return act;
    }
};
struct Device{''')
sub('Device a[N]; Ridge reg[2];','''Device a[N]; Ridge reg[2];
    OptionQ home[N],op;int action[N]={};
    mt19937 rng(seed+123456); auto rand0=[&](){return rng()/4294967296.;};
    double scoreB=0;
    const bool localRL=Ai==2,centralRL=Mode==11;
    // The unmodified common first 119 days are retained. Q-learning starts on day 119.
    double uc[2][N]={},pull[2][N]={};
    int choiceCount[4]={},homeCount[3]={};''')
sub('double ref=0,cur=0,available[N];','''double ref=0,cur=0,available[N];
            if(t==33 && d>=119 && localRL) for(int i=0;i<N;i++){
                auto &h=a[i];
                double score=h.earned-h.wear-h.bill+h.normal+.4*(h.b-h.ref-initDiff[i]);
                int st=(h.b>.25)+int(h.b>1.5)+3*int(h.daily>0 || h.failDebt>.1);
                double u0=rand0(),u1=rand0();
                action[i]=home[i].choose(st,3,score,u0,u1,.93,d<282);
                homeCount[action[i]]++;
            }''')
sub('bool warm=d<119;', '''bool warm=d<119;
            double fee0=(d<119?.50:.50+.10*feeLevel);
            if(centralRL&&!warm){
                int st=j+4*int(Q>1)+8*int(requirement>2.5)+16*int(bank-escrow<1.21*requirement*(4-j));
                double u0=rand0(),u1=rand0();
                int arm=op.choose(st,4,scoreB,u0,u1,.96,d<282);
                choiceCount[arm]++;
                mode=arm==3?8:9;
                fee0=arm==0?.50:(arm==1?.70:(arm==2?.30:.50));
            }''')
sub('double feePenalty=(d<119?.50:.50+.10*feeLevel)/','double feePenalty=fee0/')
sub('double q=0,gain=0;','double q=0,gain=0;')
sub('[i][ai];','[i][min(1,ai)];')
sub('                if(heard){','''                if(in&&!warm){
                    int policyA=localRL?action[i]:0;
                    if(i==victim)policyA=alt;
                    double qmax=step*floor((available[i]+EPS)/step);
                    if(policyA==1 && k==0)q=0; // decline standard rate
                    if(policyA==2)q=qmax;      // accept either at feasible maximum
                    if(policyA==3)q=0;         // decline all evening requests
                    if(policyA==4 && k==0)q=min(q,step); // small standard offer
                }
                if(mode==12||mode==13){
                    pull[k][i]++;uc[k][i]+=heard?q:0;
                }
                if(heard){''')
sub('if(warm&&d<58)score=', '''if(mode==12||mode==13){
                            double n=pull[z][i];
                            double U=n?min(1.,uc[z][i]/n+sqrt(2.5*log(stamp+1)/(2*n))):1.;
                            // Same price, outage and burden logic as the control.
                            if(mode==13)U=min(1.,uc[z][i]/max(1.,n)+sqrt(.1*log(stamp+1)/(2*max(1.,n))));
                            score=U*(1-z*feePenalty)*pow(.24,cold[world.group[i]])/(1+.20*h.failDebt);
                        }
                        if(warm&&d<58)score=''')
sub('assert(escrow<=bank+EPS', '''if(!warm)scoreB+=credit-.15*paid_slot-.003*(req+reply+grants+ack)-((j==3&&nmiss)?3:0);
            assert(escrow<=bank+EPS''')
sub('    assert(argc==10);','''    assert(argc==10||argc==12);
    if(argc==12){victim=atoi(argv[10]);alt=atoi(argv[11]);}''')
sub('    for(int i=0;i<N;i++){\n        auto&h=a[i]; double end=', '''    if(centralRL||localRL){
        cerr<<op.changed;
        for(int v:choiceCount)cerr<<","<<v;
        for(int v:homeCount)cerr<<","<<v;
        cerr<<"\\n";
    }
    for(int i=0;i<N;i++){
        auto&h=a[i]; double end=''')
if 'geo' in argv:
 sub('N=256','N=64')
 sub('int prepLimit=countPrep==16?','int prepLimit=countPrep==16?')
 sub('):countPrep;','):countPrep/4;')
 sub('slots=d<119?64:Slots','slots=d<119?16:Slots')
Path('cache/'+('geo' if 'geo' in argv else 'team')+'.cpp').write_text(s)
