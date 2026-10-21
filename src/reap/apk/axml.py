"""Reads package, versionCode, versionName, the min and target SDK, the requested permissions and the
legacy-storage flag from a binary AndroidManifest.xml (docs/topics/install.md#storage-access)."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any

from reap.errors import ApkError

_XML, _STRING_POOL, _RESOURCE_MAP, _START_ELEMENT = 0x0003, 0x0001, 0x0180, 0x0102
_TYPE_STRING, _TYPE_INT_DEC, _TYPE_INT_HEX, _TYPE_BOOLEAN = 0x03, 0x10, 0x11, 0x12
_UTF8_FLAG = 0x100
_ATTR_BY_ID = {
    0x0101021B: "versionCode",
    0x0101021C: "versionName",
    0x0101020C: "minSdkVersion",
    0x01010270: "targetSdkVersion",
    0x01010003: "name",
    0x01010271: "maxSdkVersion",
    0x01010603: "requestLegacyExternalStorage",
}
_WANTED = {
    "manifest": ("package", "versionCode", "versionName"),
    "uses-sdk": ("minSdkVersion", "targetSdkVersion"),
    "application": ("requestLegacyExternalStorage",),
    "uses-permission": ("name", "maxSdkVersion"),
}


@dataclass(frozen=True)
class Permission:
    """A `uses-permission`: `max_sdk` is its `maxSdkVersion`, the last SDK the app asks for it on; None when it has none."""

    name: str
    max_sdk: int | None


@dataclass(frozen=True)
class Manifest:
    package: str
    version_code: int
    version_name: str
    min_sdk: int
    target_sdk: int  # `targetSdkVersion`, else `min_sdk`, as Android takes it
    permissions: tuple[Permission, ...] = ()  # every `uses-permission`, in manifest order
    legacy_storage: bool = False  # the application's `requestLegacyExternalStorage`


def _length8(data: bytes, pos: int) -> tuple[int, int]:
    n = data[pos]
    pos += 1
    if n & 0x80:
        n = ((n & 0x7F) << 8) | data[pos]
        pos += 1
    return n, pos


def _length16(data: bytes, pos: int) -> tuple[int, int]:
    n = struct.unpack_from("<H", data, pos)[0]
    pos += 2
    if n & 0x8000:
        n = ((n & 0x7FFF) << 16) | struct.unpack_from("<H", data, pos)[0]
        pos += 2
    return n, pos


def _string_pool(data: bytes, start: int) -> list[str]:
    _t, header_size, _size, count, _styles, flags, strings_start, _styles_start = struct.unpack_from("<HHIIIIII", data, start)
    offsets = struct.unpack_from(f"<{count}I", data, start + header_size)
    base = start + strings_start
    strings = []
    for offset in offsets:
        pos = base + offset
        if flags & _UTF8_FLAG:
            _chars, pos = _length8(data, pos)
            n, pos = _length8(data, pos)
            strings.append(data[pos : pos + n].decode("utf-8", errors="replace"))
        else:
            n, pos = _length16(data, pos)
            strings.append(data[pos : pos + 2 * n].decode("utf-16-le", errors="replace"))
    return strings


def _value(strings: list[str], raw: int, data_type: int, data: int) -> Any:
    if data_type == _TYPE_STRING:
        index = raw if raw != 0xFFFFFFFF else data
        return strings[index] if index < len(strings) else None
    if data_type in (_TYPE_INT_DEC, _TYPE_INT_HEX):
        return data
    if data_type == _TYPE_BOOLEAN:
        return data != 0
    return None


def _element(data, start, header_size, strings, resource_ids) -> tuple[str, dict[str, Any]]:
    """The element's tag and its wanted attributes; none for a tag reap doesn't read."""
    ext = start + header_size
    _ns, name, attr_start, attr_size, attr_count = struct.unpack_from("<IIHHH", data, ext)
    tag = strings[name] if name < len(strings) else ""
    wanted = _WANTED.get(tag, ())
    attrs: dict[str, Any] = {}
    for i in range(attr_count if wanted else 0):
        pos = ext + attr_start + i * attr_size
        _ans, aname, raw, _size, _res0, data_type, value_data = struct.unpack_from("<IIIHBBI", data, pos)
        if aname < len(resource_ids) and resource_ids[aname] in _ATTR_BY_ID:
            attr = _ATTR_BY_ID[resource_ids[aname]]
        else:
            attr = strings[aname] if aname < len(strings) else ""
        if attr in wanted and attr not in attrs:
            value = _value(strings, raw, data_type, value_data)
            if value is not None:
                attrs[attr] = value
    return tag, attrs


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _permission(attrs: dict[str, Any]) -> Permission | None:
    """A `uses-permission` element's permission; None when it has no name."""
    name, max_sdk = attrs.get("name"), attrs.get("maxSdkVersion")
    if not isinstance(name, str):
        return None
    return Permission(name, max_sdk if type(max_sdk) is int else None)


def parse_manifest(data: bytes) -> Manifest:
    if len(data) < 8 or struct.unpack_from("<H", data, 0)[0] != _XML:
        raise ApkError("not a binary AndroidManifest.xml")
    strings: list[str] = []
    resource_ids: list[int] = []
    first: dict[str, dict[str, Any]] = {}  # tag -> the first such element's attributes
    permissions: list[Permission] = []
    pos = struct.unpack_from("<H", data, 2)[0]
    end = struct.unpack_from("<I", data, 4)[0]
    if end > len(data):
        raise ApkError(f"truncated AndroidManifest.xml: {len(data)} of {end} bytes")
    try:
        while pos + 8 <= end:
            chunk_type, header_size, chunk_size = struct.unpack_from("<HHI", data, pos)
            if chunk_size < 8:
                raise ApkError("corrupt AndroidManifest.xml chunk")
            if chunk_type == _STRING_POOL:
                strings = _string_pool(data, pos)
            elif chunk_type == _RESOURCE_MAP:
                count = (chunk_size - header_size) // 4
                resource_ids = list(struct.unpack_from(f"<{count}I", data, pos + header_size))
            elif chunk_type == _START_ELEMENT:
                tag, attrs = _element(data, pos, header_size, strings, resource_ids)
                if tag == "uses-permission":
                    permission = _permission(attrs)
                    if permission is not None:
                        permissions.append(permission)
                elif tag in _WANTED:
                    first.setdefault(tag, attrs)
            pos += chunk_size
    except (struct.error, IndexError) as exc:
        raise ApkError(f"corrupt AndroidManifest.xml: {exc}") from exc
    manifest, sdk = first.get("manifest", {}), first.get("uses-sdk", {})
    if "package" not in manifest:
        raise ApkError("AndroidManifest.xml has no package")
    min_sdk = _int(sdk.get("minSdkVersion"), 1)
    return Manifest(
        package=str(manifest["package"]),
        version_code=_int(manifest.get("versionCode"), 0),
        version_name=str(manifest.get("versionName", "")),
        min_sdk=min_sdk,
        target_sdk=_int(sdk.get("targetSdkVersion"), min_sdk),
        permissions=tuple(permissions),
        legacy_storage=first.get("application", {}).get("requestLegacyExternalStorage") is True,
    )
