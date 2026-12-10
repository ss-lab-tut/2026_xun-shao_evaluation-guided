from itertools import product
from math import comb
import numpy as np
import pandas as pd
from scipy.optimize import linprog

def mass(k,p):
    return np.array([comb(k,i)*p**i*(1-p)**(k-i) for i in range(k+1)])

def original(flip):
    costs=np.linspace(2,2.5,4)
    u=np.zeros(4);met=0.;gaps=[]
    for state in range(2):
        recommended=np.array([1,1,state,state])
        for bits in product((0,1),repeat=4):
            a=np.array(bits); mismatch=sum(a!=recommended)
            w=.5*flip**mismatch*(1-flip)**(4-mismatch)
            k=sum(a);d=np.arange(k+1);prob=mass(k,.9)
            val=lambda d: d+3*(d==4) if state else 2.5*np.minimum(d,2)
            u+=w*(3+prob@val(d)-a*costs)
            met+=w*(prob@(d>=(4 if state else 2)))
        k=sum(recommended)
        for i,m in enumerate(recommended):
            d=np.arange(k-m+1)
            inc=.9*mass(k-m,.9)@(val(d+1)-val(d))-costs[i]
            gaps.append((2*m-1)*inc)
    return met,np.log1p(u).mean(),min(gaps)

def contract(n,c_high,discount,p=.9):
    half=n//2
    counts=np.array(list(product(range(half+1),repeat=2)))
    K=len(counts);costs=np.array([1.5,c_high])
    net=[];reg=[];service=[]
    for target in [n//4,3*n//4]:
        pay=np.zeros(n+1); accepted=np.zeros(n+1); met=np.zeros(n+1)
        for k in range(n+1):
            d=np.arange(k+1); w=mass(k,p)
            accepted[k]=w@np.minimum(d,target)
            met[k]=w@(d>=target)
            if k: pay[k]=w@(4*np.minimum(d,target)*np.where(d<target,1-discount,1))/k
        k=counts.sum(1)
        net.append(6*accepted[k]-counts@costs)
        service.append(met[k])
        regrets=[]
        for i,c in enumerate(costs):
            share=counts[:,i]/half
            regrets.extend([share*(c-pay[k]),(1-share)*(pay[np.minimum(k+1,n)]-c)])
        reg.append(regrets)
    net=np.array(net); reg=np.array(reg); service=np.array(service)
    pooled=reg.transpose(1,0,2).reshape(4,-1)
    public=np.zeros((8,2*K))
    public[:4,:K]=reg[0];public[4:,K:]=reg[1]
    eq=np.repeat(np.eye(2),K,axis=1)
    upper=net.max(axis=1).mean()
    out=[]
    for name,A in [('public',public),('private',pooled)]:
        sol=linprog(-net.ravel(),A_ub=A,b_ub=np.zeros(len(A)),A_eq=eq,b_eq=[.5,.5],bounds=(0,None),method='highs')
        assert sol.success
        x=sol.x.reshape(2,K)
        assert np.max(A@sol.x)<1e-7
        gapmax=0
        for st in ([[0],[1]] if name=='public' else [[0,1]]):
            for i,m in product(range(2),range(2)):
                # regret rows for on then off
                share=counts[:,i]/half if m==0 else 1-counts[:,i]/half
                freq=(x[st]*share).sum()
                if freq>1e-9:gapmax=max(gapmax,(reg[st,2*i+m]*x[st]).sum()/freq)
        out.append([n,c_high,discount,name,-sol.fun,upper,-sol.fun/upper,(x*service).sum(),gapmax])
    return out

if __name__=='__main__':
    print('original exact',original(0),'matched exploration',original(.004))
    rows=[]
    for n,c,discount in product([4,8,16],[2,2.5,3,3.5,4],[0,.25,.5,.75,1.]):
        rows.extend(contract(n,c,discount))
    df=pd.DataFrame(rows,columns='homes high_cost discount signal welfare full_info_max recovery met max_conditional_gain'.split())
    df.to_csv('contracts.csv',index=False)
    tab=df.pivot(index=['homes','high_cost','discount'],columns='signal',values='recovery')
    tab['adv']=tab.private-tab.public
    print(tab.groupby(level=0).adv.agg(['min','mean','max',lambda x:sum(x>1e-7)]))
    print(tab.xs((3,.5),level=(1,2)))
    print(tab.sort_values('adv').tail(10))
