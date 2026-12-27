"""Your system files where your library has others than the device does (docs/topics/library.md#the-system-files), for the settings step:
in `plan`, those the library's first step is about to bring count as there; those that stay as they are, or that didn't come, don't."""

from __future__ import annotations

from collections.abc import Mapping

from reap.config.paths import alike, plain


class Arriving:
    """`files`: those on their way, each by its path on the device with its size; none in `apply`, since by then they have come or they
    haven't. `late`: those your library has that aren't on their way, or didn't come. One of these can be there at another size, cut short
    by a copy that stopped: no app is to get it. Neither holds a file that is there at your library's size. A path is compared by any of
    its names."""

    def __init__(self, files: Mapping[str, int] | None = None, late: Mapping[str, int] | None = None):
        self._files = {alike(path): (plain(path).split("/"), size) for path, size in (files or {}).items()}
        self._late = {alike(path) for path in late or ()}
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

    def lacks(self, folder: str) -> bool:
        """Whether a file that belongs at the top of a folder didn't come."""
        return any(path.rpartition("/")[0] == alike(folder) for path in self._late)

    def added(self, folder: str, held: dict[str, int]) -> dict[str, int]:
        """The files in a folder, `held` by their path under it with their sizes, as they will be. One on its way takes the place
        of one there, whose name it keeps, in whatever case; one that is late isn't there."""
        above = alike(folder)
        got = {name: size for name, size in held.items() if alike(f"{above}/{name}") not in self._late} if self._late else dict(held)
        names = {name.casefold(): name for name in held}
        for path, (parts, size) in self._files.items():
            if path.startswith(f"{above}/"):
                name = "/".join(parts[above.count("/") + 1 :])
                got[names.get(name.casefold(), name)] = size
        return got
