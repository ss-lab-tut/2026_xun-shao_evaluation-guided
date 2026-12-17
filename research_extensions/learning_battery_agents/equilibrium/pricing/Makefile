# Invoke with make -f pricing/Makefile from equilibrium/.
PYTHON ?= python3
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export WORKERS ?= 5
.PHONY: build replay tables
build:
	mkdir -p cache outputs pricing/results
	for y in 11 12; do ln -sfn ../../cache/$$y.bin cache/$$y.bin; ln -sfn ../../outputs/triggers$$y.txt outputs/triggers$$y.txt; done
	$(PYTHON) src/build.py
	$(PYTHON) src/district.py
	$(PYTHON) pricing/src/build.py
	$(PYTHON) pricing/src/split.py
replay: build
	$(PYTHON) pricing/src/screen.py
	$(PYTHON) pricing/src/controls.py
	$(PYTHON) pricing/src/budget.py
	$(PYTHON) pricing/src/exit.py
	SPLIT=1 $(PYTHON) pricing/src/exit.py
	$(PYTHON) pricing/src/validate_exit.py
	$(PYTHON) pricing/src/roll.py
	CARRY=1 $(PYTHON) pricing/src/exit.py
	$(PYTHON) pricing/src/audit.py 0_0_9_2300_32_10 1_110_9_2300_32_10 1_118_9_2300_32_10 3_110_9_2300_32_10 3_118_9_2300_32_10
	ENGINE=cache/split OUT=b $(PYTHON) pricing/src/audit.py 1_110_9_2300_32_10 1_118_9_2300_32_10 3_118_9_2300_32_10
	ENGINE=cache/roll OUT=c ROLL=2.36 REBATE=.50 $(PYTHON) pricing/src/audit.py 1_118_9_2300_32_10 3_118_9_2300_32_10
	$(MAKE) -f pricing/Makefile tables
tables:
	$(PYTHON) pricing/src/summary.py
	$(PYTHON) pricing/src/carry_stats.py
