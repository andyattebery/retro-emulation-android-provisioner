"""A core's options against the built core. The cores here are a few bytes, never one of the buildbot's."""

import datetime
import zlib

import pytest

from reap.buildbot.index import BUILDBOT, core_url
from reap.errors import ScanError
from reap.net import Http
from reap.scan.builtcore import BuiltCore, BuiltCores, check
from reap.scan.coreoptions import OptionsReading
from tests.apkbuild import make_zip
from tests.fakenet import FakeWeb, Page

COMMIT = "abcdef0123456789"


def core(data, day=datetime.date(2026, 12, 25)):
    return BuiltCore("app", day, data)


def at(day, hour=12):
    return datetime.datetime(2026, 12, day, hour, tzinfo=datetime.timezone.utc)


def found(read, built, committed=at(20), names_commit=False):
    return check(read, built, COMMIT, committed, names_commit)


def reading(*keys, left_out=()):
    return OptionsReading({}, {key: f"options.h:{number}" for number, key in enumerate(keys, 1)}, left_out={key: "options.h:90" for key in left_out})


def test_a_key_is_found_only_as_a_text_of_its_own():
    assert core(b"app_a\0").holds("app_a")
    assert core(b"\0Label\0app_a\0off\0").holds("app_a")
    assert core(b"\0\1app_a\0").holds("app_a")  # after a table of numbers, with no zero byte between
    assert not core(b"\0app_a_threshold\0").holds("app_a")
    assert not core(b"\0my_app_a\0my-app_a\0").holds("app_a")
    assert core(b"\0my_app_a\0app_a\0").holds("app_a")  # the first place it's in isn't the only one
    assert not core(b"\0app_a").holds("app_a")


def test_keys_that_are_all_there_and_left_out_ones_that_arent_say_nothing():
    result = found(reading("app_a", "app_b", left_out=["app_psp"]), core(b"\0app_a\0app_b\0"), at(20))
    assert (result.problem, result.notes) == (None, ())


def test_a_key_the_core_lacks_is_a_problem_that_names_its_line():
    result = found(reading("app_a", "app_b", "app_c"), core(b"\0app_b\0"), at(20))
    assert result.notes == () and result.problem.startswith("2 options not in the built core app (2026-12-25): app_a (options.h:1), app_c (options.h:3). ")


def test_a_key_that_only_ends_a_longer_text_is_said_to():
    problem = found(reading("app_a", "app_b", "app_c"), core(b"\0my_app_a\0app_c\0"), at(20)).problem
    assert "app_a (options.h:1, there only as the end of a longer text, as a linker may store it), app_b (options.h:2). " in problem


def test_every_key_missing_at_once_is_told_apart_as_a_wrong_start():
    result = found(reading("app_a", "app_b"), core(b"\0core_a\0core_b\0"), at(20))
    assert result.problem.startswith("none of the 2 options' names is in the built core app (2026-12-25), the first app_a (options.h:1). ") and "the start they share is read wrong" in result.problem
    renamed = found(reading("app_a", "app_b"), core(b"\0core_a\0core_b\0"), at(26)).problem  # today, in the source alone
    assert "scan again once the buildbot has built it, and if this stays, the start they share is read wrong" in renamed
    # a core's one option says nothing of a start
    assert found(reading("app_a"), core(b"\0"), at(20)).problem.startswith("1 option not in the built core")


def test_a_left_out_key_the_core_holds_is_for_a_person_and_no_problem():
    result = found(reading("app_a", left_out=["app_net", "app_psp"]), core(b"\0app_a\0app_net\0"), at(20))
    assert result.problem is None
    assert len(result.notes) == 1 and result.notes[0].startswith("1 option the build was judged not to declare, and the built core app (2026-12-25) holds the name: app_net (options.h:90). ")
    assert "asks for it by name, and the Options lists it in `by_name`" in result.notes[0]


def test_a_left_out_row_that_cant_be_read_is_noted_beside_the_rest():
    read = OptionsReading({}, {"app_a": "options.h:1"}, left_out={"app_net": "options.h:90"}, unread=("options.h:91", "options.h:92"))
    result = found(read, core(b"\0app_a\0app_net\0"))
    assert result.problem is None and len(result.notes) == 2
    assert result.notes[1].startswith("2 lines of the list in a branch the build leaves out") and result.notes[1].endswith(": options.h:91, options.h:92")


@pytest.mark.parametrize("names_commit, data, committed, older", [
    (True, b"\0v1.2 abcdef0\0", at(26), False),  # the core names the commit, whatever the days say
    (True, b"\0v1.2 abcdef01\0", at(26), False),  # by a longer start of it
    (True, b"\0v1.2 abcdef9\0", at(20), True),  # and so it does when it names another
    (True, b"\0c0abcdef0\0", at(20), True),  # the middle of another number isn't the commit
    (False, b"\0", at(23, 23), False),  # nightly after nightly has built this source
    (False, b"\0", at(24, 0), True),  # the index gives no hour, so the day before may be after the build began
    (False, b"\0", at(26), True),
])
def test_a_finding_says_whether_the_core_may_be_older_than_the_source(names_commit, data, committed, older):
    kept = found(reading("app_a"), core(data), committed, names_commit).problem
    [left_out] = found(reading(left_out=["app_a"]), core(data + b"app_a\0"), committed, names_commit).notes
    for text in (kept, left_out):
        assert (": scan again once the buildbot has built " in text) is older
        assert ("isn't older than the source: " in text) is not older


def test_a_commit_made_before_the_build_may_have_been_pushed_after_it():
    problem = found(reading("app_a"), core(b"\0"), at(20)).problem
    assert "The core names no commit, and the one read was made on 2026-12-20, before the core was built, so unless it was pushed later the core isn't older" in problem


def buildbot(data=b"\0app_a\0", day="2026-12-25", build="app"):
    crc = f"{zlib.crc32(data) & 0xFFFFFFFF:08x}"
    return FakeWeb({
        f"{BUILDBOT}/arm64-v8a/.index-extended": f"{day} {crc} {build}_libretro_android.so.zip\n",
        core_url("arm64-v8a", build): Page(make_zip({f"{build}_libretro_android.so": data})),
    })


def test_a_built_core_is_downloaded_once_and_kept(tmp_path):
    web = buildbot()
    assert BuiltCores(Http(transport=web), tmp_path).get("app") == core(b"\0app_a\0")
    assert BuiltCores(Http(transport=web), tmp_path).get("app") == core(b"\0app_a\0")
    assert [url.rpartition("/")[2] for url, _headers in web.requests] == [".index-extended", "app_libretro_android.so.zip", ".index-extended"]


def test_a_core_that_cant_be_had_is_a_scan_error(tmp_path):
    with pytest.raises(ScanError, match="the buildbot has no arm64-v8a build app2"):
        BuiltCores(Http(transport=buildbot()), tmp_path).get("app2")
    down = FakeWeb({f"{BUILDBOT}/arm64-v8a/.index-extended": Page(status=503)})
    cores = BuiltCores(Http(transport=down), tmp_path)
    for build in ("app", "app2"):
        with pytest.raises(ScanError, match="could not read the core index for arm64-v8a: .*HTTP 503"):
            cores.get(build)
    assert len(down.requests) == 1  # one that hangs isn't waited for once per core
    gone = buildbot()
    gone.pages[core_url("arm64-v8a", "app")] = Page(status=404)
    with pytest.raises(ScanError, match="HTTP 404"):
        BuiltCores(Http(transport=gone), tmp_path / "gone").get("app")
    with pytest.raises(ScanError, match="the buildbot's index gives app the day 'yesterday', which isn't a date"):
        BuiltCores(Http(transport=buildbot(day="yesterday")), tmp_path).get("app")
    cut = BuiltCores(Http(transport=buildbot()), tmp_path / "cut")
    cut.get("app")
    [kept] = (tmp_path / "cut").iterdir()
    kept.write_bytes(b"\0app")
    with pytest.raises(ScanError, match="app-.*so isn't the file the buildbot built: delete it"):
        cut.get("app")
    (tmp_path / "kept" / f"app-{zlib.crc32(b'x') & 0xFFFFFFFF:08x}.so").mkdir(parents=True)  # what the cache holds can't be read
    with pytest.raises(ScanError, match="app-.*so"):
        BuiltCores(Http(transport=buildbot(b"x")), tmp_path / "kept").get("app")
