PYTHON  := python3
MAIN    := fly-in.py
VENV    := .venv
PIP     := $(VENV)/bin/pip
PY      := $(VENV)/bin/python

# Pass script arguments through ARGS, e.g.:
# make run ARGS="maps/easy/01_linear_path.txt --terminal"
# make run ARGS="--terminal"
ifneq (,$(filter run debug,$(firstword $(MAKECMDGOALS))))
  ARGS := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
  .PHONY: $(ARGS)
  $(eval $(ARGS):;@:)
endif

.PHONY: install run debug clean lint lint-strict

install:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install pydantic pygame flake8 mypy

run:
	@$(PY) $(MAIN) $(ARGS)

debug:
	$(PY) -m pdb $(MAIN) $(ARGS)

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache

lint:
	$(VENV)/bin/flake8 --extend-exclude=.venv
	$(VENV)/bin/mypy . --warn-return-any --warn-unused-ignores \
		--ignore-missing-imports --disallow-untyped-defs \
		--check-untyped-defs --exclude '\.venv'

lint-strict:
	$(VENV)/bin/flake8 --extend-exclude=.venv
	$(VENV)/bin/mypy . --strict --exclude '\.venv'
