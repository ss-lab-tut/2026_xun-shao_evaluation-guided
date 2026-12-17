"""Stress test after choosing M2. Complete all 256 individual counterfactuals."""
from assess import *
from concurrent.futures import ThreadPoolExecutor
import subprocess,os
stage=int(argv[1]) if len(argv)>1 else 2
assert stage in (1,2,3,9)
name='fleet' if stage==2 else 'fleet'+str(stage)
s=Path('cache/district.cpp').read_text().replace('y,seed,1,9,128','y,seed,0,9,128')
# On the prescribed path, mark deviations that ever change a received quote.
s=s.replace('int policies[N]', 'bool different[N][4]={};double baseU[N];int policies[N]')
s=s.replace('if(policyA==1&&k==0)q=0;', '''if(focus==-1 && heard){
     double options[4]={q,k==0?0.:q,step*floor((available[i]+EPS)/step),0.};
     for(int b=0;b<4;b++) if(options[b]!=options[policyA])different[i][b]=true;
    }
    if(policyA==1&&k==0)q=0;''')
s=s.replace('if(i==focus)port[0]=ui;', 'if(i==focus)port[0]=ui; if(focus==-1)baseU[i]=ui;')
s=s.replace('    cout<<y<<', '''    if(focus==-1){
        for(int i=0;i<N;i++)for(int b=0;b<4;b++)if(!different[i][b])
        cout<<y<<','<<seed<<','<<i<<','<<b<<','<<baseU[i]<<','<<credited<<','<<sends<<','<<failures<<','<<payout<<'\\n';
        return;
    }
    cout<<y<<''')
s=s.replace(' for(focus=start;', ''' focus=-1;
 run({y,seed,0,9,128,2,100,0,2300},0,0);
 for(focus=start;''').replace('a++){policies[focus]', 'a++)if(different[focus][a]){policies[focus]')
cfg={1:'0,8,128,2,100,0,2300',2:'0,9,128,2,100,0,2300',3:'0,9,128,2,100,0,4300',9:'1,9,128,2,100,0,2300'}[stage]
s=s.replace('0,9,128,2,100,0,2300',cfg)
Path('cache/fleet.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/fleet.cpp','-o','cache/fleet'],check=True)
def run(y):
    data=load(2,y)
    p=select(data[:32],'CE')
    data=load(stage,y)
    assert p.max()>1-1e-10
    rule=['0']*256
    a,b=divmod(p.argmax(),4)
    rule[11]=str(a);rule[243]=str(b)
    def simulate(i):
        return subprocess.check_output(['cache/fleet',str(y),'645528',str(i),str(i+16),''.join(rule)]).decode().splitlines()
    with ThreadPoolExecutor(int(os.environ.get('WORKERS',6))) as pool:
        lines=sorted(set(line for block in pool.map(simulate,range(0,256,16)) for line in block))
    assert len(lines)==1024
    for line in lines:
        l=line.split(',');i,j=map(int,l[2:4])
        if i in [11,243]:
            r=data[32,4*(j if i==11 else a)+(j if i==243 else b)]
            assert np.allclose(np.array(l[4:],float),r[[int(i==243),2,4,5,6]],atol=1e-7,rtol=0)
        yield line+','+rule[i]
with open('results/'+name+'.csv','w') as f:
    print('year,seed,home,action,u,credit,sends,fail,pay,advised',file=f)
    for y in [11,12]:
        for line in run(y):print(line,file=f)
        f.flush();print(y,flush=True)
