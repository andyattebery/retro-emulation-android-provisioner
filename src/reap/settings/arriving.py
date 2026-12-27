"""The system files your library is about to bring (docs/topics/library.md#the-system-files): the library's first step copies them
before the settings step applies, so `plan` counts them as there. In `apply` there are none: they have come, or they haven't."""

from __future__ import annotations

from collections.abc import Mapping

from reap.config.paths import alike, plain


class Arriving:
    """`files`: each file's path on the device and its size in bytes, only those that aren't there yet, or are there at another
    size. A path is compared by any of its names."""

    def __init__(self, files: Mapping[str, int] | None = None):
        self._files = {alike(path): (plain(path).split("/"), size) for path, size in (files or {}).items()}
        self._folders = {path.rsplit("/", up)[0] for path in self._files for up in range(1, path.count("/"))}

    def brings(self, path: str) -> bool:
        """Whether a file is on its way."""
        return alike(path) in self._files

    def holds(self, path: str) -> bool:
        """Whether a file is on its way, or a folder that one is in."""
        return self.brings(path) or alike(path) in self._folders

    def fills(self, folder: str) -> bool:
        """Whether a file is on its way to the top of a folder, which is where an app looks in one you pick."""
        return any(path.rpartition("/")[0] == alike(folder) for path in self._files)

    def added(self, folder: str, held: dict[str, int]) -> dict[str, int]:
        """The files in a folder, `held` by their path under it with their sizes, as they will be. One on its way takes the place
        of one there, whose name it keeps, in whatever case."""
        if alike(folder) not in self._folders:
            return held
        above, got = alike(folder), dict(held)
        names = {name.casefold(): name for name in held}
        for path, (parts, size) in self._files.items():
            if path.startswith(f"{above}/"):
                name = "/".join(parts[above.count("/") + 1 :])
                got[names.get(name.casefold(), name)] = size
        return got
