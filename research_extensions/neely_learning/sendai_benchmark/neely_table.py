"""Expected state/action scores under each candidate's compliance battery law.
The manager never observes instantaneous SOC. The price process is exogenous."""
import numpy as np
from itertools import product
from audit import solve
def prepare(q,cap):
    T=np.zeros((4,4));u=np.zeros(4);P=np.array([[.8,.2],[.35,.65]])
    def cash(x,z,a,b):
        C=a+b
        return ((1+1.6*z-.15*C-(.1 if x else 1.4)) if a else .35)-.125*C*C
    for x,z,y,m in product(range(2),repeat=4):
        s=2*x+z;pr=z*(.25+.5*(1-q if y else q));wt=.5*(pr if m else 1-pr)
        nx=int(not m and (x or y))
        T[s,2*nx:2*nx+2]+=wt*P[z];u[s]+=wt*cash(x,z,m,z-m)
    M=T.T-np.eye(4);M[-1]=1
    mass=np.linalg.solve(M,[0,0,0,1]).reshape(2,2);mass/=mass.sum(axis=0)
    V=np.linalg.solve(np.eye(4)-.95*T,u).reshape(2,2)
    tab=np.zeros((2,2,2,2,2,5))
    # canonical home first; each dev queue conditions on own x and recommendation
    for z,y,m,a,b in product(range(2),repeat=5):
        for x in range(2):
            p=mass[x,z];pay=cash(x,z,a,b);v=[]
            for alt in (0,1):
                nx=int(not alt and (x or y))
                v.append(cash(x,z,alt,b)-cap*(alt!=m)+.95*V[nx]@P[z])
            tab[z,y,m,a,b,0]+=p*pay
            tab[z,y,m,a,b,1+2*x+m]=p*(v[1-a]-v[a])
    return tab
if __name__=='__main__':
    np.array([[prepare(.5+.05*j,c) for j in range(11)] for c in [.98,1.05]]).astype('float64').tofile('scores.bin')
