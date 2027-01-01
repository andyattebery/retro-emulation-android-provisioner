# ES-DE's theme, fetched: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development or superpowers:executing-plans, task by task. Steps use `- [ ]`.

**Goal:** a theme named in `apps.esde.theme` that is neither on the handheld nor in the workspace's `themes/` is downloaded from ES-DE's own theme list, then copied and chosen.

**Architecture:** `reap.themelist` (new, layer 2, beside `reap.buildbot`) reads the list whose address is in ES-DE's stored scan, and keeps a theme's archive unpacked in
`var/cache/themes/<app>/<theme>/`. `settings/theme.py` asks it after the device and `themes/`, and hands the folder to piece 5's copy, which doesn't change. `plan` does the
downloading, as it does an app's APK: the choices and the room are known only from the theme. The settings step holds one `ThemeList` for the run.

**Tech stack:** Python 3.11+, pytest, `reap.net.Http`, the repo's stand-ins (`tests/fakenet.py`, `tests/fakes.py`).

**Spec:** `plans/2026-12-31-esde-settings-design.md`, piece 6; the docs are written already: `docs/topics/writing.md`, "A theme from the frontend's list".

## Global constraints

- Only piece 6: how a theme is copied and chosen stays as it is, and nothing is left as changed on the device (4).
- No address is typed but a host's form of one: the list's own is the stored scan's. Code for `github.com` and `gitlab.com`; any other host is a problem that says to use `themes/`.
- The head is taken once and kept. No look for a newer one. Never over a theme that is on the device.
- Nothing half-fetched is ever under a theme's name: `var/cache/themes/<app>.part/`, then one rename.
- A choice is checked against the theme's `capabilities.xml`, never against the list.
- No token but the one `reap.net` sends to GitHub's API, which this never asks.
- No code outside the scanner names ES-DE. Code imports from a lower layer only. No backslash inside an f-string's braces (Python 3.11).
- No stored-file format number moves and the stored scan doesn't change. No golden or expected-output tests. No test needs the network, and no theme's files are committed.
- A commit is a subject line only. Nothing is pushed or merged.

## Review focus

Each has its test:

1. Ctrl-C, a cut connection or a killed run in the middle of a download: nothing under the theme's name, and the next run starts again (Task 1).
2. An archive that leads out of its folder, holds a link, or is an HTML page (Task 1).
3. A list that is a sign-in page, is down, or has lost its shape: a problem, not "the list hasn't got it" (Task 1).
4. Two handhelds in one run, or `apply` right after `plan`: one look at the list, one download, one failure (Tasks 1 and 2).
5. A download of hundreds of MB for a copy that can't be made (Task 2).

## Files

| file | what changes |
|---|---|
| `src/reap/themelist.py` (new) | `ThemeList(http, folder, say)`: `find(app, address, name, describes) -> Listed \| None`, `download(app, listed, describes) -> tuple[Path, str]`; `Listed(name, folder, address)`; `holds(folder, describes) -> bool`, from `settings/theme_copy.py` |
| `src/reap/errors.py`, `src/reap/workspace.py` | `ThemeError`; `Workspace.downloaded_themes: Path` |
| `src/reap/scan/apps/esde.py` | checks that ES-DE's downloader still reads the list by the words `themelist` does |
| `src/reap/settings/theme_copy.py` | `place_for(reads, keys, name, picking) -> str \| None`, taken out of `theme_copy` |
| `src/reap/settings/theme.py` | `theme_wanted(reads, keys, given, themes, lists: ThemeList, picking)` |
| `src/reap/settings/files.py` | `ThemeCopy.fetched: str \| None`; `lines(app) -> list[str]` in place of `line` |
| `src/reap/settings/step.py` | one `ThemeList` for the run |

---

### Task 1: the list, and a theme downloaded from it

**Produces:** the first three rows above.

- [ ] **Step 1: the tests.** Apply:

````diff
````

- [ ] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_themelist.py tests/test_scan_esde.py`. Expected: fails, `reap.themelist` isn't there.
- [ ] **Step 3: the code.** Apply:

````diff
````

- [ ] **Step 4:** the same command passes, and so does `tests/test_architecture.py`.
- [ ] **Step 5:** commit, `ES-DE's theme, fetched: its theme list, and a theme downloaded from it`.

### Task 2: the settings step asks the list

**Consumes:** `ThemeList`, `Listed`, `holds`, `ThemeError`, `Workspace.downloaded_themes`.

- [ ] **Step 1: the tests.** Apply:

````diff
````

- [ ] **Step 2:** `uv run --isolated --python 3.13 pytest -q tests/test_settings_theme_fetch.py`. Expected: fails.
- [ ] **Step 3: the code.** Apply:

````diff
````

- [ ] **Step 4:** the whole suite on both Pythons: `uv run --isolated --python 3.13 pytest -q` and `uv run --isolated --python 3.11 pytest -q`. Expected: 4261 passed, 1 skipped on each.
- [ ] **Step 5:** commit, `ES-DE's theme, fetched: reap downloads a theme by its name`.
