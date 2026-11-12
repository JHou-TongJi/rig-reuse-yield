# rig-reuse-yield -- reference implementation for the manuscript
PY ?= python

.PHONY: help install test run audit relace figs numbers check clean

help:
	@echo "make install   install the dependencies"
	@echo "make test      run the test suite"
	@echo "make run       the lacing analysis"
	@echo "make audit     validation against the audit records"
	@echo "make relace    bounded re-lacing optimiser"
	@echo "make numbers   rebuild the manuscript numbers"
	@echo "make figs      redraw the figures (needs private inputs)"
	@echo "make check     everything CI runs, locally"

install:
	$(PY) -m pip install -r requirements.txt

test:
	$(PY) -m pytest tests -q

run:
	$(PY) -m rigreuse

audit:
	$(PY) -m rigreuse.audit

relace:
	$(PY) -m rigreuse.relace

numbers:
	$(PY) tools/paper_results.py

figs:
	$(PY) tools/make_figs.py

check: test run audit numbers
	@echo "all checks passed"

clean:
	rm -rf __pycache__ */__pycache__ .pytest_cache
