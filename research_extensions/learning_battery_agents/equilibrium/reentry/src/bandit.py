"""Adapt the CUCB-Avg index (arXiv 2003.09505, Alg 2) to kWh replies. No claim of original-model regret."""
from pathlib import Path
import csv,os,subprocess
from concurrent.futures import ThreadPoolExecutor
s=Path('cache/edge.cpp').read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('void run(Config cfg,','double alpha;int armMode;double hitsU[N],nU[N];\nvoid run(Config cfg,')
edit('if(!warm && scheme==3)\n                            score', '''if(!warm){
                            double m=nU[i]?hitsU[i]/nU[i]:0;
                            score=nU[i]?min(1.,m+sqrt(alpha*log(stamp-119*4+2)/(2*nU[i]))):2.;
                            if(armMode==2){
                                if(marked[i]==d*48+t)score=reported[i]*chance;
                                score*=pow(.24,cold[world.group[i]]);
                            }
                        }
                        if(!warm && scheme==3)
                            score''')
edit('double done=0,known=0,','double predSum=0,done=0,known=0,')
edit('if(known>=requirement-EPS)break;', '''if(known>=requirement-EPS)break;
                if(!warm&&armMode==0&&predSum>requirement-.5)break;''')
edit('if(!q)sendReport','''if(k){predSum+=nU[i]?hitsU[i]/nU[i]:0.;nU[i]++;hitsU[i]+=heard?q:0.;}
                if(!q)sendReport''')
edit('local=atoi(argv[4]);bufferQ=atoi(argv[5]);','armMode=atoi(argv[4]);alpha=atof(argv[5]);local=armMode==2?3:0;bufferQ=0;')
Path('cache/bandit.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/bandit.cpp','-o','cache/bandit'],check=True)
with open('reentry/results/plans.csv') as g:cases=list(csv.reader(g))[1:]
def job(t):
    data=subprocess.check_output(['cache/bandit',*map(str,t)])
    if t[-2:]==(2,.1):Path('cache/paths/'+str(t[0])+'_'+str(t[1])+'_21').write_bytes(data)
    return ','.join(data.decode().splitlines()[-1].split()[1:]) + ','+str(t[-2])+','+str(t[-1])
with open('reentry/results/bandit.csv','w') as f,ThreadPoolExecutor(int(os.environ.get('WORKERS',5))) as ex:
    print('year,seed,rank,credit,sends,miss,pay,pre,full,carry_days,maxextra,min_balance,profit,local,buffer,fields,probes,se,variant,alpha',file=f)
    for line in ex.map(job,[(t[0],t[1],21,m,a) for t in cases if int(t[1])>1000000 and t[2]=='9' for a in (.1,2.) for m in range(3)]):print(line,file=f,flush=True)
def one(r):return subprocess.check_output(["cache/device",*r[:2],"21","0"]).decode()
with open('reentry/results/bandit_audit.csv','w') as f,ThreadPoolExecutor(5) as p:
    f.write(open('reentry/results/audit.csv').readline())
    for l in p.map(one,[r for r in cases if r[2]=='9' and int(r[1])>1000000]):f.write(l)
