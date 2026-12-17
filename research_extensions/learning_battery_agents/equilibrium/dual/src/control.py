"""Post hoc ablations. Keep the packet, next volume regression and analogue horizon unchanged."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,csv
p=Path('cache/joint.cpp').read_text()
p=p.replace('alg==6||alg==7||alg==8||alg==9','alg>=6').replace('alg==6?0:1','(alg==6||alg==8)?0:1')
p=p.replace('double x=r*(1.-.50*mc/.95);','if(alg==9)mc=.95;if(alg==10)mc=.475;double x=r*(1.-.50*mc/.95);')
Path('cache/ctrl.cpp').write_text(p)
subprocess.run(['g++','-std=c++17','-O3','cache/ctrl.cpp','-o','cache/ctrl'],check=True)
B=Path('dual/results')
def one(task):
 y,z=task
 p=subprocess.Popen(['cache/ctrl',y],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 data=[];args=[]
 for seed in z:
    for h in (8,9,10):
        id=3040+h
        p.stdin.write(f'{seed} 1 {h} 0 {id}\n'.encode());p.stdin.flush()
        args.append(f'{seed} {id}\n')
        with open(f'cache/paths/{y}_{seed}_{id}','wb') as k:
            while True:
                v=p.stdout.readline();assert v;k.write(v)
                if v.startswith(b'F '):break
        row=v.decode().split()[1:];data.append([y,seed,h,row[3],row[4],row[5]])
 p.stdin.close();assert p.wait()==0
 args.extend(f'{seed} 1017\n' for seed in z)
 lines=subprocess.check_output(['cache/respond',y],input=''.join(args).encode()).decode().splitlines()
 table={(v[1],v[2],v[3]):v for v in map(lambda l:l.split(','),lines)}
 for a in data:
    v=table[(a[1],str(a[2]+3040),'always')]
    assert abs(float(v[12])-float(a[3]))<1e-6
    a.append(v[-1])
 for seed in z:
    v=table[(seed,'1017','pretrain')]
    assert int(v[6])==0 and float(v[10])<1e-7
 return data
tasks=[]
for name in ['main','more']:
 with open(B/(name+'.csv')) as f:d=list(csv.DictReader(f))
 for y in ['11','12']:
    z=[r['seed'] for r in d if r['year']==y and r['mode']=='1017']
    tasks.extend((y,z[i:i+4]) for i in range(0,len(z),4))
with open(B/'control.csv','w') as f,ThreadPoolExecutor(5) as ex:
 w=csv.writer(f,lineterminator='\n');w.writerow(['year','seed','home','credit','sends','miss','paid'])
 for r in ex.map(one,tasks):w.writerows(r);f.flush()
