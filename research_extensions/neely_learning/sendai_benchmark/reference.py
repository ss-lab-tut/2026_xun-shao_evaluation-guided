"""Usage: python reference.py /path/to/2026_xun-shao_evaluation-guided ."""
import sys,pathlib,csv
sys.path.insert(0,str(pathlib.Path(sys.argv[1])/'research_extensions/paper1_strengthening/src'))
import common as C, design_v3 as D, opt
with open('method3.csv','w') as f:
    wr=csv.writer(f);wr.writerow(['N','cap','W','pstar','status','stage'])
    for n,k,d,dy,cap in [(2,1,0,0,.98),(2,1,0,0,1.05),(8,3,.05,.1,1.66),(8,3,.05,.1,1.8)]:
        env=C.make_env(n,k,d,dy,None)
        pi,_,_=opt.hand_design(env,C.FROZEN)
        res=D.method3_v3(env,cap,pi,keep_mech=True)
        if n==8:
            from eight import model
            import numpy as np
            for j in range(11):
                pair=[model(j/10,g,cap) for g in (0,1)]
                peer=C.J.evaluate(env,np.concatenate([v[3] for v in pair]))
                assert abs(peer['W']-4*sum(v[0] for v in pair))<1e-8
                assert abs(peer['p']-max(v[1] for v in pair))<1e-8
            with open('lot'+str(cap)+'.txt','w') as lottery:
                for (a,b),ls in res['_mech'].items():
                    for prob,counts in ls:
                        print(a,b,prob,*counts,file=lottery)
        print(n,cap,res.get('W'),res.get('p_exact'),res['status'],flush=True)
        wr.writerow([n,cap,res.get('W'),res.get('p_exact'),res['status'],res.get('stage')])
