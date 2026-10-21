import hashlib
import struct
import zipfile

import pytest

from reap.apk.axml import Permission
from reap.apk.inspect import inspect_apk
from reap.apk.signing import signer_digests, signers_match
from reap.errors import ApkError
from tests.apkbuild import V2_ID, V3_ID, add_signing_block, make_apk, make_zip, manifest_xml, scheme_value


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write(tmp_path, data: bytes):
    path = tmp_path / "a.apk"
    path.write_bytes(data)
    return path


def test_inspect_reads_manifest_abis_signers_and_hash(tmp_path):
    data = make_apk("org.example", 42, "4.2", 26, abis=("arm64-v8a", "armeabi-v7a"))
    path = tmp_path / "a.apk"
    path.write_bytes(data)
    info = inspect_apk(path)
    assert (info.package, info.version_code, info.version_name, info.min_sdk) == ("org.example", 42, "4.2", 26)
    assert info.abis == ("arm64-v8a", "armeabi-v7a")
    assert info.signers == (sha(b"cert-A"),)
    assert info.sha256 == sha(data)


def test_inspect_reads_target_sdk_permissions_and_the_legacy_flag(tmp_path):
    data = make_apk(
        "org.example", 1, target_sdk=29,
        permissions=(("android.permission.WRITE_EXTERNAL_STORAGE", 28), ("android.permission.READ_EXTERNAL_STORAGE", None)),
        legacy=True,
    )
    info = inspect_apk(write(tmp_path, data))
    assert info.target_sdk == 29 and info.legacy_storage is True
    assert info.permissions == (
        Permission("android.permission.WRITE_EXTERNAL_STORAGE", 28), Permission("android.permission.READ_EXTERNAL_STORAGE", None),
    )


def test_target_sdk_defaults_to_min_sdk(tmp_path):
    info = inspect_apk(write(tmp_path, make_apk("org.example", 1, min_sdk=26)))
    assert info.target_sdk == 26
    assert info.permissions == ()
    assert not info.legacy_storage


def test_v3_and_v2_certificates_are_both_kept_v3_first(tmp_path):
    apk = make_zip({"AndroidManifest.xml": manifest_xml("org.example", 1)})
    apk = add_signing_block(apk, {V2_ID: scheme_value([b"old-key"]), V3_ID: scheme_value([b"new-key"])})
    path = tmp_path / "rotated.apk"
    path.write_bytes(apk)
    assert signer_digests(path) == (sha(b"new-key"), sha(b"old-key"))


def test_signers_match_on_any_shared_certificate():
    assert signers_match(("a", "b"), ("b",)) is True
    assert signers_match(("a",), ("c",)) is False
    assert signers_match((), ("c",)) is None


def test_unsigned_or_v1_only_apk_has_unknown_signers(tmp_path):
    path = tmp_path / "v1.apk"
    path.write_bytes(make_apk("org.example", 1, certs=()))
    assert signer_digests(path) == ()


def test_not_a_zip_is_an_apk_error(tmp_path):
    path = tmp_path / "bad.apk"
    path.write_bytes(b"not a zip")
    with pytest.raises(ApkError, match="bad.apk"):
        inspect_apk(path)


def test_every_certificate_of_every_signer_is_kept(tmp_path):
    # scheme_value(...)[4:] is one length-prefixed signer; two of them make a two-signer value.
    signers = scheme_value([b"k1"])[4:] + scheme_value([b"k2", b"k3"])[4:]
    apk = add_signing_block(make_apk("org.example", 1, certs=()), {V2_ID: struct.pack("<I", len(signers)) + signers})
    path = tmp_path / "two.apk"
    path.write_bytes(apk)
    assert signer_digests(path) == (sha(b"k1"), sha(b"k2"), sha(b"k3"))


def test_every_cut_in_a_scheme_value_is_an_apk_error(tmp_path):
    # A length that runs past its container is corruption, not a shorter certificate.
    value = scheme_value([b"cert-A", b"cert-B"])
    unsigned = make_apk("org.example", 1, certs=())
    path = tmp_path / "cut.apk"
    for n in range(len(value)):
        path.write_bytes(add_signing_block(unsigned, {V2_ID: value[:n]}))
        with pytest.raises(ApkError, match="cut.apk: corrupt signing block"):
            signer_digests(path)


@pytest.mark.parametrize("leading, footer", [(25, 24), (16, 16)])
def test_a_signing_block_with_bad_sizes_is_an_apk_error(tmp_path, leading, footer):
    # An empty block, [size][size][magic], with its two size fields rewritten. They must agree and be at least 24.
    apk = bytearray(add_signing_block(make_apk("org.example", 1, certs=()), {}))
    magic = apk.find(b"APK Sig Block 42")
    apk[magic - 16 : magic - 8] = struct.pack("<Q", leading)
    apk[magic - 8 : magic] = struct.pack("<Q", footer)
    path = tmp_path / "sizes.apk"
    path.write_bytes(apk)
    with pytest.raises(ApkError, match="corrupt signing block"):
        signer_digests(path)


def test_a_zip_without_a_manifest_is_an_apk_error(tmp_path):
    path = tmp_path / "plain.apk"
    path.write_bytes(make_zip({"classes.dex": b"dex"}))
    with pytest.raises(ApkError, match="plain.apk"):
        inspect_apk(path)


@pytest.mark.parametrize("utf8_names", [False, True])
@pytest.mark.parametrize("mask", [0x01, 0xFF])
def test_a_corrupt_byte_raises_nothing_but_apk_error(tmp_path, mask, utf8_names):
    # Deflated, as in a real APK, so a flipped byte can also break the compressed stream. With UTF-8
    # names (bit 11), a flipped name byte or name length can also break zipfile's name decoding.
    files = {"AndroidManifest.xml": manifest_xml("org.example", 1), "lib/arm64-v8a/libmain.so": b"\x7fELF"}
    zipped = make_zip(files, zipfile.ZIP_DEFLATED, utf8_names=utf8_names)
    data = add_signing_block(zipped, {V2_ID: scheme_value([b"cert-A"])})
    path = tmp_path / "flipped.apk"
    for i in range(len(data)):
        path.write_bytes(data[:i] + bytes([data[i] ^ mask]) + data[i + 1 :])
        try:
            inspect_apk(path)
        except ApkError:
            pass


def test_any_compression_method_raises_nothing_but_apk_error(tmp_path):
    data = make_apk("org.example", 1)
    entry = data.find(b"PK\x01\x02")  # the manifest's central-directory entry
    path = tmp_path / "method.apk"
    for method in range(100):
        path.write_bytes(data[: entry + 10] + struct.pack("<H", method) + data[entry + 12 :])
        try:
            inspect_apk(path)
        except ApkError:
            pass
