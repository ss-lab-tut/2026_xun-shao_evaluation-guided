PYTHON ?= python3
CXX ?= g++
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export WORKERS ?= 4
export DER_INPUTS ?= $(abspath ../der_recruitment/inputs)
PHASES = train main controls reserve sensitivity reach pilot final protected price holdout
.PHONY: data verify build prepare replay check summarize archive audit report
data:
	$(MAKE) -C ../der_recruitment data
verify:
	$(PYTHON) ../der_recruitment/src/inputs_check.py
build:
	mkdir -p cache outputs runs
	$(CXX) -std=c++17 -O3 -Wall -o cache/runner src/restore.cpp
prepare: verify build
	$(PYTHON) src/prepare.py 10 11 12
	cp cache/*_rmse.txt outputs/
replay: prepare
	unset READONLY; set -e; for p in $(PHASES); do $(PYTHON) src/bench.py $$p; if [ "$$p" = train ]; then $(PYTHON) src/trigger.py; fi; done
	$(MAKE) audit
check:
	$(PYTHON) src/check.py
summarize:
	$(PYTHON) src/summary.py
audit: check summarize
archive:
	$(PYTHON) src/export.py
report: summarize
	$(PYTHON) paper/report.py
