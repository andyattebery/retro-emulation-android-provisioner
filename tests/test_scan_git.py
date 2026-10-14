import shutil
import subprocess

import pytest

from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import highest_tag, tag_release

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


def test_tags_peels_annotated_tags(tmp_path, upstream):
    tags = GitCache(tmp_path / "cache").tags(upstream.as_uri())
    assert tags["v1.9.0"] == _git(upstream, "rev-parse", "v1.9.0^{commit}")
    assert tags["v1.10.0"] == _git(upstream, "rev-parse", "v1.10.0")


def test_highest_tag_compares_numbers_not_text(tmp_path, upstream):
    release = highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"v(\d+)\.(\d+)\.(\d+)")
    assert (release.name, release.ref) == ("v1.10.0", "refs/tags/v1.10.0")
    assert release.commit == _git(upstream, "rev-parse", "v1.10.0")


def test_fetch_and_read(tmp_path, upstream):
    cache = GitCache(tmp_path / "cache")
    commit = cache.fetch(upstream.as_uri(), "refs/tags/v1.10.0")
    assert commit == _git(upstream, "rev-parse", "v1.10.0")
    assert cache.read(upstream.as_uri(), commit, "dir/b.txt") == "bee\n"
    assert cache.read(upstream.as_uri(), commit, "missing.txt") is None
    assert (cache.repo_dir(upstream.as_uri()) / "HEAD").exists()
    assert cache.repo_dir(upstream.as_uri()).is_relative_to(tmp_path / "cache" / "local")


def test_a_commit_in_the_cache_is_not_fetched_again(tmp_path, upstream):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return subprocess.run(args, **kwargs)

    cache = GitCache(tmp_path / "cache", run=run)
    cache.fetch(upstream.as_uri(), "refs/tags/v1.9.0")
    cache.fetch(upstream.as_uri(), "refs/tags/v1.9.0")
    assert sum(1 for args in calls if args[1] == "fetch") == 1


def test_a_tag_that_isnt_there_is_a_scan_error(tmp_path, upstream):
    with pytest.raises(ScanError, match="git fetch"):
        GitCache(tmp_path / "cache").fetch(upstream.as_uri(), "refs/tags/v9.9.9")
    with pytest.raises(ScanError, match="no tag v9.9.9"):
        tag_release(GitCache(tmp_path / "cache"), upstream.as_uri(), "v9.9.9")
    with pytest.raises(ScanError, match="no tag matches"):
        highest_tag(GitCache(tmp_path / "cache"), upstream.as_uri(), r"release-(\d+)")


def test_missing_git_is_a_scan_error(tmp_path):
    def run(args, **kwargs):
        raise FileNotFoundError("git")

    with pytest.raises(ScanError, match="git isn't installed"):
        GitCache(tmp_path / "cache", run=run).tags("https://example.invalid/app.git")
