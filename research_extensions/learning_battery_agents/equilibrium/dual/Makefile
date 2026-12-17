# From equilibrium. Presumes prior make prepare in parent.
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export WORKERS ?= 5
PYTHON ?= python3
.PHONY: replay tables report
replay:
	mkdir -p cache/paths outputs dual/results
	for y in 11 12; do ln -sfn ../../cache/$$y.bin cache/$$y.bin; ln -sfn ../../outputs/triggers$$y.txt outputs/triggers$$y.txt; done
	$(PYTHON) dual/src/build.py
	set -e; for phase in main fixed stress more; do $(PYTHON) dual/src/test.py $$phase; done
	$(PYTHON) dual/src/game.py main more
	$(PYTHON) dual/src/archives.py
	$(PYTHON) dual/src/respond.py
	$(PYTHON) dual/src/control.py
	$(PYTHON) dual/src/strict.py
	$(MAKE) -f dual/Makefile tables
tables:
	$(PYTHON) dual/src/tables.py
report: tables
	$(PYTHON) dual/src/report.py
