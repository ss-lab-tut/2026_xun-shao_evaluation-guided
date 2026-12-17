"""Reference-path experiments. No household or link outcome in the future is exposed."""
from pathlib import Path
import subprocess,numpy as np,csv,os
from concurrent.futures import ThreadPoolExecutor
s=Path('cache/plan.cpp').read_text()
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
sub('void run(Config cfg,',r'''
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
void run(Config cfg,''')
sub('double requirement=max(0.,target+gap);','double requirement=max(0.,target+gap+(d<119?0:.25*bufferQ));')
sub('choice[i][k]={qual,estimate,base,x};','''if(local&&marked[i]==d*48+t&&k==1){
                        estimate=max(.01,reported[i]);
                        se+=pow(reported[i]-.25*floor(4*available[i]+EPS),2); probes++;
                    }
                    choice[i][k]={qual,estimate,base,x};''')
sub('if(!heard||!q)continue;', '''if(!q)sendReport(d,t,i,h.b,in,heard);
                if(!heard||!q)continue;''')
sub('h.recent=u;', '''sendReport(d,t,i,h.b,int(link(2))+int(!(link(2)&&link(3))&&link(4)),ok);
                h.recent=u;''')
sub('rebate=.50;ceiling=2.36;', 'local=atoi(argv[4]);bufferQ=atoi(argv[5]);rebate=.50;ceiling=2.36;')
sub('<<worst<<" "<<profit','<<worst<<" "<<profit<<" "<<local<<" "<<bufferQ<<" "<<count3<<" "<<probes<<" "<<se')
Path('cache/edge.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/edge.cpp','-o','cache/edge'],check=True)
def job(t):
    raw=subprocess.check_output(['cache/edge',*map(str,t)])
    Path('cache/paths/'+'_'.join(map(str,t))).write_bytes(raw)
    return ','.join(raw.decode().splitlines()[-1].split()[1:])
with open('reentry/results/plans.csv') as f:cases=list(csv.reader(f))[1:]
jobs=[(*t[:3],a,b) for t in cases if int(t[1])>1000000 for a,b in ([(0,1),(0,2)] if t[2]=='9' else [])+[(1,0),(2,0),(3,0)]]
with ThreadPoolExecutor(int(os.environ.get('WORKERS',5))) as pool,open('reentry/results/edge.csv','w') as f:
    print('year,seed,rank,credit,sends,miss,pay,pre,full,carry_days,maxextra,min_balance,profit,local,buffer,fields,probes,se',file=f)
    for j,line in enumerate(pool.map(job,jobs)):
        print(line,file=f,flush=True)
        if j%32==31:print(j+1,flush=True)
