"""Fetch the published source files only. Verify against Git's blob digest."""
import hashlib,sys,urllib.request,shutil
from pathlib import Path
d=Path(sys.argv[1]);d.mkdir(exist_ok=True,parents=True)
base='https://raw.githubusercontent.com/'
a=base+'CITCEA-UPC/cddpm-probpvdis/07a414f5b552473d2d4abb30609018a722028c7e/data/'
b=base+'ftheoleyre/fitiotlab-multichannel-dataset/6528f0913b6f3df9b2e2d095e8a86d2334acf970/'
for url,sha in [(a+'pv_norm_cap_v2.csv','a2dea17cbdcca2faeaebba957c3d54112fe2b3b7'),(a+'nc_norm_maxexp_v2.csv','d62dbc33f7cc76210cf44908e039c84ff28c3710'),(a+'capacity_estimation_GG_pred.csv','2f82716806ecb78bb85536ed4d2b1dd971a1b50c'),(b+'FIT-IoTLAB_dataset','a860a8bf6c09d019d75431d4a5ce02708f7bc5cf')]:
 f=d/url.split('/')[-1]
 if not f.exists():
  tmp=f.with_suffix('.partial')
  with urllib.request.urlopen(url,timeout=120) as src,open(tmp,'wb') as out:shutil.copyfileobj(src,out)
  data=tmp.read_bytes()
 else:data=f.read_bytes()
 assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==sha, f
 if not f.exists():tmp.replace(f)
 print(sha,f)
