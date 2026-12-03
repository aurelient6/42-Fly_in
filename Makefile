SYS_PYTHON := python3
MAIN       := fly-in.py
VENV       := .venv
PYTHON     := $(VENV)/bin/python3
PIP        := $(VENV)/bin/pip

ifneq (,$(filter run debug,$(firstword $(MAKECMDGOALS))))
  ARGS := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  .PHONY: $(ARGS)
  $(eval $(ARGS):;@:)
endif

.PHONY: install run debug clean lint lint-strict

install:
	$(SYS_PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install pydantic pygame flake8 mypy

run:
	@$(PYTHON) $(MAIN) $(ARGS)

debug:
	$(PYTHON) -m pdb $(MAIN) $(ARGS)

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache .venv

lint:
	$(PYTHON) -m flake8 --extend-exclude=.venv
	$(PYTHON) -m mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs --exclude '\.venv'

lint-strict:
	$(PYTHON) -m flake8 --extend-exclude=.venv
	$(PYTHON) -m mypy . --strict --exclude '\.venv'
