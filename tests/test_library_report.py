import copy
import json

import pytest

from reap.errors import LibraryError
from reap.library.report import Refusal, read_report
from tests.fakelibrary import CARD, GB, INTERNAL, artwork, files, games, refusal, report

FULL = report(
    files("sony_playstation", 512), games("sony_playstation", "psx", 40 * GB, 2 * GB), artwork("psx", "sony_playstation", 9),
    not_copied=[("roms", "microsoft_xbox", "no source ROMs")], macos_files=4,
)


def test_a_report_comes_out_in_reaps_words():
    got = read_report(json.dumps(FULL))
    [bios], [roms], [media] = got.of("system_files"), got.of("games"), got.of("artwork")
    assert (bios.storage, bios.to, bios.names) == ("card", f"{CARD}/BIOS/sony_playstation", {"sub/a.bin": 512})
    assert (roms.bytes, roms.send_bytes, roms.set, roms.sets) == (40 * GB, 2 * GB, "best", {"best": 40 * GB, "tiny": None})
    assert (media.storage, media.set, media.names) == ("internal", None, None)
    assert got.storages["card"].free == 402 * GB and got.storages["internal"].root == INTERNAL
    assert got.left_out("games", "no source ROMs") == ["microsoft_xbox"] and got.macos_files == 4


def changed(change):
    data = copy.deepcopy(FULL)
    change(data)
    return json.dumps(data)


@pytest.mark.parametrize("change, says", [
    (lambda d: d.pop("macos_files"), "the report: no `macos_files`"),
    (lambda d: d.update(extra=1), "the report: unknown field `extra`"),
    (lambda d: d["storages"]["sd"].update(free="1"), "storages.sd.free: expected a whole number"),
    (lambda d: d["storages"].update(usb=d["storages"]["sd"]), "storages: 'usb' is none of sd, internal"),
    (lambda d: d["storages"]["sd"].update(free=-1), "storages.sd.free: expected a whole number"),
    (lambda d: d["storages"]["sd"].update(root=CARD + "/"), "storages.sd.root: expected an absolute path with no / at its end"),
    (lambda d: d["device"].update(model=5), "device.model: expected text"),
    (lambda d: d["transfers"][0].update(kind="saves"), "transfers[0].kind: 'saves' is none of bios, roms, media"),
    (lambda d: d["transfers"][0].pop("names"), "transfers[0]: no `names`"),
    (lambda d: d["transfers"][1].update(variant="huge"), "transfers[1].variant: 'huge' is none of best, tiny"),
    (lambda d: d["transfers"][1].update(to="ROMs/psx"), "transfers[1].to: expected an absolute path"),
    (lambda d: d["transfers"][1].update(to="/storage/9999-0000/ROMs/psx"), "isn't on its storage"),
    (lambda d: d["storages"].pop("sd"), "transfers[0].storage: `sd` isn't in storages"),
    (lambda d: d["transfers"][2]["send"].update(files=True), "transfers[2].send.files: expected a whole number"),
    (lambda d: d["not_copied"][0].update(reason="felt like it"), "not_copied[0].reason"),
    (lambda d: d.update(transfers={}), "transfers: expected a list"),
])
def test_a_report_not_as_the_schema_has_it_is_refused_naming_the_field(change, says):
    with pytest.raises(LibraryError) as caught:
        read_report(changed(change))
    assert says in str(caught.value)


def test_another_format_is_said_as_that_whatever_else_changed():
    with pytest.raises(LibraryError, match="has format 2, and reap reads format 1"):
        read_report('{"format": 2, "copies": []}')


@pytest.mark.parametrize("text", ["Measuring the sources...", "[]", "null", '{"format": 1}'])
def test_anything_but_a_report_is_refused(text):
    with pytest.raises(LibraryError):
        read_report(text)


def test_a_refusal_tells_unreachable_from_the_rest_and_is_one_line():
    assert read_report(json.dumps(refusal("could not read\n  nas: refused", "unreachable"))) == Refusal(True, "could not read nas: refused")
    assert read_report(json.dumps(refusal("no such set"))) == Refusal(False, "no such set")


def test_a_kind_with_none_of_its_folders_is_missing_and_an_empty_or_copied_one_isnt():
    gone = report(artwork("snes", "nintendo_snes", 5), not_copied=[("roms", "nintendo_snes", "ROMs missing on the source")])
    got = read_report(json.dumps(gone))
    assert got.missing("games") and not got.missing("artwork")
    none = report(not_copied=[("bios", "nintendo_snes", "no BIOS source")])
    copied = report(games("nintendo_snes", "snes", GB, 0), not_copied=[("roms", "sony_psp", "ROMs missing on the source")])
    assert not read_report(json.dumps(none)).missing("system_files") and not read_report(json.dumps(copied)).missing("games")
