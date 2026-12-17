"""M0 is the math control. M1 changes the 16:30 gate. M2 adds rank residuals. M3 uses only the rank residuals with the original PV gate."""
import os,subprocess,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from itertools import product
s=Path('cache/game.cpp').read_text()
s=s.replace('int first,int second){','int first,int second){\n    bool diff[2][4]={};')
s=s.replace('        double total=0;', '        double total=0;')
s=s.replace('int policyA=(i==11?first:second);','''int policyA=(i==11?first:second);
                    int which=i==11?0:1;
                    double reference=q;
                    if(policyA==1 && k==0)reference=0;
                    if(policyA==2)reference=step*floor((available[i]+EPS)/step);
                    if(policyA==3)reference=0;
                    double opts[4]={q,k==0?0.:q,step*floor((available[i]+EPS)/step),0.};
                    for(int act=0;act<4;act++)if(fabs(opts[act]-reference)>EPS)diff[which][act]=true;''')
s=s.replace('    cout<<y<<','''    for(int a=0;a<4;a++)for(int b=0;b<4;b++)if(!seen[a][b]&&!diff[0][a]&&!diff[1][b]){
    seen[a][b]=true;first=a;second=b;
    cout<<y<<''')
s='bool seen[4][4]={};\n'+s
s=s.replace('int main(int argc', '}\nint main(int argc')
s=s.replace('code++)run({y,seed,1,m,128,2,100,0,2300}', 'code++)if(!seen[code/4][code%4])run({y,seed,(m>=8?1:0),((m==2||m==3)?9:(m<8?8:m)),128,2,100,0,((m==0||m==3)?4300:2300)}')
Path('cache/step.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/step.cpp','-o','cache/step'],check=True)
seeds=np.random.default_rng(261218).choice(900000,64,replace=False)+100000
def job(arg):
    m,seed,y=arg
    f=Path(f'cache/s{m}_{y}_{seed}.txt')
    if not f.exists():
        x=subprocess.check_output(['cache/step',str(y),str(seed),str(m),'0','16']).decode().splitlines()
        x.sort(key=lambda l:l.split(',')[3:5]);assert len(x)==16
        f.write_text('\n'.join(x)+'\n')
    return f.read_text()
for seed,y in product(seeds[:3],[11,12]):
    assert job((9,seed,y))==Path(f'cache/t9_{y}_{seed}.txt').read_text()
with ThreadPoolExecutor(int(os.environ.get('WORKERS',4))) as pool:
    for m in (0,1,2,3):
        with open(f'results/matrix{m}.csv','w') as w:
            print('year,seed,rank,a,b,u,v,credit,full,sends,fail,pay,profit,grid',file=w)
            for i,t in enumerate(pool.map(job,product([m],seeds,[11,12]))):
                w.write(t)
                if i%16==15:w.flush();print(m,i+1,flush=True)
