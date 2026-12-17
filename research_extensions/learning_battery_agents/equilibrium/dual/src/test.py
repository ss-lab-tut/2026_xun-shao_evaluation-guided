from pathlib import Path
import os,sys,subprocess, numpy as np,csv
from concurrent.futures import ThreadPoolExecutor
out=Path('dual/results')
phase=sys.argv[1]
pairs=[(0,1),(0,2),(0,5),(0,7),(1,1),(1,2),(1,3),(1,4),(1,5),(1,6),(1,7),(2,5),(2,7),(3,5),(5,5)]
seeds=np.random.default_rng(661281).choice(850000,32,replace=False)+3100000
caps=[0]
if phase=='stress':caps=[1,3];pairs=[(1,2),(1,3),(1,5),(1,7),(2,5)]
if phase=='fixed':pairs=[(1,2)];seeds=np.random.default_rng(7342211).choice(900000,32,replace=False)+2100000
if phase=='more':pairs=[(1,1),(1,2),(1,3),(1,4),(1,5),(1,6),(1,7),(2,5),(2,7),(3,5),(5,5),(0,1),(0,2),(0,5),(0,7)]
if phase not in ('fixed','more'):seeds=seeds[:16]
if phase=='more':seeds=seeds[16:]
fields='year seed mode credit sends miss maxpay pre full carry_days maxextra min_balance profit dummy buffer fields probes se flags a0 a1 a2'
def job(z):
 y,group=z
 p=subprocess.Popen(['cache/joint',str(y)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 res=[]
 for seed in group:
  for k in caps:
   for g,h in pairs:
    m=1000+100*k+10*g+h
    p.stdin.write(f'{seed} {g} {h} {k} {m}\n'.encode());p.stdin.flush()
    lines=[];q=np.zeros(256)
    while True:
     line=p.stdout.readline();assert line
     lines.append(line)
     if line.startswith(b'E '):
      _,t,i,u,b=line.split();q[int(i)]+=max(float(u),0.)
     if line.startswith(b'F '):break
    if phase!='fixed':Path(f'cache/paths/{y}_{seed}_{m}').write_bytes(b''.join(lines))
    r=line.decode().split()[1:]
    assert len(r)==len(fields.split()) and int(r[1])==seed
    res.append(r+[g,h,k,int((q>0).sum()),q.max(),np.sort(q)[-26:].sum()/q.sum()])
 p.stdin.close();assert p.wait()==0
 return res
with open(out/(phase+'.csv'),'w') as f,ThreadPoolExecutor(int(os.getenv('WORKERS',5))) as ex:
 w=csv.writer(f,lineterminator='\n');w.writerow(fields.split()+'agg home cap active peak share'.split())
 for j,r in enumerate(ex.map(job,[(y,s) for s in np.array_split(seeds,len(seeds)//2) for y in [11,12]])):
    w.writerows(r);f.flush();print(phase,j,flush=True)
