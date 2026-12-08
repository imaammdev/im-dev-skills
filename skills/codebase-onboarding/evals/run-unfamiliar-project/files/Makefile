.PHONY: test serve reset-db

test:
	KASIR_DB=:memory: PYTHONPATH=src python3 -m unittest discover -s tests -q

serve:
	PYTHONPATH=src python3 -m kasir.server --port $${PORT:-8080}

reset-db:
	bash scripts/reset_db.sh
