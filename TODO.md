# TODO: Library Manager

The whole plan: scope, long-term goal, and every feature in build order. Written for the Claude
agents building the project. `PROGRESS.md` is the user's short view of where we are now.

> Drafted on 2026-12-23 from the README and the code. Features marked `paused` are suggestions the user
> has not agreed to. Change one to `todo` to approve it.

## Goal

A small library can run its daily work, lending, returns, fees and members, from one dashboard. Done means it installs
from the README on a new machine and keeps a correct loan history.

## Scope

**In scope:** books, members, loans and returns, late fees, statistics, a dashboard and a command-line version.

**Out of scope:** not recorded. To be decided by the user.

## How agents use this file

1. Pick the first feature, top to bottom, that is `todo` and whose dependencies are all `done`.
   If one is already `in-progress`, continue that one instead.
2. Set it to `in-progress` and make it the current task in `PROGRESS.md`, with its sub-tasks.
3. When every sub-task is ticked, set it to `done`, then update Completed and Next in `PROGRESS.md`.
4. If nothing can be picked, stop and tell the user why.

| Status | Meaning |
|---|---|
| `todo` | Ready once its dependencies are done |
| `in-progress` | Being built |
| `paused` | Waiting on the user. Say what for |
| `human-only` | Agents must not touch it. Say why |
| `done` | Every sub-task finished |

Agents may change statuses and add features the user agreed to. Changing the goal, the scope or the
order is the user's call: suggest it, don't do it.

## Roadmap

Milestones in order, each one a usable step toward the goal. Features inside are in build order.

```
### Milestone 1: <what works at the end of it>
- **<Feature>** · slug: `<slug>` · status: todo · depends on: none
  - <what it does and why it's needed>
```

### Milestone 1: Working application
- **Command-line library manager** · slug: `cli` · status: done · depends on: none
- **Streamlit dashboard** · slug: `dashboard` · status: done · depends on: `cli`

### Milestone 2: Installs anywhere
- **Settings from `.env`, and Docker** · slug: `env-config` · status: done · depends on: none
- **Database migrations** · slug: `migrations` · status: done · depends on: `env-config`

### Milestone 3: Correct and safe
- **Correct loan history** · slug: `loan-history` · status: done · depends on: `env-config`
- **Hashed member passwords, and reset by email** · slug: `password-hashing` · status: done · depends on: `env-config`
- **Automated tests** · slug: `tests` · status: done · depends on: `env-config`
- **Login** · slug: `login` · status: paused · depends on: `password-hashing`
  - Staff and member roles. Spec: `docs/specs/login.md`, passed two goldfish tests. Waiting for the user to approve building it. Covers T-08 and T-09.

## Later

Ideas that aren't part of the plan yet. Agents don't pick from here.
