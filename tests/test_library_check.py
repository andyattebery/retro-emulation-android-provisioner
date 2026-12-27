import json

from reap.library.check import LEAST, MOST, disagreement, duration, largest, room, size, would_fit
from reap.library.report import read_report
from tests.fakelibrary import CARD, GB, INTERNAL, artwork, files, games, report

FOLDERS = {"nintendo_snes": "snes", "sony_playstation": "psx"}


def read(*transfers, **kwargs):
    return read_report(json.dumps(report(*transfers, **kwargs)))


def test_folders_agree_by_any_of_their_names():
    got = read(games("nintendo_snes", "snes", GB, root=f"{INTERNAL}/ROMs"))
    assert disagreement(got, "games", "/sdcard/roms", FOLDERS) is None


def test_another_root_is_given_as_the_two_roots():
    got = read(games("nintendo_snes", "snes", GB), games("sony_playstation", "psx", GB))
    assert disagreement(got, "games", f"{INTERNAL}/ROMs", FOLDERS) == (f"{CARD}/ROMs", f"{INTERNAL}/ROMs")
    got = read(games("nintendo_snes", "SNES", GB))
    assert disagreement(got, "games", f"{INTERNAL}/ROMs", FOLDERS) == (f"{CARD}/ROMs", f"{INTERNAL}/ROMs")


def test_another_folder_for_one_system_is_given_whole():
    got = read(games("nintendo_snes", "snes", GB), games("sony_playstation", "ps1", GB))
    assert disagreement(got, "games", f"{CARD}/ROMs", FOLDERS) == (f"{CARD}/ROMs/ps1", f"{CARD}/ROMs/psx")


def test_a_kind_is_checked_on_its_own():
    got = read(games("nintendo_snes", "snes", GB), files("nintendo_snes", 8))
    assert disagreement(got, "system_files", f"{CARD}/BIOS", {"nintendo_snes": "nintendo_snes"}) is None


def test_room_counts_what_is_still_to_send_and_what_the_kinds_before_take():
    got = read(games("nintendo_snes", "snes", 300 * GB, 200 * GB), games("sony_playstation", "psx", 100 * GB))
    here = room(got, "games", {"card": 2 * GB, "internal": 50 * GB})
    assert (here.storage, here.need, here.free, here.spare) == ("card", 300 * GB, 400 * GB, 90 * GB)


def test_what_fits_to_the_byte_has_nothing_spare_and_one_more_is_short():
    fits = room(read(games("nintendo_snes", "snes", 392 * GB)), "games", {})
    assert fits.spare == 0
    assert room(read(games("nintendo_snes", "snes", 392 * GB + 1)), "games", {}).spare == -1


def test_the_whole_of_a_kind_has_to_fit_the_other_storage():
    got = read(artwork("snes", "nintendo_snes", 95 * GB, 1 * GB, root=f"{CARD}/ES-DE/downloaded_media"))  # part of it on the card
    assert would_fit(got, "artwork", "internal", {})
    assert not would_fit(got, "artwork", "internal", {"internal": 1})
    assert not would_fit(read(artwork("snes", "nintendo_snes", 1), card=None), "artwork", "card", {})


def test_the_largest_go_by_what_is_still_to_send_until_they_make_up_the_lack():
    got = read(*[games(f"s{n}", f"s{n}", 100 * GB, n * GB) for n in range(9)])
    assert [each.system for each in largest(got, 1)] == ["s8", "s7", "s6"] and LEAST == 3
    assert [each.system for each in largest(got, 22 * GB)] == ["s8", "s7", "s6", "s5"]
    assert len(largest(got, 999 * GB)) == MOST
    assert [each.system for each in largest(read(games("a", "a", GB), games("b", "b", GB, 0)), GB)] == ["a"]


def test_size():
    assert [size(n) for n in (0, 999, 8_500_000, GB - 1, 402 * GB)] == ["0 B", "999 B", "8.5 MB", "1.0 GB", "402.0 GB"]


def test_duration():
    assert [duration(each) for each in (0.4, 45, 59.6, 181, 4920, 90061)] == ["0 s", "45 s", "1 min 0 s", "3 min 1 s", "1 h 22 min", "25 h 1 min"]
