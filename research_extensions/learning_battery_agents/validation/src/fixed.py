"""Fix daily offer class by a public 50/50 rotation. Re-use confirmation seeds."""
from trial import *
from pathlib import Path
s=Path('cache/regconfirm.cpp').read_text()
a='auto &h=a[i];auto &ch=choice[i][z];'
assert s.count(a)==1
s=s.replace(a,'''if(!warm && z!=((i+d+seed)%2))continue;
                        '''+a)
Path('cache/fixed.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/fixed.cpp','-o','cache/fixed'],check=True)
Path('cache/fixed_runs/runs').mkdir(parents=True,exist_ok=True)
for name in ['cache','outputs']:
    p=Path('cache/fixed_runs')/name
    if not p.exists():p.symlink_to(Path(name).resolve(),target_is_directory=True)
cmd=Path('cache/fixed').resolve()
def test(a):
    y,seed=a
    answers=[]
    def read(p):
        d=np.loadtxt(p,delimiter=',')
        pay=d[:,13]+.65*d[:,24]
        assert np.all(pay.reshape(-1,4).sum(1)<=d[::4,15]+1e-8)
        miss=d[:,8].reshape(-1,4).any(1).sum()
        return [miss,int(miss<=24),d[:,7].sum(),d[:,9:13].sum()+d[:,25].sum(),pay.sum()]
    for v in [-1,243,11]:
        args=list(map(str,[y,seed,1,9,128,2,100,0,2300,v,int(v>=0)]))
        subprocess.run([cmd]+args,cwd='cache/fixed_runs',check=True,capture_output=True)
        key='_'.join(args)
        x=np.loadtxt('cache/fixed_runs/runs/'+key+'_homes.csv',delimiter=',')
        assert np.allclose(x[:,10]+x[:,11],x[:,1])
        if v<0:
            base=x
            metrics=read('runs/'+key+'.csv')+read('cache/fixed_runs/runs/'+key+'.csv')
        else:
            assert x[v,10]==0
            answers.append([y,seed,v,base[v,8],x[v,8],x[v,8]-base[v,8],*base[v,10:],*x[v,10:],*metrics])
    return answers
rng=np.random.default_rng(20261217)
seeds=rng.choice(900000,64,replace=False)+100000
with ProcessPoolExecutor(6) as pool:
    rows=list(it.chain.from_iterable(pool.map(test,it.product([11,12],seeds))))
df=pd.DataFrame(rows,columns='year seed home baseline deviation gain low high asksL asksH devL devH devasksL devasksH oldFail oldPass oldCredit oldTx oldPay fail pass10 credit tx pay'.split())
df.to_csv('results/fixed.csv',index=False,float_format='%.9f')
print(df.groupby(['year','home']).mean().round(3).to_string())
