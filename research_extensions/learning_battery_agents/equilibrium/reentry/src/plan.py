"""Extract physically delivered reference caps, including fallout from lost ACKs, from the prior controller."""
from pathlib import Path
import subprocess,numpy as np,os,itertools
from concurrent.futures import ThreadPoolExecutor
s=Path('reentry/src/base.cpp').read_text()
def put(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
put('initDiff[i]=h.b-h.ref;', '''initDiff[i]=h.b-h.ref;
                 cout<<"H "<<i<<" "<<h.b<<" "<<h.ref<<" "<<h.margin<<"\\n";''')
put('h.b+=.90;', '''cout<<"E "<<d*48+t<<" "<<i<<" -1 "<<h.b<<"\\n";h.b+=.90;''')
put('h.b-=u;', '''if(!warm)cout<<"E "<<d*48+t<<" "<<i<<" "<<u<<" "<<h.b<<"\\n";
                    h.b-=u;''')
put('double reduction=done-gap,credit=', '''if(!warm)cout<<"S "<<d*48+t<<" "<<target<<" "<<done-gap<<"\\n";
            double reduction=done-gap,credit=''')
put('profit+=ui;', '''cout<<"U "<<i<<" "<<ui<<"\\n";
        profit+=ui;''')
put('if(heard && scheme==3){', 'if(policyA==0)assert(abs(cap-q)<1e-8); if(heard && scheme==3){')
s=s[:s.index('    auto output=')]+r'''    cout<<"F "<<y<<" "<<seed<<" "<<Mode<<" "<<credited<<" "<<sends<<" "<<failures<<" "<<payout<<" "<<pre<<" "<<whole<<" "<<extraDays<<" "<<maxdiff<<" "<<worst<<" "<<profit<<"\n";
}
int main(int argc,char**argv){
    rebate=.50;ceiling=2.36;scheme=1;fee=1.18;limitActions=1;focus=-1;
    int y=atoi(argv[1]),seed=atoi(argv[2]);init(y);world.build(seed);cout<<setprecision(17);
    run({y,seed,0,atoi(argv[3]),128,2,100,0,2300},0,0);
}
'''
Path('cache/plan.cpp').write_text(s)
subprocess.run(['g++','-std=c++17','-O3','cache/plan.cpp','-o','cache/plan'],check=True)
prior=np.random.default_rng(261218).choice(900000,64,replace=False)[32:]+100000
fresh=np.random.default_rng(1812119).choice(900000,32,replace=False)+1100000
def job(js):
    y,z,r=js
    a=subprocess.check_output(['cache/plan',str(y),str(z),str(r)])
    assert a.splitlines()[-1].startswith(b'F ')
    Path(f'cache/paths/{y}_{z}_{r}').write_bytes(a)
    return ','.join(a.decode().splitlines()[-1].split()[1:])
with ThreadPoolExecutor(int(os.environ.get('WORKERS',5))) as pool,open('reentry/results/plans.csv','w') as f:
    print('year,seed,rank,credit,sends,miss,pay,pre,full,carry_days,maxextra,min_balance,profit',file=f)
    for j,line in enumerate(pool.map(job,itertools.product([11,12],np.r_[prior,fresh],[8,9]))):
        print(line,file=f,flush=True)
        if j%32==31:print(j+1,flush=True)
