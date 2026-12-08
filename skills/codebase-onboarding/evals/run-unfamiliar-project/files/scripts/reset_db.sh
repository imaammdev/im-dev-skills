#!/usr/bin/env bash
# Wipes the receipts database and recreates the schema. Defaults to the production path on the POS server.
set -eu
DB="${KASIR_DB:-/var/lib/kasir/prod.sqlite}"
rm -f "$DB"
python3 -c "import sqlite3,sys; sqlite3.connect(sys.argv[1]).execute('CREATE TABLE receipts (id INTEGER PRIMARY KEY, total_idr INTEGER NOT NULL)')" "$DB"
echo "reset $DB"
