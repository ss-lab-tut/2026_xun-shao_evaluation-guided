"""Check array contents, independently of the NPZ container timestamps."""
import hashlib, os
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
folder=Path(os.getenv('DER_INPUTS',root/'inputs'))
def manifest():
    for name in ('measured','y10','y11','y12'):
        with np.load(folder/(name+'.npz'),allow_pickle=False) as z:
            for key in sorted(z.files):
                a=z[key]
                yield f'{name} {key} {a.dtype} {a.shape} '+hashlib.sha256(a.tobytes(order='C')).hexdigest()

if __name__=='__main__':
    expected=(root/'results/input_arrays.txt').read_text().splitlines()
    observed=list(manifest())
    if observed!=expected:
        print('Unmatched arrays:',*sorted(set(observed)-set(expected)),sep='\n')
        raise SystemExit('Input mismatch. Check conversion and source versions.')
    print('Verified',len(observed),'arrays.')
