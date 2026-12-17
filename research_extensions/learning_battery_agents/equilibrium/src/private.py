"""Coarse own-cost information, plus a remedy using one policy across two calendars."""
from assess import *
import subprocess,os
def margins():
    src=Path('../src/restore.cpp').read_text()
    s=src[:src.index('        for(int d=0;d<D;d++){',src.index('struct World'))]+'''
        cout<<seed<<","<<margin[11]<<","<<margin[243]<<"\\n";
    }
} world;
int main(){cout<<setprecision(14); int seed;while(cin>>seed)world.build(seed);}
'''
    Path('cache/private.cpp').write_text(s)
    subprocess.run(['g++','-std=c++17','-O2','cache/private.cpp','-o','cache/private'],check=True)
    seeds=np.random.default_rng(261218).choice(900000,64,replace=False)+100000
    raw=subprocess.check_output(['cache/private'],input='\n'.join(map(str,seeds)).encode())
    Path('results/types.csv').write_text('seed,home11,home243\n'+raw.decode())
def private_gap(z,types,p):
    # The policy depends on no reports. The deviator alone sees its own cost bin.
    gains_by_home=[]
    for i in range(2):
        v=0.
        for t in [0,1]:
            w=(types[:,i]==t)
            assert w.any()
            a=u(z[w])[:,:,i];b=p.reshape(4,4)
            if i==1:a,b=a.T,b.T
            v+=w.mean()*((b@a.T).max(1).sum()-(a*b).sum())
        gains_by_home.append(v)
    return max(0.,*gains_by_home)
def cuts(z,types,kind):
    if kind=='plain':return matrix(u(z),'CE')
    out=[]
    for i in range(2):
        for t in (0,1):
            w=types[:,i]==t
            out.extend(matrix(u(z[w]),'CE')[12*i:12*i+12])
    return np.asarray(out)
if __name__=='__main__':
    if not Path('results/types.csv').exists():margins()
    types=pd.read_csv('results/types.csv').values[:,1:]>=.10
    out=[]
    for m in (0,1,2,3,8,9):
        ds={y:load(m,y) for y in [11,12]}
        for calendars in [[11],[12],[11,12]]:
            tr=[ds[y][:32] for y in calendars]
            for kind in ['plain','private']:
                H=np.vstack([np.vstack([cuts(z,types[:32],kind),constraints(z)]) for z in tr])
                p=solve(u(tr[0]),'free',np.vstack(tr).mean(0)[:,4],H)
                for y in calendars:
                    for part,sl in [('train',slice(None,32)),('test',slice(32,None))]:
                        z=ds[y][sl]
                        info=[m,y,len(tr),kind,part,p is not None]
                        if p is None:out.append(info+[None]*(len(cols)+2));continue
                        v=private_gap(z,types[sl],p)
                        assert v+1e-6>=audit(u(z),p)[1]
                        if kind=='private' and part=='train':assert v<1e-6
                        out.append(info+[pack(p),v,*metrics(z,p)])
    r=pd.DataFrame(out,columns='mode year calendars design part feasible rule private'.split()+cols)
    r.to_csv('results/private.csv',index=False,float_format='%.9f')
    print(r.query('part=="test" and feasible')[['mode','year','calendars','design','rule','ce','private','sends','fail']].round(4).to_string(index=False))
