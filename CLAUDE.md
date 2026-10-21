# reap

Read `docs/spec.md` before any work. When a feature changes, change it there first, then in its topic
doc under `docs/topics/`.

Before changing code, read `docs/architecture.md`. `tests/test_architecture.py` enforces its layer table.

## Tests

Run the suite on both Pythons before calling anything done:
`uv run pytest -q` and `uv run --isolated --python 3.11 pytest -q` (without `--isolated`, uv rebuilds `.venv`).

## Conventions

- `tasks/` and `plans/` are committed in this repo (no personal information in them); `var/` never is.
- `docs/` holds current facts only: no history sections or dated "superseded" counts. History lives in
  `tasks/`, `plans/` and git.
- `reap-scan` writes into the source checkout and needs `git` 2.45+; its caches go under `var/sources/`.

## Git

In this repo you may `git add` and `git commit` on the current branch without asking, which overrides the
user-level rule that every git write needs a quoted authorization. A commit message is a subject line only.
Every other git write (push, merge, rebase, reset, branch or worktree removal) still follows that rule.
