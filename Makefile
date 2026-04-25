.PHONY: install-dev lint typecheck test build sample-run

install-dev:
	python -m pip install -e ".[dev]"

lint:
	ruff check .

typecheck:
	mypy src

test:
	pytest

build:
	python -m build

sample-run:
	bankops-automation process-dir --dry-run

