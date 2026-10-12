from functools import cmp_to_key

from reap.pack.choose import Candidate, filter_apks, filter_by_arch, is_apk_type, pick
from reap.pack.compare import compare_alphanumeric


def c(*names):
    return [Candidate(n, f"https://dl.example/{n}") for n in names]


def test_digit_runs_compare_as_numbers():
    names = ["v1.10.apk", "v1.9.apk", "v1.2.apk"]
    assert sorted(names, key=cmp_to_key(compare_alphanumeric)) == ["v1.2.apk", "v1.9.apk", "v1.10.apk"]


def test_number_sorts_after_text_and_shorter_first():
    assert compare_alphanumeric("1", "a") == 1
    assert compare_alphanumeric("a", "1") == -1
    assert compare_alphanumeric("app", "app2") == -1
    assert compare_alphanumeric("same", "same") == 0


def test_apk_types_include_bundles():
    assert is_apk_type("x.APK") and is_apk_type("x.xapk") and is_apk_type("x.apkm") and is_apk_type("x.apks")
    assert not is_apk_type("x.apk.sha256")


def test_filter_apks_and_invert():
    cands = c("app-release.apk", "app-fdroid-release.apk")
    assert [x.name for x in filter_apks(cands, "fdroid", False)] == ["app-fdroid-release.apk"]
    assert [x.name for x in filter_apks(cands, "fdroid", True)] == ["app-release.apk"]
    assert filter_apks(cands, "", False) == cands


def test_arch_filter_takes_the_first_abi_that_narrows():
    cands = c("app-arm64-v8a-release.apk", "app-armeabi-v7a-release.apk", "app-release.apk", "app-x86_64-release.apk")
    assert [x.name for x in filter_by_arch(cands, ("arm64-v8a", "armeabi-v7a"))] == ["app-arm64-v8a-release.apk"]


def test_arch_filter_uses_aliases_and_ignores_case():
    assert [x.name for x in filter_by_arch(c("Emu-AARCH64.apk", "Emu-x86.apk"), ("arm64-v8a",))] == ["Emu-AARCH64.apk"]


def test_arch_filter_keeps_all_when_nothing_narrows():
    cands = c("a.apk", "b.apk")
    assert filter_by_arch(cands, ("arm64-v8a",)) == cands


def test_pick_clamps_the_index_like_obtainium():
    cands = c("a.apk", "b.apk")
    assert pick(cands, -1).name == "a.apk"
    assert pick(cands, 1).name == "b.apk"
    assert pick(cands, 4).name == "b.apk"
    assert pick([], 0) is None
