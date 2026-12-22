"""Which systems' folders an app is asked for (docs/topics/writing.md#the-rom-folder-an-app-is-asked-for), from the
config and the folder table alone."""

from reap.settings.scoped import _rom_folders, _system_folders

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


def test_the_rom_folders_are_the_systems_own_unless_the_app_sets_one():
    def folders(value, where, app="dolphin", storage=STORAGE):
        return _rom_folders(VALUES, {"folders.roms": (value, where)}, TABLE, app, storage)

    assert list(folders("ROMs/", "settings", storage=f"{STORAGE}/").values()) == [f"{STORAGE}/ROMs/wii", f"{STORAGE}/ROMs/gc"]
    assert list(folders("/storage/1234-ABCD/Games", "settings").values())[0] == "/storage/1234-ABCD/Games/wii"
    assert folders("ROMs", "apps.dolphin.settings") == {}  # as you wrote it
    assert folders("ROMs", "settings", app="esde") == {}  # it runs no system
