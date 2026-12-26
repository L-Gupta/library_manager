# backend/migrations/

## Purpose
Alembic migrations: the only place where tables are defined or changed.

## Contents
- `env.py`: connects with the settings from `backend/src/database.py`.
- `script.py.mako`: template for new migrations.
- `versions/0001_tables.py`: creates the tables, or converts those of older versions.
- `versions/0002_hash_passwords.py`: hashes existing passwords and adds `password_reset`.
- `versions/0003_login.py`: staff, login attempts, and who handled each loan.

## How it fits in
`Database` refuses to start if the database isn't on the newest version.

## Gotchas
- MySQL can't undo a half-finished migration. Check the data first, and make every step safe to repeat.
- There are no models, so `--autogenerate` doesn't work. Write migrations by hand.
