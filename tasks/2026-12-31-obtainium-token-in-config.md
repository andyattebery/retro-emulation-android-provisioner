# The token in the config (piece 2 of the Obtainium settings design)

## Status: Done
Started: 2026-12-31 23:17 CST · Updated: 2026-12-31 23:55 CST
Built, reviewed and fixed on `claude/beautiful-dubinsky-f488d0`; the orchestration session merges it. Nothing is sent to Obtainium: that is piece 3.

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
  passes for either, being letters, digits and `_`. It is one rule more than the scheme had, taken because the value itself is what the scheme refuses. It goes by
  how long a token runs on without a `_` (36 after `ghp_`, 20 after `github_pat_`), so `github_pat_for_my_handheld` is a name.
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
- ~2026-12-31 23:42 CST: **built** by one Opus agent, two commits (`961fb40`, `875e7f2`), as the plan has them. It noticed that a token as an app's, a core's or a shader's name was still printed. So the special
  case in one function went, and the one place that raises a config's problems takes GitHub's tokens out of all of them (`2c9745b`; its test had one wrong case, mended in `e587b76`).
- ~2026-12-31 23:53 CST: **reviewed** by a fresh Opus agent: nothing serious. It loaded 8,754 slips of `config.yaml` (no piece of a token of GitHub's two shapes came out), ran 63 configs through the
  commands, 37 slips of `secrets.yaml`, 46 HTTP cases and 13 configs without the key against the code before. Fixed, with tests (`f6f7fcc`): names such as `github_pat_for_obtainium_rp5_handheld` were taken for a token, in any
  app's secret key; an answer or a redirect that quotes the token back was printed; a doc sentence claimed more than the errors raised as the config loads. Left: a token typed as the value of another key
  that takes text (`pack.version`) is used and shown as that key's value is, and the lines in the backlog.
- 2026-12-31 23:54 CST: both suites: 3897 passed, 1 skipped. On the simulated handheld with each form and made-up tokens:

  | the config says | `plan` and `apply` | `config show` | `doctor` |
  |---|---|---|---|
  | no key, or `none` | as before | no row, or `none` | no line, and one request, reap's own |
  | `secret:` or `env:` | the note; exit codes as without the key | the name | `GitHub takes it; 4999 of 5000 API requests left`, asked with that token alone |
  | `command:` | the same | the command line | not asked about; exit 0 |
  | a name that isn't there | the same | the name | the `secrets` line fails; GitHub isn't asked; exit 1 |
  | one GitHub refuses, or with a line break in it | the same | the name | fails by its name; exit 1 |
  | the token itself | refused, with how to move it, exit 1 | the same | the same |

  No token was in anything printed, sent to the device or under `var/`. Against the real GitHub, with `GITHUB_TOKEN` unset: no line with no token in the config, and a made-up one is refused.

## Review of the whole (end of the run)

- **Names:** `obtainium.github_token`, `OBTAINIUM_TOKEN`, `SECRET_KEYS`, `without_tokens`, `with_token` and "hand over" are the same in the code, its messages and the docs.
- **Structure:** the key is checked where the other sections are, and marked secret in the one list; the HTTP client is still the only one; no new module.
- **Leftovers:** one older backlog line now names piece 3, one has a sentence more, and four are new, under "From the token in the config".
- **Goal:** row 2 of the design's build order is met, but for a `command:`'s token, which `doctor` doesn't ask about (Decisions).

## Open / blocked

- Nothing here. Not seen: a token GitHub accepts, a real password manager, a handheld.
