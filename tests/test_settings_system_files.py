"""System files (docs/topics/writing.md#system-files) in the settings step: what each app is asked for, given or warned
about, on a made-up Retroid Pocket Nova whose files live in `remote_files`."""

import shutil

import pytest

from reap.appdata import Alternative, Apps, Build, Facts, Place, Source, StoredScan, data_dir, save_stored
from reap.errors import DeviceError
from reap.run import Outcome
from reap.settings.step import SettingsStep
from tests.test_settings_step import (
    STORAGE, bench, by_hand_line, enabled, install, nova_device, planned, rom_bench,
)

BIOS = f"{STORAGE}/BIOS"


def bios_line(app, folder, where):
    return by_hand_line(app, folder, where).replace("folders.roms", "folders.system_files")


@pytest.mark.parametrize("app, config, folder, where", [
    ("duckstation", enabled("sony_playstation"), f"{BIOS}/sony_playstation", "DuckStation"),
    ("nethersx2", enabled(sony_playstation_2="nethersx2"), f"{BIOS}/sony_playstation_2", "NetherSX2"),
    ("duckstation", enabled("sony_playstation") + "settings: {folders: {system_files: /storage/1234-ABCD/BIOS}}\n",
     "/storage/1234-ABCD/BIOS/sony_playstation", "DuckStation"),  # a card, with saves left on internal storage
    ("duckstation", enabled("sony_playstation") + "apps: {duckstation: {settings: {folders: {system_files: Mine}}}}\n",
     f"{STORAGE}/Mine/sony_playstation", "DuckStation"),  # set for one app, it still has a folder for each system
    ("duckstation", "apps: {duckstation: {install: true}}\n", BIOS, "DuckStation"),  # it runs no enabled system
])
def test_an_app_set_by_hand_names_its_systems_own_folder(tmp_path, app, config, folder, where):
    b = rom_bench(tmp_path, app, config)
    assert bios_line(app, folder, where) in b.step.plan(b.run, b.earlier).lines


# What a mapping says each place takes: here, a stand-in for ARMSX2, whose setup copies a BIOS out of the folder you pick.

MIB = 1 << 20
PS2 = enabled("sony_playstation_2")
PS2_BIOS = f"{BIOS}/sony_playstation_2"
OWN = f"{STORAGE}/Android/data/org.example.armsx2/files/bios"
ASKED = f"  {'pick':<16} {'armsx2':<14} pick {PS2_BIOS} on the BIOS page of its setup"
ASK = """system_files:
  bios:
    ask: on the BIOS page of its setup
    systems: {sony_playstation_2: {needs: [[{range: [4194304, 8388608]}]], source: "BiosTools.cpp:18"}}
"""


def system_bench(tmp_path, app, places, block, config, files=(), first_run="nothing", outcome="unchanged"):
    """`app` with `places` and a mapping holding `block`, on scoped storage with the controller mode set, and `files`,
    each path with its size. `outcome="install"`: planned for install and not on the device yet."""
    apps_dir = tmp_path / "data" / "apps"
    apps_dir.mkdir(parents=True)
    shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
    package = f"org.example.{app}"
    facts = Facts(Build(package, None, 34), "1.0", places, None, ())
    save_stored(apps_dir, StoredScan(app, Source("r", "v1", "c"), facts))
    (apps_dir / f"{app}.yaml").write_text(
        "reviewed: {release: v1, commit: c, version: '1.0'}\n"
        f"first_run: {{asks: {first_run}, checked_on: '1.0'}}\nsettings: {{}}\n{block}")
    dev = nova_device()
    dev.switch = "1"
    if outcome == "unchanged":
        install(dev, package, 34, "1.0", uid=10160)
    dev.remote_files.update({path: bytes(size) for path, size in dict(files).items()})
    step = SettingsStep(apps=Apps(apps_dir))
    return bench(tmp_path, dev, [planned(tmp_path, app, package, outcome=outcome, target_sdk=34, permissions=())], config=config, step=step)


def ps2_bench(tmp_path, files=(), config=PS2, **kwargs):
    places = {"bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),))}
    return system_bench(tmp_path, "armsx2", places, ASK, config, files, **kwargs)


def of(plan, *actions):
    """The plan's lines with one of `actions`, but for the one on closing apps."""
    return [line for line in plan.lines if line.split()[0] in actions and "closes" not in line]


def warned(app, text):
    return f"  {'warning':<16} {app:<14} {text}"


def test_a_place_only_the_app_fills_is_asked_for_on_every_run_until_a_file_is_there(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/SCPH-90001.BIN": 4 * MIB, f"{PS2_BIOS}/SCPH-90001.MEC": 4})
    for _run in range(2):  # listed again though it's recorded: reap can see it isn't done
        plan = b.step.plan(b.run, b.earlier)
        assert of(plan, "pick", "warning") == [ASKED] and plan.changes
        assert Outcome(True, f"armsx2: {ASKED.split('armsx2')[1].strip()}", pending=True) in b.step.apply(b.run, plan, b.earlier)
    b.dev.remote_files[f"{OWN}/SCPH-90001.BIN"] = bytes(4 * MIB)  # you did it
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick", "warning") == [] and not plan.changes
    assert not any("expects its system files" in note for note in plan.notes)


@pytest.mark.parametrize("files", [
    {},
    {f"{PS2_BIOS}/SCPH-90001.MEC": 4, f"{PS2_BIOS}/scph5501.bin": 512 * 1024},  # no file of a PS2 BIOS's size
    {f"{PS2_BIOS}/old/SCPH-90001.BIN": 4 * MIB},  # the app takes only what's at the top of the folder you pick
    {f"{PS2_BIOS}/.trashed-SCPH-90001.BIN": 4 * MIB},
])
def test_a_system_with_nothing_that_meets_its_need_is_a_warning_and_no_change(tmp_path, files):
    plan = (b := ps2_bench(tmp_path, files)).step.plan(b.run, b.earlier)
    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {PS2_BIOS} or {OWN}"
    assert of(plan, "pick", "warning") == [warned("armsx2", lacks)]
    assert not plan.changes and not plan.failed and b.step.apply(b.run, plan, b.earlier) == []


def test_a_system_files_folder_on_a_card_is_read_there(tmp_path):
    card = "/storage/1234-ABCD/BIOS"
    b = ps2_bench(tmp_path, {f"{card}/sony_playstation_2/bios.bin": 4 * MIB}, PS2 + f"settings: {{folders: {{system_files: {card}}}}}\n")
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [ASKED.replace(BIOS, card)]


def test_a_system_that_is_not_enabled_is_not_mentioned(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB}, "apps: {armsx2: {install: true}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick", "warning") == [] and not any("system files" in note for note in plan.notes)


def test_a_folder_the_device_will_not_list_is_a_note(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB})

    def refuse(command):
        raise DeviceError("Permission denied")

    b.dev.on(f"find {BIOS} ", refuse)
    plan = b.step.plan(b.run, b.earlier)
    assert f"armsx2: can't list {BIOS}, so reap can't see the system files in it: Permission denied" in plan.notes
    assert of(plan, "pick", "warning") == [] and not plan.failed


def test_a_device_lost_while_reap_lists_your_files_stops_the_plan_and_fails_the_app(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB})
    plan = b.step.plan(b.run, b.earlier)

    def lost(command):
        raise DeviceError("device offline")

    b.dev.on("true", lost)
    b.dev.on(f"find {BIOS} ", lost)
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(False, "armsx2: device offline")]
    with pytest.raises(DeviceError, match="device offline"):  # the pipeline then stops this device's plan
        b.step.plan(b.run, b.earlier)


def test_your_folder_for_a_system_is_found_in_any_case(tmp_path):
    b = ps2_bench(tmp_path, {f"{BIOS}/Sony_PlayStation_2/bios.bin": 4 * MIB})
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [ASKED]


def test_an_app_set_by_hand_is_warned_about_by_your_folder_alone(tmp_path):
    b = rom_bench(tmp_path, "duckstation", enabled("sony_playstation"))
    folder = f"{BIOS}/sony_playstation"
    lacks = f"sony_playstation may not work without a file of 512 KiB: none in {folder}"
    assert warned("duckstation", lacks) in b.step.plan(b.run, b.earlier).lines
    b.dev.remote_files[f"{folder}/SCPH1001.BIN"] = bytes(512 * 1024)
    assert of(b.step.plan(b.run, b.earlier), "warning") == []
