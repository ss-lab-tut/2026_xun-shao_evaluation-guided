PYTHON ?= python3
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export WORKERS ?= 4
.PHONY: replay audit check
replay:
	mkdir -p cache outputs results
	for y in 11 12; do ln -sfn ../../cache/$$y.bin cache/$$y.bin; ln -sfn ../../outputs/triggers$$y.txt outputs/triggers$$y.txt; done
	$(PYTHON) src/build.py
	g++ -std=c++17 -O3 cache/game.cpp -o cache/game
	$(PYTHON) src/run.py
	$(PYTHON) src/steps.py
	$(PYTHON) src/district.py
	$(PYTHON) src/all.py 0
	$(PYTHON) src/all.py 1
	for m in 2 1 9 3; do $(PYTHON) src/fleet.py $$m || exit 1; done
	$(MAKE) audit
audit:
	mkdir -p cache
	$(PYTHON) src/reference.py
	$(PYTHON) src/assess.py
	$(PYTHON) src/guard.py
	$(PYTHON) src/learning.py
	$(PYTHON) src/private.py
	$(PYTHON) src/choose.py
	$(PYTHON) src/oracle.py
	$(PYTHON) src/district_eval.py
	$(PYTHON) src/mixture.py
	$(PYTHON) src/sensitivity.py
	$(MAKE) check
check:
	$(PYTHON) src/check.py
