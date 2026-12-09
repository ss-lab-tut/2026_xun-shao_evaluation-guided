from concurrent.futures import ThreadPoolExecutor
from itertools import product
import subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
def run(params):
 return subprocess.check_output([str(root/'scale'),*map(str,params)],text=True)
if __name__=='__main__':
 with ThreadPoolExecutor(8) as pool,open(root/'targets.csv','w') as f:
  f.write('homes,noisy,seed,mode,welfare,follow,gap,units,met\n')
  for line in pool.map(run,product([2,4,8,16],[0,1],range(12),[6,7,8])): f.write(line);f.flush()
