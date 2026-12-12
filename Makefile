# ============================================================================
# Fly-in - Makefile
# ============================================================================

PYTHON      ?= python3
VENV        := .venv
VENV_PY     := $(VENV)/bin/python
MAIN        := main.py

MYPY_FLAGS  := --warn-return-any --warn-unused-ignores \
               --ignore-missing-imports --disallow-untyped-defs \
               --check-untyped-defs

.DEFAULT_GOAL := help

.PHONY: help install run debug clean fclean lint lint-strict

help:
	@echo "Available rules:"
	@echo "  install      Create a virtualenv and install the dependencies"
	@echo "  run          Run the main script"
	@echo "  debug        Run the main script under pdb"
	@echo "  clean        Remove caches and temporary files"
	@echo "  fclean       clean + remove the virtualenv"
	@echo "  lint         flake8 + mypy (mandatory flags)"
	@echo "  lint-strict  flake8 + mypy --strict"

install:
	$(PYTHON) -m venv $(VENV)
	$(VENV_PY) -m pip install --upgrade pip
	$(VENV_PY) -m pip install -r requirements.txt

run:
	$(VENV_PY) $(MAIN)

debug:
	$(VENV_PY) -m pdb $(MAIN)

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -prune -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -prune -exec rm -rf {} +
	find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -delete

fclean: clean
	rm -rf $(VENV)

lint:
	$(VENV_PY) -m flake8 . --exclude $(VENV)
	$(VENV_PY) -m mypy . $(MYPY_FLAGS) --exclude $(VENV)

lint-strict:
	$(VENV_PY) -m flake8 . --exclude $(VENV)
	$(VENV_PY) -m mypy . --strict --exclude $(VENV)
