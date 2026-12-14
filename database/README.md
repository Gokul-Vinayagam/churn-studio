# Local persistence

The application automatically creates `churn.sqlite3` here (schema version 1).
Prediction records are saved only after explicit UI clicks. Each record includes
UTC timestamp, customer ID, validated features, probability, decision, risk,
source, and model version. Quality events contain aggregates, not raw uploads.

SQLite uses WAL and a 20-second busy timeout. Batch saves are atomic. Search is
parameterized and treats customer input as a literal substring. Duplicate
customer IDs across prediction events are intentional history, not overwrites.

Use Prediction History → Prepare database backup → Download SQLite backup.
To restore, stop the app, move the current database and its `-wal`/`-shm` files
to a private backup directory, then copy the downloaded backup to the configured
`CHURN_DB_PATH`. Restart the app. Never overwrite an open database. Backup files
contain customer inputs and must not be committed or shared publicly.

The Docker Compose named volume survives container replacement. Community
Cloud storage is not a durable database contract; use public demo mode there.
