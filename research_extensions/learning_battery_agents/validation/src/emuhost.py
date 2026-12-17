"""Generate a ReCefore disaster-mode YAML/JSON config for an isolated lab runner."""
from pathlib import Path
import tempfile,os,json
code=Path(__file__).resolve().with_name('udp.py')
folder=Path(tempfile.mkdtemp(prefix='der_emu_',dir=Path.cwd()))
# The nodes must share a filesystem. A separate output folder prevents stale markers.
conf=dict(hosts=3,switches=3,k=1,seed=42,num=9918,output_dir=str(folder/'emulator'),no_cli=True,duration=150,results_json='results.json',
 host_apps=[dict(hosts=[i],argv=['python3',str(code),role,str(folder)],log=str(folder/(role+'.log'))) for i,role in enumerate(['server','client'])])
f=folder/'case.yaml'
f.write_text(json.dumps(conf,indent=2))
print('Use from a dedicated cefore-emu-sslab checkout with host_apps support:')
print('sudo .venv/bin/python3 -m src disaster --config',f)
print('Check',folder,'for the complete marker, expected.json, ledger.json, udp.csv and the two logs. No complete marker means failure.')
