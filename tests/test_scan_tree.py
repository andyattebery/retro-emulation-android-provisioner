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


URL = "https://example.invalid/app.git"


class CountingCache:
    def __init__(self):
        self.fetched = []
        self.reads = []

    def fetch_files(self, url, commit, paths):
        self.fetched.append((url, commit, list(paths)))

    def lines_holding(self, url, commit, texts, endings, prefix=""):
        return [(path, FILES[path]) for path in self.paths(url, commit, prefix) if path.endswith(endings) and any(text in FILES[path] for text in texts)]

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


def test_the_lines_that_hold_a_text_are_found_in_the_files_of_a_kind_each_fetched_first():
    files = {**FILES, "D.KT": "val d\nclass D\nenum E"}
    assert DictTree(files).lines_holding(("class", "enum"), (".kt",)) == [("D.KT", "class D"), ("D.KT", "enum E"), ("app/src/main/A.kt", "class A")]
    assert DictTree(files).lines_holding(("class",), (".kt",), "app/") == [("app/src/main/A.kt", "class A")]
    under = CountingCache()
    GitTree(under, URL, "abc").lines_holding(["class"], (".kt",), "common/")
    assert under.fetched == [(URL, "abc", ["common/src/main/C.kt"])]  # and nothing outside the folder
    cache = CountingCache()
    assert GitTree(cache, URL, "abc").lines_holding(["class"], (".kt",)) == [("app/src/main/A.kt", "class A")]
    assert cache.fetched == [(URL, "abc", ["app/src/main/A.kt", "common/src/main/C.kt"])] and cache.reads == []
