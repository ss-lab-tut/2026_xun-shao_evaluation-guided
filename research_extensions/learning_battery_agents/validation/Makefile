PYTHON ?= python3
export WORKERS ?= 5
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OMP_NUM_THREADS=1
export DER_INPUTS ?= $(abspath ../../der_recruitment/inputs)
CXX ?= g++
.PHONY: build core geography native udp emu stats replay
build:
	mkdir -p runs cache outputs results
	for y in 10 11 12; do ln -sfn ../../cache/$$y.bin cache/$$y.bin; ln -sfn ../../outputs/triggers$$y.txt outputs/triggers$$y.txt; done
	$(PYTHON) src/extend.py
	$(CXX) -O3 -std=c++17 cache/team.cpp -o cache/team
	$(PYTHON) src/extend.py geo
	$(CXX) -O3 -std=c++17 cache/geo.cpp -o cache/geo
core: build
	$(PYTHON) src/trial.py base dev
	$(PYTHON) src/confirm.py
	sed "s/seed,2,11/seed,1,9/g;s@results/confirm.csv@results/regconfirm.csv@g;s@cache/confirm@cache/regconfirm@g" src/confirm.py >cache/rc.py
	PYTHONPATH=src $(PYTHON) cache/rc.py
	$(PYTHON) src/fixed.py
geography: build
	$(PYTHON) src/geo.py
	$(PYTHON) src/fine.py
native:
	mkdir -p cache/native/inputs cache/native/src
	ln -sfn "$(DER_INPUTS)/rhode.xlsx" cache/native/inputs/rhode.xlsx
	for f in ri native annual; do cp ../../der_recruitment/src/$$f.py cache/native/src/;done
	cd cache/native/src && $(PYTHON) ri.py 1000 && $(PYTHON) native.py
	cmp cache/native/src/native_summary.csv ../../der_recruitment/results/native_summary.csv
	cp cache/native/src/native_summary.csv results/
udp:
	$(PYTHON) src/udp.py
emu:
	$(PYTHON) src/emuhost.py
stats:
	$(PYTHON) src/stat.py
replay: core geography native
	$(PYTHON) src/packetize.py
	$(MAKE) udp stats
	$(PYTHON) src/validate.py
