import pandas as pd
from robust import design
rows=[]
for cost,cut in [(3.5,.75),(4.,1.)]:
    for mode in ['prior_grid','both_grid']:
        rows.extend(design(16,cost,cut,mode))
pd.DataFrame(rows,columns='n cost cut mode pi rho welfare recovery gain certificate_max'.split()).to_csv('bounds.csv',index=False)
