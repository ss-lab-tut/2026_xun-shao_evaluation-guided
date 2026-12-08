import sys, numpy as np
sys.path.insert(0, sys.argv[1])
import study as S
for seed in (75,77,85,72):
    rows=S.replicate(seed)
    w=sum(r[3] for r in rows if r[2]=='estimated6'); n=sum(r[9] for r in rows if r[2]=='estimated0')
    rng=np.random.default_rng(seed); print(seed, round(w,6), n, rng.binomial(480,.95,5))
