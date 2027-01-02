# The project's data pipeline, one command per stage. Run `make` on its own to list the commands,
# from this folder (uk-critical-minerals/).
#
# Commands use the project's virtual environment (.venv) directly, so it doesn't need activating.
# To use another Python, pass it in, e.g. `make build PYTHON=python3`. To keep a copy of the output
# in output.txt, run a command through run.sh instead, e.g. `./run.sh build`.

PYTHON ?= .venv/bin/python

# Print progress as it happens. Without this, Python holds its output until a script ends whenever the output
# goes through a pipe, as it does when run.sh copies it into output.txt.
export PYTHONUNBUFFERED := 1

.PHONY: help setup data fetch build lookups ots abs usgs interim charts live notebooks
.NOTPARALLEL:

help:
	@echo "make setup     create the virtual environment (.venv) and install the pinned packages"
	@echo "make data      fetch everything from HMRC, the ONS and USGS, then build (a full pull takes a while)"
	@echo "make fetch     fetch the HMRC lookups and trade data, the ONS industry table and the USGS data into data/raw/"
	@echo "make build     rebuild the interim table, chart tables, manifest and live specs from data/raw/"
	@echo ""
	@echo "One stage at a time, in pipeline order:"
	@echo "make lookups   pipeline/fetch_lookups.py"
	@echo "make ots       pipeline/fetch_ots.py"
	@echo "make abs       pipeline/fetch_ons_abs.py"
	@echo "make usgs      pipeline/fetch_usgs_mcs.py and fetch_usgs_mcs2025_world.py"
	@echo "make interim   pipeline/build_interim.py"
	@echo "make charts    pipeline/build_charts.py (every chart; to build one, run the script with its chart ID)"
	@echo "make live      pipeline/update_live_specs.py"
	@echo ""
	@echo "make notebooks run every notebook and save its outputs (hmrc_trade_data and world_bank_data query the APIs)"

setup:
	python3 -m venv .venv --prompt pp434
	.venv/bin/pip install -r requirements.txt

data: fetch build

fetch: lookups ots abs usgs

build: interim charts live

lookups:
	$(PYTHON) pipeline/fetch_lookups.py

ots:
	$(PYTHON) pipeline/fetch_ots.py

abs:
	$(PYTHON) pipeline/fetch_ons_abs.py

usgs:
	$(PYTHON) pipeline/fetch_usgs_mcs.py
	$(PYTHON) pipeline/fetch_usgs_mcs2025_world.py

interim:
	$(PYTHON) pipeline/build_interim.py

charts:
	$(PYTHON) pipeline/build_charts.py

live:
	$(PYTHON) pipeline/update_live_specs.py

# Each notebook runs in a fresh kernel and is saved with its outputs; the first that fails stops the rest
notebooks:
	for notebook in notebooks/*.ipynb; do \
		$(PYTHON) -m nbconvert --to notebook --execute --inplace "$$notebook" || exit 1; \
	done
