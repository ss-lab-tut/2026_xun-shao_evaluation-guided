"""Minimize day payout with an unrestricted ex-post per-slot linear rate in [.86,1.18].
Single-slot lower bounds suffice if feasible. Otherwise solve the joint covering LP.
Also recompute the proposed full-payment value without prefix recursion.
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import linprog
import subprocess,os,csv,numpy as np
s=Path('reentry/src/device.cpp').read_text()
s=s.replace('ep=a.back().R;', '''ep=a.back().R;
        if(h.n>1){
            double zprice[4]={};
            for(int j=0;j<4;j++)for(int r=1;r<=h.w[j];r++)
                zprice[j]=max(zprice[j],a[h.stride[j]*r].g/(.25*r)+cost-low);
            double val=0,gap=0,compare=0;
            for(int j=0;j<4;j++)val+=zprice[j]*h.w[j]*.25;
            for(auto &z:a){
                double cover=0;for(int j=0;j<4;j++)cover+=zprice[j]*z.q[j]*.25;
                double need=z.g+(cost-low)*z.x;
                compare=max(compare,need);gap=max(gap,need-cover);
                assert(ep-z.R>=-EPS&&ep-z.R<=(top-low)*(h.size-z.x)+EPS);
            }
            assert(abs(compare-ep)<EPS);
            cout<<h.n<<" "<<h.size*low<<" "<<val<<" "<<gap;
            if(gap>1e-9){
                for(int j=0;j<4;j++)cout<<" "<<h.w[j]*.25;
                for(auto &z:a){
                    for(int j=0;j<4;j++)cout<<" "<<z.q[j]*.25;
                    cout<<" "<<z.g+(cost-low)*z.x;
                }
            }
            cout<<"\\n";
        }''')
s=s.replace('ofstream detail("cache/paths/"+name+".prices");','ofstream detail;')
s=s.replace('for(int i=0;i<N;i++)one(i,detail);','cout<<setprecision(15);for(int i=0;i<N;i++)one(i,detail);return 0;')
Path('cache/slots.cpp').write_text(s)
subprocess.run(['g++','-Icache','-std=c++17','-O3','cache/slots.cpp','-o','cache/slots'],check=True)
def one(p):
    out=subprocess.check_output(['cache/slots',p['year'],p['seed'],'9','3']).decode()
    total=.5*float(p['pre']);n=hard=0
    for line in out.splitlines():
        v=np.fromstring(line,sep=' ');n+=1
        total+=v[1]
        if v[3]<=1e-9:total+=v[2]
        else:
            hard+=1
            a=v[8:].reshape(-1,5)
            opt=linprog(v[4:8],-a[:,:4],-a[:,4],bounds=(0,.32))
            assert opt.success and opt.fun+1e-7>=v[2]
            total+=opt.fun
    return [p['year'],p['seed'],n,hard,total]
with open('reentry/results/edge.csv') as f:cases=[p for p in csv.DictReader(f) if p['rank']=='9' and p['local']=='3']
with open('reentry/results/slots.csv','w') as f,ThreadPoolExecutor(3) as pool:
    w=csv.writer(f,lineterminator='\n');w.writerow(['year','seed','days','lp','slotpay'])
    for row in pool.map(one,cases):w.writerow(row);f.flush()
