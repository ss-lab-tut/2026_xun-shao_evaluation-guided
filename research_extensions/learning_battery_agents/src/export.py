from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import os,pandas as pd,hashlib,sys
os.chdir(Path(__file__).resolve().parents[1])
for block,phases in [('initial','train main'),('stress','controls reach reserve sensitivity pilot'),('dispatch','final protected price'),('holdout','holdout')]:
    if sys.argv[1:] and block not in sys.argv[1:]:continue
    table=pd.concat([pd.read_csv('outputs/'+p+'.csv') for p in phases.split()])
    keys=table.iloc[:,:9].astype(str).agg('_'.join,axis=1)
    assert keys.is_unique
    lines=[]
    with ZipFile('../DER_agents_'+block+'.zip','w',compression=ZIP_DEFLATED,compresslevel=5) as z:
        for k in keys:
            for suffix in ['.csv','_homes.csv']:
                path=Path('runs')/(k+suffix); data=path.read_bytes()
                z.writestr(str(path),data)
                lines.append(hashlib.sha256(data).hexdigest()+'  '+str(path))
        z.writestr('SHA256SUMS-'+block,'\n'.join(lines)+'\n')
        z.writestr('HOW_TO_CHECK_'+block+'.txt','Unpack in research_extensions/learning_battery_agents/.\nsha256sum -c SHA256SUMS-'+block+'\npython src/check.py '+phases+'\nSee docs/records.md for column definitions.\n')
    print(block,len(lines),flush=True)
