# What `make test` runs: each NAME stands for integration_tests/test_NAME.py.
# Edit the list, or override it for one run: make test COMMANDS="init deploy"
COMMANDS ?= add config deploy eject embrace format_version fork git init merge patch rejoin rm status update use

test:
	uv run --with pytest-xdist pytest -n auto -v $(COMMANDS:%=tdm/tests/integration_tests/test_%.py) -x

make build:
	uv run pyinstaller --name tdm --onefile --specpath bin/ --noconfirm tdm/__main__.py
	uv run pyinstaller --distpath bin/ bin/tdm.spec
	rm bin/tdm.spec
	rm -rf dist
	rm -rf build




