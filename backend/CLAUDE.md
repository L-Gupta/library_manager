# backend/

## Purpose
Domain logic, database access and the command-line app.

## Contents
- `src/`: the Python code.
- `migrations/`: creates and changes the tables.
- `sql/`: creates the database and its account, for a setup without Docker.

## How it fits in
The dashboard in `frontend/` imports from `src/`.
