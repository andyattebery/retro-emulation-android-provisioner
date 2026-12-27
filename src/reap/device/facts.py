"""What reap reads from a device (docs/topics/install.md#device-facts, docs/topics/devices.md)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import unquote

from reap.device.adb import DeviceLike
from reap.errors import DeviceError

_PROP_LINE = re.compile(r"^\[(?P<key>[^\]]+)\]: \[(?P<value>.*)\]$")
_PACKAGE_LINE = re.compile(r"^package:(?P<package>\S+) versionCode:(?P<code>\d+)$")
_DUMPSYS_KEYS = ("versionName", "firstInstallTime", "primaryCpuAbi")
_TARGET_SDK = re.compile(r"^versionCode=.*\btargetSdk=(?P<n>\d+)")
_DATA_DIR = re.compile(r"^dataDir=(?P<path>/\S*)")
_USER_ID = re.compile(r"^(?:userId|appId)=(?P<n>\d+)")  # which spelling a given Android version prints isn't settled
_GRANTED = re.compile(r"^(?P<name>[^:\s]+): granted=true\b")
_REQUESTED = "requested permissions:"
_TREE = re.compile(r"content://com\.android\.externalstorage\.documents/tree/(?P<id>[^/]+)")
_SD_CARD = re.compile(r"[0-9A-F]{4}-[0-9A-F]{4}")  # a removable volume's id, as /storage/<id> names it
_URI = re.compile(r"content://[^\s{}\[\]]+")
_NOT_PERSISTED = re.compile(r"\bpersisted(?:ModeFlags)?=0x0\b")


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
    # The installed app's storage state (docs/topics/install.md#storage-access)
    target_sdk: int | None = None  # `targetSdk=` on the `versionCode=` line
    uid: int | None = None  # `userId=` or `appId=`
    requested: frozenset[str] = frozenset()  # the `requested permissions:` block
    granted: frozenset[str] = frozenset()  # every permission shown `granted=true`, install or runtime
    data_dir: str | None = None  # `dataDir=`, the app's own private folder, which adb can name and not read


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


def _first_int(lines: list[str], pattern: re.Pattern[str]) -> int | None:
    return next((int(match["n"]) for match in map(pattern.match, lines) if match), None)


def _requested(lines: list[str]) -> frozenset[str]:
    """The first `requested permissions:` block: each line's permission name, before any `:` (Android 11 and later
    append `: restricted=true`), up to the first line not indented deeper than the heading."""
    names: set[str] = set()
    heading: int | None = None
    for line in lines:
        indent = len(line) - len(line.lstrip())
        if heading is None:
            heading = indent if line.strip() == _REQUESTED else None
        elif indent > heading and line.strip():
            names.add(line.strip().split(":", 1)[0])
        else:
            break
    return frozenset(names)


def parse_dumpsys_package(output: str) -> PackageInfo | None:
    if "Unable to find package" in output:
        return None
    lines = output.splitlines()
    stripped = [line.strip() for line in lines]
    fields: dict[str, str] = {}
    for line in stripped:
        for key in _DUMPSYS_KEYS:
            if key not in fields and line.startswith(key + "="):
                fields[key] = line[len(key) + 1 :]
    if "versionName" not in fields:
        return None
    return PackageInfo(
        version_name=fields["versionName"],
        first_install_time=fields.get("firstInstallTime", ""),
        primary_cpu_abi=fields.get("primaryCpuAbi", ""),
        target_sdk=_first_int(stripped, _TARGET_SDK),
        uid=_first_int(stripped, _USER_ID),
        requested=_requested(lines),
        granted=frozenset(match["name"] for match in map(_GRANTED.match, stripped) if match),
        data_dir=next((match["path"] for match in map(_DATA_DIR.match, stripped) if match), None),
    )


def package_info(dev: DeviceLike, package: str) -> PackageInfo | None:
    return parse_dumpsys_package(dev.shell(f"dumpsys package {package}"))


@dataclass(frozen=True)
class Volume:
    """A removable volume, such as an SD card: its state in Android's words, and its folder, None where it isn't mounted or has no id."""

    state: str
    path: str | None


def parse_volumes(output: str) -> tuple[Volume, ...]:
    volumes = []
    for line in output.splitlines():
        words = line.split()
        if len(words) > 1 and words[0].startswith("public:") and words[1] not in ("removed", "bad_removal"):
            state, name = words[1], words[2] if len(words) > 2 else "null"
            there = state in ("mounted", "mounted_ro") and name != "null"
            volumes.append(Volume(state, f"/storage/{name}" if there else None))
    return tuple(volumes)


def removable_volumes(dev: DeviceLike) -> tuple[Volume, ...]:
    """The SD cards and USB sticks in the device, mounted or not (docs/topics/settings.md#a-folder-on-the-sd-card)."""
    return parse_volumes(dev.shell("sm list-volumes public"))


def uri_to_path(uri: str) -> str | None:
    """A folder-picker grant's folder on the device: a tree URI of the external storage provider, on the primary
    volume or an SD card, its path decoded. Any other URI, or any other volume, is None: reap never guesses a path
    for it (docs/topics/writing.md#where-a-place-is-now)."""
    match = _TREE.fullmatch(uri)
    if match is None:
        return None
    volume, colon, path = unquote(match["id"]).partition(":")
    if not colon:
        return None
    if volume == "primary":
        root = "/storage/emulated/0"
    elif _SD_CARD.fullmatch(volume):
        root = f"/storage/{volume}"
    else:
        return None
    return f"{root}/{path}" if path else root


def uri_grants(dev: DeviceLike, uid: int) -> list[str]:
    """The folders the app with `uid` holds a picker grant on, in Android's grant table (`dumpsys activity
    permissions`; docs/topics/devices.md check 15), each once, in the table's order: every `content://` token in the
    lines under `* UID <uid> holds:`, up to a line not indented deeper than that one. No capture in the repo records
    those lines' shape (AOSP prints `UriPermission{<hash> <uri> [user 0]}`; a `uri=<uri> …` shape is also taken), and
    the token reads the same in either. A line saying the grant isn't persisted is skipped; a URI `uri_to_path`
    can't place is dropped."""
    header = f"* UID {uid} holds:"
    paths: list[str] = []
    indent: int | None = None  # the header's, while inside its block
    for line in dev.shell("dumpsys activity permissions").splitlines():
        stripped = line.strip()
        depth = len(line) - len(line.lstrip())
        if indent is None or stripped.startswith("* UID") or (stripped and depth <= indent):
            indent = depth if stripped == header else None
            continue
        if _NOT_PERSISTED.search(line):
            continue
        for token in _URI.findall(line):
            path = uri_to_path(token.rstrip(",;"))
            if path is not None and path not in paths:
                paths.append(path)
    return paths
