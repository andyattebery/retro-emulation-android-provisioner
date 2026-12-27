"""A folder on the device's SD card, `card:ROMs` (docs/topics/settings.md#a-folder-on-the-sd-card), on simulated devices with one
card, with none and with two. A FakeDevice fails any command nobody gave it an answer for, so `asked` is every question about cards."""

import pytest

from reap.config.builtin import load_builtin
from reap.config.card import card_root, put_on_card
from reap.config.resolve import resolve
from reap.device.facts import read_facts
from reap.errors import ConfigError
from tests.fakelibrary import CARD
from tests.fakes import FakeDevice, InstallingDevice, device_props, with_card
from tests.test_plan_apply_commands import run, web

ONE = "public:179,1 mounted 1234-ABCD\n"
TWO = ONE + "public:8,1 mounted 5678-EF01\n"
ASK = "sm list-volumes public"
ON_CARD = {"settings": {"folders": {"roms": "card:ROMs", "system_files": "card:BIOS"}}}
PSP = "sony_playstation_portable"
CONFIG = f"""
systems: {{{PSP}: {{enabled: true}}}}
apps: {{obtainium: {{install: false}}}}
obtainium: {{import: false}}
"""
FOLDERS = "settings: {folders: {roms: card:ROMs, system_files: card:BIOS}}\n"


def carded(volumes=ONE, connection="FAKE1", serial="THOR0001", kind=InstallingDevice):
    return with_card(kind(connection, device_props(**{"ro.serialno": serial})), volumes)


def merged(user, volumes=ONE):
    device = carded(volumes, kind=FakeDevice)
    return put_on_card(resolve(load_builtin(), user, read_facts(device)), device), device


def test_each_devices_own_card():
    other, _device = merged(ON_CARD, "public:179,1 mounted 9ABC-0123\n")
    assert other.values["settings"]["folders"] == {
        "roms": "/storage/9ABC-0123/ROMs", "system_files": "/storage/9ABC-0123/BIOS", "saves": "Save Files", "states": "Save States"}
    assert merged(ON_CARD)[0].values["settings"]["folders"]["roms"] == f"{CARD}/ROMs"


def test_an_apps_own_folder_and_a_storage_of_your_own():
    user = {"device": {"storage": "/storage/emulated/0/Emulation"},
            "apps": {"ppsspp": {"settings": {"folders": {"roms": "Card: /Games/PSP/ "}}}}}
    got = merged(user)[0]
    assert got.values["apps"]["ppsspp"]["settings"]["folders"]["roms"] == f"{CARD}/Games/PSP"
    assert got.values["settings"]["folders"]["roms"] == "ROMs"  # the others stay under device.storage
    assert got.values["device"]["storage"] == "/storage/emulated/0/Emulation"


def test_the_card_is_asked_for_once_and_only_when_a_folder_is_on_it():
    assert merged(ON_CARD)[1].commands.count(ASK) == 1
    plain, device = merged({"settings": {"folders": {"roms": f"{CARD}/ROMs"}}})
    assert ASK not in device.commands and plain.on_card == {}


def root(volumes):
    return card_root(carded(volumes, kind=FakeDevice), "library.artwork (card)", "set library.artwork to internal")


GONE = "public:8,1 removed null\npublic:8,17 bad_removal 5678-EF01\n"


@pytest.mark.parametrize("volumes", [ONE, ONE.replace("mounted", "mounted_ro"), ONE + GONE, "Volumes:\nprivate mounted null\n" + ONE])
def test_the_one_volume_there_is_the_card(volumes):
    assert root(volumes) == CARD


NO_FOLDER = "Android has this device's SD card as {}, with no folder reap can use"


@pytest.mark.parametrize("volumes, why, do", [
    ("", "this device has no SD card", "Put a card in"),
    (GONE, "this device has no SD card", "Put a card in"),
    ("private mounted null\n", "this device has no SD card", "Put a card in"),  # a card adopted as internal storage
    ("public:179,1 unmountable null\n", NO_FOLDER.format("unmountable"), "Put a card in"),
    ("public:179,1 ejecting 1234-ABCD\n", NO_FOLDER.format("ejecting"), "Put a card in"),
    ("public:179,1 mounted null\n", NO_FOLDER.format("mounted"), "Put a card in"),
    ("public:179,1 mounted \n", NO_FOLDER.format("mounted"), "Put a card in"),
    (TWO, "this device has 2 removable volumes, /storage/1234-ABCD and /storage/5678-EF01, and reap doesn't guess", "take one out"),
    ("public:179,1 checking 1234-ABCD\npublic:8,1 mounted 5678-EF01\n",
     "this device has 2 removable volumes, one that is checking and /storage/5678-EF01, and reap doesn't guess", "take one out"),
])
def test_no_one_card_is_a_problem_that_names_who_asked_and_what_else_to_do(volumes, why, do):
    with pytest.raises(ConfigError) as caught:
        root(volumes)
    assert str(caught.value).startswith(f"library.artwork (card): {why}")
    assert str(caught.value).endswith(f"{do}, or set library.artwork to internal")


def test_a_volume_android_gives_apps_no_folder_of_isnt_the_card():
    device = carded(kind=FakeDevice)
    device.remote_dirs.clear()
    with pytest.raises(ConfigError, match=f"library.artwork: there is no {CARD}, though Android has that volume mounted"):
        card_root(device, "library.artwork", "set it to internal")


def test_without_a_card_each_folder_written_with_card_is_named():
    with pytest.raises(ConfigError) as caught:
        merged(ON_CARD, "")
    assert str(caught.value).startswith("settings.folders.roms (card:ROMs), settings.folders.system_files (card:BIOS): ")
    assert str(caught.value).endswith("or give the folder another path in a profile for this device")


def test_a_profile_for_the_device_without_a_card_takes_the_folders_off_it():
    here = {"name": "no card", "match": {"serial": "THOR0001"}, "settings": {"folders": {"roms": "ROMs", "system_files": "BIOS"}}}
    got, device = merged({**ON_CARD, "profiles": [here]}, "")
    assert got.values["settings"]["folders"]["roms"] == "ROMs" and ASK not in device.commands


def workspace(tmp_path, folders=FOLDERS):
    (tmp_path / "config.yaml").write_text(CONFIG + folders, encoding="utf-8")
    return tmp_path


def test_config_show_has_the_path_and_what_you_wrote(tmp_path):
    code, text = run(workspace(tmp_path), ["config", "show"], carded(), web())
    [row] = [line for line in text.splitlines() if line.startswith("settings.folders.roms ")]
    assert code == 0 and row.split(None, 1)[1] == f"{CARD}/ROMs (card:ROMs)  config.yaml top level"


def test_plan_says_exactly_what_it_says_with_the_whole_path_and_where_it_is_from(tmp_path):
    whole = FOLDERS.replace("card:", f"{CARD}/")
    for command in ("plan", "by-hand"):
        _, plain = run(workspace(tmp_path, whole), [command], carded(), web())
        code, text = run(workspace(tmp_path), [command], carded(), web())
        said = [line for line in text.splitlines() if "from card:" in line]
        assert [line.strip().removeprefix("note").strip() for line in said] == [
            f"settings.folders.roms is {CARD}/ROMs, from card:ROMs", f"settings.folders.system_files is {CARD}/BIOS, from card:BIOS"]
        assert [line for line in text.splitlines() if line not in said] == plain.splitlines()
        assert f"{CARD}/ROMs" in plain


@pytest.mark.parametrize("volumes", ["", TWO])
def test_without_one_card_nothing_is_applied(tmp_path, volumes):
    device = carded(volumes)
    code, text = run(workspace(tmp_path), ["plan"], device, web())
    assert code == 1 and "problem" in text and "settings.folders.roms (card:ROMs)" in text and "planning stopped" in text
    code, _text = run(tmp_path, ["apply", "--yes"], device, web())
    assert code == 1 and device.installed == [] and not [each for each in device.commands if each.startswith("mkdir")]
    assert run(tmp_path, ["config", "show"], device, web())[0] == 1


def test_one_config_for_every_device_and_one_without_a_card_stops_alone(tmp_path):
    others = [carded("public:179,1 mounted 9ABC-0123\n", "FAKE2", "THOR0002"), carded("", "FAKE3", "THOR0003")]
    code, text = run(workspace(tmp_path), ["plan", "--all"], [carded(), *others], web())
    first, second, third = text.split("THOR000")[1:]
    assert code == 1 and f"pick {CARD}/ROMs/psp" in first and "pick /storage/9ABC-0123/ROMs/psp" in second
    assert "this device has no SD card" in third and "pick" not in third
