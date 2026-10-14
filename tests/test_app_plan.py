import json
import re
from pathlib import Path

import pytest

from reap.apk.inspect import ApkInfo
from reap.device.facts import DeviceFacts
from reap.errors import ApkError, CacheError, DeviceError
from reap.install.plan import SIGNER_MISMATCH, InstalledSigners, decide
from reap.install.wanted import Want
from reap.pack.model import PackEntry
from tests.apkbuild import make_apk
from tests.fakes import FakeDevice

FACTS = DeviceFacts("T1", "S1", "AYN", "TestThor", "thor", "SM8550", ("arm64-v8a",), 34, 3)


def want(hold=False, expected="org.example", allow_change=False):
    entry = PackEntry("org.example", "Example", "https://github.com/o/r", "GitHub", 0, {}, allow_change, {})
    return Want("example", "pack", entry, expected, hold, None)


def apk(code=10, package="org.example", min_sdk=21, abis=("arm64-v8a",), signers=("k1",)):
    return ApkInfo(package, code, "1.0", min_sdk, abis, signers, "sha")


def plan(installed=None, updates_on=True, signers=("k1",), **kw):
    return decide(kw.pop("w", want()), kw.pop("a", apk()), Path("x.apk"), "https://dl/x.apk",
                  installed or {}, FACTS, updates_on, lambda package, code: signers)


def test_not_installed_is_install():
    assert plan().outcome == "install"


def test_higher_version_code_is_upgrade():
    assert plan(installed={"org.example": 5}).outcome == "upgrade"


def test_same_is_unchanged_and_lower_is_never_a_downgrade():
    assert plan(installed={"org.example": 10}).outcome == "unchanged"
    assert plan(installed={"org.example": 11}).outcome == "newer installed"


def test_hold_and_updates_off_show_update_available():
    assert plan(installed={"org.example": 5}, w=want(hold=True)).outcome == "update available"
    assert plan(installed={"org.example": 5}, updates_on=False).outcome == "update available"


def test_signer_mismatch_blocks_with_the_explanation():
    result = plan(installed={"org.example": 5}, signers=("someone-else",))
    assert result.outcome == "blocked"
    assert result.reason == SIGNER_MISMATCH
    assert "uninstalling first would delete" in SIGNER_MISMATCH


def test_unknown_installed_signers_do_not_block():
    assert plan(installed={"org.example": 5}, signers=()).outcome == "upgrade"


def test_identity_min_sdk_and_abi_block():
    assert "is com.other" in plan(a=apk(package="com.other")).reason
    assert plan(a=apk(min_sdk=35)).outcome == "blocked"
    assert plan(a=apk(abis=("x86_64",))).outcome == "blocked"


def test_allow_id_change_accepts_with_a_warning():
    result = plan(a=apk(package="com.new"), w=want(allow_change=True))
    assert result.outcome == "install"
    assert "com.new" in result.warning


def test_installed_signers_pull_base_apk_once_per_version(tmp_path):
    dev = FakeDevice(packages={"org.example": 5})
    dev.on("pm path org.example", lambda c: "package:/data/app/~~x/org.example-1/base.apk\npackage:/data/app/~~x/org.example-1/split_a.apk\n")
    dev.remote_files["/data/app/~~x/org.example-1/base.apk"] = make_apk("org.example", 5, certs=(b"cert-A",))
    lookup = InstalledSigners(dev, tmp_path)
    first = lookup("org.example", 5)
    second = lookup("org.example", 5)
    assert first == second and len(first) == 1
    assert len(dev.pulled) == 1


BASE_APK = "/data/app/~~x/org.example-1/base.apk"


def installed_example():
    dev = FakeDevice(packages={"org.example": 5})
    dev.on("pm path org.example", lambda c: f"package:{BASE_APK}\n")
    return dev


@pytest.mark.parametrize("leave", [lambda local: None, lambda local: local.mkdir()], ids=["nothing", "a folder"])
def test_a_pull_that_leaves_no_readable_file_is_an_apk_error(tmp_path, leave):
    """adb said the pull worked, so the device is there: the problem is this app's, not the device's."""
    dev = installed_example()
    dev.pull = lambda remote, local: leave(Path(local))
    with pytest.raises(ApkError, match="left no readable file") as raised:
        InstalledSigners(dev, tmp_path)("org.example", 5)
    assert not isinstance(raised.value, DeviceError)
    assert not (tmp_path / "org.example-5.json").exists()


@pytest.mark.parametrize("record", ["[\"trunc", '{"a": 1}'], ids=["not-json", "not-a-list-of-digests"])
def test_a_corrupt_signer_record_counts_as_missing_and_is_written_again(tmp_path, record):
    dev = installed_example()
    dev.remote_files[BASE_APK] = make_apk("org.example", 5, certs=(b"cert-A",))
    (tmp_path / "org.example-5.json").write_text(record, encoding="utf-8")
    digests = InstalledSigners(dev, tmp_path)("org.example", 5)
    assert len(digests) == 1 and len(dev.pulled) == 1
    assert json.loads((tmp_path / "org.example-5.json").read_text(encoding="utf-8")) == list(digests)


def test_a_corrupt_pulled_copy_is_an_apk_error_and_is_not_kept(tmp_path):
    dev = installed_example()
    dev.remote_files[BASE_APK] = b"not an apk"
    with pytest.raises(ApkError):
        InstalledSigners(dev, tmp_path)("org.example", 5)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("broken", ["a-file-in-its-place", "a-folder-in-place-of-the-record"])
def test_a_broken_signer_cache_fails_the_app_not_the_run(tmp_path, broken):
    dev = installed_example()
    dev.remote_files[BASE_APK] = make_apk("org.example", 5, certs=(b"cert-A",))
    cache = tmp_path / "signers"
    if broken == "a-file-in-its-place":
        cache.write_text("not a folder")
    else:  # the pull works, and writing the record fails
        (cache / "org.example-5.json").mkdir(parents=True)
    with pytest.raises(CacheError, match=re.escape("org.example: the signer cache can't be read or written (")):
        InstalledSigners(dev, cache)("org.example", 5)
