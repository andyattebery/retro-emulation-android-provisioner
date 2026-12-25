# Retire the device checks that results already answer

## Status: Done
Started: 2026-12-25 17:49 CST · Updated: 2026-12-25 17:56 CST
`docs/topics/devices.md` lists 17 open checks, from 63. Documents only; no code, no device. On `claude/review-fixes-config-1beb6c`.

## Goal
Asked by the orchestration session, on the user's words about a session on the Nova (2026-12-25): "these checks are really dumb. we
already know reap can write successfully to retroarch config files at the different levels of its waterfall (content dir, etc)".
Take off the open list what a result answers, on any device; give each check left what would be done differently if it failed;
correct the sentences and backlog lines that lean on a retired one.

## Decisions
- **The open list holds open checks only.** It held all 63, passed ones too. Each result now carries its check's name, so the list
  can shrink without losing what a number meant. The steps of an answered check are in git.
- **"If it fails" comes before "how".** It is what decides whether a check is worth anyone's time.
- **Retired rows say what wasn't seen,** beside the evidence that answers them.
- **53 is a note on the rule, not a check** (display plan 4's thread, through the orchestrator). I had kept it open, since no result
  bears on it. Its failure would be seen by anyone who plays a Game Boy game, so nobody has to go and look. `defaults.md` says it's
  unseen, what it would look like and the fix.
- **Only 62 and 52 are worth running on purpose,** and the list says so. The orchestrator read those two (with 63) as all that stays open. The
  other fourteen stay listed: no result answers them and something would change, but they wait for someone who uses the app.
- **57 is retired:** `apply` itself says when 180 seconds wasn't enough, so a timing would tell reap nothing it doesn't report.
- **39 went into 34** (one pull, one toggle), and "`ROMs` alone" for Flycast and hakuX into 28.
- **`main` wasn't merged here,** though the request said to: a merge needs the user's own words (CLAUDE.md, Git), and a
  session's message isn't that. The five files were taken from `main` at `5910ca3` in a commit of their own, and edited in the next.

## Progress
- 2026-12-25 17:53 CST: each check judged against the results, the RP5 run's record, the old project's survey
  (`tasks/2026-12-22-old-project-survey.md`, 2.3), and the Nova reads of the same day. Two of the trigger captures read again for 39.
- 2026-12-25 17:54 CST: by script, every number from 1 to 64 but 31 is in the open list or the results, and every "open check" or
  "check N" link in `docs/` points at the part that has it.

- 2026-12-25 17:56 CST: on the settings thread's word, two sentences that called the presets' order unseen without naming check 64 (`settings.md`,
  `writing.md`); then every "nobody has seen" and "no device has shown" in `docs/` read, and no other leans on a retired check.
  `settings.md` taken from `main` at `5910ca3` too.

## Open / blocked
- Seen in passing, not mine to edit: `tasks/2026-12-25-nova-display-reads.md` says a Game Boy Advance game tells 960 lines from 912
  on the Nova. At 6x it is 1440 wide and the screen is 1280, so it is 5x either way. An NES game does, as display plan 4's record says.
- The next change to `src/reap/data/profiles.yaml`: its third line's comment points at check 1 under `#open-checks`; it is in the results now.
