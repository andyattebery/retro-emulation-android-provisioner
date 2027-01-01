import datetime
import re
import shutil
import subprocess

import pytest

from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import highest_tag, tag_release
from reap.scan.tree import GitTree

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git isn't installed")


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def upstream(tmp_path):
    """A made-up source repository: an annotated v1.9.0, then a lightweight v1.10.0 and a nightly tag."""
    repo = tmp_path / "upstream"
    repo.mkdir()
    _git(repo, "init", "--quiet", "-b", "main")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "test")
    _git(repo, "config", "uploadpack.allowFilter", "true")
    _git(repo, "config", "uploadpack.allowAnySHA1InWant", "true")
    (repo / "a.txt").write_text("one\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "--quiet", "-m", "one")
    _git(repo, "tag", "-a", "v1.9.0", "-m", "v1.9.0")
    (repo / "a.txt").write_text("two\n")
    (repo / "dir").mkdir()
    (repo / "dir" / "b.txt").write_text("bee\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "--quiet", "-m", "two")
    _git(repo, "tag", "v1.10.0")
    _git(repo, "tag", "nightly")
    return repo


def test_fetch_and_read(tmp_path, upstream):
    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache")
    listed = _git(upstream, "rev-parse", "v1.10.0")
    assert cache.fetch(url, "refs/tags/v1.10.0", listed) == listed
    assert cache.read(url, listed, "dir/b.txt") == "bee\n"
    assert cache.read(url, listed, "missing.txt") is None
    assert (cache.repo_dir(url) / "HEAD").exists()
    assert cache.repo_dir(url).is_relative_to(tmp_path / "cache" / "local")
    # nightly names the same commit, and isn't fetched with it
    assert _git(cache.repo_dir(url), "for-each-ref", "--format=%(refname)") == "refs/tags/v1.10.0"


def test_reading_a_source_that_was_never_fetched_is_a_scan_error(tmp_path, upstream):
    with pytest.raises(ScanError, match="hasn't been fetched"):
        GitCache(tmp_path / "cache").read(upstream.as_uri(), _git(upstream, "rev-parse", "v1.10.0"), "a.txt")
    with pytest.raises(ScanError, match="hasn't been fetched"):
        GitCache(tmp_path / "cache").fetch_files(upstream.as_uri(), _git(upstream, "rev-parse", "v1.10.0"), ["a.txt"])


def test_a_commit_in_the_cache_is_not_fetched_again_and_a_moved_tag_is(tmp_path, upstream):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return subprocess.run(args, **kwargs)

    def fetches():
        return sum(1 for args in calls if args[1] == "fetch")

    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache", run=run)
    old = cache.tags(url)["v1.9.0"]
    assert cache.fetch(url, "refs/tags/v1.9.0", old) == old
    assert cache.fetch(url, "refs/tags/v1.9.0", old) == old
    assert fetches() == 1

    _git(upstream, "tag", "-f", "-a", "-m", "moved", "v1.9.0", "main")
    new = cache.tags(url)["v1.9.0"]
    assert new == _git(upstream, "rev-parse", "main")
    assert cache.fetch(url, "refs/tags/v1.9.0", new) == new
    assert fetches() == 2
    assert cache.read(url, new, "dir/b.txt") == "bee\n"

    assert cache.fetch(url, "refs/tags/v1.9.0", old) == old
    assert fetches() == 2


def test_a_tag_that_moves_between_listing_and_fetching_is_a_scan_error(tmp_path, upstream):
    def run(args, **kwargs):
        if args[1] == "fetch":
            _git(upstream, "tag", "-f", "v1.10.0", "v1.9.0^{commit}")
        return subprocess.run(args, **kwargs)

    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache", run=run)
    listed = cache.tags(url)["v1.10.0"]
    moved_to = _git(upstream, "rev-parse", "v1.9.0^{commit}")
    with pytest.raises(ScanError, match=f"refs/tags/v1.10.0 moved .*{listed[:12]}.*{moved_to[:12]}"):
        cache.fetch(url, "refs/tags/v1.10.0", listed)


def test_a_tag_that_isnt_there_is_a_scan_error(tmp_path, upstream):
    with pytest.raises(ScanError, match="git fetch"):
        GitCache(tmp_path / "cache").fetch(upstream.as_uri(), "refs/tags/v9.9.9", "0" * 40)
    with pytest.raises(ScanError, match="no tag v9.9.9"):
        tag_release(GitCache(tmp_path / "cache"), upstream.as_uri(), "v9.9.9")
    with pytest.raises(ScanError, match="no tag matches"):
        highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"release-(\d+)")


def test_missing_git_is_a_scan_error(tmp_path):
    def run(args, **kwargs):
        raise FileNotFoundError("git")

    with pytest.raises(ScanError, match="git isn't installed"):
        GitCache(tmp_path / "cache", run=run).tags("https://example.invalid/app.git")


def test_paths_lists_the_files_under_a_prefix_at_a_commit(tmp_path, upstream):
    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache")
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    assert cache.paths(url, commit) == ["a.txt", "dir/b.txt"]
    assert cache.paths(url, commit, "dir/") == ["dir/b.txt"]
    assert cache.paths(url, commit, "nothing/") == []
    assert cache.paths(url, commit, "di") == ["dir/b.txt"]


def test_fetch_files_brings_only_the_files_named_and_once(tmp_path, upstream):
    url = upstream.as_uri()
    fetches = []

    def run(args, **kwargs):
        if "fetch" in args:
            fetches.append((args, kwargs.get("input")))
        return subprocess.run(args, **kwargs)

    cache = GitCache(tmp_path / "cache", run=run)
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    repo = cache.repo_dir(url)
    a, b = (_git(upstream, "rev-parse", f"v1.10.0:{path}") for path in ("a.txt", "dir/b.txt"))

    def missing():
        listed = _git(repo, "rev-list", "--objects", "--missing=print", commit)
        return {line[1:] for line in listed.splitlines() if line.startswith("?")}

    assert missing() == {a, b}
    cache.fetch_files(url, commit, ["dir/b.txt", "dir", "no/such.txt"])  # a folder and an unknown path are ignored
    assert missing() == {a} and len(fetches) == 2 and fetches[1][1] == f"{b}\n"
    cache.fetch_files(url, commit, ["dir/b.txt"])
    cache.fetch_files(url, commit, [])
    assert len(fetches) == 2  # nothing missing: no fetch
    cache.fetch_files(url, commit, ["a.txt", "dir/b.txt"])
    assert missing() == set() and fetches[2][1] == f"{a}\n"
    assert cache.read(url, commit, "a.txt") == "two\n"


def test_fetch_files_passes_over_a_submodule(tmp_path, upstream):
    submodule = "1234567890" * 4  # a commit of another repository, which this one can't send
    _git(upstream, "update-index", "--add", "--cacheinfo", f"160000,{submodule},vendored")
    _git(upstream, "commit", "--quiet", "-m", "a submodule")
    _git(upstream, "tag", "v1.11.0")
    url, commit = upstream.as_uri(), _git(upstream, "rev-parse", "v1.11.0")
    asked = []

    def run(args, **kwargs):
        asked.append(kwargs.get("input") or "")
        return subprocess.run(args, **kwargs)

    cache = GitCache(tmp_path / "cache", run=run)
    cache.fetch(url, "refs/tags/v1.11.0", commit)
    cache.fetch_files(url, commit, cache.paths(url, commit))  # paths lists it, as melonDS's submodules are
    assert any(asked) and submodule not in "".join(asked)
    assert cache.paths(url, commit) == ["a.txt", "dir/b.txt", "vendored"]
    assert cache.read(url, commit, "vendored") is None and cache.read(url, commit, "a.txt") == "two\n"


def test_fetch_files_that_bring_nothing_is_a_scan_error(tmp_path, upstream):
    def run(args, **kwargs):
        if "--stdin" in args:
            return subprocess.CompletedProcess(args, 0, "", "")
        return subprocess.run(args, **kwargs)

    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache", run=run)
    commit = _git(upstream, "rev-parse", "v1.10.0")
    cache.fetch(url, "refs/tags/v1.10.0", commit)
    with pytest.raises(ScanError, match=re.escape(f"{url}: the files of {commit[:7]} didn't arrive")):
        cache.fetch_files(url, commit, ["a.txt"])


def test_branch_gives_the_heads_commit_and_refuses_an_unknown_branch(tmp_path, upstream):
    url = upstream.as_uri()
    cache = GitCache(tmp_path / "cache")
    head = cache.branch(url, "main")
    assert head == _git(upstream, "rev-parse", "main")
    assert cache.fetch(url, "refs/heads/main", head) == head
    assert cache.read(url, head, "dir/b.txt") == "bee\n"
    with pytest.raises(ScanError, match=re.escape(f"{url}: no branch develop")):
        cache.branch(url, "develop")


def test_committed_gives_when_a_commit_was_made_not_written(tmp_path, upstream):
    _git(upstream, "commit", "--quiet", "--allow-empty", "--date=2001-02-03T04:05:06Z", "-m", "three")
    url = upstream.as_uri()
    cache = GitCache(tmp_path / "sources")
    head = cache.branch(url, "main")
    cache.fetch(url, "refs/heads/main", head)
    assert cache.committed(url, head).timestamp() == int(_git(upstream, "show", "--no-patch", "--format=%ct", head))
    assert cache.committed(url, head).utcoffset() == datetime.timedelta(0)


def test_lines_holding_gives_the_lines_that_hold_a_text_and_downloads_nothing(tmp_path, upstream):
    (upstream / "c.TXT").write_bytes(b"one\r\nbee: \x00 and\rtwo\r\n")
    (upstream / "d.md").write_text("bee\n")
    _git(upstream, "add", ".")
    _git(upstream, "commit", "--quiet", "-m", "three")
    url, commit = upstream.as_uri(), _git(upstream, "rev-parse", "main")
    cache = GitCache(tmp_path / "cache")
    cache.fetch(url, "refs/heads/main", commit)
    with pytest.raises(ScanError, match="grep"):  # nothing is fetched yet, and it fetches nothing itself
        cache.lines_holding(url, commit, ["bee"], [".txt"])
    cache.fetch_files(url, commit, ["a.txt", "dir/b.txt", "c.TXT"])
    _git(cache.repo_dir(url), "config", "color.ui", "always")  # as a maintainer's own git may have it
    # not d.md, which holds one and wasn't asked for
    assert cache.lines_holding(url, commit, ["bee", "tw"], [".txt"]) == [("a.txt", "two"), ("c.TXT", "bee: \0 and"), ("dir/b.txt", "bee")]
    assert cache.lines_holding(url, commit, ["b.e"], [".txt"]) == []  # a text, not a pattern
    assert cache.lines_holding(url, commit, ["bee", "tw"], [".txt"], "dir/") == [("dir/b.txt", "bee")] and cache.lines_holding(url, commit, ["bee"], []) == []


def test_a_tree_searches_only_the_files_it_fetched_in_an_empty_cache(tmp_path, upstream):
    names = ("src/x.cpp", "src/y.CPP", "src/deep/z.h", "src/n.md", "src2/x.cpp", "external/x.cpp", "s[r]c/x.cpp", ".cpp")
    for number, name in enumerate(names):
        (upstream / name).parent.mkdir(parents=True, exist_ok=True)
        (upstream / name).write_text(f"call {number}\n")
    _git(upstream, "add", ".")
    _git(upstream, "commit", "--quiet", "-m", "three")
    url, commit = upstream.as_uri(), _git(upstream, "rev-parse", "main")

    def found(endings, prefix=""):
        cache = GitCache(tmp_path / f"cache of {prefix} {' '.join(endings)}".replace("/", ""))
        cache.fetch(url, "refs/heads/main", commit)
        return [path for path, _line in GitTree(cache, url, commit).lines_holding(["call"], endings, prefix)]

    assert found((".cpp", ".h"), "src/") == ["src/deep/z.h", "src/x.cpp", "src/y.CPP"]  # not external/x.cpp, which isn't in the cache
    assert found((".cpp",), "src") == ["src/x.cpp", "src/y.CPP", "src2/x.cpp"]  # a text, not a folder
    assert found((".cpp",), "s[r]c/") == ["s[r]c/x.cpp"]  # nor a pattern
    assert found((".cpp",)) == [".cpp", "external/x.cpp", "s[r]c/x.cpp", "src/x.cpp", "src/y.CPP", "src2/x.cpp"]  # not src/n.md
    assert found((".cpp",), "nothing/") == found(()) == []
