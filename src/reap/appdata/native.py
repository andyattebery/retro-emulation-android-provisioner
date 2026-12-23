"""A native size: the frame a core draws at with every option at its default, or an app's 1x size, which its resolution
setting multiplies (docs/topics/scanning.md#native-sizes)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from reap.appdata.common import _record


@dataclass(frozen=True)
class Native:
    """`size` is the width and height, for a core while a game runs; `aspect` is the shape it is shown at, width over
    height, kept to three places."""

    size: tuple[int, int]
    aspect: float

    def __post_init__(self) -> None:
        size = tuple(self.size) if isinstance(self.size, (list, tuple)) else ()
        if len(size) != 2 or any(not isinstance(n, int) or isinstance(n, bool) or n <= 0 for n in size):
            raise ValueError(f"size is a width and a height, two whole numbers above 0, not {self.size!r}")
        if not isinstance(self.aspect, (int, float)) or isinstance(self.aspect, bool) or not 0 < round(float(self.aspect), 3) < math.inf:
            raise ValueError(f"aspect is a finite number above 0, to three places, not {self.aspect!r}")
        object.__setattr__(self, "size", size)
        object.__setattr__(self, "aspect", round(float(self.aspect), 3))


def native_json(n: Native | None) -> dict[str, Any] | None:
    return None if n is None else {"size": list(n.size), "aspect": n.aspect}


def native_from(data: Any, path: str) -> Native | None:
    """The other way round; a ValueError names `path`."""
    if data is None:
        return None
    _record(data, path, ("size", "aspect"))
    try:
        return Native(data["size"], data["aspect"])
    except ValueError as exc:
        raise ValueError(f"{path}: {exc}") from exc
