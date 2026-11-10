"""Bare, blob-less git caches of app and core sources under var/sources (docs/topics/scanning.md#the-app-scan).

A commit is fetched shallow and without file contents. Git keeps the source as a promisor remote, so the
first read of a file downloads that one file and nothing else; a scanner that sweeps fetches the commit's files
in one go instead.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable
from urllib.parse import urlparse

from reap.errors import ScanError

Runner = Callable[..., subprocess.CompletedProcess]


class GitCache:
    def __init__(self, root: Path, run: Runner = subprocess.run):
        self.root = Path(root)
        self._run = run

    def _git(self, *args: str, cwd: Path | None = None) -> str:
        try:
            proc = self._run(
                ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
            )
        except FileNotFoundError as exc:
            raise ScanError("git isn't installed, and reap-scan needs it") from exc
        if proc.returncode != 0:
            raise ScanError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.returncode}")
        return proc.stdout

    def repo_dir(self, url: str) -> Path:
        parsed = urlparse(url)
        path = parsed.path.strip("/")
        if path.endswith(".git"):
            path = path[: -len(".git")]
        return self.root / (parsed.hostname or "local") / path

    def tags(self, url: str) -> dict[str, str]:
        """Every tag on the remote, name -> commit. An annotated tag is peeled to its commit."""
        tags: dict[str, str] = {}
        for line in self._git("ls-remote", "--tags", url).splitlines():
            sha, _, ref = line.partition("\t")
            name = ref.removeprefix("refs/tags/")
            if name.endswith("^{}"):
                tags[name[: -len("^{}")]] = sha
            else:
                tags.setdefault(name, sha)
        return tags

    def branch(self, url: str, name: str) -> str:
        """The commit the remote's branch `name` points at: a core's newest source is its branch's head."""
        ref = f"refs/heads/{name}"
        for line in self._git("ls-remote", "--heads", url, ref).splitlines():
            sha, _, listed = line.partition("\t")
            if listed == ref:  # ls-remote matches a pattern against any ref's tail; only the branch itself counts
                return sha
        raise ScanError(f"{url}: no branch {name}")

    def fetch(self, url: str, ref: str, commit: str) -> str:
        """`commit`, which `ref` named when `tags` or `branch` listed it, fetched shallow and without file contents.

        A commit already in the cache isn't fetched again. A ref that names another commit by the time it's
        fetched has moved since it was listed, and is a ScanError.
        """
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            repo.mkdir(parents=True, exist_ok=True)
            self._git("init", "--quiet", "--bare", str(repo))
        try:
            # Without --no-lazy-fetch, git fetches a missing commit from the promisor remote, with its history.
            self._git("--no-lazy-fetch", "cat-file", "-e", f"{commit}^{{commit}}", cwd=repo)
            return commit
        except ScanError:
            pass
        self._git("fetch", "--quiet", "--depth", "1", "--filter=blob:none", "--no-tags", url, f"+{ref}:{ref}", cwd=repo)
        fetched = self._git("rev-parse", "--verify", f"{ref}^{{commit}}", cwd=repo).strip()
        if fetched != commit:
            raise ScanError(
                f"{url}: {ref} moved between listing and fetching: it named {commit[:12]}, now {fetched[:12]}"
            )
        return commit

    def read(self, url: str, commit: str, path: str) -> str | None:
        """One file's text at `commit`, downloaded on its first read. None if the commit has no such file."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to read")
        for entry in self._git("ls-tree", "-z", commit, "--", path, cwd=repo).split("\0"):
            meta, _, name = entry.partition("\t")
            if name == path and meta.split()[1] == "blob":
                return self._git("show", f"{commit}:{path}", cwd=repo)
        return None

    def paths(self, url: str, commit: str, prefix: str = "") -> list[str]:
        """Every file path that starts with `prefix` at `commit`, sorted. The trees are in the cache without the
        files. `prefix` is text, not a git pathspec, as in every Tree: `dir` takes in `dir2/` too, and a folder
        is named with its `/`."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
        listed = self._git("ls-tree", "-r", "-z", "--name-only", commit, cwd=repo)
        return sorted(name for name in listed.split("\0") if name and name.startswith(prefix))

    def fetch_files(self, url: str, ref: str, commit: str) -> None:
        """The files of `commit`, fetched in one go for a scanner that reads hundreds of them. Nothing is
        fetched when no file is missing. Git 2.36 or later (`--refetch`). `--no-filter` because the first,
        blob-less fetch stored `blob:none` as the remote's filter, and `--refetch` would inherit it and fetch
        no files. A file still missing afterwards (a fetch that brought none, or `ref` moved to another commit)
        is a ScanError, not a silent fall back to one download per read."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
        if not self._missing(repo, commit):
            return
        self._git("fetch", "--quiet", "--refetch", "--no-filter", "--depth", "1", "--no-tags", url, f"+{ref}:{ref}", cwd=repo)
        if self._missing(repo, commit):
            raise ScanError(f"{url}: the files of {commit[:7]} didn't arrive")

    def _missing(self, repo: Path, commit: str) -> bool:
        """Whether any object of `commit` is missing from the cache, as a blob-less fetch leaves its files."""
        listed = self._git("rev-list", "--objects", "--missing=print", commit, cwd=repo)
        return any(line.startswith("?") for line in listed.splitlines())
