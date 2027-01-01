"""What your config may say for a secret (docs/topics/configuration.md#secrets): where its value is, and never the value.
Looking one up is reap.secrets' work. No message here holds what was written, since that may be the value itself."""

from __future__ import annotations

import re
from typing import Any, NamedTuple

from reap.config.library import command_words

NONE = "none"  # reap leaves what the app has
OBTAINIUM_TOKEN = ("obtainium", "github_token")  # the token Obtainium is to ask GitHub with (docs/topics/obtainium.md#your-github-token)
SECRET_KEYS = (OBTAINIUM_TOKEN,)  # reap's own config keys that take a secret; an app's are marked in its stored scan
_TYPED = (
    "this key is a secret, so its value can't be in this file: put it in secrets.yaml, beside config.yaml, as `<name>: <the value>`, and write"
    " `secret:<name>` here, with no space after the colon; or write `env:<NAME>`, `command:<command line>`, or `none` to leave what the app has"
)
SECRET_NAME = re.compile(r"[A-Za-z0-9_.-]+")
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# GitHub's tokens, told by how they start and how long they run on without a `_`, which a name such as `github_pat_for_my_handheld` doesn't
_TOKEN = re.compile(r"gh[opsur]_[a-z0-9]{36,}|github_pat_[a-z0-9]{20,}\w*", re.ASCII | re.IGNORECASE)


class Reference(NamedTuple):
    """Where a secret is: its `form`, `secret`, `env` or `command`, and the `name` after the colon."""

    form: str
    name: str


def reference(value: str) -> Reference:
    """A value that secret_problem passed, other than `none`, as a Reference."""
    form, _colon, name = value.partition(":")
    return Reference(form, name)


def without_tokens(text: str) -> str:
    """A text with each of GitHub's tokens in it taken out: a slip can put one where a name goes, and a message quotes names."""
    return _TOKEN.sub("(a GitHub token)", text)


def secret_problem(value: Any) -> str | None:
    """What is wrong with what a config says for a secret, without quoting it; None when it's one of the forms."""
    if value == NONE:
        return None
    form, colon, name = value.partition(":") if isinstance(value, str) else ("", "", "")
    if not colon or form not in ("secret", "env", "command") or _TOKEN.search(name):
        return _TYPED
    if form == "secret":
        return None if SECRET_NAME.fullmatch(name) else "`secret:` takes a name of letters, digits, `_`, `-` and `.`, with no space before it"
    if form == "env":
        return None if _ENV_NAME.fullmatch(name) else "`env:` takes the name of an environment variable, with no space before it"
    try:
        words = command_words(name)
    except ValueError:
        return "`command:` has a quote that is never closed"
    return None if words else "`command:` takes a command line"
