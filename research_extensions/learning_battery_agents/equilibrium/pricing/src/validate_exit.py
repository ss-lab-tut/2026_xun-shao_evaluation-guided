"""Cross-check telescoping stopping gains by independent direct replays from each exit.
A single site can leave without changing any later exogenous loads at that site.
"""
from screen import *
import csv
s=Path('cache/exit_split.cpp').read_text()
s=s.replace('stop+=delta;','''stop+=delta;
            if(i==11 || i==243 || i==147 || i==232 || i==0 || i==59 || i==64 || i==89){
                cout<<"X,"<<i<<","<<ev.t<<","<<ev.before<<","<<ev.after<<","<<ev.netincome<<","<<stop<<","<<(a[i].earned-a[i].wear-a[i].bill+.4*a[i].b)<<"\\n";
            }''')
s=s.replace('h.b+=.90;', 'h.b+=.90;')
Path('cache/ind.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/ind.cpp','-o','cache/ind'],check=True)
E=6*np.sqrt(.9)
def check(yr,fee):
    raw=subprocess.check_output(['cache/ind',str(yr),'645528','1',str(fee)]).decode().splitlines()
    net=np.memmap(f'cache/{yr}.bin',dtype='float64',mode='r',shape=(364*48,256))
    by={}
    for row in csv.reader(raw):
        if row[0]=='X':
            by.setdefault(int(row[1]),{})[int(row[2])]=tuple(map(float,row[3:]))
    errors=[]
    for i,e in by.items():
        times=sorted(e)
        assert len(times)>0
        start=times[0]
        # All exits and the uninterrupted path start at the same state before event one.
        b=np.full(len(e)+1,e[start][0]); cash=np.zeros_like(b)
        for t in range(start,len(net)):
            if t!=start:
                x=net[t,i]
                if x>0:
                    y=np.minimum(min(x,1.5),(E-b)/.9)
                    cash+=.15*(x-y);b+=.9*y
                else:
                    y=np.minimum(min(-x,1.5),b)
                    price=1 if 34<=t%48<42 else .65 if 14<=t%48<34 else .40
                    cash-=price*(-x-y)+.05*y;b-=y
            if t in e:
                j=times.index(t)
                bef,aft,netpay,*_=e[t]
                assert abs(b[-1]-bef)<1e-6
                # Exiting just before this event omits this and all later interventions.
                b[j+1:]+=aft-bef;cash[j+1:]+=netpay
        v=cash+.4*b
        for j,t in enumerate(times):
            diff=v[j]-v[-1]-e[t][3]
            assert abs(diff)<1e-6,(yr,i,t,diff)
            errors.append(abs(diff))
    return [yr,fee,len(by),len(errors),max(errors)]
with open('pricing/results/exit_check.csv','w') as f:
    print('year,fee,active_homes,events,max_error',file=f)
    for y in [11,12]:
        for price in (1.10,1.18):
            v=check(y,price); print(*v,sep=',',file=f);print(v,flush=True)
