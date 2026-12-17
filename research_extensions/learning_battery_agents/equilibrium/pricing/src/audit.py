"""One full-path counterfactual at a time, with all other households on standard response."""
from screen import *
def audit(opt):
    mode,price,rank,prep,seed,n,tag=opt
    path=Path('pricing/results/'+tag+'.csv')
    if os.environ.get('ENGINE')=='cache/roll' and len(fields)==21:fields.extend('roll extraDays excess balance minbalance'.split())
    def branch(pair):
        y,i=pair
        raw=invoke(y,seed,mode,price,rank,i,i+8,n,None,prep)
        return [s for s in raw if int(s.split(',')[5])//8==i//8]
    with ThreadPoolExecutor(int(os.environ.get('WORKERS',6))) as pool,path.open('w') as f:
        print(','.join(fields),file=f)
        for k,rows in enumerate(pool.map(branch,itertools.product((11,12),range(0,256,8)))):
            assert len(rows)==8*n
            for row in rows:print(row,file=f)
            if k%4==3:print(tag,k+1,flush=True);f.flush()
if __name__=='__main__':
    for name in argv[1:]:
        mode,price,rank,prep,idx,n=map(int,name.split('_'))
        audit((mode,price/100,rank,prep,int(seeds[idx]),n,os.environ.get('OUT','a')+name))
