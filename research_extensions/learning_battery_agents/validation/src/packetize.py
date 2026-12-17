from pathlib import Path
import subprocess, numpy as np, csv
s=Path('cache/team.cpp').read_text()
s=s.replace('    Device a[N];','    ofstream wire("cache/pk.csv");\n    Device a[N];')
s=s.replace('prepTx+=received;', '''prepTx+=received;
                    wire<<d<<",-1,"<<i<<",prep,"<<received<<","<<(received&&pass(1))<<","<<int(yes)*1000<<"\\n";''')
s=s.replace('                if(heard){','''                if(d>=119)wire<<d<<","<<j<<","<<i<<",poll,"<<in<<","<<heard<<","<<int(round(q*1000))<<"\\n";
                if(heard){''')
s=s.replace('                if(got){','''                if(d>=119){
                    wire<<d<<","<<j<<","<<i<<",grant,"<<link(2)<<","<<(link(2)&&link(3))<<","<<int(round(u*1000))<<"\\n";
                    if(!(link(2)&&link(3)))wire<<d<<","<<j<<","<<i<<",grant,"<<link(4)<<","<<(link(4)&&link(5))<<","<<int(round(u*1000))<<"\\n";
                }
                if(got){''')
Path('cache/wire.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/wire.cpp','-o','cache/wire'],check=True)
for m in [9,11]:
 a=[11,49001,1 if m==9 else 2,m,128,2,100,0,2300]
 subprocess.run(['cache/wire']+list(map(str,a)),check=True)
 p='_'.join(map(str,a))
 assert Path('runs/'+p+'.csv').read_bytes()==Path('runs/'+p+'_-1_0.csv').read_bytes()
 x=np.loadtxt('runs/'+p+'.csv',delimiter=',').reshape(245,4,26)
 tx=x[:,:,9:13].sum((1,2))+x[:,:,25].sum(1)
 day=119+int(np.argmax(np.where(x[:,0,25]>0,tx,-1)))
 rows=[r for r in csv.reader(open('cache/pk.csv')) if int(r[0])==day]
 assert sum(1+int(r[4]) for r in rows)==tx[day-119]
 assert sum({(r[1],r[2]):int(r[6]) for r in rows if r[3]=='grant' and int(r[4])}.values())==round(x[day-119,:,5].sum()*1000)
 with open('results/packets'+str(m)+'.csv','w') as f:csv.writer(f,lineterminator='\n').writerows(rows)
 print(day,len(rows),tx[day-119])
