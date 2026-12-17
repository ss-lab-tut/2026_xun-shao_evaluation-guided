from trial import *
from pathlib import Path
s=Path('cache/team.cpp').read_text()
s=s.replace('    Device a[N];','    double byprice[N][2]={},byask[N][2]={}; Device a[N];')
s=s.replace('                if(in){','                if(in&&!warm)byask[i][k]++;\n                if(in){')
s=s.replace('h.b-=u;done+=u;','if(!warm)byprice[i][k]+=u; h.b-=u;done+=u;')
s=s.replace("<<avgErr/count<<'\\n';","<<avgErr/count<<','<<byprice[i][0]<<','<<byprice[i][1]<<','<<byask[i][0]<<','<<byask[i][1]<<'\\n';")
Path('cache/confirm.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/confirm.cpp','-o','cache/confirm'],check=True)
def test(a):
    y,seed=a
    answers=[]
    for v in [-1,243,11]:
        args=list(map(str,[y,seed,2,11,128,2,100,0,2300,v,int(v>=0)]))
        subprocess.run(['cache/confirm']+args,check=True,capture_output=True)
        key='_'.join(args)
        x=np.loadtxt('runs/'+key+'_homes.csv',delimiter=',')
        assert x.shape==(256,14)
        assert np.allclose(x[:,10]+x[:,11],x[:,1])
        if v<0:base=x
        else:
            assert x[v,10]==0
            answers.append([y,seed,v,base[v,8],x[v,8],x[v,8]-base[v,8],*base[v,10:],*x[v,10:],x[v,2]-base[v,2],x[v,5]-base[v,5]])
    return answers
rng=np.random.default_rng(20261217)
seeds=rng.choice(900000,64,replace=False)+100000
with ProcessPoolExecutor(5) as pool:
    rows=list(it.chain.from_iterable(pool.map(test,it.product([11,12],seeds))))
df=pd.DataFrame(rows,columns='year seed home baseline deviation gain low high asksL asksH devL devH devasksL devasksH paydiff discomfortdiff'.split())
df.to_csv('results/confirm.csv',index=False,float_format='%.9f')
print(df.groupby(['year','home']).mean().round(3).to_string())
