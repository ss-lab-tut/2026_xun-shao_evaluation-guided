from model import *
sys.path.insert(0,str(Path(sys.argv[1])/'research_extensions/paper1_strengthening/src'))
import common as C,calib as CA,opt as O,design_v3 as D
n=32;k=12;s=n//2;out=[]
with CA.patched(price[1]):
    E=CA.make_env(n,k,.05,p[0],p[1],pz)
    anchor,_,_=O.hand_design(E,C.FROZEN)
    for cap in [1.15,1.35]:
        r=D.method3_v3(E,cap,anchor,keep_mech=True)
        if r['status']!='ok':raise ValueError(r['status'])
        for cor in (0,1):
            gen,T=inputs(cor);prob=np.zeros((2,3,2))
            for w,gg in enumerate(gen):
                for (l,h),lot in r['_mech'].items():
                    weight=binom.pmf(l,s,gg[0])*binom.pmf(h,s,gg[1])
                    counts=sum(pp*np.asarray(count) for pp,count in lot)
                    for g in range(2):
                        for y in (0,1):prob[g,w,y]+=weight*counts[2*g+y]/(s*(gg[g] if y else 1-gg[g]))
            vals=[solver(n,0,0,g,cor,prob[g]) for g in (0,1)]
            W=s*sum(v[0] for v in vals);ps=max(v[1] for v in vals)
            if not cor: assert abs(W-r['W'])<1e-7 and abs(ps-r['p_exact'])<1e-7,(W,r['W'],ps,r['p_exact'])
            out.append([cap,cor,W,ps,ps<=cap])
pd.DataFrame(out,columns='cap weather W pstar certified'.split()).to_csv('method3.csv',index=False)
