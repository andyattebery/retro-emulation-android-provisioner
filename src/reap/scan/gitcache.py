"""Bare, blob-less git caches of app and core sources under var/sources (docs/topics/scanning.md#the-app-scan).

A commit is fetched shallow and without file contents. Git keeps the source as a promisor remote, so the
first read of a file downloads that one file and nothing else; a scanner that reads many names them first, and they
are fetched in one go.
"""

from __future__ import annotations

import datetime
import re
import subprocess
from pathlib import Path
from typing import Callable, Iterable
from urllib.parse import urlparse

from reap.errors import ScanError

Runner = Callable[..., subprocess.CompletedProcess]


class GitCache:
    def __init__(self, root: Path, run: Runner = subprocess.run):
        self.root = Path(root)
        self._run = run

    def _git(self, *args: str, cwd: Path | None = None, stdin: str | None = None, nothing_found: int = 0) -> str:
        """git's output. An exit code other than 0 is a ScanError, but for `nothing_found` with no error printed, as
        `git grep` ends when no file matches."""
        try:
            proc = self._run(
                ["git", *args], cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
            )
        except FileNotFoundError as exc:
            raise ScanError("git isn't installed, and reap-scan needs it") from exc
        if proc.returncode != 0 and (proc.returncode != nothing_found or proc.stderr.strip()):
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

    def committed(self, url: str, commit: str) -> datetime.datetime:
        """When `commit`, already fetched, was made: its committer's date, which a push can follow by days."""
        listed = self._git("--no-lazy-fetch", "rev-list", "--no-walk", "--timestamp", commit, cwd=self.repo_dir(url))  # "<seconds> <commit>", whatever git's config
        return datetime.datetime.fromtimestamp(int(listed.split()[0]), datetime.timezone.utc)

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

    def fetch_files(self, url: str, commit: str, paths: Iterable[str]) -> None:
        """The files at `paths` in `commit`, fetched in one go for a scanner that reads many of them, and no other
        file of the commit. A path the commit lacks is ignored (reading it says so), and nothing is fetched when no
        file is missing. The files are asked for by their object ids, on git's standard input, since hundreds of ids
        are too long for a command line. A file still missing afterwards is a ScanError, not a silent fall back to
        one download per read."""
        repo = self.repo_dir(url)
        if not (repo / "HEAD").exists():
            raise ScanError(f"{url} hasn't been fetched, so there's nothing to list")
        wanted = set(paths)
        ids = set()
        for entry in self._git("ls-tree", "-r", "-z", commit, cwd=repo).split("\0"):
            meta, _, name = entry.partition("\t")
            if name in wanted and meta.split()[1] == "blob":
                ids.add(meta.split()[2])
        missing = ids & self._missing(repo, commit)
        if not missing:
            return
        # The way git itself asks a promisor remote for missing files: without noop it refuses ids it doesn't have.
        self._git(
            "-c", "fetch.negotiationAlgorithm=noop", "fetch", "--quiet", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin", url,
            cwd=repo, stdin="".join(f"{blob}\n" for blob in sorted(missing)),
        )
        if missing & self._missing(repo, commit):
            raise ScanError(f"{url}: the files of {commit[:7]} didn't arrive")

    def lines_holding(self, url: str, commit: str, texts: Iterable[str], endings: Iterable[str], prefix: str = "") -> list[tuple[str, str]]:
        """(path, line) for each line that holds one of `texts`, in the files of `commit` under `prefix` whose name ends
        in one of `endings`, in any case: all of them already fetched. One git call reads them all, where reading each
        would take two calls a file. It is told the prefix and the endings, since hundreds of paths are too long for a
        command line, and opens no other file. One of them that isn't in the cache is a ScanError, not a download."""
        wanted = [f"{_as_text(prefix)}*{_in_any_case(ending)}" for ending in endings]
        if not wanted:
            return []  # without a path, git would search every file
        patterns = [part for text in texts for part in ("-e", text)]
        found = self._git(
            "--no-lazy-fetch", "grep", "--no-color", "--full-name", "--text", "--fixed-strings", "-z", *patterns, commit, "--", *wanted,
            cwd=self.repo_dir(url), nothing_found=1,
        )
        lines = []
        for entry in found.split("\n")[:-1]:
            path, named, line = entry.partition("\0")
            if named and path.startswith(f"{commit}:"):  # the rest of a line with a carriage return in it names no path
                lines.append((path.removeprefix(f"{commit}:"), line))
        return lines

    def _missing(self, repo: Path, commit: str) -> set[str]:
        """The ids of the objects of `commit` that aren't in the cache, as a blob-less fetch leaves its files."""
        listed = self._git("rev-list", "--objects", "--missing=print", commit, cwd=repo)
        return {line[1:] for line in listed.splitlines() if line.startswith("?")}


def _as_text(text: str) -> str:
    """`text` in a git pathspec, where it stands for itself and is no pattern."""
    return re.sub(r"([\\*?\[:])", r"\\\1", text)


def _in_any_case(ending: str) -> str:
    """`ending` in a git pathspec, in capitals or not."""
    return "".join(f"[{char.lower()}{char.upper()}]" if char.isalpha() else _as_text(char) for char in ending)
