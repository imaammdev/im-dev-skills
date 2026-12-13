.PHONY: test e2e check

test:
	python3 -m unittest discover -s tests/unit -t .

e2e:
	python3 -m unittest discover -s tests/e2e -t .

check: test e2e
