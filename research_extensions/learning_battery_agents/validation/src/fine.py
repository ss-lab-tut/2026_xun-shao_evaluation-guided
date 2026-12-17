from pathlib import Path
import subprocess
s=Path('cache/geo.cpp').read_text().replace('double step=d<119?.25:resolution;', 'double step=d<119?.25:.0625;')
Path('cache/fine.cpp').write_text(s)
subprocess.run(['g++','-O3','-std=c++17','cache/fine.cpp','-o','cache/fine'],check=True)
s=Path('src/geo.py').read_text().replace("binpath=Path('cache/geo')","binpath=Path('cache/fine')").replace('cache/geo_runs','cache/fine_runs').replace("results/geo.csv","results/fine.csv")
exec(s)
