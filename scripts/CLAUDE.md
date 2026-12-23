# scripts/

## Purpose
Developer scripts, run from the project root.

## Contents
- `verify.sh`: Checks that all Python files compile. Stops at the first failure.

## How it fits in
CI (`.github/workflows/ci.yml`) runs `verify.sh`, and the tests in `tests/` as a separate job.

## Gotchas
- It only compiles the code. The tests need MySQL, so run them separately.
