from pathlib import Path
import subprocess,sys,csv,os
from concurrent.futures import ThreadPoolExecutor
s=Path('reentry/src/device.cpp').read_text()
Path('cache/common.h').write_text(Path('dual/src/reference.cpp').read_text().split('struct Device')[0]+s.split('#include "physics.h"')[1].split('void one(')[0])
subprocess.run(['g++','-std=c++17','-O3','-Icache','dual/src/game.cpp','-o','cache/game2'],check=True)
src=Path('dual/results')
def job(t):
 year,batch=t
 data=''.join(f"{z} {m}\n" for z,m in batch)
 return subprocess.check_output(['cache/game2',year],input=data.encode()).decode()
for phase in sys.argv[1:]:
 with open(src/(phase+'.csv')) as f:a=list(csv.DictReader(f))
 batches=[]
 for year in ['11','12']:
    cases=[(row['seed'],row['mode']) for row in a if row['year']==year]
    batches.extend((year,cases[j:j+5]) for j in range(0,len(cases),5))
 with open(src/('game_'+phase+'.csv'),'w') as f,ThreadPoolExecutor(int(os.getenv('WORKERS',5))) as p:
    print('year,seed,mode,factor,profitable,totalgain,maxgain,obeypay,paid,withheld,prep_skips,credit,whole,miss,sends,check,n,hsse,hsae,hbias,rsse,rsae,rbias',file=f)
    for j,res in enumerate(p.map(job,batches)):
        f.write(res);f.flush()
        if j%10==0:print(phase,j,len(batches),flush=True)
