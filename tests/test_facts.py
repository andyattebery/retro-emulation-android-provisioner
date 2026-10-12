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
        version_name="1.22.2", first_install_time="2026-10-12 11:00:01", primary_cpu_abi="arm64-v8a"
    )


def test_package_info_for_a_missing_package_is_none():
    assert parse_dumpsys_package("Unable to find package: com.nope\n") is None
    assert package_info(FakeDevice(), "com.nope") is None
