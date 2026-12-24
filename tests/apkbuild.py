"""Builds minimal binary manifests and APKs for tests (no Android SDK needed)."""

from __future__ import annotations

import io
import struct
import zipfile

ANDROID_NS = "http://schemas.android.com/apk/res/android"
RES_IDS = {
    "versionCode": 0x0101021B,
    "versionName": 0x0101021C,
    "minSdkVersion": 0x0101020C,
    "targetSdkVersion": 0x01010270,
    "name": 0x01010003,
    "maxSdkVersion": 0x01010271,
    "requestLegacyExternalStorage": 0x01010603,
}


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
            elif isinstance(value, bool):  # a boolean, as aapt writes one: all bits set for true
                raw, data_type, data = 0xFFFFFFFF, 0x12, 0xFFFFFFFF if value else 0
            else:
                raw, data_type, data = 0xFFFFFFFF, 0x10, value
            attr_bytes += struct.pack("<IIIHBBI", ns, index(name), raw, 8, 0, data_type, data)
        ext = struct.pack("<IIHHHHHH", 0xFFFFFFFF, index(tag), 20, 20, len(attrs), 0, 0, 0)
        body += _chunk(0x0102, node, ext + attr_bytes)
        body += _chunk(0x0103, node, struct.pack("<II", 0xFFFFFFFF, index(tag)))
    body += _chunk(0x0101, node, struct.pack("<II", index("android"), index(ANDROID_NS)))
    pool = _string_pool(strings, utf8)
    return struct.pack("<HHI", 0x0003, 8, 8 + len(pool) + len(body)) + pool + body


def manifest_xml(
    package: str,
    version_code: int,
    version_name: str = "1.0",
    min_sdk: int = 21,
    utf8: bool = False,
    target_sdk: int | None = None,
    permissions: tuple[tuple[str, int | None], ...] = (),
    legacy: bool = False,
) -> bytes:
    """`permissions` holds (name, maxSdkVersion or None); `legacy` sets the application's requestLegacyExternalStorage."""
    sdk = [("minSdkVersion", min_sdk, True)] + ([("targetSdkVersion", target_sdk, True)] if target_sdk is not None else [])
    elements = [
        ("manifest", [("versionCode", version_code, True), ("versionName", version_name, True), ("package", package, False)]),
        ("uses-sdk", sdk),
    ]
    for name, max_sdk in permissions:
        elements.append(("uses-permission", [("name", name, True)] + ([("maxSdkVersion", max_sdk, True)] if max_sdk is not None else [])))
    if legacy:
        elements.append(("application", [("requestLegacyExternalStorage", True, True)]))
    return build_axml(elements, utf8=utf8)


def make_zip(files: dict[str, bytes], compression: int = zipfile.ZIP_STORED, utf8_names: bool = False) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return _flag_utf8_names(buffer.getvalue()) if utf8_names else buffer.getvalue()


def _flag_utf8_names(zip_bytes: bytes) -> bytes:
    """Sets bit 11 (UTF-8 name) on every entry, as some real APKs do; Python's writer sets it only for non-ASCII names."""
    out = bytearray(zip_bytes)
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        entries = archive.infolist()
    central = struct.unpack_from("<I", zip_bytes, zip_bytes.rfind(b"PK\x05\x06") + 16)[0]
    for entry in entries:
        for flags in (entry.header_offset + 6, central + 8):  # the local header's and the central directory's
            struct.pack_into("<H", out, flags, struct.unpack_from("<H", out, flags)[0] | 0x800)
        name, extra, comment = struct.unpack_from("<HHH", zip_bytes, central + 28)
        central += 46 + name + extra + comment
    return bytes(out)


V2_ID, V3_ID = 0x7109871A, 0xF05368C0


def _prefixed(data: bytes) -> bytes:
    return struct.pack("<I", len(data)) + data


def scheme_value(certs: list[bytes]) -> bytes:
    """A v2/v3 block value with one signer holding `certs` (digests and signatures left empty)."""
    signed_data = _prefixed(b"") + _prefixed(b"".join(_prefixed(c) for c in certs)) + _prefixed(b"")
    signer = _prefixed(signed_data) + _prefixed(b"") + _prefixed(b"")
    return _prefixed(_prefixed(signer))


def add_signing_block(zip_bytes: bytes, pairs: dict[int, bytes]) -> bytes:
    eocd = zip_bytes.rfind(b"PK\x05\x06")
    cd_offset = struct.unpack_from("<I", zip_bytes, eocd + 16)[0]
    content = b"".join(struct.pack("<QI", len(v) + 4, k) + v for k, v in pairs.items())
    size = len(content) + 24
    block = struct.pack("<Q", size) + content + struct.pack("<Q", size) + b"APK Sig Block 42"
    out = zip_bytes[:cd_offset] + block + zip_bytes[cd_offset:]
    eocd += len(block)
    return out[: eocd + 16] + struct.pack("<I", cd_offset + len(block)) + out[eocd + 20 :]


def make_apk(
    package, version_code, version_name="1.0", min_sdk=21, abis=("arm64-v8a",), certs=(b"cert-A",),
    target_sdk=None, permissions=(), legacy=False, files=None,
) -> bytes:
    """`files` holds more members of the APK, such as its assets, by their path in it."""
    manifest = manifest_xml(package, version_code, version_name, min_sdk, target_sdk=target_sdk, permissions=permissions, legacy=legacy)
    files = {"AndroidManifest.xml": manifest, **(files or {})}
    for abi in abis:
        files[f"lib/{abi}/libmain.so"] = b"\x7fELF"
    apk = make_zip(files)
    return add_signing_block(apk, {V2_ID: scheme_value(list(certs))}) if certs else apk
