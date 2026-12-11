# Code Nomic's Scheme runs from its own folder, so its relative paths
# (lib, prelude.scm, initial-rules.scm) resolve there.
SCHEME = cd code-nomic && chibi-scheme -I lib

.PHONY: test test-kernel test-game test-python repl setup

test: test-kernel test-game test-python

test-kernel:
	$(SCHEME) tests/kernel-test.scm

test-game:
	$(SCHEME) tests/game-test.scm

test-python:
	uv run python -m pytest -q

repl:
	$(SCHEME) bin/repl.scm

# Creates the Python environment. Run the games with ./metanomicon,
# which works even when macOS flags .venv as hidden.
setup:
	uv sync
