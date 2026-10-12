from dataclasses import dataclass
from typing import Any, TextIO

from reap.workspace import Workspace


@dataclass
class Context:
    """What every command gets: where it works, how it reaches devices, where it prints."""

    workspace: Workspace
    adb: Any
    out: TextIO
    err: TextIO
