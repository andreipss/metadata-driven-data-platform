UV ?= uv
RUN = $(UV) run --locked

.PHONY: install test lint format format-check typecheck smoke check build schemas

install:
	$(UV) sync --locked

test:
	$(RUN) pytest

lint:
	$(RUN) ruff check .

format:
	$(RUN) ruff format .

format-check:
	$(RUN) ruff format --check .

typecheck:
	$(RUN) mypy

smoke:
	$(RUN) mdp --help
	$(RUN) mdp --version
	$(RUN) mdp validate --env local
	$(RUN) mdp validate --env dev

schemas:
	$(RUN) python -m metadata_platform.metadata.schemas

check: lint format-check typecheck test smoke

build:
	$(UV) build
