.PHONY: install run-pipeline test lint format clean

install:
	pip install -e ".[dev]"

run-pipeline:
	python -m annot_ops.cli --seed 42 --tasks 500

test:
	pytest

lint:
	ruff check src tests
	ruff format --check src tests

format:
	ruff check --fix src tests
	ruff format src tests

clean:
	rm -rf .pytest_cache .ruff_cache build dist *.egg-info
