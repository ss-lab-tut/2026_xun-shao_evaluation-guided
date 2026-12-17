"""Reprice BEFORE dispatch, allow a strict margin while retaining the same deposits."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv,subprocess
S=Path('dual/src');B=Path('dual/results')
base=Path('cache/joint.cpp').read_text()
assert base.count('rebate=.50;')==1 and base.count('fee=1.18;')==1
Path('cache/strict.cpp').write_text(base.replace('rebate=.50;','rebate=.51;').replace('fee=1.18;','fee=1.19;'))
subprocess.run(['g++','-std=c++17','-O3','cache/strict.cpp','-o','cache/strict'],check=True)
s=(S/'respond.cpp').read_text().replace('low*amount+factor','(low+.01)*amount+factor').replace('p0=low*h.size','p0=(low+.01)*h.size').replace('pe=low*','pe=(low+.01)*').replace('-.15*(buy-took)','-.14*(buy-took)').replace('pay[r]+=pe+.5*took','pay[r]+=pe+.51*took').replace('for(int r=0;r<R;r++)','for(int r=0;r<1;r++)')
Path('cache/strictpay.cpp').write_text(s)
subprocess.run(['g++','-std=c++17','-O3','-Icache','cache/strictpay.cpp','-o','cache/strictpay'],check=True)
def calc(job):
 y,seeds=job
 p=subprocess.Popen(['cache/strict',y],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 data=[]
 for seed in seeds:
    p.stdin.write(f'{seed} 1 5 0 2015\n'.encode());p.stdin.flush()
    volume=0
    with open(f'cache/paths/{y}_{seed}_2015','wb') as f:
        while True:
            x=p.stdout.readline();assert x;f.write(x)
            if x.startswith(b'E '):volume+=max(0.,float(x.split()[3]))
            if x.startswith(b'F '):break
    row=x.decode().split()[1:]
    assert abs(float(row[6])-volume*1.19-float(row[7])*.51)<1e-6
    data.append([y,seed,row[3],row[4],row[5],row[6],row[7],volume])
 p.stdin.close();assert p.wait()==0
 out=subprocess.check_output(['cache/strictpay',y],input=''.join(f'{z} 2015\n' for z in seeds).encode()).decode().splitlines()
 for a,v in zip(data,out):
    fields=v.split(',')
    assert fields[1]==a[1] and abs(float(fields[12])-float(a[2]))<1e-6
    a.append(fields[-1])
 return data
jobs=[]
for f in ['main','more']:
 with open(B/(f+'.csv')) as k:rows=list(csv.DictReader(k))
 for y in ['11','12']:
    seeds=[r['seed'] for r in rows if r['mode']=='1015' and r['year']==y]
    jobs.extend((y,seeds[i:i+4]) for i in range(0,len(seeds),4))
with open(B/'strict.csv','w') as f,ThreadPoolExecutor(2) as pool:
 w=csv.writer(f,lineterminator='\n');w.writerow(['year','seed','credit','sends','miss','maxpay','pre','volume','paid'])
 for r in pool.map(calc,jobs):w.writerows(r);f.flush()
