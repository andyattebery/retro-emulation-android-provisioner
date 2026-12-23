"""What `reap plan` lists for ARMSX2: every setting by hand, the ROM folder to pick, and where the rest goes."""

import pytest

from reap.appdata import data_dir, load_mapping, load_model, load_stored
from reap.run import Outcome
from reap.settings.wanted import SWAP
from tests.test_settings_step import NO_FOLDERS, TREE, bench, install, nova_device, planned

ARMSX2 = "com.armsx2"
ALL_FILES = "android.permission.MANAGE_EXTERNAL_STORAGE"
STORAGE = "/storage/emulated/0"
OWN = f"{STORAGE}/Android/data/com.armsx2/files"


def armsx2_bench(tmp_path, app="install: true", config=None):
    dev = nova_device()
    dev.switch = "1"
    install(dev, ARMSX2, 37, "3.0.5", uid=10140)
    return bench(tmp_path, dev, [planned(tmp_path, "armsx2", ARMSX2, target_sdk=37, permissions=(ALL_FILES,))], config=config or f"apps: {{armsx2: {{{app}}}}}\n")


def test_a_first_plan_lists_each_hand_step_and_a_second_the_pick_alone(tmp_path):
    b = armsx2_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == [
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.menu: Settings > Hotkeys: Menu / Pause = select + west",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.save_state: Settings > Hotkeys: Quick Save State = select + r1",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.load_state: Settings > Hotkeys: Quick Load State = select + l1",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.fast_forward: Settings > Hotkeys: Fast Forward (toggle) = select + r2",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.exit: Settings > Hotkeys: Close Game & Quit = select + start",
        f"  {'by hand':<16} {'armsx2':<14} hotkeys.show_fps: Settings > Hotkeys: Cycle Perf Stats (OSD) = select + north",
        f"  {'by hand':<16} {'armsx2':<14} controls.layout: Settings > Controls > Button Mapping: Cross, Circle, Square, Triangle = Cross on the south button, Circle east, Square west, Triangle north",
        f"  {'pick':<16} {'armsx2':<14} pick /storage/emulated/0/ROMs as armsx2's roms folder",
    ]
    assert plan.notes == [
        f"armsx2 keeps its saves in {OWN}/memcards",
        f"armsx2 keeps its states in {OWN}/sstates",
    ]
    assert not plan.failed and not plan.problems
    b.step.apply(b.run, plan, b.earlier)
    assert b.step.plan(b.run, b.earlier).lines == plan.lines[-1:]  # reap can see it isn't made


def test_with_ps2_enabled_the_pick_is_its_own_folder(tmp_path):
    b = armsx2_bench(tmp_path, config="systems: {sony_playstation_2: {enabled: true}}\n")
    picks = [line for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")]
    assert len(picks) == 1 and f"pick {STORAGE}/ROMs/ps2 as armsx2's" in picks[0]


def test_none_asks_for_no_pick(tmp_path):
    b = armsx2_bench(tmp_path, config="systems: {sony_playstation_2: {enabled: true}}\n" + NO_FOLDERS)
    plan = b.step.plan(b.run, b.earlier)
    assert not [line for line in plan.lines if line.startswith("  pick ")]
    assert plan.notes == []  # nor does it say where the saves and states stay


def holding(b, *folders):
    """Each of these folders of shared storage is there, and ARMSX2 holds Android's grant on it."""
    b.dev.remote_dirs.update(f"{STORAGE}/{folder}" for folder in folders)
    b.dev.grant_table = "  * UID 10140 holds:\n" + "".join(f"    UriPermission{{1a2b {TREE}primary%3A{f.replace('/', '%2F')} [user 0]}}\n" for f in folders)


PS2 = "systems: {sony_playstation_2: {enabled: true}}\n"


@pytest.mark.parametrize("config, picked, listed", [
    (PS2, (), 1), (PS2, ("ROMs/psx",), 1), (PS2, ("ROMs/ps2",), 0), (PS2, ("roms/PS2",), 0),
    (PS2 + "device: {storage: /sdcard}\n", ("ROMs/ps2",), 0),  # another name for the same storage
])
def test_a_pick_is_listed_until_the_app_holds_it(tmp_path, config, picked, listed):
    b = armsx2_bench(tmp_path, config=config)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    if picked:
        holding(b, *picked)
    plan = b.step.plan(b.run, b.earlier)
    assert len([line for line in plan.lines if line.startswith("  pick ")]) == listed
    assert plan.changes == bool(listed)


@pytest.mark.parametrize("config, picked, says", [
    (PS2, ("ROMs/psx",), " (it has ROMs/psx)"), (PS2, ("ROMs",), " (it has ROMs)"), (PS2, ("Emulators/ARMSX2",), ""), (PS2, (), ""),
    (PS2, ("ROMs/psx", "roms"), " (it has ROMs and ROMs/psx)"),
    (PS2 + "apps: {armsx2: {settings: {folders: {roms: ROMs/ps2}}}}\n", ("ROMs/ps2/psx", "ROMs"),  # a folder set for it alone
     " (it has ROMs and ROMs/ps2/psx)"),
])
def test_a_wrong_folder_is_named(tmp_path, config, picked, says):
    b = armsx2_bench(tmp_path, config=config)
    if picked:
        holding(b, *picked)
    for has in (says, ""):
        (line,) = [line for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")]
        assert line.endswith(f"pick {STORAGE}/ROMs/ps2 as armsx2's roms folder{has}")
        b.dev.remote_dirs.clear()  # Android keeps a grant on a folder that isn't there any more


def test_the_brackets_are_not_in_what_is_recorded(tmp_path):
    b = armsx2_bench(tmp_path, config=PS2)
    holding(b, "ROMs/psx")
    pick = f"pick {STORAGE}/ROMs/ps2 as armsx2's roms folder"
    assert Outcome(True, f"armsx2: {pick}", pending=True) in b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert b.run.state.listed("armsx2")["folders.roms.sony_playstation_2"] == pick


def test_a_data_folder_is_a_pick_until_it_is_granted(tmp_path):
    b = armsx2_bench(tmp_path, "install: true, data_folder: Emulators/ARMSX2")
    plan = b.step.plan(b.run, b.earlier)
    assert f"  {'pick':<16} {'armsx2':<14} pick {STORAGE}/Emulators/ARMSX2 as armsx2's data folder" in plan.lines
    assert f"armsx2 keeps its saves in {OWN}/memcards" in plan.notes


def test_a_picked_data_folder_takes_the_saves_and_states_but_not_the_bios(tmp_path):
    b = armsx2_bench(tmp_path, config="systems: {sony_playstation_2: {enabled: true}}\n")
    holding(b, "BIOS/sony_playstation_2", "ROMs/ps2", "Emulators/ARMSX2")
    b.dev.remote_files[f"{STORAGE}/Emulators/ARMSX2/PCSX2-Android.ini"] = b"[Folders]\nBios = bios\n"
    plan = b.step.plan(b.run, b.earlier)
    assert not [line for line in plan.lines if line.startswith("  pick ")]
    assert plan.notes == [
        f"armsx2 keeps its saves in {STORAGE}/Emulators/ARMSX2/memcards",
        f"armsx2 keeps its states in {STORAGE}/Emulators/ARMSX2/sstates",
    ]
    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {STORAGE}/BIOS/sony_playstation_2 or {OWN}/bios"
    assert f"  {'warning':<16} {'armsx2':<14} {lacks}" in plan.lines


def test_the_layout_texts_follow_the_default_binds_and_the_swap(tmp_path):
    """`xbox` is what ARMSX2's defaults give on a pad that sends A from south; `nintendo` is that with the pairs swapped."""
    apps = data_dir() / "apps"
    defaults = {key.label: key.default for key in load_stored(apps, "armsx2").facts.keys if key.key[0].startswith("pad.map.")}
    slots = load_model(data_dir() / "models", "rp5").controller.arrangements["xbox"].slots
    position = {str(slots[name].key): name for name in ("south", "east", "west", "north")}
    places = [(name, position[defaults[name]]) for name in ("Cross", "Circle", "Square", "Triangle")]

    def text(pairs):
        (first, where), *rest = pairs
        return f"{first} on the {where} button, " + ", ".join(f"{name} {place}" for name, place in rest)

    assert dict(load_mapping(apps, "armsx2").settings["controls.layout"].values) == {
        "xbox": text(places), "nintendo": text([(name, SWAP[place]) for name, place in places]),
    }


def test_its_bios_is_asked_for_in_its_setup_until_one_is_there(tmp_path):
    b = armsx2_bench(tmp_path, config="systems: {sony_playstation_2: {enabled: true}}\n")
    yours, theirs = f"{STORAGE}/BIOS/sony_playstation_2", f"{OWN}/bios"

    def said():
        return [line for line in b.step.plan(b.run, b.earlier).lines if yours in line]

    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {yours} or {theirs}"
    assert said() == [f"  {'warning':<16} {'armsx2':<14} {lacks}"]
    b.dev.remote_files[f"{yours}/SCPH-90001.BIN"] = bytes(4 << 20)
    for _run in range(2):  # reap can see it isn't done, so it's listed again
        assert said() == [f"  {'pick':<16} {'armsx2':<14} pick {yours} on the BIOS page of ARMSX2's setup"]
        b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    b.dev.remote_files[f"{theirs}/SCPH-90001.BIN"] = bytes(4 << 20)
    assert said() == []
