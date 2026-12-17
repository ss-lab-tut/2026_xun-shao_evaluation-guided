import numpy as np,pandas as pd,hashlib,sys
from pathlib import Path
def verify(p,sha):
 data=p.read_bytes()
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha,p
def prepare(yr):
 d=Path('../inputs'); base=dict(np.load(d/'measured.npz'))
 if yr==12 and not (d/'yr12_1.csv').exists() and not (d/'aus12.csv').exists():
  assert len(base['id'])==257
  return base
 files=sorted(d.glob(f'yr{yr}_*.csv'),key=lambda p:int(p.stem.split('_')[-1]))
 file=d/f'aus{yr}.csv'
 if len(files):
  assert [int(p.stem.split('_')[-1]) for p in files]==list(range(1,len(files)*16000,16000))
  file.write_bytes(b''.join(p.read_bytes() for p in files))
 sha={12:'a12bbf2bc296db0d6e39206fbacd1ba4ceada631',11:'02f8feed9a6e3be9246b849f6bd74f9cb7049add',10:'e752ddfea0a9295ffb8c28b83e0cdd5dff030ab4'}[yr]
 for nl in [True,False]:
  data=file.read_bytes()
  if not nl and data.endswith(b'\n'):file.write_bytes(data[:-1])
  try: verify(file,sha);break
  except AssertionError:
   if not nl:raise
 a=pd.read_csv(file,skiprows=1,low_memory=False)
 print(a.shape,a.iloc[:,3].value_counts(),flush=True)
 days=pd.date_range(f'20{yr}-07-02',periods=364)
 date=pd.to_datetime(a.iloc[:,4],format='%d/%m/%Y' if yr!=10 else '%d-%b-%y')
 frame=a.iloc[:,5:53].copy()
 assert frame.shape[1]==48 and np.isfinite(frame.to_numpy()).all()
 frame.index=pd.MultiIndex.from_arrays([a.iloc[:,0],date,a.iloc[:,3]])
 assert frame.index.is_unique
 ids=base['id'];index=pd.MultiIndex.from_product([ids,days])
 b={}
 for key in ['GG','GC','CL']:
  s=frame.xs(key,level=2).reindex(index)
  print(key,s.isna().any(axis=1).sum())
  if key!='CL':assert s.notna().all().all()
  b[key]=np.rint(s.fillna(0).values.reshape(257,364,48)*1000).astype('int32')
 caps=a.groupby(a.columns[0])[a.columns[1]].first().reindex(ids).values
 print('caps',np.max(abs(base['cap']-caps)),'neg',[(k,v.min()) for k,v in b.items()])
 assert np.allclose(caps,base['cap'])
 if yr==12:
  for key,v in [('pv',b['GG']),('use',b['GC']+b['CL'])]:
   e=base[key]-v;print('compare',key,np.count_nonzero(e),abs(e).max(),e.sum(),v.sum())
 base.update(pv=b['GG'].clip(0),use=(b['GC']+b['CL']).clip(0),dates=days.values)
 np.savez_compressed(d/f'y{yr}.npz',**base)
 return base
if __name__=='__main__':
 for yr in map(int,sys.argv[1:]):
  b=prepare(yr)
  print(yr,b['dates'][[0,119,-1]],b['pv'].mean()*.048,b['use'].mean()*.048)
