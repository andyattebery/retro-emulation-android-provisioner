# Move the topic docs to docs/topics/

## Status: Done
Started: 2026-10-12 13:56 CDT · Updated: 2026-10-12 13:57 CDT
The 8 topic docs are in `docs/topics/`. Every live reference resolves. The docs are committed as `d368a53` on `main` (2026-10-12 14:32 CDT, on the user's "commit").

## Goal

The user, mid-turn: "i think spec and architecture should stay top level in docs/ and the rest be moved to
docs/components (or suggest if you have a better name)". I suggested `topics`, the term `spec.md`, `CLAUDE.md` and
the plans already use ("topic doc"). The user picked "topics (Recommended)".

## Decisions

- **Moved:** `cli`, `configuration`, `defaults`, `devices`, `install`, `obtainium`, `pack` and `retroarch` (`.md`).
  **Staying:** `spec.md` and `architecture.md`. `tests/test_architecture.py` (impl-01 Task 12) reads
  `docs/architecture.md`, so that path must not change.
- **Plain `mv`, not `git mv`.** The files are untracked, and `git mv` is a git write the user hasn't authorized.
- **Rewritten:**
  - every `docs/<topic>.md` reference in the five implementation plans, including the docstrings their code
    will carry into `src/`;
  - the relative links in `spec.md` and `architecture.md`;
  - the topic docs' links back to `spec.md`;
  - `CLAUDE.md`;
  - the two memory lines.
- **Not rewritten:**
  - task files: each is a timestamped record, true at the time;
  - the accepted-plan copy `plans/2026-10-12-spec-installation.md`: it gets a note in its execution-notes header
    instead, so it still shows what was planned.

  Old paths in those files map to `docs/topics/<same name>`.

## Case set (counted before the move)

- **`docs/<topic>.md` references in plans:** impl-00 29, impl-01 32, impl-02 33, impl-03 11, impl-04 11 (116). The
  accepted-plan copy has 8, which are left as is.
- **Relative links to topic docs:** 13 in `spec.md`, 26 in `architecture.md`.
- **Topic docs linking to `spec.md`:** 1 (`install.md` line 155). None link to `architecture.md`.
- **Other mentions:** `CLAUDE.md` ("topic doc under `docs/`"); the memory index; `spec-doc-shape.md`.

## Progress

- 2026-10-12 13:56 CDT: task file created; case set counted.
- 2026-10-12 13:57 CDT, done:
  - **Moved** with `mv`: `docs/` now holds `spec.md`, `architecture.md` and `topics/`.
  - **Rewrote references.** Occurrence counts, which differ from the line counts above because some lines have
    two:
    - plans impl-00 39, impl-01 37, impl-02 34, impl-03 12, impl-04 13;
    - `spec.md` 17 links, `architecture.md` 26 links plus a `[topics/](topics/)` pointer in its intro;
    - `topics/install.md`'s spec link, now `../spec.md`;
    - `CLAUDE.md`, the memory index and `spec-doc-shape.md`;
    - a "Later, same day" note in the accepted-plan copy.
  - **Mistake, no damage:** the first rewrite run asserted line counts as occurrence counts. It stopped at
    `spec.md` before writing it, after the plans (which had no assertion) were already rewritten. Checked those:
    no `docs/topics/topics`, and no old path left. The rest was re-run with occurrence counts.
  - **Checks:**
    - `link_check.py`: 309 links, with only the 7 expected `devices.md#recorded-properties` misses (impl-00 Task 1
      creates that section);
    - no `docs/<topic>.md` without `topics/` in plans, docs, `CLAUDE.md` or memory, and no bare topic file names
      in the plans;
    - the architecture test still parses 18 units from `docs/architecture.md`.
  - Rewrapped `architecture.md`'s intro after the pointer made line 4 too long.

## Open / blocked

- The user had `docs/retroarch.md` open in the IDE; it is now `docs/topics/retroarch.md`. Mentioned in the
  hand-over.
