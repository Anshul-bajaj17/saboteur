# Saboteur's own checks. Host only, standard library only.
PY ?= python3

.PHONY: test
test:
	$(PY) -B -m unittest discover -s tests/unit -t . -v
