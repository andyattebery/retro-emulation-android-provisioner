# The token in the config (piece 2 of the Obtainium settings design)

## Status: In progress
Started: 2026-12-31 23:17 CST · Updated: 2026-12-31 23:36 CST
The docs are changed, and the plan is written and pre-flighted. An Opus agent builds it next.

## Goal

Build row 2 of `plans/2026-12-31-obtainium-settings-design.md`, "The pieces, in build order": `obtainium.github_token`, marked secret, and
`reap doctor`'s line with a request of its own. Delivering the token is piece 3 and no part of this. Branch `claude/beautiful-dubinsky-f488d0`.

Case set: one config key, in two places (the top level, a profile); four forms (`secret:`, `env:`, `command:`, `none`), the value itself, and no key at
all. For the doctor: no token, one, two names for one token, two tokens, one that can't be looked up, one GitHub refuses, one that can't be sent, GitHub out of
reach. For `plan`: Obtainium there or about to be, not there, and `obtainium.import: false`.

## Decisions

- **`reap doctor` runs no `command:`, for this token either.** The design says it asks with "each different token in your config"; the secrets scheme says that the doctor
  runs no command, since it could ask you to unlock something, and this piece takes the scheme's rules as they are. So a token by a command gets a line that says it wasn't asked about.
- **`plan` looks the token up nowhere.** Nothing is done with it yet, and the scheme looks up only what a device needs. A name that is missing is `reap doctor`'s to say.
- **The note shows with `obtainium.import: false` too,** since the design sends the token there as well, and not where Obtainium isn't on the device and isn't about to be.
- **A token that can't go into a request header is refused before one is made.** Python's own error quotes the whole header (`Invalid header value b'Bearer …'`), and reap's
  client would have put it in its error. The check is in `reap.net`, so `GITHUB_TOKEN` gets it too.
- **GitHub's tokens are told by how they start, and never shown** where a key or a secret's name goes. The secrets scheme prints an unknown key that has a value, and `secret:<anything>`; a token
  passes for either, being letters, digits and `_`. It is one rule more than the scheme had, taken because the value itself is what the scheme refuses. It asks for
  20 characters after the prefix, so a name like `ghp_for_obtainium` is fine.
- **The note doesn't send you to `reap doctor`,** which doesn't ask about a `command:`'s token.

## Progress

- 2026-12-31 23:19 CST: read the design, its research, the secrets piece's plan and record, the spec, the architecture and the code this touches. Told Obtainium 1, ES-DE 2, ES-DE 5 and
  ES-DE 7 which files change. Read in GitHub's docs (docs.github.com, REST API and personal access tokens): `GET /rate_limit` costs nothing of the
  allowance; a token that is wrong gets 401, and after several in a short time 403 for a while, good ones too; the 5,000 an hour are the account's, over all its tokens; a
  fine-grained token always reads public repositories.
- 2026-12-31 23:25 CST: the plan is `plans/2026-12-31-obtainium-token-in-config.md`, two tasks, each a diff taken from a scratch clone. The real line was tried once against GitHub, with no
  token in the config (no line) and with a made-up one (refused, by its name); `GITHUB_TOKEN` was unset for it.
- 2026-12-31 23:36 CST: **pre-flight** by an Opus agent on a clone of its own: nine findings, no blocker. Fixed in the plan, with tests: a token typed as a key with something after it was printed, and so was
  `secret:<the token>`; the note was wrong for a `command:`; a token with a space at its end would have been called good; the client's check had refused characters Python sends; two
  plan sentences said more than the code does. 31 faults put in by hand: three went unnoticed, and the two that matter have tests now. Left: an answer of 60 an
  hour with a token, which GitHub doesn't give. The corrected code: 3889 passed, 1 skipped on both Pythons.

## Open / blocked
