import pytest

from reap.cores.index import BUILDBOT, IndexCache, choose_build, core_url, parse_index
from reap.errors import CoreError
from reap.net import Http
from tests.fakenet import FakeWeb, Page

INDEX = (
    "2026-10-11 d6b5c36e snes9x_libretro_android.so.zip\n"
    "2026-10-12 052910A4 mupen64plus_next_gles3_libretro_android.so.zip\n"
    "2026-10-12 c81556ca mupen64plus_next_gles2_libretro_android.so.zip\n"
    "\n"
)
N64 = [{"id": "mupen64plus_next_gles3", "min_gles": 3}, {"id": "mupen64plus_next_gles2"}]


def test_parse_index_lowercases_crcs():
    crcs = parse_index(INDEX)
    assert crcs["snes9x_libretro_android.so.zip"] == "d6b5c36e"
    assert crcs["mupen64plus_next_gles3_libretro_android.so.zip"] == "052910a4"
    assert len(crcs) == 3


def test_core_url():
    assert core_url("arm64-v8a", "snes9x") == f"{BUILDBOT}/arm64-v8a/snes9x_libretro_android.so.zip"


def test_gles3_device_takes_the_gles3_build():
    assert choose_build(N64, parse_index(INDEX), 3) == ("mupen64plus_next_gles3", "052910a4")


def test_gles2_device_falls_back():
    assert choose_build(N64, parse_index(INDEX), 2) == ("mupen64plus_next_gles2", "c81556ca")


def test_a_build_missing_from_the_index_is_skipped():
    assert choose_build([{"id": "nope"}, {"id": "snes9x"}], parse_index(INDEX), 3) == ("snes9x", "d6b5c36e")
    assert choose_build([{"id": "nope"}], parse_index(INDEX), 3) is None


def test_index_is_fetched_once_per_abi_per_run():
    web = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": INDEX})
    cache = IndexCache(Http(transport=web))
    cache.crcs("arm64-v8a")
    cache.crcs("arm64-v8a")
    assert len(web.requests) == 1


def test_a_failed_index_fetch_is_not_cached():
    # Cached, it would show every core as "no Android build" on the next device in the run.
    web = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": Page(b"", status=502)})
    cache = IndexCache(Http(transport=web))
    for _ in range(2):
        with pytest.raises(CoreError, match="could not read the core index for arm64-v8a"):
            cache.crcs("arm64-v8a")
    assert len(web.requests) == 2


@pytest.mark.parametrize("page", [
    "<html><body>Bad gateway</body></html>\n",
    # nginx's standard error page: two of its lines have three words, as an index line does
    "<html>\r\n<head><title>502 Bad Gateway</title></head>\r\n<body>\r\n"
    "<center><h1>502 Bad Gateway</h1></center>\r\n<hr><center>nginx</center>\r\n</body>\r\n</html>\r\n",
], ids=["no-3-word-line", "nginx-502"])
def test_an_index_with_no_entries_is_unreadable_not_a_missing_build(page):
    web = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": page})
    with pytest.raises(CoreError, match="could not read the core index for arm64-v8a"):
        IndexCache(Http(transport=web)).crcs("arm64-v8a")
