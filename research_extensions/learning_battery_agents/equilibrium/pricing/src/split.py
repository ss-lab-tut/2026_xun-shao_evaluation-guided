"""Firm-price floor and charging credit, with and without normalized willingness."""
from pathlib import Path
import subprocess
s=Path('cache/post.cpp').read_text()
s=s.replace('double fee;', 'double fee;constexpr double rebate=.50;')
s=s.replace('escrow+.65','escrow+rebate').replace('escrow+=.65','escrow+=rebate').replace('h.earned+=.65; paid+=.65','h.earned+=rebate; paid+=rebate')
assert s.count('rebate')==5 and 'h.bill+=.65' in s
Path('cache/split.cpp').write_text(s)
subprocess.run(['g++','-std=c++17','-O3','cache/split.cpp','-o','cache/split'],check=True)
