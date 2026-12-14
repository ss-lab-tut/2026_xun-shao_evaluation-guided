#!/usr/bin/env bash
set -eu
root=$(cd "$1" && pwd)
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for name in daily_price.csv daily_pv_yield.csv; do cp "$root/research_extensions/paper1_strengthening/data_external/derived/$name" .; done
python prepare.py
python model.py
python inputs.py
python original.py "$root"
g++ -O3 -std=c++17 sim.cpp -o scale
for n in 32 128 256; do for c in 0 1; do ./scale "$n" "$c" 8 > "valid${n}_${c}.csv" & done; done
wait
python physical.py
python available.py
python forecast.py
python summarize.py
