"""Restricted master with exact column pricing and separated incentive constraints."""
from itertools import product
from functools import lru_cache
import numpy as np
from scipy.optimize import linprog
from scipy.stats import binom
from scipy.sparse import csr_matrix,vstack
from scipy.special import betainc
from eps_model import endpoint
from threadpoolctl import threadpool_limits
import csv,sys,os
threadpool_limits(1)
@lru_cache(None)
def model(n,c,d):
    data=[]; vals=[]; groups=[]
    for s,D in enumerate([n//4,3*n//4]):
        pair=[endpoint(n,c,d,D,r) for r in (0,1)]
        H=pair[0][-1];groups.append(H+s*(n+1))
        vals.append(.59*pair[0][1]+.41*pair[1][1])
        ids={(z,t):2*i for i,(z,t) in enumerate((z,t) for z in range(n+1) for t in (0,1) if (n-z,z)[t])}
        tt=[]
        for A,*_ in pair:
            types=[]
            for t in (0,1):
                idx=[ids[i+t,t] for i in range(n)]
                ir=A[idx]; diff=A[np.array(idx)+1]-ir
                types.append((ir,diff))
            tt.append(types)
        data.append(tt)
    return np.concatenate(groups),np.concatenate(vals),data
def solve(n,c,d,method,width=.2,avg=False):
    G,V,data=model(n,c,d);H=G%(n+1); k=len(G)//2
    mass=lambda m,p:binom.pmf(np.arange(m+1),m,p)
    w=mass(n,.5) if not avg else (betainc(np.arange(n+1)+1,n-np.arange(n+1)+1,.7)-betainc(np.arange(n+1)+1,n-np.arange(n+1)+1,.3))/(.4*(n+1))
    obj=.5*w[H]*V
    if method=='old': P=np.eye(n)
    elif method=='grid': P=np.array([mass(n-1,p) for p in np.linspace(.5-width,.5+width,17)])
    elif width==0: P=mass(n-1,.5)[None,:]
    else:
        edges=np.linspace(.5-width,.5+width,round(2*width/.05)+1)
        P=np.unique(np.round([np.convolve(mass(j,b),mass(n-1-j,a)) for a,b in zip(edges,edges[1:]) for j in range(n)],16),axis=0)
    # Templates index environment, type, state-specific IR or report-and-refusal deviation.
    templates=[]
    for r,t in product((0,1),repeat=2):
        for s in (0,1):
            templates.append([(s,data[s][r][t][0])])
            if method=='old': templates.append([(s,sum(data[s][r][t]))])
        if method!='old':
            for flags in product((0,1),repeat=2):
                templates.append([(s,.5*(ir+flags[s]*diff)) for s in (0,1) for ir,diff in [data[s][r][t]]])
    from scipy.sparse import hstack
    zero=csr_matrix((n,k))
    A=[hstack([dict(parts).get(s,zero) for s in (0,1)],format='csr') for parts in templates]
    # Seed one idle and all payment variants of the physically best dispatch per composition.
    active=set();N=2*(n+1)
    for z in range(N):
        idx=np.where(G==z)[0]; best=idx[np.argmax(V[idx])]
        active.add(idx[0]);active.update(range(best-best%5,best-best%5+5))
    eq=csr_matrix((np.ones(len(G)),(G,np.arange(len(G)))),shape=(N,len(G)))
    cuts=[];seen=set()
    for iteration in range(1200):
        cols=np.array(sorted(active)); M=vstack(cuts,format='csr') if cuts else None
        sol=linprog(-obj[cols],A_ub=M[:,cols] if cuts else None,b_ub=np.zeros(len(cuts)) if cuts else None,A_eq=eq[:,cols],b_eq=np.ones(N),bounds=(0,None),method='highs',options={'threads':1,'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
        if not sol.success:
            sol=linprog(-obj[cols],A_ub=M[:,cols] if cuts else None,b_ub=np.zeros(len(cuts)) if cuts else None,A_eq=eq[:,cols],b_eq=np.ones(N),bounds=(0,None),method='highs-ipm',options={'threads':1,'presolve':False,'primal_feasibility_tolerance':1e-9,'ipm_optimality_tolerance':1e-10})
        assert sol.success,(n,c,d,method,width,sol.message)
        nz=sol.x>0; xx=sol.x[nz]; ii=cols[nz]
        gains=[P@(a[:,ii]@xx) for a in A];peak=max(np.max(g) for g in gains)
        for j,g in enumerate(gains):
            for p in np.argsort(g)[-3:]:
                if g[p]>2e-8 and (j,p) not in seen:
                    cuts.append(csr_matrix(P[p:p+1])@A[j]);seen.add((j,p))
        rc=obj+sol.eqlin.marginals[G]
        if M is not None:rc+=M.T@sol.ineqlin.marginals
        ubgap=sum(max(0.,rc[G==z].max()) for z in range(N))
        if peak<2e-8 and ubgap<2e-7:break
        for z in range(N):
            js=np.where((G==z)&(rc>1e-10))[0]
            if len(js):active.update(js[np.argsort(rc[js])[-5:]])
    else:raise RuntimeError((iteration,peak,ubgap))
    out=[]
    for p in (.3,.5,.7):
        ww=mass(n,p)[H]; val=.5*(ww[ii]*V[ii])@xx
        up=.5*sum(mass(n,p)[z%(n+1)]*V[G==z].max() for z in range(N))
        out.append(100*val/up)
    return [n,c,d,method,width,avg,*out,float(-sol.fun),peak,ubgap]
def job(param):
    import warnings
    warnings.filterwarnings('ignore',message='Unrecognized options')
    n,c,d,mode,width,avg=param
    try:row=solve(*param)
    except Exception as e:
        print(param,repr(e),flush=True);row=None
    model.cache_clear();endpoint.cache_clear()
    return row
if __name__=='__main__':
    from multiprocessing import Pool
    task=[]
    for n,c,d in product([16,32,4,8],[4.,3.5,3.,2.5,2.],[1.,.75,.5,.25,0.]):
        task.extend([(n,c,d,'old',0,False),(n,c,d,'contract',0,False),(n,c,d,'contract',.2,False)])
        if (c,d)==(4.,1.):
            task.extend((n,c,d,'contract',w,False) for w in (.05,.1,.15))
            task.append((n,c,d,'contract',.2,True))
    prior=[]
    if os.path.exists('results.csv'):
        with open('results.csv') as f:
            prior=[(int(z['n']),float(z['cost']),float(z['deduction']),z['method'],float(z['halfwidth']),z['average_objective']=='True') for z in csv.DictReader(f)]
    task=[k for k in task if k not in prior]
    with Pool(5) as pool, open('results.csv','a',1) as f:
        writer=csv.writer(f)
        if not prior:writer.writerow('n cost deduction method halfwidth average_objective rec30 rec50 rec70 objective gain_tol pricing_gap'.split())
        for row in pool.imap_unordered(job,task):
            if row:writer.writerow(row)
