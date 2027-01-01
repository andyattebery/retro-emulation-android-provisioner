"""What a scanner reads from: a file by path, the paths under a prefix, and the record of what it read
(docs/topics/scanning.md#the-app-scan). A scanner that reads many files names them to `fetch` first, because the
blob-less cache otherwise downloads one per read."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from reap.errors import ScanError


class Tree:
    """A Tree is callable so the readers, which take a `read` function, accept it. `release` is the name of the release
    it holds, for an app whose source doesn't name its version; None where the source has no release (a core's)."""

    def __init__(self, release: str | None = None) -> None:
        self.release = release
        self.reads: set[str] = set()

    def read(self, path: str) -> str:
        raise NotImplementedError

    def paths(self, prefix: str = "") -> list[str]:
        raise NotImplementedError

    def fetch(self, paths: Iterable[str]) -> None:
        """Fetch these files in one go, before they're read. Nothing to do where they're already here."""

    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...], prefix: str = "") -> list[tuple[str, str]]:
        """(path, line) for each line that holds one of `texts`, in the files under `prefix` whose name ends in one of
        `endings`, in any case. Every such file is fetched, in one go."""
        raise NotImplementedError

    def __call__(self, path: str) -> str:
        return self.read(path)


class DictTree(Tree):
    """A made-up tree for tests: a mapping of path to text."""

    def __init__(self, files: Mapping[str, str], release: str | None = None) -> None:
        super().__init__(release)
        self._files = dict(files)

    def read(self, path: str) -> str:
        if path not in self._files:
            raise ScanError(f"{path} isn't in the source")
        self.reads.add(path)
        return self._files[path]

    def paths(self, prefix: str = "") -> list[str]:
        return sorted(path for path in self._files if path.startswith(prefix))

    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...], prefix: str = "") -> list[tuple[str, str]]:
        texts = tuple(texts)
        return [
            (path, line)
            for path, held in sorted(self._files.items()) if path.startswith(prefix) and path.lower().endswith(endings)
            for line in held.split("\n") if any(text in line for text in texts)
        ]


class GitTree(Tree):
    """A commit of a source repository in the git cache. Each file is read once. Listing the paths fetches no file."""

    def __init__(self, cache: Any, url: str, commit: str, release: str | None = None) -> None:
        super().__init__(release)
        self._cache, self._url, self._commit = cache, url, commit
        self._texts: dict[str, str] = {}

    def read(self, path: str) -> str:
        if path not in self._texts:
            text = self._cache.read(self._url, self._commit, path)
            if text is None:
                raise ScanError(f"{path} isn't in {self._url} at {self._commit[:7]}")
            self._texts[path] = text
        self.reads.add(path)
        return self._texts[path]

    def paths(self, prefix: str = "") -> list[str]:
        return self._cache.paths(self._url, self._commit, prefix)

    def fetch(self, paths: Iterable[str]) -> None:
        self._cache.fetch_files(self._url, self._commit, paths)

    def lines_holding(self, texts: Iterable[str], endings: tuple[str, ...], prefix: str = "") -> list[tuple[str, str]]:
        paths = [path for path in self.paths(prefix) if path.lower().endswith(endings)]
        self.fetch(paths)
        return self._cache.lines_holding(self._url, self._commit, texts, paths)
