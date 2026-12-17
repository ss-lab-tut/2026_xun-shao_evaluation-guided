from results3 import load,root
from pathlib import Path
import hashlib,zipfile,sys
x=load()
with zipfile.ZipFile(sys.argv[1],'x',compression=zipfile.ZIP_STORED) as fp:
    files={}
    for r in x.itertuples():
        key=f'runs/{r.year}_{r.seed}_{r.arm}_{r.mode}_{r.high}.npz'
        path=root/key
        assert key not in files
        files[key]=hashlib.sha256(path.read_bytes()).hexdigest()
        fp.write(path,key)
    fp.writestr('SHA256SUMS',''.join(f'{v}  {k}\n' for k,v in sorted(files.items())))
    fp.writestr('START_HERE.txt','''Third revision. Replay logs only. Use a fresh copy of the private GitHub project
ss-lab-tut/2026_xun-shao_evaluation-guided branch paper/paid-leases-2026-12
in research_extensions/der_recruitment. See docs/REVIEW_v3.md. Extract in that folder,
verify SHA256SUMS and run make audit-lease with requirements.txt installed.
The source measurements and the historical v2 feedback trials are separate.
''')
print(len(files))
