# ES-DE's theme, fetched (piece 6)

## Status: In progress
Started: 2027-01-01 10:44 CST · Updated: 2027-01-01 11:11 CST
The plan is pre-flighted and being built.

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

## Open / blocked
