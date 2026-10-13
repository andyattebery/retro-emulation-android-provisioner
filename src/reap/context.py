from dataclasses import dataclass, field
from typing import Any, Callable, TextIO

from reap.workspace import Workspace


def _ask_stdin(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


@dataclass
class Context:
    """What every command gets: where it works, how it reaches devices and the web, where it prints."""

    workspace: Workspace
    adb: Any
    out: TextIO
    err: TextIO
    http: Any = None  # a reap.net.Http, which sits in this layer and so can't be named here
    ask: Callable[[str], bool] = field(default=_ask_stdin)
