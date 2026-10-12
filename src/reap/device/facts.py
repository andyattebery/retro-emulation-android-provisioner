"""What reap reads from a device (docs/topics/install.md#device-facts, docs/topics/devices.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from reap.device.adb import DeviceLike
from reap.errors import DeviceError

_PROP_LINE = re.compile(r"^\[(?P<key>[^\]]+)\]: \[(?P<value>.*)\]$")
_PACKAGE_LINE = re.compile(r"^package:(?P<package>\S+) versionCode:(?P<code>\d+)$")
_DUMPSYS_KEYS = ("versionName", "firstInstallTime", "primaryCpuAbi")


@dataclass(frozen=True)
class DeviceFacts:
    connection_id: str
    serial: str
    manufacturer: str
    model: str
    codename: str  # ro.product.device
    soc_model: str
    abis: tuple[str, ...]
    sdk: int
    gles_major: int


@dataclass(frozen=True)
class PackageInfo:
    version_name: str
    first_install_time: str
    primary_cpu_abi: str


def parse_getprop(output: str) -> dict[str, str]:
    props: dict[str, str] = {}
    for line in output.splitlines():
        match = _PROP_LINE.match(line.strip())
        if match:
            props[match["key"]] = match["value"]
    return props


def _int(value: str) -> int:
    value = value.strip()
    return int(value) if value.isdigit() else 0


def read_facts(dev: DeviceLike) -> DeviceFacts:
    props = parse_getprop(dev.shell("getprop"))
    serial = props.get("ro.serialno", "").strip()
    if not serial:
        raise DeviceError(
            f"{dev.connection_id}: the device reports no ro.serialno, which reap uses to tell devices apart"
        )
    abilist = props.get("ro.product.cpu.abilist", "")
    return DeviceFacts(
        connection_id=dev.connection_id,
        serial=serial,
        manufacturer=props.get("ro.product.manufacturer", ""),
        model=props.get("ro.product.model", ""),
        codename=props.get("ro.product.device", ""),
        soc_model=props.get("ro.soc.model", ""),
        abis=tuple(abi.strip() for abi in abilist.split(",") if abi.strip()),
        sdk=_int(props.get("ro.build.version.sdk", "")),
        gles_major=_int(props.get("ro.opengles.version", "")) >> 16,
    )


def parse_package_list(output: str) -> dict[str, int]:
    packages: dict[str, int] = {}
    for line in output.splitlines():
        match = _PACKAGE_LINE.match(line.strip())
        if match:
            packages[match["package"]] = int(match["code"])
    return packages


def installed_packages(dev: DeviceLike) -> dict[str, int]:
    return parse_package_list(dev.shell("pm list packages --show-versioncode"))


def parse_dumpsys_package(output: str) -> PackageInfo | None:
    if "Unable to find package" in output:
        return None
    fields: dict[str, str] = {}
    for line in output.splitlines():
        stripped = line.strip()
        for key in _DUMPSYS_KEYS:
            if key not in fields and stripped.startswith(key + "="):
                fields[key] = stripped[len(key) + 1 :]
    if "versionName" not in fields:
        return None
    return PackageInfo(
        version_name=fields["versionName"],
        first_install_time=fields.get("firstInstallTime", ""),
        primary_cpu_abi=fields.get("primaryCpuAbi", ""),
    )


def package_info(dev: DeviceLike, package: str) -> PackageInfo | None:
    return parse_dumpsys_package(dev.shell(f"dumpsys package {package}"))
