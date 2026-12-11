# Deployment

The package is a pure-Python library with two entry points and no build step.
It runs on Linux, macOS and Windows.

## Requirements

- Python 3.10 or newer
- NumPy (only third-party dependency of `rigreuse/`)
- Matplotlib and pytest, for the figures and the test suite

## Install

From a clone:

```bash
git clone https://github.com/JHou-TongJi/rig-reuse-yield
cd rig-reuse-yield
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

As a library, without cloning:

```bash
pip install git+https://github.com/JHou-TongJi/rig-reuse-yield
```

## Run

```bash
python -m rigreuse          # lacing analysis, writes results/lacing.csv and lacing_report.json
python -m rigreuse.audit    # validation against the audit artefacts in data/audit/
python -m rigreuse.relace   # bounded re-lacing optimiser
python -m rigreuse.design_map
```

The sweep-based yield (`python -m rigreuse.yield_`) needs local inputs that are
not redistributed; see `docs/DATA.md`.

## Where outputs go

All outputs go to `results/` and `figs/` by default. Override with

```bash
export RIGREUSE_OUT=/path/to/out
export RIGREUSE_FIG=/path/to/figs
export RIGREUSE_DATA=/path/to/private/data
```

## Continuous integration

`.github/workflows/ci.yml` runs the test suite on Python 3.10–3.12, executes
both entry points, and checks that the shipped `results/results.json` still
matches the manuscript's headline numbers. A release is cut only when that
workflow is green on `main`.

## Reproducibility notes

The lacing analysis is deterministic and needs no random seed. The audit
validation uses one permutation test with a fixed seed (`20261030`), so its
p-value is reproducible to the last digit. Nothing in the package downloads
data at run time.
