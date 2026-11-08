import pytest

from reap.device.facts import (
    DeviceFacts,
    PackageInfo,
    installed_packages,
    package_info,
    parse_dumpsys_package,
    parse_getprop,
    parse_package_list,
    read_facts,
    uri_grants,
    uri_to_path,
)
from reap.errors import DeviceError
from tests.fakes import FakeDevice, device_props


def test_parse_getprop():
    output = "[ro.serialno]: [ABC123]\n[ro.soc.model]: [SM8550]\n[empty.prop]: []\n"
    assert parse_getprop(output) == {"ro.serialno": "ABC123", "ro.soc.model": "SM8550", "empty.prop": ""}


def test_read_facts():
    assert read_facts(FakeDevice()) == DeviceFacts(
        connection_id="FAKE1",
        serial="THOR0001",
        manufacturer="AYN",
        model="TestThor",
        codename="thor",
        soc_model="SM8550",
        abis=("arm64-v8a",),
        sdk=34,
        gles_major=3,
    )


def test_read_facts_splits_the_abi_list():
    facts = read_facts(FakeDevice(props=device_props(**{"ro.product.cpu.abilist": "arm64-v8a,armeabi-v7a,armeabi"})))
    assert facts.abis == ("arm64-v8a", "armeabi-v7a", "armeabi")


def test_read_facts_needs_a_serial():
    with pytest.raises(DeviceError, match="ro.serialno"):
        read_facts(FakeDevice(props=device_props(**{"ro.serialno": ""})))


def test_missing_sdk_and_gles_read_as_zero():
    props = device_props()
    del props["ro.opengles.version"]
    del props["ro.build.version.sdk"]
    facts = read_facts(FakeDevice(props=props))
    assert (facts.sdk, facts.gles_major) == (0, 0)


def test_parse_package_list():
    output = "package:com.retroarch.aarch64 versionCode:1597175272\npackage:org.ppsspp.ppsspp versionCode:119030000\n"
    assert parse_package_list(output) == {"com.retroarch.aarch64": 1597175272, "org.ppsspp.ppsspp": 119030000}


def test_installed_packages_reads_the_device():
    dev = FakeDevice(packages={"org.ppsspp.ppsspp": 7})
    assert installed_packages(dev) == {"org.ppsspp.ppsspp": 7}


def test_parse_dumpsys_package():
    output = (
        "Packages:\n"
        "  Package [com.retroarch.aarch64] (1a2b3c):\n"
        "    versionCode=1597175272 minSdk=21 targetSdk=34\n"
        "    versionName=1.22.2\n"
        "    primaryCpuAbi=arm64-v8a\n"
        "    firstInstallTime=2026-10-12 11:00:01\n"
    )
    assert parse_dumpsys_package(output) == PackageInfo(
        version_name="1.22.2", first_install_time="2026-10-12 11:00:01", primary_cpu_abi="arm64-v8a", target_sdk=34,
        uid=None, requested=frozenset(), granted=frozenset(),
    )


DUMPSYS = """Packages:
  Package [com.retroarch.aarch64] (abc):
    userId=10234
    versionCode=1759000000 minSdk=21 targetSdk=28
    versionName=1.22.2_GIT
    firstInstallTime=2026-10-12 11:00:00
    requested permissions:
      android.permission.READ_EXTERNAL_STORAGE
      android.permission.WRITE_EXTERNAL_STORAGE
    install permissions:
      android.permission.INTERNET: granted=true
    User 0: ...
      runtime permissions:
        android.permission.READ_EXTERNAL_STORAGE: granted=true, flags=[ USER_SET]
        android.permission.WRITE_EXTERNAL_STORAGE: granted=false, flags=[ USER_SET]
"""


def test_dumpsys_package_gives_target_sdk_uid_requested_and_granted():
    info = parse_dumpsys_package(DUMPSYS)
    assert (info.target_sdk, info.uid) == (28, 10234)
    assert info.requested == {"android.permission.READ_EXTERNAL_STORAGE", "android.permission.WRITE_EXTERNAL_STORAGE"}
    assert info.granted == {"android.permission.INTERNET", "android.permission.READ_EXTERNAL_STORAGE"}


def test_the_uid_is_read_from_userId_or_appId():
    assert "    userId=10234\n" in DUMPSYS
    assert parse_dumpsys_package(DUMPSYS).uid == 10234
    assert parse_dumpsys_package(DUMPSYS.replace("    userId=10234\n", "    appId=10234\n")).uid == 10234


def test_a_requested_permission_drops_android_11s_restricted_suffix():
    text = DUMPSYS.replace("      android.permission.WRITE_EXTERNAL_STORAGE\n", "      android.permission.WRITE_EXTERNAL_STORAGE: restricted=true\n")
    assert "restricted=true" in text
    assert "android.permission.WRITE_EXTERNAL_STORAGE" in parse_dumpsys_package(text).requested


def test_dumpsys_without_those_lines_leaves_them_empty():
    info = parse_dumpsys_package("    versionName=1.0\n    firstInstallTime=2026-10-12 11:00:01\n")
    assert (info.target_sdk, info.uid) == (None, None)
    assert info.requested == info.granted == frozenset()


def test_package_info_for_a_missing_package_is_none():
    assert parse_dumpsys_package("Unable to find package: com.nope\n") is None
    assert package_info(FakeDevice(), "com.nope") is None


TREE = "content://com.android.externalstorage.documents/tree/"


def test_uri_to_path_decodes_primary_and_sd_card_trees_and_ignores_others():  # Review Focus 5
    assert uri_to_path(TREE + "primary%3AES-DE") == "/storage/emulated/0/ES-DE"
    assert uri_to_path(TREE + "1234-ABCD%3AROMs%2FDS") == "/storage/1234-ABCD/ROMs/DS"
    assert uri_to_path(TREE + "primary%3ASave%20Files") == "/storage/emulated/0/Save Files"
    assert uri_to_path(TREE + "primary%3A") == "/storage/emulated/0"
    assert uri_to_path("content://com.android.providers.downloads.documents/tree/x") is None
    assert uri_to_path("content://com.android.providers.downloads.documents/tree/primary%3AES-DE") is None
    assert uri_to_path(TREE + "home%3AES-DE") is None  # a volume that is neither primary nor an XXXX-XXXX id
    assert uri_to_path(TREE + "1234-abcd%3AROMs") is None
    assert uri_to_path(TREE + "primary%3AES-DE/document/primary%3AES-DE%2Fx") is None
    assert uri_to_path("/storage/emulated/0/ES-DE") is None


PERMISSIONS = f"""ACTIVITY MANAGER URI PERMISSIONS (dumpsys activity permissions)
  Granted Uri Permissions:
  * UID 10123 holds:
    UriPermission{{3f2a {TREE}primary%3AES-DE [user 0]}}
    UriPermission{{9b1c {TREE}primary%3AROMs [user 0]}}
    UriPermission{{77aa content://com.android.providers.downloads.documents/tree/downloads [user 0]}}
  * UID 10200 holds:
    uri={TREE}1234-ABCD%3AROMs%2FDS persistedModeFlags=0x3
    uri={TREE}primary%3ABIOS persistedModeFlags=0x0
    uri={TREE}primary%3ASave%20Files persistedModeFlags=0x3
  Pending Uri Permissions:
    uri={TREE}primary%3AOther persistedModeFlags=0x3
"""


def test_uri_grants_reads_one_uids_trees_in_either_shape():
    dev = FakeDevice()
    dev.on("dumpsys activity permissions", lambda command: PERMISSIONS)
    assert uri_grants(dev, 10123) == ["/storage/emulated/0/ES-DE", "/storage/emulated/0/ROMs"]
    assert uri_grants(dev, 10200) == ["/storage/1234-ABCD/ROMs/DS", "/storage/emulated/0/Save Files"]
    assert uri_grants(dev, 10999) == []
    assert dev.commands == ["dumpsys activity permissions"] * 3
