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


def test_a_tree_knows_its_release_when_told():
    assert DictTree(FILES, "3.0.5").release == "3.0.5" and DictTree(FILES).release is None
    assert GitTree(CountingCache(), URL, "abc", "v1").release == "v1" and GitTree(CountingCache(), URL, "abc").release is None
    DictTree(FILES).fetch(["app/src/main/A.kt"])  # a tree whose files are here has nothing to fetch


URL = "https://example.invalid/app.git"


class CountingCache:
    def __init__(self):
        self.fetched = []
        self.reads = []

    def fetch_files(self, url, commit, paths):
        self.fetched.append((url, commit, list(paths)))

    def paths(self, url, commit, prefix=""):
        return [path for path in sorted(FILES) if path.startswith(prefix)]

    def read(self, url, commit, path):
        self.reads.append(path)
        return FILES.get(path)


def test_a_git_tree_fetches_the_files_it_is_told_and_listing_fetches_none():
    cache = CountingCache()
    tree = GitTree(cache, URL, "abc")
    assert tree.paths("common/") == ["common/src/main/C.kt"] and tree.paths() == sorted(FILES) and cache.fetched == []
    tree.fetch(["app/src/main/A.kt", "common/src/main/C.kt"])
    assert cache.fetched == [(URL, "abc", ["app/src/main/A.kt", "common/src/main/C.kt"])]
    assert tree.reads == set()


def test_a_git_tree_reads_each_file_once_and_names_a_missing_one():
    cache = CountingCache()
    tree = GitTree(cache, URL, "abc")
    assert tree.read("app/src/main/B.java") == tree.read("app/src/main/B.java")
    assert cache.reads == ["app/src/main/B.java"]
    with pytest.raises(ScanError, match=r"nope\.kt isn't in https://example\.invalid/app\.git at abc"):
        tree.read("nope.kt")
