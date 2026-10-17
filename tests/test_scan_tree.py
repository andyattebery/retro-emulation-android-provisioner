import pytest

from reap.errors import ScanError
from reap.scan.tree import DictTree, GitTree

FILES = {"app/src/main/A.kt": "class A", "app/src/main/B.java": "class B {}", "common/src/main/C.kt": "object C"}


def test_a_dict_tree_reads_lists_and_remembers():
    tree = DictTree(FILES)
    assert tree.read("app/src/main/A.kt") == "class A"
    assert tree("common/src/main/C.kt") == "object C"
    assert tree.paths() == ["app/src/main/A.kt", "app/src/main/B.java", "common/src/main/C.kt"]
    assert tree.paths("app/src/") == ["app/src/main/A.kt", "app/src/main/B.java"]
    assert tree.reads == {"app/src/main/A.kt", "common/src/main/C.kt"}
    with pytest.raises(ScanError, match="app/src/main/D.kt isn't in the source"):
        tree.read("app/src/main/D.kt")


class CountingCache:
    def __init__(self):
        self.fetches = 0
        self.reads = []

    def fetch_files(self, url, ref, commit):
        self.fetches += 1

    def paths(self, url, commit, prefix=""):
        return [path for path in sorted(FILES) if path.startswith(prefix)]

    def read(self, url, commit, path):
        self.reads.append(path)
        return FILES.get(path)


def test_a_git_tree_fetches_the_files_on_its_first_listing_only():
    cache = CountingCache()
    tree = GitTree(cache, "https://example.invalid/app.git", "refs/tags/v1", "abc")
    assert tree.read("app/src/main/A.kt") == "class A" and cache.fetches == 0
    assert tree.paths("common/") == ["common/src/main/C.kt"] and cache.fetches == 1
    assert tree.paths() == sorted(FILES) and cache.fetches == 1


def test_a_git_tree_reads_each_file_once_and_names_a_missing_one():
    cache = CountingCache()
    tree = GitTree(cache, "https://example.invalid/app.git", "refs/tags/v1", "abc")
    assert tree.read("app/src/main/B.java") == tree.read("app/src/main/B.java")
    assert cache.reads == ["app/src/main/B.java"]
    with pytest.raises(ScanError, match=r"nope\.kt isn't in https://example\.invalid/app\.git at abc"):
        tree.read("nope.kt")
