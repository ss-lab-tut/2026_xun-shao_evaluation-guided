from pathlib import Path
import subprocess
S=Path('dual/src')
s=(S/'reference.cpp').read_text()
def sub(u,v):
 global s
 assert s.count(u)==1,u
 s=s.replace(u,v)
sub('void run(Config cfg,',(S/'policy.h').read_text()+'\nvoid run(Config cfg,')
sub('initDiff[i]=h.b-h.ref;', '''fixedM[i]=nU[i]?min(1.,hitsU[i]/nU[i]+sqrt(.1*log(2.)/(2*nU[i]))):2.;
                 fixedP[i]=(h.clean+4)/(h.link+5);
                 initDiff[i]=h.b-h.ref;''')
sub('double allot=1.65*total,','''if((d-119)%7==0)fill(weekUse,weekUse+N,0.);
        if(d>=119){
            st=dayState(total,cash);oldTx=sends;
            pick=cen==2?pickAction(d,st):cen>=3?cen-3:1;
        }
        double allot=1.65*total,''')
sub('int req=0,reply=0,','''double orderScore[N];
            if(!warm) for(int i=0;i<N;i++){
                double p=cen==0?fixedP[i]:choice[i][1].rate;
                double v=cen==0?fixedM[i]:(nU[i]?min(1.,hitsU[i]/nU[i]+sqrt(.1*log(stamp-119*4+2)/(2*nU[i]))):2.);
                if(marked[i]==d*48+t)v=reported[i]*p;
                if(pick>0&&ignoredTo[i]>=d*48+t) v=-.1;
                if(pick==2) v*=min(1.,p*p);
                if(allowance==1&&a[i].daily>=1.-EPS)v=-.2;
                if(allowance==3&&weekUse[i]>=3.-EPS)v=-.2;
                orderScore[i]=v;
            }
            int req=0,reply=0,''')
a=s.index('                        if(!warm){\n                            double m=nU[i]')
b=s.index('                        if(!warm && scheme==3',a)
s=s[:a]+s[b:]
sub('for(int z=0;z<2;z++){','''if(!warm){
                    if(bank-escrow>=step*offer[1]-EPS){
                        double damp[16];for(int g=0;g<16;g++)damp[g]=pow(.24,cold[g]);
                        for(int i=0;i<N;i++)if(!asked[i]&&orderScore[i]>=0){
                            double score=orderScore[i]*damp[world.group[i]];
                            if(score>best){id=i;best=score;k=1;}
                        }
                    }
                }else for(int z=0;z<2;z++){''')
sub('if(!q)sendReport(d,t,i,h.b,in,heard);','if(!q)report(d,t,i,h.b,in,heard);')
sub('sendReport(d,t,i,h.b,int(link(2))','report(d,t,i,h.b,int(link(2))')
sub('if(u<step)continue;', '''if(!warm&&allowance==1)u=min(u,1.-h.daily);
                if(!warm&&allowance==3)u=min(u,3.-weekUse[i]);
                if(u<step)continue;''')
sub('h.daily+=u;','h.daily+=u;weekUse[i]+=u;')
sub('payout+=paid;pre+=extra;sends+=prepTx;','''payout+=paid;pre+=extra;sends+=prepTx;
            if(cen==2){
                double targetNext=0;
                if(d+1<D)for(int j=0;j<4;j++)targetNext+=.5*goal[d+1][j];
                int ns=dayState(targetNext,cash);
                double r=(100.-(sends-oldTx)-150.*(nmiss>0))/100.;
                double bestNext=d==D-1?0.:*max_element(Qval[ns],Qval[ns]+3);
                Qval[st][pick]+= .20*(r+.90*bestNext-Qval[st][pick]);
            }''')
sub('<<probes<<" "<<se','<<probes<<" "<<se<<" "<<flags<<" "<<sel[0]<<" "<<sel[1]<<" "<<sel[2]')
s=s[:s.index('int main(')]+r'''
int main(int argc,char**argv){
    int y=atoi(argv[1]);init(y);
    int seed,mode;
    while(cin>>seed>>cen>>home>>allowance>>mode){
        flags=probes=count3=0;se=0;
        fill(sel,sel+3,0);memset(Qval,0,sizeof Qval);memset(usedState,0,sizeof usedState);
        fill(ignoredTo,ignoredTo+N,0);fill(marked,marked+N,0);
        fill(hitsU,hitsU+N,0.);fill(nU,nU+N,0.);
        armMode=2;learner.seed(seed+391);world.build(seed);
        local=home?3:0;bufferQ=0;rebate=.50;ceiling=2.36;scheme=1;fee=1.18;limitActions=1;focus=-1;
        cout<<setprecision(17);
        run({y,seed,0,mode,128,2,100,0,2300},0,0);
        cout<<flush;
    }
}
'''
Path('cache/joint.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/joint.cpp','-o','cache/joint'],check=True)
