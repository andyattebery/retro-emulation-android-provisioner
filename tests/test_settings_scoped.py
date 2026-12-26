"""Which systems' folders an app is asked for (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for), from the
config and the folder table alone, and which files a mapping writes."""

from reap.appdata import Binds, Mapping
from reap.settings.scoped import _system_folders, _written

STORAGE = "/storage/emulated/0"
TABLE = {"nintendo_gamecube": "gc", "nintendo_wii": "wii", "sony_playstation": "psx"}
VALUES = {"systems": {
    "nintendo_wii": {"enabled": True, "emulator": "dolphin"},
    "nintendo_gamecube": {"enabled": True, "emulator": "dolphin"},
    "sony_playstation": {"enabled": False, "emulator": "duckstation"},
    "made_up": {"enabled": True, "emulator": "dolphin"},
}}


def test_an_apps_enabled_systems_each_with_its_folder_under_a_root():
    assert list(_system_folders(VALUES, TABLE, "dolphin", f"{STORAGE}/BIOS").items()) == [  # the config's order, any root
        ("nintendo_wii", f"{STORAGE}/BIOS/wii"), ("nintendo_gamecube", f"{STORAGE}/BIOS/gc"),
    ]  # made_up isn't in the table
    assert _system_folders(VALUES, TABLE, "duckstation", STORAGE) == {} == _system_folders(VALUES, TABLE, "esde", STORAGE)


def test_the_file_of_by_hand_binds_isnt_one_the_mapping_writes():
    def written(**how):
        return _written(Mapping("fakeapp", None, {}, binds=Binds("pad.cfg", "keycode", {"south": ["a"]}, **how)))

    assert written() == {"pad.cfg"} and written(route="by_hand", where="Pad") == set()
