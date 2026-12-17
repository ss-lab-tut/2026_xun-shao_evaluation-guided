from concurrent.futures import ThreadPoolExecutor
import subprocess,csv,os
subprocess.run(['g++','-O3','-std=c++17','-Icache','reentry/src/stress.cpp','-o','cache/stress'],check=True)
with open('reentry/results/plans.csv') as f:cases=list(csv.reader(f))[1:]
def job(t):
    return subprocess.check_output(['cache/stress',*map(str,t)]).decode()
jobs=[(t[0],t[1],b,a,t[2]) for t in cases if int(t[1])>1000000 for b,a in ([(0,0),(1,0),(2,0)] if t[2]=='9' else [(0,0)])]
with open('reentry/results/stress.csv','w') as f,ThreadPoolExecutor(int(os.environ.get('WORKERS',5))) as ex:
    print('year,seed,rank,local,buffer,pct,miss,credit,full,declines,lost',file=f)
    for line in ex.map(job,jobs):f.write(line)
