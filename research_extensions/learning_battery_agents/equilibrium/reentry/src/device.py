from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,csv,os
Path('cache/physics.h').write_text(Path('cache/plan.cpp').read_text().split('struct Device')[0])
subprocess.run(['g++','-O3','-std=c++17','-Icache','reentry/src/device.cpp','-o','cache/device'],check=True)
def job(t):
    return subprocess.check_output(['cache/device',*t]).decode()
with open('reentry/results/plans.csv') as g:cases=list(csv.reader(g))[1:]
cases=[row[:3]+[m] for row in cases for m in (['0','3'] if int(row[1])>1000000 else ['0'])]
with ThreadPoolExecutor(int(os.environ.get('WORKERS',6))) as pool,open('reentry/results/audit.csv','w') as f:
    print('year,seed,rank,local,method,paid,positive,worst,sumgain,home,bound,single,uncovered,queue,profiles,events,maxmenu,states,check',file=f)
    for j,x in enumerate(pool.map(job,cases)):
        f.write(x)
        if j%16==15:f.flush();print(j+1,flush=True)
