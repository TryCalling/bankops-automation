PYTHON ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
RUFF := $(VENV)/bin/ruff
MYPY := $(VENV)/bin/mypy
UVICORN := $(VENV)/bin/uvicorn
ALEMBIC := $(VENV)/bin/alembic

.PHONY: install lint test api db-upgrade

install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"

lint:
	$(RUFF) check .
	$(MYPY) src

test:
	$(PYTEST)

api:
	$(UVICORN) bankops_release_control_platform.api:app --host 0.0.0.0 --port 8000 --reload

db-upgrade:
	$(ALEMBIC) upgrade head
