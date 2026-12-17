# Run in equilibrium/
PYTHON ?= python3
export WORKERS ?= 5
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export OMP_NUM_THREADS=1
.PHONY: replay summary report
replay:
	mkdir -p cache/paths outputs reentry/results
	for y in 11 12; do ln -sfn ../../cache/$$y.bin cache/$$y.bin; ln -sfn ../../outputs/triggers$$y.txt outputs/triggers$$y.txt; done
	set -e; for s in plan edge device stress rescue slots bandit confirm integrate fair caps week audit; do $(PYTHON) reentry/src/$$s.py; done
	$(MAKE) -f reentry/Makefile summary
summary:
	$(PYTHON) reentry/src/summary.py
report: summary
	$(PYTHON) reentry/src/report.py
