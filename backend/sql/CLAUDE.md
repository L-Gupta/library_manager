# backend/sql/

## Purpose
Database setup for a manual install.

## Contents
- `schema.sql`: creates the `project` database with the tables `book`, `member`,
  `issue_and_return` and `member_details`, and adds sample rows.

## How it fits in
`initialize_tables` in `backend/src/database.py` creates the same tables without the keys. Change
both.

## Gotchas
- `cust_id` is an integer here, but the application makes IDs like `123A45`. See `THREATS.md`.
