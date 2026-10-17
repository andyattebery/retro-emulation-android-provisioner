"""What a scanner reads from: a file by path, the paths under a prefix, and the record of what it read
(docs/topics/scanning.md#the-app-scan). The git-backed tree fetches a commit's files in one go the first time a
scanner lists paths, because a sweep reads hundreds of files and the blob-less cache downloads one per read."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from reap.errors import ScanError


class Tree:
    """A Tree is callable so the readers, which take a `read` function, accept it."""

    def __init__(self) -> None:
        self.reads: set[str] = set()

    def read(self, path: str) -> str:
        raise NotImplementedError

    def paths(self, prefix: str = "") -> list[str]:
        raise NotImplementedError

    def __call__(self, path: str) -> str:
        return self.read(path)


class DictTree(Tree):
    """A made-up tree for tests: a mapping of path to text."""

    def __init__(self, files: Mapping[str, str]) -> None:
        super().__init__()
        self._files = dict(files)

    def read(self, path: str) -> str:
        if path not in self._files:
            raise ScanError(f"{path} isn't in the source")
        self.reads.add(path)
        return self._files[path]

    def paths(self, prefix: str = "") -> list[str]:
        return sorted(path for path in self._files if path.startswith(prefix))


class GitTree(Tree):
    """A commit of a source repository in the git cache. Each file is read once; the first `paths` fetches
    the commit's files in one go."""

    def __init__(self, cache: Any, url: str, ref: str, commit: str) -> None:
        super().__init__()
        self._cache, self._url, self._ref, self._commit = cache, url, ref, commit
        self._texts: dict[str, str] = {}
        self._fetched = False

    def read(self, path: str) -> str:
        if path not in self._texts:
            text = self._cache.read(self._url, self._commit, path)
            if text is None:
                raise ScanError(f"{path} isn't in {self._url} at {self._commit[:7]}")
            self._texts[path] = text
        self.reads.add(path)
        return self._texts[path]

    def paths(self, prefix: str = "") -> list[str]:
        if not self._fetched:
            self._cache.fetch_files(self._url, self._ref, self._commit)
            self._fetched = True
        return self._cache.paths(self._url, self._commit, prefix)
