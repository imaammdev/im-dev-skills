# orders-service

PostgreSQL 15. Migrations use golang-migrate: `migrations/NNNN_name.up.sql` and `.down.sql`, applied by CI
with `migrate -path migrations -database $DATABASE_URL up` **before** the new version rolls out. Rollouts are
rolling (old and new pods serve traffic together for about 10 minutes), so we never take downtime.

Table sizes in production: `orders` about 40 million rows, around 30 writes per second at peak.
