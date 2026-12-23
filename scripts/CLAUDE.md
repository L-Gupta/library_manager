# scripts/

## Purpose
Developer scripts, run from the project root.

## Contents
- `verify.sh`: Checks that all Python files compile. Stops at the first failure.

## How it fits in
CI (`.github/workflows/ci.yml`) runs `verify.sh`, so a local pass and a CI pass mean the same
thing.

## Gotchas
- There are no automated tests yet, so a pass doesn't show that anything works. `verify_setup.py`
  in the root checks a real installation.
