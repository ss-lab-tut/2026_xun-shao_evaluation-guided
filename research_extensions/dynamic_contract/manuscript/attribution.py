"""Initial dispatch feasibility and final dispatch changes in the confirmation panel."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
import public_update as pub
from capped_dispatch import models, design
from cap_refinement import prices, refine

def region(seed):
    rows = []
    for cell in range(64):
        _, op, _ = models(seed, cell)
        pi = pub.planner(op)
        quote = pub.tariff(pub.reduce_model(op, pi), 5.)
        high = (pi > 0) & (quote > 35 + 1e-9)
        feasible = prices(op, pi, 5.) is not None
        final, pay, _ = refine(op, pi, 5.)
        same = final == pi
        swap = (pi > 0) & (final > 0) & ~same
        idle = (pi > 0) & (final == 0)
        assert pay.max() <= 35+1e-7 and (not feasible or same.all())
        assert np.array_equal(high, high & (same|swap|idle))
        old, _, _ = design(op,pi,quote,'reroute',35.,margin=5.)
        final_quote=pub.tariff(pub.reduce_model(op,final),5.)
        price_saved = high & same & (final_quote>35+1e-9) & (pay<=35+1e-7)
        old_changed = old!=pi
        rows.append(dict(price_saved=int(price_saved.sum()),saved_old_changed=int((price_saved & old_changed).sum()),seed=seed,cell=cell,initial_feasible=int(feasible),
                         flagged=int(high.sum()),flagged_kept=int((high & same).sum()),
                         flagged_swapped=int((high & swap).sum()),flagged_idled=int((high & idle).sum()),
                         swapped=int(swap.sum()),idled=int(idle.sum()),added=int(((pi==0)&(final>0)).sum())))
    return rows
if __name__=='__main__':
    with ProcessPoolExecutor(6) as pool:
        rows=[row for batch in pool.map(region,range(168,192)) for row in batch]
    pd.DataFrame(rows).to_csv(Path(__file__).with_name('attribution.csv'),index=False)
