# orders-service

PostgreSQL 15, golang-migrate (`migrations/`), one primary and two read replicas. One-off jobs live in
`scripts/` and are run by hand with `python3 scripts/<name>.py` using `DATABASE_URL`.

`orders` has about 25 million rows and takes writes all day (peak about 30 per second).
