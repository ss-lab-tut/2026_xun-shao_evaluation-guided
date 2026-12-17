from pathlib import Path
import csv,os,subprocess
from concurrent.futures import ThreadPoolExecutor
s=Path('cache/edge.cpp').read_text().split('int main(')[0]
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('void run(Config cfg,','''double initialB[N],initialRef[N],cmd[D*48][N],targets[D*48],reduction0[D*48];
bool used[D*48][N],confirm[D*48][N]; int queries[D*48];
void run(Config cfg,''')
edit('initDiff[i]=h.b-h.ref;', 'initDiff[i]=h.b-h.ref;initialB[i]=h.b;initialRef[i]=h.ref;')
edit('h.b+=.90;', 'cmd[d*48+t][i]=-1;h.b+=.90;')
edit('if(!warm)cout<<"E "', 'if(!warm){cmd[d*48+t][i]=u;confirm[d*48+t][i]=ok;} if(!warm)cout<<"E "')
edit('if(!warm)cout<<"S "', '''if(!warm){int n=d*48+t;targets[n]=target;reduction0[n]=done-gap;
    queries[n]=req;copy(asked,asked+N,used[n]);}if(!warm)cout<<"S "''')
Path('cache/rescue.cpp').write_text(s+Path('reentry/src/rescue.cpp').read_text())
subprocess.run(['g++','-O3','-std=c++17','cache/rescue.cpp','-o','cache/rescue'],check=True)
with open('reentry/results/plans.csv') as g:cases=list(csv.reader(g))[1:]
def job(t):return subprocess.check_output(['cache/rescue',*t]).decode()
with open('reentry/results/rescue.csv','w') as f,ThreadPoolExecutor(int(os.environ.get('WORKERS',5))) as ex:
    print('year,seed,rank,local,pct,miss,credit,full,extraTx,moved,unplaced,extraQueries',file=f)
    for line in ex.map(job,[t[:3]+[m] for t in cases if int(t[1])>1000000 for m in ['0','3']]):f.write(line)
