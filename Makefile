# Run from the repo root.
PY ?= python3

.PHONY: sync check test validate leaks

# Each skill folder must be self-contained (installers copy one folder), so the
# helper scripts live once in tools/ and are copied into the skills that use them.
sync:
	$(PY) tools/sync_scripts.py

check: test validate leaks
	$(PY) tools/sync_scripts.py --check
	@echo "all checks passed"

test:
	$(PY) -m unittest discover -s tests

validate:
	$(PY) tools/validate_skills.py

leaks:
	sh tools/leak_check.sh
