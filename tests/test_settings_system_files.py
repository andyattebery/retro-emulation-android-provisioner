"""System files (docs/topics/writing.md#system-files) in the settings step: what each app is asked for, given or warned
about, on a made-up Retroid Pocket Nova whose files live in `remote_files`."""

import pytest

from tests.test_settings_step import STORAGE, by_hand_line, enabled, rom_bench

BIOS = f"{STORAGE}/BIOS"


def bios_line(app, folder, where):
    return by_hand_line(app, folder, where).replace("folders.roms", "folders.system_files")


@pytest.mark.parametrize("app, config, folder, where", [
    ("duckstation", enabled("sony_playstation"), f"{BIOS}/sony_playstation", "DuckStation"),
    ("nethersx2", enabled(sony_playstation_2="nethersx2"), f"{BIOS}/sony_playstation_2", "NetherSX2"),
    ("duckstation", enabled("sony_playstation") + "settings: {folders: {system_files: /storage/1234-ABCD/BIOS}}\n",
     "/storage/1234-ABCD/BIOS/sony_playstation", "DuckStation"),  # a card, with saves left on internal storage
    ("duckstation", "apps: {duckstation: {install: true}}\n", BIOS, "DuckStation"),  # it runs no enabled system
])
def test_an_app_set_by_hand_names_its_systems_own_folder(tmp_path, app, config, folder, where):
    b = rom_bench(tmp_path, app, config)
    assert bios_line(app, folder, where) in b.step.plan(b.run, b.earlier).lines
