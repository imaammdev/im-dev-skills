# kasir-warung

Point-of-sale prototype for one warung. **Not deployed anywhere yet**: there is no production database and no
real orders. Everyone works against a local PostgreSQL 16 with a few seed rows, recreated with
`dropdb kasir && createdb kasir && migrate -path migrations -database $DATABASE_URL up`.

Migrations use golang-migrate: `migrations/NNNN_name.up.sql` and `.down.sql`.
