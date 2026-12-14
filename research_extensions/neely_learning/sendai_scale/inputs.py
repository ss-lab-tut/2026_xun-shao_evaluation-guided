from model import *
rules=pd.read_csv('rules.csv')
for (n,cor),grp in rules.groupby(['N','weather']):
    gen,T=inputs(cor)
    with open(f'env{n}_{cor}.txt','w') as f:
        def emit(v):print(*np.asarray(v).flatten(),file=f)
        emit([price[1],pz[0,1],pz[1,1],cal['persist']*cor]);emit(weather_mass);emit(gen)
        for row in grp.itertuples():
            emit([row.quota,row.alpha,row.W,row.pstar])
            for g in range(2):
                _,_,qs,v,s=solver(n,[row.quota,3*n//8-row.quota][g],row.alpha,g,cor)
                emit(s[6:]/(s[6:]+s[:6]));emit(.95*T@(v[6:]-v[:6]))
