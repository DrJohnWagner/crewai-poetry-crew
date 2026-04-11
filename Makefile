# Core configuration
PYTHON := python3
VENV_DIR := .venv
PYTHON_VENV := $(VENV_DIR)/bin/python
PIP := $(VENV_DIR)/bin/pip
PYTEST := $(VENV_DIR)/bin/pytest

.DEFAULT_GOAL := help

.PHONY: help venv install install-dev test run clean validate

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "%-12s %s\n", $$1, $$2}'

venv: ## Create virtual environment
	$(PYTHON) -m venv $(VENV_DIR)

install: venv ## Install project dependencies
	$(PYTHON_VENV) -m pip install --upgrade pip
	$(PIP) install -e .

install-dev: install ## Install development dependencies
	$(PIP) install pytest

test: ## Run tests
	$(PYTEST)

run: ## Run the poetry crew entrypoint
	$(PYTHON_VENV) -m crewai_poetry_crew.main

clean: ## Remove caches and build artifacts
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache
	rm -f .coverage
	rm -rf dist
	rm -rf build

validate: ## Validate required project structure and files
	@test -f pyproject.toml
	@test -f README.md
	@test -d src/crewai_poetry_crew
	@test -d tests