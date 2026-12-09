SCHEME = chibi-scheme -I src

.PHONY: test test-kernel test-game test-client repl client-setup

test: test-kernel test-game test-client

test-kernel:
	$(SCHEME) tests/kernel-test.scm

test-game:
	$(SCHEME) tests/game-test.scm

test-client:
	cd client && uv run python -m pytest -q

repl:
	$(SCHEME) bin/repl.scm

# Creates the client's environment. Run the client with client/metanomicon,
# which works even when macOS flags .venv as hidden.
client-setup:
	cd client && uv sync
