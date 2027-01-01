# ES-DE's theme, fetched (piece 6)

## Status: Done
Started: 2027-01-01 10:44 CST · Updated: 2027-01-01 11:21 CST
Built, reviewed and fixed on `claude/dazzling-dijkstra-ff3c05`; the orchestration session merges it. No handheld has shown it, and it adds no open check of its own.

## Goal

Build piece 6, and only piece 6, of `plans/2026-12-31-esde-settings-design.md`: a theme named in `apps.esde.theme` that is neither on the
handheld nor in the workspace's `themes/` is looked up in ES-DE's own theme list and downloaded to the computer, from where piece 5 copies it.
Branch `claude/dazzling-dijkstra-ff3c05`.

## Decisions

- **`plan` downloads, as it does an app's APK.** The design shows `plan` checking a theme's choices and listing the copy's size, and both are known only from the theme. `apply` in
  the same command uses what `plan` got.
- **The line is `fetch theme`, as the design has it, and says the theme is on this computer now.** A run that finds the theme in the cache lists the copy alone.
- **The host's own archive, not `git`.** reap needs no `git` on the user's computer. GitHub's is on its web pages, which the API's hourly limit doesn't count, so no token is sent.
- **`git.es-de.org` is a problem line, with the `git clone` that fills `themes/`.** What it answers (2027-01-01): it is a Gitea 1.22; its archive pages give 404 for `HEAD`, `main` and
  `master` (the branch is `master`), and its git address answers as a server for `git clone`, which is how ES-DE's downloader gets a theme. Its API has an archive address too, which
  wasn't tried with a GET: the host's `robots.txt`, read after the first requests, asks Claude's crawler to keep out altogether and every automated client to keep out of its API and
  archives, so I sent it nothing more. That is why I stopped, not a rule for reap. If the API does serve it, the host is one more line in `_ARCHIVES`.
- **The list is asked for on each run that needs it, and isn't kept.** It is needed only for a theme that is neither on the device, in `themes/` nor downloaded, and it is small (186 KB).
- **A list that can't be read is a problem, not the by-hand line:** reap can't tell then whether the list has the theme.
- **A theme is looked for in the list by `reponame` alone,** the folder's name and the value of `Theme`. The title (`Art Book Next`) finds nothing.
- **Nothing is downloaded for a copy that can't be made:** `place_for`, taken out of piece 5's `theme_copy`, is asked first.
- **A link in an archive is refused,** as piece 5 refuses one in `themes/`. None of the theme tried has one.
- **The scanner checks the words ES-DE reads in its list,** as it does for `capabilities.xml`. The stored scan doesn't change: piece 3 stored the address already.

- **Each run downloads into a folder of its own,** and the first to end keeps its copy. A lock was the other way; it needs code for each kind of computer and makes the second run fail.

## Progress

- 2027-01-01 10:44 CST: read the design, its research, pieces 3 and 5 and the code. Told "ES-DE 4" which files this piece changes.

- ~2027-01-01 10:46 CST: the real list read: 80 themes and 2 for Android; 79 on `github.com`, 1 on `gitlab.com`, 2 on `git.es-de.org`; no name twice.
  Fetched by hand, all of it kept out of the repository: the list, and the theme `art-book-next-es-de` from GitHub. A probe of the one theme on GitLab, `grimmlex-es-de`, was meant to
  take one byte and the server sent it whole; it was thrown away as it came. A 90 MB archive of the list's own repository was fetched and deleted.
- ~2027-01-01 10:57 CST: the code is written on a scratch clone, and the plan carries it: 4261 passed, 1 skipped on both Pythons (4217 before). Through the code, the real list gives an address
  for all 82, and `art-book-next-es-de` came down in 8 s: 1,414 files, 227 MB, its choices read.
- 2027-01-01 10:58 CST: the plan applies to a fresh clone and gives the same code. The pre-flight starts.
- 2027-01-01 11:06 CST: "ES-DE 4" builds piece 4 beside this (`claude/quirky-lalande-19aa5e`). Where the two join, in `theme_wanted`: it adds `ThemeWanted.missing`, with no default, set from
  `found is None` right after `_find`. Each `ThemeWanted(...)` of this piece after that point takes `missing=missing`, and the one for a config with no name `missing=False`.
- 2027-01-01 11:11 CST: the pre-flight is back: nothing critical, three important faults and eleven minor ones, each checked here. The three and the minor ones that could mislead are fixed in the plan, which lists
  them. 4276 passed, 1 skipped on both Pythons. The five command-line runs give what they gave before. The build starts.
- ~2027-01-01 11:24 CST: **built** by one Opus agent, two commits (`99c0568`, `54dcc48`), equal to the plan's diffs.
- 2027-01-01 11:21 CST: a fresh Opus reviewer, given the design and the branch and not this file's reasons, returned nothing critical, two important findings and six minor ones, all fixed after the build:
  1. a name the list hasn't got, often a title typed for a name, was told only to download it in ES-DE, whose downloader has the same list. The instruction stays as it was, as the brief asks; the note beside it says
     the list hasn't got the name, or gives the name where a title was typed;
  2. a theme that can't be downloaded is a problem that now also says where in ES-DE to get it. `settings.md`'s example was Slate, which reap can't download: it is `art-book-next-es-de` now;
  3. `apply`'s line on a theme that isn't there any more could be untrue; a cached theme with an unreadable `capabilities.xml` says to remove its folder; another run's folder that goes at the wrong moment fails nothing; the
     docs say that two names differing by case are one on a Mac; a list nested too deep is a problem line and no traceback; untested lines have tests.
  Both suites: 4280 passed, 1 skipped. 26 lines broken one at a time, all noticed (one only after its test was corrected). `reap-scan apps scan esde --reviewed`: "reproduces the stored scan"; the scan again: "No change". The two ran on
  a copy of the main checkout's source cache, since on an empty one they fail, as they do without this piece (backlog).
- 2027-01-01 11:21 CST: **`reap plan`, `apply` and `by-hand` through the real command line** on the simulated device, with a made-up theme of four files and stand-ins for the list and the host:

  | the theme | `plan` | `apply` | afterwards |
  |---|---|---|---|
  | only in the list | `fetch theme`, `copy theme`, two keys; exit 2 | copies and writes, asks the network nothing; exit 0 | `plan`: nothing to do, nothing asked |
  | downloaded before, another handheld, list and host down | `copy theme`, two keys; exit 2 | copies and writes; exit 0 | |
  | a name the list hasn't got | the by-hand line and the note; exit 2 | the same, pending; exit 2 | `by-hand` lists it; exit 0 |
  | on `git.es-de.org` | a problem with the `git clone` and ES-DE's menu; exit 1 | the same; exit 1 | no cache folder |
  | a download cut after 200 bytes | a problem with the host's answer; exit 1 | the same; exit 1, no file left | the next `apply` downloads, copies and writes; exit 0; then quiet |

### Backlog lines on these files (the pre-flight's list, by first line at `3bb749f`)

- **Settled:** 204 (`git.es-de.org`). **Kept, reworded:** 199 (every listed theme's `capabilities.xml`), 526 (updating a theme).
- **Touch the same spot, and stay:** 196 (keys `plan` didn't list), 202 (checks 80 and 81), 528, 530, 532 (a stopped copy, a pick held back, a lock for each device), 1172 (nested JSON in `doctor`).
- **Left, in files this piece changes:** ES-DE and its scanner: 46, 122, 299, 534, 705; `settings/step.py`: 124, 127, 129, 135, 146, 214, 382, 394, 496, 573, 576, 592, 598, 600, 602, 612, 812, 826, 923, 1019, 1042, 1091, 1099, 1103,
  1122, 1129, 1141; `settings/files.py`: 590, 607, 613, 633.

## Open / blocked

- Not tried: a downloaded theme on a handheld, which is open checks 80 and 81 as for any copied theme; GitLab's archive through the code (a probe got one); Windows as the computer; whether `git.es-de.org`'s API gives an archive.
- Leftovers are in `tasks/backlog.md`, four lines under "Anyone, when passing".

## Summary of the finished work

- **Names:** `ThemeList`, `find`, `download`, `fetched` and `fetch theme` are the same words in the code and the docs.
- **Structure:** the list, the hosts and the cache are in `reap.themelist`; `settings/theme.py` only asks it; the copy is piece 5's, with `place_for` taken out of it. No code outside the scanner names ES-DE.
- **Leftovers:** none in the code. The plan's diffs are as first built; the review's fixes are the commit after them.
- **Goal:** each part of row 6 is built, and nothing of piece 4.
