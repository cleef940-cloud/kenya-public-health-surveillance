PYTHON ?= python3
export PYTHONPATH := $(CURDIR)/src

.PHONY: setup download pipeline test analysis report dashboard all

setup:
	$(PYTHON) -m pip install -r requirements.txt

download:
	$(PYTHON) -m kphs.download

pipeline:
	$(PYTHON) -m kphs.pipeline

test:
	$(PYTHON) -m pytest -q

analysis:
	$(PYTHON) analysis/python/run_analysis.py
	Rscript analysis/r/run_analysis.R

report:
	quarto render report/surveillance_report.qmd

dashboard:
	$(PYTHON) -m streamlit run dashboard/app.py --server.headless true --server.port 8501

all: pipeline test analysis
