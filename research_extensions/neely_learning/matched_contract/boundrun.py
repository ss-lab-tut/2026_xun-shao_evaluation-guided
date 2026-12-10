from study import job
from multiprocessing import Pool
import csv
if __name__=='__main__':
    with Pool(2) as pool,open('upper_bounds.csv','w',1) as f:
        wr=csv.writer(f)
        wr.writerow('n cost deduction method halfwidth average_objective rec30 rec50 rec70 objective gain_tol pricing_gap'.split())
        for row in pool.imap_unordered(job,[(n,c,d,'grid',.2,False) for n in [16,32] for c,d in [(4.,1.),(3.5,.75)]]):
            if row: wr.writerow(row)
