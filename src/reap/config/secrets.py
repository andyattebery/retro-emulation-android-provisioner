"""What your config may say for a secret (docs/topics/configuration.md#secrets): where its value is, and never the value.
Looking one up is reap.secrets' work. No message here holds what was written, since that may be the value itself."""

from __future__ import annotations

import re
from typing import Any, NamedTuple

from reap.config.library import command_words

NONE = "none"  # reap leaves what the app has
_TYPED = (
    "this key is a secret, so its value can't be in this file: put it in secrets.yaml, beside config.yaml, as `<name>: <the value>`, and write"
    " `secret:<name>` here, with no space after the colon; or write `env:<NAME>`, `command:<command line>`, or `none` to leave what the app has"
)
SECRET_NAME = re.compile(r"[A-Za-z0-9_.-]+")
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class Reference(NamedTuple):
    """Where a secret is: its `form`, `secret`, `env` or `command`, and the `name` after the colon."""

    form: str
    name: str


def reference(value: str) -> Reference:
    """A value that secret_problem passed, other than `none`, as a Reference."""
    form, _colon, name = value.partition(":")
    return Reference(form, name)


def secret_problem(value: Any) -> str | None:
    """What is wrong with what a config says for a secret, without quoting it; None when it's one of the forms."""
    if value == NONE:
        return None
    form, colon, name = value.partition(":") if isinstance(value, str) else ("", "", "")
    if not colon or form not in ("secret", "env", "command"):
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
