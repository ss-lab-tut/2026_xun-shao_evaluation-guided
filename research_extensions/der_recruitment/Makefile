PYTHON ?= python3
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
export WORKERS ?= 4
LATEX = pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode

.PHONY: check tables paper audit build data verify smoke train replay equal native history
check:
	$(PYTHON) -m unittest discover -s tests -v
tables:
	$(PYTHON) src/tables.py
	$(PYTHON) src/stress.py
	$(PYTHON) src/plot.py
paper: check tables
	cd paper && $(LATEX) main.tex && $(LATEX) main.tex
audit: check tables
	$(PYTHON) src/audit_runs.py
build:
	cd src && bash build.sh
	mkdir -p runs
data:
	cd src && $(PYTHON) download.py ../inputs && $(PYTHON) prepare.py ../inputs
	cd src && $(PYTHON) sources.py && $(PYTHON) annual.py 10 11 12
	$(PYTHON) src/inputs_check.py
verify:
	$(PYTHON) src/inputs_check.py
smoke: build verify
	$(PYTHON) src/replay.py smoke
train: build verify
	$(PYTHON) src/train_rank.py
	cmp runs/training_rewards.csv results/training_rewards.csv
replay: build verify
	$(PYTHON) src/replay.py
	$(PYTHON) src/collect.py
	cmp runs/assignments.csv results/assignments.csv
equal: build verify
	$(PYTHON) src/equal.py
	cmp runs/equal_train.csv results/equal_train.csv
	cmp runs/equal.csv results/equal.csv
history: build verify
	$(PYTHON) src/history.py
native:
	cd src && $(PYTHON) ri.py 1000 && $(PYTHON) native.py
	cmp src/native_summary.csv results/native_summary.csv

.PHONY: check-feedback feedback replay-feedback
check-feedback: check
	$(PYTHON) src/audit_feedback.py
	$(PYTHON) src/train_timing.py
	$(PYTHON) src/frontier.py
	$(PYTHON) src/poll_cost.py
	$(PYTHON) src/capacity.py
	$(PYTHON) src/report_feedback.py
feedback:
	$(PYTHON) src/report_feedback.py
	$(PYTHON) src/fig_feedback.py
	cd paper && $(LATEX) feedback.tex && $(LATEX) feedback.tex
replay-feedback: build verify
	set -e; for phase in fit pilot test adaptive price; do $(PYTHON) src/feedback_trial.py $$phase; done
	$(MAKE) check-feedback

.PHONY: lease audit-lease replay-lease
lease:
	$(PYTHON) src/lease_fig.py
	$(PYTHON) src/results3.py
	cd paper && $(LATEX) lease.tex && $(LATEX) lease.tex
audit-lease: check
	$(PYTHON) src/results3.py --audit
	$(PYTHON) src/slots3.py
	$(PYTHON) src/fix_pilot.py
replay-lease: build verify
	set -e; for phase in pilot base grant repair stress holdout front legacy3; do $(PYTHON) src/trial3.py $$phase; done
	$(MAKE) audit-lease
