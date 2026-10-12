"""Builds minimal binary manifests and APKs for tests (no Android SDK needed)."""

from __future__ import annotations

import io
import struct
import zipfile

ANDROID_NS = "http://schemas.android.com/apk/res/android"
RES_IDS = {"versionCode": 0x0101021B, "versionName": 0x0101021C, "minSdkVersion": 0x0101020C}


def _chunk(chunk_type: int, header: bytes, body: bytes) -> bytes:
    header_size = 8 + len(header)
    return struct.pack("<HHI", chunk_type, header_size, header_size + len(body)) + header + body


def _string_pool(strings: list[str], utf8: bool) -> bytes:
    data, offsets = b"", []
    for s in strings:
        offsets.append(len(data))
        if utf8:
            encoded = s.encode("utf-8")
            data += bytes([len(s), len(encoded)]) + encoded + b"\x00"
        else:
            encoded = s.encode("utf-16-le")
            data += struct.pack("<H", len(encoded) // 2) + encoded + b"\x00\x00"
    while len(data) % 4:
        data += b"\x00"
    header = struct.pack("<IIIII", len(strings), 0, 0x100 if utf8 else 0, 28 + 4 * len(strings), 0)
    return _chunk(0x0001, header, b"".join(struct.pack("<I", o) for o in offsets) + data)


def build_axml(elements, utf8: bool = False) -> bytes:
    strings: list[str] = []

    def index(s: str) -> int:
        if s not in strings:
            strings.append(s)
        return strings.index(s)

    android_names = []
    for _tag, attrs in elements:
        for name, _value, android in attrs:
            if android and name not in android_names:
                android_names.append(name)
    for name in android_names:
        index(name)
    for s in (ANDROID_NS, "android"):
        index(s)
    for tag, attrs in elements:
        index(tag)
        for name, value, _android in attrs:
            index(name)
            if isinstance(value, str):
                index(value)

    node = struct.pack("<II", 0, 0xFFFFFFFF)
    body = _chunk(0x0180, b"", b"".join(struct.pack("<I", RES_IDS[n]) for n in android_names))
    body += _chunk(0x0100, node, struct.pack("<II", index("android"), index(ANDROID_NS)))
    for tag, attrs in elements:
        attr_bytes = b""
        for name, value, android in attrs:
            ns = index(ANDROID_NS) if android else 0xFFFFFFFF
            if isinstance(value, str):
                raw, data_type, data = index(value), 0x03, index(value)
            else:
                raw, data_type, data = 0xFFFFFFFF, 0x10, value
            attr_bytes += struct.pack("<IIIHBBI", ns, index(name), raw, 8, 0, data_type, data)
        ext = struct.pack("<IIHHHHHH", 0xFFFFFFFF, index(tag), 20, 20, len(attrs), 0, 0, 0)
        body += _chunk(0x0102, node, ext + attr_bytes)
        body += _chunk(0x0103, node, struct.pack("<II", 0xFFFFFFFF, index(tag)))
    body += _chunk(0x0101, node, struct.pack("<II", index("android"), index(ANDROID_NS)))
    pool = _string_pool(strings, utf8)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(pool) + len(body)) + pool + body


def manifest_xml(package: str, version_code: int, version_name: str = "1.0", min_sdk: int = 21, utf8: bool = False) -> bytes:
    return build_axml(
        [
            ("manifest", [("versionCode", version_code, True), ("versionName", version_name, True), ("package", package, False)]),
            ("uses-sdk", [("minSdkVersion", min_sdk, True)]),
        ],
        utf8=utf8,
    )


def make_zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()
