"""Re-run refusals, linear tariffs and concentration on the confirmation assignments."""
from pathlib import Path
import subprocess,sys,numpy as np,pandas as pd
from concurrent.futures import ThreadPoolExecutor
B=Path('reentry/results')
a=pd.read_csv(B/'confirm.csv').query('variant==2')
assert len(a)==64
s=Path('reentry/src/slots.py').read_text().replace("'9','3'","'21','3'").replace("results/edge.csv","results/confirm.csv").replace("p['rank']=='9'","p['rank']=='21'").replace('results/slots.csv','results/confirm_slots.csv')
exec(compile(s,'confirm_slots','exec'),{})
s=Path('reentry/src/rescue.py').read_text().replace('cache/edge.cpp','cache/confirm.cpp').replace('bufferQ=0;rebate','bufferQ=0;rebate')
s=s.replace("Path('reentry/src/rescue.cpp').read_text()",'''Path('reentry/src/rescue.cpp').read_text().replace('bufferQ=0;rebate','armMode=2;alpha=.1;bufferQ=0;rebate')''')
s=s.replace('results/plans.csv','results/confirm.csv').replace("int(t[1])>1000000 for m in ['0','3']","t[13]=='3' for m in ['3']").replace('results/rescue.csv','results/confirm_rescue.csv')
exec(compile(s,'confirm_rescue','exec'),{})
def calc(row):
    y,z=int(row.year),int(row.seed)
    data=subprocess.check_output(['cache/stress',str(y),str(z),'0','3','21']).decode()
    def burden(key):
        q=np.zeros(256)
        for line in Path(f'cache/paths/{y}_{z}_{key}').read_text().splitlines():
            if line.startswith('E '):
                _,t,i,u,b=line.split()
                q[int(i)]+=max(float(u),0)
        return [int((q>0).sum()),q.max(),np.sort(q)[-26:].sum()/q.sum()]
    return data,[y,z]+burden('21_3_0')
with open(B/'confirm_stress.csv','w') as f,ThreadPoolExecutor(4) as p:
    f.write(open(B/'stress.csv').readline());rows=[]
    for s,r in p.map(calc,a.itertuples()):f.write(s);rows.append(r)
pd.DataFrame(rows,columns=['year','seed','active','max_kwh','top26share']).to_csv(B/'concentration.csv',index=False)
