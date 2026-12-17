from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import csv,subprocess
subprocess.run('g++ -std=c++17 -O3 -Icache dual/src/respond.cpp -o cache/respond'.split(),check=True)
def one(a):
 y,cases=a
 return subprocess.check_output(['cache/respond',y],input=''.join(f"{r['seed']} {r['mode']}\n" for r in cases).encode()).decode()
a=[]
for phase in ['main','more']:
 with open('dual/results/'+phase+'.csv') as f:a.extend(list(csv.DictReader(f)))
tasks=[]
for y in ['11','12']:
 b=[r for r in a if r['year']==y and r['mode'] in ['1015','1025','1005']]
 tasks.extend((y,b[j:j+6]) for j in range(0,len(b),6))
with open('dual/results/respond.csv','w') as f,ThreadPoolExecutor(3) as x:
 print('year,seed,mode,agent,offers,unseen,skip,late,lateSkip,loss,maxloss,bad,credit,miss,paid',file=f)
 for data in x.map(one,tasks):f.write(data);f.flush()
