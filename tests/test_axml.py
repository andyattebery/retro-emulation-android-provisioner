import struct

import pytest

from reap.apk.axml import Manifest, parse_manifest
from reap.errors import ApkError
from tests.apkbuild import build_axml, manifest_xml


@pytest.mark.parametrize("utf8", [False, True])
def test_reads_package_versions_and_min_sdk(utf8):
    data = manifest_xml("com.retroarch.aarch64", 1597175272, "1.22.2", 21, utf8=utf8)
    assert parse_manifest(data) == Manifest("com.retroarch.aarch64", 1597175272, "1.22.2", 21, 21)


def test_attributes_are_found_by_resource_id_even_when_names_are_odd():
    data = build_axml([
        ("manifest", [("versionCode", 7, True), ("package", "org.example", False)]),
    ])
    data = data.replace("versionCode".encode("utf-16-le"), "xxxxxxxxxxx".encode("utf-16-le"))
    assert parse_manifest(data).version_code == 7


def test_missing_values_have_defaults():
    data = build_axml([("manifest", [("package", "org.example", False)])])
    assert parse_manifest(data) == Manifest("org.example", 0, "", 1, 1)


def test_not_a_binary_manifest():
    with pytest.raises(ApkError, match="binary AndroidManifest"):
        parse_manifest(b"<?xml version='1.0'?><manifest/>")


def test_manifest_without_package_is_an_error():
    with pytest.raises(ApkError, match="no package"):
        parse_manifest(build_axml([("manifest", [("versionCode", 1, True)])]))


@pytest.mark.parametrize("utf8", [False, True])
def test_every_truncation_is_an_apk_error(utf8):
    data = manifest_xml("com.retroarch.aarch64", 1597175272, "1.22.2", 21, utf8=utf8)
    for n in range(8, len(data)):
        with pytest.raises(ApkError):
            parse_manifest(data[:n])


@pytest.mark.parametrize("utf8", [False, True])
def test_a_cut_chunk_raises_nothing_but_apk_error(utf8):
    data = manifest_xml("com.retroarch.aarch64", 1597175272, "1.22.2", 21, utf8=utf8)
    for n in range(8, len(data)):
        # The header claims only the bytes left, so the reader walks into the cut chunk.
        try:
            parse_manifest(data[:4] + struct.pack("<I", n) + data[8:n])
        except ApkError:
            pass


def test_a_chunk_smaller_than_its_header_is_an_error():
    data = bytearray(manifest_xml("org.example", 1))
    data[12:16] = bytes(4)  # the string pool's chunk size
    with pytest.raises(ApkError, match="corrupt AndroidManifest.xml chunk"):
        parse_manifest(bytes(data))
