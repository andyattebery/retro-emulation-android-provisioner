import os
import struct
import sys
import zlib

import pytest

from reap.cores.fetch import fetch_core
from reap.cores.index import core_url
from reap.errors import CoreError, ReapError
from reap.net import Http
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb, Page

SO = b"\x7fELF fake core"
CRC = f"{zlib.crc32(SO) & 0xFFFFFFFF:08x}"


def web(files):
    return FakeWeb({core_url("arm64-v8a", "snes9x"): Page(make_zip(files))})


def zip_with_method(method: int) -> bytes:
    """A one-entry stored zip whose local and central headers name another compression method."""
    data = bytearray(make_zip({"snes9x_libretro_android.so": SO}))
    struct.pack_into("<H", data, 8, method)  # the local header's compression method
    struct.pack_into("<H", data, data.rfind(b"PK\x01\x02") + 10, method)  # the central directory's
    return bytes(data)


def test_extracts_checks_and_caches(tmp_path):
    w = web({"snes9x_libretro_android.so": SO})
    path = fetch_core(Http(transport=w), tmp_path, "arm64-v8a", "snes9x", CRC)
    assert path == tmp_path / f"snes9x-{CRC}.so"
    assert path.read_bytes() == SO
    fetch_core(Http(transport=w), tmp_path, "arm64-v8a", "snes9x", CRC)
    assert len(w.requests) == 1
    assert not list(tmp_path.glob("*.part"))


def test_crc_mismatch_is_refused_and_not_cached(tmp_path):
    with pytest.raises(CoreError, match="does not match"):
        fetch_core(Http(transport=web({"snes9x_libretro_android.so": SO})), tmp_path, "arm64-v8a", "snes9x", "00000000")
    assert list(tmp_path.iterdir()) == []


def test_zip_must_hold_exactly_one_so(tmp_path):
    with pytest.raises(CoreError, match="expected one .so"):
        fetch_core(Http(transport=web({"a.so": SO, "b.so": SO})), tmp_path, "arm64-v8a", "snes9x", CRC)


@pytest.mark.parametrize(
    "page",
    [
        Page(b"Not Found", status=404),
        Page(make_zip({"snes9x_libretro_android.so": SO}), headers={"Content-Length": "100000"}),
        Page(b"<html>busy</html>"),
        Page(zip_with_method(99)),  # zipfile raises NotImplementedError for a method it doesn't know
    ],
    ids=["http-error", "short-body", "not-a-zip", "unknown-method"],
)
def test_a_failed_download_is_a_reap_error_and_leaves_no_file(tmp_path, page):
    with pytest.raises(ReapError):
        fetch_core(Http(transport=FakeWeb({core_url("arm64-v8a", "snes9x"): page})), tmp_path, "arm64-v8a", "snes9x", CRC)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "broken",
    [
        "a-file-in-its-place",
        pytest.param(
            "mode-000",
            marks=pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="root and Windows ignore mode 000"),
        ),
    ],
)
def test_a_broken_cache_folder_fails_the_core_not_the_run(tmp_path, broken):
    cache = tmp_path / "arm64-v8a"
    if broken == "a-file-in-its-place":
        cache.write_text("not a folder")
    else:
        cache.mkdir()
        cache.chmod(0o000)
    try:
        with pytest.raises(CoreError):
            fetch_core(Http(transport=web({"snes9x_libretro_android.so": SO})), cache, "arm64-v8a", "snes9x", CRC)
    finally:
        if broken == "mode-000":
            cache.chmod(0o700)  # so that pytest can remove tmp_path
