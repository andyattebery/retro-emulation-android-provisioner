"""System files (docs/topics/writing.md#system-files) in the settings step: what each app is asked for, given or warned
about, on a made-up Retroid Pocket Nova whose files live in `remote_files`."""

import shutil
from dataclasses import replace
from urllib.parse import quote

import pytest

from reap.appdata import Alternative, Apps, BiosFile, Build, Facts, Key, Mover, Place, Source, StoredScan, data_dir, save_stored
from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import Outcome
from reap.settings import step as step_module
from reap.settings.step import CLOSE_WAIT, LAUNCH_WAIT, SettingsStep
from reap.settings.system_files import _tree
from tests.test_settings_step import (
    CFG, CFG_PATH, READ, RETROARCH, SNES, STORAGE, TREE, WRITE, bench, by_hand_line, enabled, install, nova_device, planned,
    rom_bench,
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


def system_bench(tmp_path, app, places, block, config, files=(), first_run="nothing", outcome="unchanged", keys=(),
                 legacy=False, move_files=False):
    """`app` with `places` and a mapping holding `block`, on scoped storage with the controller mode set, and `files`,
    each path with its size. `outcome="install"`: planned for install and not on the device yet. `keys`: those
    its settings files hold. `legacy`: with the storage permission instead, so it can use a folder of yours."""
    apps_dir = tmp_path / "data" / "apps"
    apps_dir.mkdir(parents=True)
    shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
    package, sdk, granted = f"org.example.{app}", 28 if legacy else 34, (READ, WRITE) if legacy else ()
    facts = Facts(Build(package, None, sdk), "1.0", places, None, keys)
    save_stored(apps_dir, StoredScan(app, Source("r", "v1", "c"), facts))
    (apps_dir / f"{app}.yaml").write_text(
        "reviewed: {release: v1, commit: c, version: '1.0'}\n"
        f"first_run: {{asks: {first_run}, checked_on: '1.0'}}\nsettings: {{}}\n{block}")
    dev = nova_device()
    dev.switch = "1"
    if outcome == "unchanged":
        install(dev, package, sdk, "1.0", granted=granted, uid=10160)
    dev.remote_files.update({path: bytes(size) for path, size in dict(files).items()})
    step = SettingsStep(apps=Apps(apps_dir), move_files=move_files)
    return bench(tmp_path, dev, [planned(tmp_path, app, package, outcome=outcome, target_sdk=sdk, permissions=granted)], config=config, step=step)


def ps2_bench(tmp_path, files=(), config=PS2, at=("app_external", "bios"), block=ASK, **kwargs):
    places = {"bios": Place("folder", purpose="bios", at=(Alternative(*at),))}
    return system_bench(tmp_path, "armsx2", places, block, config, files, **kwargs)


def of(plan, *actions):
    """The plan's lines with one of `actions`, but for the one on closing apps."""
    return [line for line in plan.lines if line.split()[0] in actions and "closes" not in line]


def warned(app, text):
    return f"  {'warning':<16} {app:<14} {text}"


def closes(plan):
    """The apps the plan says it closes, in its words."""
    return [line.split("closes ")[1].split(":")[0] for line in plan.lines if "writing settings closes " in line]


def refuse(command):
    raise DeviceError("Permission denied")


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
    {f"{PS2_BIOS}/.trashed-SCPH-90001.BIN": 4 * MIB},
])
def test_a_system_with_nothing_that_meets_its_need_is_a_warning_and_no_change(tmp_path, files):
    plan = (b := ps2_bench(tmp_path, files)).step.plan(b.run, b.earlier)
    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {PS2_BIOS} or {OWN}"
    assert of(plan, "pick", "warning") == [warned("armsx2", lacks)]
    assert not plan.changes and not plan.failed and b.step.apply(b.run, plan, b.earlier) == []


def would_do(folder, *files):
    """How the warning ends for files of yours in a deeper folder than the app looks in: each by its path, and by where it would do."""
    return "".join(f"; {folder}/{deep} would do as {folder}/{place}" for deep, place in files)


@pytest.mark.parametrize("files, named", [
    ({"SCPH-90001/SCPH-90001.bin": 4 * MIB, "SCPH-90001/SCPH-90001.nvm": 1024}, ["SCPH-90001/SCPH-90001.bin"]),
    ({"a/b/x.bin": 4 * MIB, "x.bin": 5, "a/y.bin": 0, "a/z.bin": 9 * MIB}, ["a/b/x.bin"]),  # the one at the top is no good
    ({f"{n}/{n}.bin": 4 * MIB for n in (4, 3, 2, 1)}, ["1/1.bin", "2/2.bin", "3/3.bin"]),
    ({f"all/{n}.bin": 4 * MIB for n in (2, 1)}, ["all/1.bin", "all/2.bin"]),
])
def test_a_needed_file_in_a_deeper_folder_is_named_with_where_it_would_do(tmp_path, files, named):
    """The app takes only what's at the top of the folder you pick."""
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/{name}": size for name, size in files.items()})
    plan = b.step.plan(b.run, b.earlier)
    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {PS2_BIOS} or {OWN}"
    assert of(plan, "pick", "warning")[-1:] == [warned("armsx2", lacks + would_do(PS2_BIOS, *((name, name.split("/")[-1]) for name in named)))]
    assert of(plan, "pick") == [] and not plan.changes


def test_a_system_files_folder_on_a_card_is_read_there(tmp_path):
    card = "/storage/1234-ABCD/BIOS"
    b = ps2_bench(tmp_path, {f"{card}/sony_playstation_2/bios.bin": 4 * MIB}, PS2 + f"settings: {{folders: {{system_files: {card}}}}}\n")
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [ASKED.replace(BIOS, card)]


def test_a_system_that_is_not_enabled_is_not_mentioned(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB}, "apps: {armsx2: {install: true}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick", "warning") == [] and not any("system files" in note for note in plan.notes)
    assert not any(command.startswith("find ") for command in b.dev.commands)  # nor looked for


def test_a_folder_the_device_will_not_list_is_a_note(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB})
    b.dev.on(f"find {BIOS} ", refuse)
    plan = b.step.plan(b.run, b.earlier)
    assert f"armsx2: can't list {BIOS}, so reap can't see the system files in it: Permission denied" in plan.notes
    assert of(plan, "pick", "warning") == [] and not plan.failed


@pytest.mark.parametrize("yours", [{}, {f"{PS2_BIOS}/bios.bin": 4 * MIB}])
def test_an_app_folder_the_device_will_not_list_is_a_note_and_no_more(tmp_path, yours):
    b = ps2_bench(tmp_path, {**yours, f"{OWN}/bios.bin": 4 * MIB})  # reap can't tell the app has one
    b.dev.on(f"find {OWN} ", refuse)
    plan = b.step.plan(b.run, b.earlier)
    assert f"armsx2: can't list {OWN}, so reap can't see the system files in it: Permission denied" in plan.notes
    assert of(plan, "pick", "warning") == [] and not plan.changes and not plan.failed


# Two files needed, each of 2 bytes.
BOTH = """system_files:
  bios:
    ask: on the BIOS page of its setup
    systems: {sony_playstation_2: {needs: [[{name: a.bin, sizes: [2]}], [{name: b.bin, sizes: [2]}]], source: x}}
"""


@pytest.mark.parametrize("files", [
    {f"{OWN}/a.bin": 2, f"{PS2_BIOS}/b.bin": 2},
    {f"{OWN}/a.bin": 2, f"{PS2_BIOS}/a.bin": 1, f"{PS2_BIOS}/b.bin": 2},  # your bad copy of one the app has
    {f"{OWN}/a.bin": 1, f"{PS2_BIOS}/a.bin": 2, f"{PS2_BIOS}/b.bin": 2},  # its bad copy of one you have
])
def test_a_need_met_by_the_app_and_you_together_is_a_pick_until_the_app_holds_it_all(tmp_path, files):
    b = ps2_bench(tmp_path, files, block=BOTH)
    for _run in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert of(plan, "pick", "warning") == [ASKED]
        b.step.apply(b.run, plan, b.earlier)
    b.dev.remote_files.update({f"{OWN}/a.bin": bytes(2), f"{OWN}/b.bin": bytes(2)})
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == []


def test_only_what_neither_the_app_nor_you_have_is_warned_about(tmp_path):
    b = ps2_bench(tmp_path, {f"{OWN}/a.bin": 2}, block=BOTH)
    lacks = f"sony_playstation_2 may not work without b.bin of 2 bytes: none in {PS2_BIOS} or {OWN}"
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [warned("armsx2", lacks)]


def test_a_warning_names_each_group_the_subfolder_and_the_hint(tmp_path):
    needs = "[[{name: a.bin, sizes: [8208]}, {name: b.bin}], [{name: c.bin}]]"
    entry = f"{{needs: {needs}, source: x, hint: its website has them, from: sub}}"
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/c.bin": 1}, block=f"system_files: {{bios: {{ask: in it, systems: {{sony_playstation_2: {entry}}}}}}}\n")
    lacks = (f"sony_playstation_2 may not work without a.bin of 8208 bytes or b.bin and c.bin: none in {PS2_BIOS}/sub or {OWN};"
             " its website has them")
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [warned("armsx2", lacks)]


def test_hidden_files_and_those_in_a_hidden_folder_are_passed_over(tmp_path):
    names = ("a.bin", "sub/b.bin", ".nomedia", ".thumbnails/a.bin", "sub/.old/b.bin", "sub/.old/older/b.bin")
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/{name}": 3 for name in names})
    assert _tree(b.dev, PS2_BIOS) == {"a.bin": 3, "sub/b.bin": 3}


def test_a_place_reap_can_not_see_is_asked_for_once(tmp_path):
    b = ps2_bench(tmp_path, {f"{PS2_BIOS}/bios.bin": 4 * MIB}, at=("private", "bios"))
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick", "warning") == [ASKED]
    b.step.apply(b.run, plan, b.earlier)
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == []


def test_a_folder_the_picker_refuses_is_a_note_and_not_a_pick(tmp_path):
    folder = f"{STORAGE}/Android/data/org.example.other/files/bios"  # another app's own, which adb can read
    config = PS2 + f"settings: {{folders: {{system_files: {folder}}}}}\n"
    b = ps2_bench(tmp_path, {f"{folder}/sony_playstation_2/bios.bin": 4 * MIB}, config)
    plan = b.step.plan(b.run, b.earlier)
    assert f"armsx2's bios folder can't be {folder}/sony_playstation_2: the picker refuses it" in plan.notes
    assert of(plan, "pick", "warning") == [] and not plan.changes and not plan.failed


def test_two_places_asked_for_one_system_are_each_listed_once(tmp_path):
    places = {name: Place("folder", purpose="bios", at=(Alternative("app_external", name),)) for name in ("bios", "bios_more")}
    block = "system_files:\n" + "".join(f"  {name}: {{ask: as its {name}, systems: {{sony_playstation_2: {{}}}}}}\n" for name in places)
    b = system_bench(tmp_path, "armsx2", places, block, PS2, {f"{PS2_BIOS}/bios.bin": 1})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "pick", "warning") == [f"  {'pick':<16} {'armsx2':<14} pick {PS2_BIOS} as its {name}" for name in places]
    b.step.apply(b.run, plan, b.earlier)
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == []


def test_where_a_system_files_place_was_found_is_recorded(tmp_path):
    picked = Place("folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker="nand.bin")
    b = system_bench(tmp_path, "melonds", {"bios_dsi": picked}, "", PS2, {f"{STORAGE}/Mine/nand.bin": 1})
    b.dev.grant_table = f"  * UID 10160 holds:\n    UriPermission{{1a2b {TREE}primary%3AMine [user 0]}}\n"
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert b.run.state.places_found("melonds") == {"bios_dsi": f"{STORAGE}/Mine"}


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
    lacks = f"sony_playstation may not work without a file of 512 KiB, 4089584 bytes or 4 MiB: none in {folder}"
    assert warned("duckstation", lacks) in b.step.plan(b.run, b.earlier).lines
    for size in (512 * 1024, 0x3E66F0, 4 * MIB):  # a PS1's, the PS3's, a PS2's
        b.dev.remote_files[f"{folder}/bios.bin"] = bytes(size)
        assert of(b.step.plan(b.run, b.earlier), "warning") == []


def test_an_app_set_by_hand_is_told_of_a_file_in_a_deeper_folder(tmp_path):
    b = rom_bench(tmp_path, "duckstation", enabled("sony_playstation"))
    folder = f"{BIOS}/sony_playstation"
    b.dev.remote_files[f"{folder}/US/scph5501.bin"] = bytes(512 * 1024)
    lacks = f"sony_playstation may not work without a file of 512 KiB, 4089584 bytes or 4 MiB: none in {folder}"
    assert of(b.step.plan(b.run, b.earlier), "warning") == [warned("duckstation", lacks + would_do(folder, ("US/scph5501.bin", "scph5501.bin")))]


# Copying: RetroArch, whose cores all look in one folder.

SYSTEM = f"{STORAGE}/RetroArch/system"
KIB = 1 << 10


def retro_bench(tmp_path, config, files=(), granted=(READ, WRITE)):
    """The shipped RetroArch, `granted` its storage, with `files`, each path with its size, or its bytes."""
    dev = nova_device()
    dev.switch = "1"
    install(dev, RETROARCH, 28, "1.22.2", granted=granted)
    dev.remote_files[CFG_PATH] = CFG
    dev.remote_files.update({path: data if isinstance(data, bytes) else bytes(data) for path, data in dict(files).items()})
    permissions = granted or ()
    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH, permissions=permissions)], config=config)


def copied(source, target, n, app="retroarch"):
    return f"  {'copy':<16} {app:<14} {n} file{'' if n == 1 else 's'} {source} -> {target}"


def test_your_files_are_copied_where_the_core_looks_and_a_second_plan_is_quiet(tmp_path):
    cd, sega = f"{BIOS}/sega_cd", enabled("sega_cd")
    b = retro_bench(tmp_path, sega, {f"{cd}/bios_CD_U.bin": 128 * KIB, f"{cd}/bios_CD_E.bin": 128 * KIB, f"{cd}/.nomedia": 0})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(cd, SYSTEM, 2)] and plan.changes
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(True, f"retroarch: copied 2 files from {cd} to {SYSTEM}") in outcomes
    files = b.dev.remote_files
    assert len(files[f"{SYSTEM}/bios_CD_U.bin"]) == len(files[f"{cd}/bios_CD_U.bin"]) == 128 * KIB  # yours stays
    assert f"{SYSTEM}/.nomedia" not in files and not any(path.endswith(".reap-tmp") for path in files)
    again = b.step.plan(b.run, b.earlier)
    assert of(again, "copy", "warning") == [] and not again.changes and not any("same file" in note for note in again.notes)


@pytest.mark.parametrize("system, files, targets", [
    ("cbs_colecovision", ["Machines/COL - ColecoVision/config.ini", "Machines/COL - ColecoVision/coleco.rom"], None),  # a tree stays one
    ("snk_neo_geo", ["neogeo.zip"], ["fbneo/neogeo.zip"]),
    ("snk_neo_geo", ["fbneo/neogeo.zip"], ["fbneo/neogeo.zip"]),  # already laid out as the core wants it
    ("snk_neo_geo_cd", ["neocd_z.rom", "extra/x.bin"], ["neocd/neocd_z.rom", "neocd/extra/x.bin"]),
    ("sega_saturn", ["mpr-17933.bin"], None),  # any of the names the core takes meets the need
])
def test_each_file_goes_where_its_core_looks(tmp_path, system, files, targets):
    b = retro_bench(tmp_path, enabled(system), {f"{BIOS}/{system}/{name}": 1 for name in files})
    plan = b.step.plan(b.run, b.earlier)
    folder = f"{SYSTEM}/{targets[0].split('/')[0]}" if targets else SYSTEM  # the core's own, where it has one
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/{system}", folder, len(files))]
    count = "1 file" if len(files) == 1 else f"{len(files)} files"
    assert Outcome(True, f"retroarch: copied {count} from {BIOS}/{system} to {folder}") in b.step.apply(b.run, plan, b.earlier)
    assert {f"{SYSTEM}/{name}" for name in targets or files} == {path for path in b.dev.remote_files if path.startswith(SYSTEM)}


@pytest.mark.parametrize("system, lacks", [
    ("sega_saturn", f"saturn_bios.bin, sega_101.bin or mpr-17933.bin: none in {BIOS}/sega_saturn or {SYSTEM}"),
    ("snk_neo_geo", f"neogeo.zip: none in {BIOS}/snk_neo_geo, {SYSTEM}/fbneo or {STORAGE}/ROMs/neogeo"),
    ("cbs_colecovision", "Machines/COL - ColecoVision/config.ini and Machines/COL - ColecoVision/coleco.rom: none in"
     f" {BIOS}/cbs_colecovision or {SYSTEM}; RetroArch's Online Updater > Core System Files Downloader > blueMSX.zip brings both"),
])
def test_a_core_with_nothing_that_meets_its_systems_need_is_a_warning(tmp_path, system, lacks):
    plan = (b := retro_bench(tmp_path, enabled(system))).step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [warned("retroarch", f"{system} may not work without {lacks}")]


COLECO = "Machines/COL - ColecoVision"


@pytest.mark.parametrize("system, files, named", [
    ("sega_cd", {"US/bios_CD_U.bin": 128 * KIB, "eu/BIOS_CD_E.BIN": 128 * KIB, "US/bios_CD_J.bin": 0}, [
        ("US/bios_CD_U.bin", "bios_CD_U.bin"), ("eu/BIOS_CD_E.BIN", "BIOS_CD_E.BIN")]),
    ("sega_saturn", {"jp/sega_101.bin": 512 * KIB, "jp/other.bin": 512 * KIB}, [("jp/sega_101.bin", "sega_101.bin")]),
    ("nintendo_famicom_disk_system", {"bios/disksys.rom": 8192, "raw/disksys.rom": 8208}, [("bios/disksys.rom", "disksys.rom")]),
    ("snk_neo_geo", {"fbneo/sets/neogeo.zip": 1}, [("fbneo/sets/neogeo.zip", "neogeo.zip")]),
    ("cbs_colecovision", {f"blueMSX/{COLECO}/config.ini": 5, f"blueMSX/{COLECO}/coleco.rom": 8192, "blueMSX/Machines/MSX/config.ini": 5}, [
        (f"blueMSX/{COLECO}/coleco.rom", f"{COLECO}/coleco.rom")]),  # one line for the tree
    ("cbs_colecovision", {f"{COLECO}/config.ini": 5, "coleco.rom": 8192, "COL - ColecoVision/coleco.rom": 8192}, []),  # none too deep
])
def test_a_core_is_said_to_miss_a_file_that_a_deeper_folder_of_yours_has(tmp_path, system, files, named):
    b = retro_bench(tmp_path, enabled(system), {f"{BIOS}/{system}/{name}": size for name, size in files.items()})
    for _run in range(2):  # what is there is copied, each file with its path, and it's still missed
        plan = b.step.plan(b.run, b.earlier)
        lacks, = [line for line in of(plan, "warning") if "may not work without" in line]
        before, *ends = lacks.split("; ")
        assert "none in" in before and "".join(f"; {end}" for end in ends if " would do as " in end) == would_do(f"{BIOS}/{system}", *named)
        assert not named or " would do as " in ends[-1]  # after what else the warning says
        b.step.apply(b.run, plan, b.earlier)
    for deep, place in named:  # moved as it says
        b.dev.remote_files[f"{BIOS}/{system}/{place}"] = b.dev.remote_files.pop(f"{BIOS}/{system}/{deep}")
    assert not named or lacks not in b.step.plan(b.run, b.earlier).lines


@pytest.mark.parametrize("beside", ["Games/neogeo.zip", "Games/neogeo/neogeo.zip"])
def test_a_rom_folder_set_for_the_app_is_looked_in_both_as_the_systems_and_as_the_one_that_holds_it(tmp_path, beside):
    config = enabled("snk_neo_geo") + "apps: {retroarch: {settings: {folders: {roms: Games}}}}\n"
    b = retro_bench(tmp_path, config, {f"{STORAGE}/{beside}": 1})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == []


@pytest.mark.parametrize("system, there", [
    ("sega_saturn", f"{SYSTEM}/sega_101.bin"),  # RetroArch has one
    ("snk_neo_geo", f"{STORAGE}/ROMs/neogeo/neogeo.zip"),  # beside the games
    ("snk_neo_geo", f"{SYSTEM}/neogeo.zip"),  # FBNeo looks at the top too
    ("snk_neo_geo", f"{SYSTEM}/fbneo/neogeo.zip"),
    ("nintendo_game_boy", None),  # it needs none
])
def test_a_need_already_met_or_none_at_all_is_silent(tmp_path, system, there):
    plan = (b := retro_bench(tmp_path, enabled(system), {there: 1} if there else {})).step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [] and not any("system files" in note for note in plan.notes)


def test_a_file_already_there_is_never_written_over(tmp_path):
    cd = f"{BIOS}/sega_cd"
    b = retro_bench(tmp_path, enabled("sega_cd"), {
        f"{cd}/bios_CD_U.bin": b"yours", f"{SYSTEM}/bios_CD_U.bin": b"older",  # the same size
        f"{cd}/bios_CD_E.bin": b"yours", f"{SYSTEM}/bios_CD_E.bin": b"another size"})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == []
    for name in ("bios_CD_U.bin", "bios_CD_E.bin"):
        note = f"retroarch: {SYSTEM}/{name} isn't the same file as {cd}/{name}; reap leaves it. Delete it to have yours copied"
        assert note in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"] == b"older"


def test_a_name_in_another_case_is_the_same_file_and_is_copied_as_the_core_writes_it(tmp_path):
    cd = f"{BIOS}/sega_cd"
    b = retro_bench(tmp_path / "yours", enabled("sega_cd"), {f"{cd}/BIOS_CD_U.BIN": 9})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(cd, SYSTEM, 1)]
    b.step.apply(b.run, plan, b.earlier)
    assert f"{SYSTEM}/bios_CD_U.bin" in b.dev.remote_files and not b.step.plan(b.run, b.earlier).changes
    b = retro_bench(tmp_path / "theirs", enabled("sega_cd"), {f"{cd}/bios_CD_U.bin": b"yours", f"{SYSTEM}/Bios_cd_u.bin": b"older"})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == []
    assert f"retroarch: {SYSTEM}/Bios_cd_u.bin isn't the same file as {cd}/bios_CD_U.bin; reap leaves it. Delete it to have yours copied" in plan.notes


def test_names_a_shell_would_trip_on_are_copied_and_compared(tmp_path):
    names = ["7800 BIOS (U).rom", "[BIOS] Atari Jaguar CD (World).j64", "it's & $HOME;.bin", "Pokémon.min", "line\u2028end.bin"]
    b = retro_bench(tmp_path, enabled("atari_7800"), {f"{BIOS}/atari_7800/{name}": 1 for name in names})
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert {f"{SYSTEM}/{name}" for name in names} == {path for path in b.dev.remote_files if path.startswith(SYSTEM)}
    again = b.step.plan(b.run, b.earlier)
    assert not again.changes and not any("same file" in note for note in again.notes)


def test_a_wrong_file_in_the_apps_folder_does_not_meet_the_need_and_keeps_yours_out(tmp_path):
    name = "nintendo_famicom_disk_system"
    b = retro_bench(tmp_path, enabled(name), {f"{BIOS}/{name}/disksys.rom": 8192, f"{SYSTEM}/disksys.rom": 100})
    plan = b.step.plan(b.run, b.earlier)
    lacks = f"{name} may not work without disksys.rom of 8 KiB or FdsBios.bin of 8 KiB: yours in {BIOS}/{name} isn't copied"
    assert of(plan, "copy", "warning") == [warned("retroarch", lacks)]
    assert any(note.endswith("reap leaves it. Delete it to have yours copied") for note in plan.notes)


def test_a_file_of_a_size_the_emulator_refuses_is_not_copied(tmp_path):
    fds = f"{BIOS}/nintendo_famicom_disk_system"
    b = retro_bench(tmp_path, enabled("nintendo_famicom_disk_system"), {f"{fds}/disksys.rom": 8208})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [
        warned("retroarch", f"{fds}/disksys.rom is 8208 bytes, not 8 KiB: not copied"),
        warned("retroarch", f"nintendo_famicom_disk_system may not work without disksys.rom of 8 KiB or FdsBios.bin of 8 KiB: yours in {fds} isn't copied"),
    ]


@pytest.mark.parametrize("top, theirs, deeper", [
    (8208, None, [("fixed/disksys.rom", "disksys.rom")]),  # with a header
    (0, None, [("fixed/disksys.rom", "disksys.rom")]),
    (8192, 100, []),  # yours is good, and the app's own is in its way: another copy of yours would be no help
])
def test_a_good_file_deeper_than_your_bad_one_is_named_too(tmp_path, top, theirs, deeper):
    name = "nintendo_famicom_disk_system"
    fds = f"{BIOS}/{name}"
    files = {f"{fds}/disksys.rom": top, f"{fds}/fixed/disksys.rom": 8192, **({f"{SYSTEM}/disksys.rom": theirs} if theirs else {})}
    b = retro_bench(tmp_path, enabled(name), files)
    lacks = f"{name} may not work without disksys.rom of 8 KiB or FdsBios.bin of 8 KiB: yours in {fds} isn't copied"
    assert of(b.step.plan(b.run, b.earlier), "warning")[-1] == warned("retroarch", lacks + would_do(fds, *deeper))


def test_reaps_own_copy_is_not_named_as_a_file_of_yours_that_would_do(tmp_path):
    cd, own = f"{BIOS}/sega_cd", f"{BIOS}/sega_cd/ra"  # RetroArch's folder, inside yours
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{cd}/x/bios_CD_U.bin": 9})
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{own}"\n'.encode()
    lacks = f"sega_cd may not work without bios_CD_U.bin, bios_CD_E.bin or bios_CD_J.bin: none in {cd} or {own}"
    for _run in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert of(plan, "warning") == [warned("retroarch", lacks + would_do(cd, ("x/bios_CD_U.bin", "bios_CD_U.bin")))]
        b.step.apply(b.run, plan, b.earlier)
    assert f"{own}/x/bios_CD_U.bin" in b.dev.remote_files


def test_two_systems_with_the_same_file_copy_it_once(tmp_path):
    both = {f"{BIOS}/{system}/neogeo.zip": b"zip" for system in ("arcade_finalburnneo", "snk_neo_geo")}
    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), both)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", f"{SYSTEM}/fbneo", 1)]
    b.step.apply(b.run, plan, b.earlier)
    again = b.step.plan(b.run, b.earlier)
    assert not again.changes and not any("same file" in note for note in [*plan.notes, *again.notes])


def test_a_file_that_comes_with_one_system_meets_anothers_need(tmp_path):
    config = "systems: {snk_neo_geo: {enabled: true}, arcade_finalburnneo: {enabled: true}}\n"  # Neo Geo first
    b = retro_bench(tmp_path, config, {f"{BIOS}/arcade_finalburnneo/neogeo.zip": 1})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", f"{SYSTEM}/fbneo", 1)]


def left_as_it_is(theirs, yours):
    return f"retroarch: {theirs} isn't the same file as {yours}; reap leaves it. Delete it to have yours copied"


def comes_later(yours, first):
    return f"retroarch: {yours} isn't copied: {first} goes to the same place, and comes first"


def about_files(plan):
    """The plan's notes on files that aren't copied."""
    return [note for note in plan.notes if "same" in note or "copied" in note]


def test_two_of_your_files_that_want_one_place_and_differ_are_a_note_on_every_run(tmp_path):
    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
    for name, other in (("size", b"longer"), ("bytes", b"yyy")):
        b = retro_bench(tmp_path / name, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: other})
        plan = b.step.plan(b.run, b.earlier)
        assert about_files(plan) == [comes_later(geo, arcade)]
        assert of(plan, "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", f"{SYSTEM}/fbneo", 1)]
        b.step.apply(b.run, plan, b.earlier)
        again = b.step.plan(b.run, b.earlier)
        assert not again.changes and about_files(again) == [comes_later(geo, arcade)]


def test_two_files_of_one_system_that_want_one_place_and_differ_are_a_note_on_every_run(tmp_path):
    laid_out, loose = f"{GEO}/fbneo/neogeo.zip", f"{GEO}/neogeo.zip"
    b = retro_bench(tmp_path, enabled("snk_neo_geo"), {laid_out: b"old"})
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    b.dev.remote_files[loose] = b"newer"  # added once the place was filled
    plan = b.step.plan(b.run, b.earlier)
    assert not plan.changes and about_files(plan) == [comes_later(loose, laid_out)]


def test_a_wrong_file_from_one_system_does_not_take_the_place_of_anothers_good_one(tmp_path):
    snes, sgb = f"{BIOS}/nintendo_snes/SGB1.sfc", f"{BIOS}/nintendo_super_game_boy/SGB1.sfc"
    both = enabled("nintendo_snes", "nintendo_super_game_boy")
    wrong = warned("retroarch", f"{snes} is 100 bytes, not 256 KiB: not copied")
    b = retro_bench(tmp_path / "both", both, {snes: 100, sgb: 256 * KIB})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/nintendo_super_game_boy", SYSTEM, 1), wrong]
    b = retro_bench(tmp_path / "wrong", both, {snes: 100})
    lacks = f"nintendo_super_game_boy may not work without SGB1.sfc of 256 KiB: none in {BIOS}/nintendo_super_game_boy or {SYSTEM}"
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [wrong, warned("retroarch", lacks)]


@pytest.mark.parametrize("theirs, first, second", [
    (b"xxx", False, True),  # the first of yours
    (b"yyy", True, False),  # the second
    (b"zzz", True, True),  # neither
])
def test_which_of_two_rivals_the_app_holds_decides_the_notes(tmp_path, theirs, first, second):
    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
    there = f"{SYSTEM}/fbneo/neogeo.zip"
    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: b"yyy", there: theirs})
    assert about_files(b.step.plan(b.run, b.earlier)) == [
        *([left_as_it_is(there, arcade)] if first else []), *([comes_later(geo, arcade)] if second else [])]


def test_only_the_file_the_plan_listed_is_copied_to_its_place(tmp_path):
    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: b"yyy"})
    plan = b.step.plan(b.run, b.earlier)
    del b.dev.remote_files[arcade]  # the plan said this one
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(False, f"retroarch: copying {geo}: not in the plan; run plan again") in outcomes
    assert f"{SYSTEM}/fbneo/neogeo.zip" not in b.dev.remote_files


@pytest.mark.parametrize("theirs", [bytes(9), b"another"])
def test_a_file_that_got_there_since_the_plan_is_left_and_said(tmp_path, theirs):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    plan = b.step.plan(b.run, b.earlier)
    b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"] = theirs
    why = "1 file the plan listed can't be copied now, or needn't be; run plan again"
    assert Outcome(False, f"retroarch: copying {BIOS}/sega_cd to {SYSTEM}: {why}") in b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"] == theirs


GEO = f"{BIOS}/snk_neo_geo"


@pytest.mark.parametrize("named", [GEO, f"{GEO}/", f"{BIOS}/SNK_Neo_Geo", GEO.replace(STORAGE, "/sdcard")])
def test_a_core_that_looks_in_your_folder_itself_is_given_nothing_twice(tmp_path, named):
    b = retro_bench(tmp_path, enabled("snk_neo_geo", "sega_cd"), {f"{GEO}/neogeo.zip": 3, f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{named}"\n'.encode()
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy") == [copied(f"{BIOS}/sega_cd", named.rstrip("/").replace("/sdcard", STORAGE), 1)]
    b.step.apply(b.run, plan, b.earlier)
    again = b.step.plan(b.run, b.earlier)
    assert of(again, "copy") == [] and not any("/fbneo" in path for path in b.dev.remote_files)
    assert not any("move its files" in note for note in plan.notes + again.notes)  # FinalBurn Neo has what it needs


def test_your_own_folder_without_the_cores_subfolder_is_said(tmp_path):
    own = f"{BIOS}/snk_neo_geo_cd"
    b = retro_bench(tmp_path, enabled("snk_neo_geo_cd"), {f"{own}/neocd_z.rom": 3})
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{own}"\n'.encode()
    said = f"retroarch: snk_neo_geo_cd's core looks in {own}/neocd, inside your own folder; move its files there"
    plan = b.step.plan(b.run, b.earlier)
    assert said in plan.notes and of(plan, "copy") == []
    b.dev.remote_files[f"{own}/neocd/neocd_z.rom"] = b.dev.remote_files.pop(f"{own}/neocd_z.rom")
    plan = b.step.plan(b.run, b.earlier)
    assert said not in plan.notes and of(plan, "copy") == []


@pytest.mark.parametrize("config, file, size", [
    ("systems: {nintendo_famicom_disk_system: {enabled: true, core: nestopia}}\n"  # a core the mapping has no sizes for
     "cores: {nestopia: {builds: [{id: nestopia}]}}\n", "nintendo_famicom_disk_system/disksys.rom", 8208),
    (SNES, "nintendo_snes/SGB1.sfc", 512 * KIB),  # Super Game Boy, which takes 256 KiB, isn't enabled
])
def test_only_what_is_enabled_says_which_sizes_are_wrong(tmp_path, config, file, size):
    b = retro_bench(tmp_path, config, {f"{BIOS}/{file}": size})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/{file.partition('/')[0]}", SYSTEM, 1)]


def test_nothing_is_copied_while_the_file_that_names_the_folder_cannot_be_read(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    read = b.dev.read

    def refused(path):
        if path == CFG_PATH:
            raise DeviceError("refused")
        return read(path)

    b.dev.read = refused
    plan = b.step.plan(b.run, b.earlier)
    assert plan.failed and of(plan, "copy", "warning") == []
    assert "retroarch: reap can't tell where its bios folder is, so no system files are copied to it" in plan.notes


def test_nothing_is_copied_to_an_app_folder_the_device_will_not_list(tmp_path):  # what is there can't be told
    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 9, f"{SYSTEM}/bios_CD_U.bin": 9, f"{BIOS}/sega_saturn/junk.bin": 1}
    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), files)
    listed = b.step.plan(b.run, b.earlier)
    b.dev.on(f"find {SYSTEM} ", refuse)
    plan = b.step.plan(b.run, b.earlier)
    assert of(listed, "copy", "warning") != [] == of(plan, "copy", "warning") and not plan.failed  # nor is Saturn's need judged
    note = f"retroarch: can't list {SYSTEM}, so reap can't see the system files in it: Permission denied"
    assert [each for each in plan.notes if "system files" in each] == [note]  # said once, though two systems' files go there
    b.step.apply(b.run, listed, b.earlier)
    assert [path for path in b.dev.remote_files if path.startswith(SYSTEM)] == [f"{SYSTEM}/bios_CD_U.bin"]


def test_a_place_in_an_app_folder_found_twice_says_so(tmp_path):
    data = Place("folder", purpose="data", at=(Alternative("none"),), moved_by=(Mover("first_run", to="app_external"), Mover("first_run", to="shared")), marker="m.ini")
    places = {"data": data, "bios": Place("folder", purpose="bios", at=(Alternative("data", "bios"),))}
    both = f"{STORAGE}/Android/data/org.example.flycast/files", STORAGE
    files = {f"{folder}/m.ini": 1 for folder in both} | {f"{BIOS}/sega_dreamcast/dc_boot.bin": 9}
    b = system_bench(tmp_path, "flycast", places, "system_files: {bios: {systems: {sega_dreamcast: {}}}}\n", enabled("sega_dreamcast"), files)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy") == [] and f"flycast's data is in {both[0]} and {both[1]}: reap changes neither" in plan.notes
    assert "flycast: reap can't tell where its bios folder is, so no system files are copied to it" in plan.notes


def test_files_on_a_card_are_copied_to_internal_storage(tmp_path):
    card = "/storage/1234-ABCD/BIOS"
    config = enabled("sega_cd") + f"settings: {{folders: {{system_files: {card}}}}}\n"
    b = retro_bench(tmp_path, config, {f"{card}/sega_cd/bios_CD_U.bin": 9})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{card}/sega_cd", SYSTEM, 1)]
    b.step.apply(b.run, plan, b.earlier)
    assert len(b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin"]) == 9


def test_files_the_plan_listed_that_are_gone_fail(tmp_path):  # the card was taken out
    card = "/storage/1234-ABCD/BIOS"
    config = enabled("sega_cd") + f"settings: {{folders: {{system_files: {card}}}}}\n"
    b = retro_bench(tmp_path, config, {f"{card}/sega_cd/bios_CD_U.bin": 9})
    plan = b.step.plan(b.run, b.earlier)
    del b.dev.remote_files[f"{card}/sega_cd/bios_CD_U.bin"]
    gone = f"retroarch: copying {card}/sega_cd to {SYSTEM}: 1 file the plan listed can't be copied now, or needn't be; run plan again"
    assert Outcome(False, gone) in b.step.apply(b.run, plan, b.earlier)


@pytest.mark.parametrize("theirs", ["FBNeo/neogeo.zip", "FBNeo/other.zip"])
def test_a_core_folder_in_another_case_is_the_same_folder(tmp_path, theirs):
    b = retro_bench(tmp_path, enabled("snk_neo_geo"), {f"{BIOS}/Snk_Neo_Geo/neogeo.zip": 3, f"{SYSTEM}/{theirs}": 3})
    b.dev.shared_storage = True
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "warning") == [] and bool(of(plan, "copy")) == ("other" in theirs)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert all(outcome.ok for outcome in outcomes) and not b.step.plan(b.run, b.earlier).changes
    assert f"{SYSTEM}/FBNeo/neogeo.zip" in b.dev.remote_files and not any("/fbneo" in path for path in b.dev.remote_files)


@pytest.mark.parametrize("system_directory", [BIOS, f"{BIOS}/sega_cd"])
def test_retroarchs_folder_may_be_yours_and_still_gets_each_file_once(tmp_path, system_directory):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{system_directory}"\n'.encode()
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    plan = b.step.plan(b.run, b.earlier)
    assert f"{system_directory}/bios_CD_U.bin" in b.dev.remote_files
    assert of(plan, "copy", "warning") == [] and not any("same file" in note for note in plan.notes)


@pytest.mark.parametrize("volume", ["/storage/1234-ABCD", "/sdcard"])
def test_no_folder_is_made_in_the_apps_own_storage_on_any_volume(tmp_path, volume):
    own = f"Android/data/{RETROARCH}/files/system"
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{volume}/{own}"\n'.encode()
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert not any("mkdir" in command and own in command for command in b.dev.commands)
    assert not any(own in path for path in [*b.dev.remote_files, *b.dev.remote_dirs])


@pytest.mark.parametrize("systems", [SNES, "apps: {retroarch: {install: true}}\n"])
def test_move_files_never_moves_a_folder_that_holds_system_files(tmp_path, systems):  # needed in this run or not
    emu = f"{STORAGE}/Emu"
    b = retro_bench(tmp_path, systems, {f"{emu}/system/bios_CD_U.bin": 9, f"{emu}/game.srm": 1})
    b.dev.remote_files[CFG_PATH] = CFG.replace(b'savefile_directory = "default"', f'savefile_directory = "{emu}"'.encode()) + f'system_directory = "{emu}/system"\n'.encode()
    b = bench(tmp_path, b.dev, b.earlier["apps"].data, config=systems, step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "move") == [] and any("also holds retroarch's bios" in note for note in plan.notes)
    b.step.apply(b.run, plan, b.earlier)
    assert f"{emu}/system/bios_CD_U.bin" in b.dev.remote_files


def test_a_folder_where_a_file_should_go_is_left_and_said(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9, f"{SYSTEM}/bios_CD_U.bin/x": 1})
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert Outcome(False, f"retroarch: bios_CD_U.bin not copied to {SYSTEM}: already there") in outcomes


def test_the_folder_retroarchs_own_key_names_is_the_one_copied_into(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 1})
    b.dev.remote_files[CFG_PATH] = CFG + b'system_directory = "/storage/emulated/0/Mine"\n'
    assert copied(f"{BIOS}/sega_cd", f"{STORAGE}/Mine", 1) in b.step.plan(b.run, b.earlier).lines
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{BIOS}/sega_cd/in"\n'.encode()  # inside yours: not its own files again
    b.dev.remote_files[f"{BIOS}/sega_cd/in/bios_CD_U.bin"] = bytes(1)
    assert of(b.step.plan(b.run, b.earlier), "copy") == []


def test_in_an_apps_own_storage_reap_makes_no_folder(tmp_path):
    own = f"{STORAGE}/Android/data/{RETROARCH}/files/system"  # RetroArch without its storage permission
    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_cd/sub/x.bin": 1}
    b = retro_bench(tmp_path / "ran", enabled("sega_cd"), {**files, f"{own}/readme": 1}, granted=())
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_cd", own, 1)]
    alone = "which isn't there, and only retroarch makes folders in its own storage"
    assert f"retroarch: 1 file in {BIOS}/sega_cd not copied: it goes in {own}/sub, {alone}" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert f"{own}/bios_CD_U.bin" in b.dev.remote_files and not any(own in c for c in b.dev.commands if c.startswith("mkdir"))


def test_a_copy_the_device_refuses_leaves_no_half_file_and_the_next_system_goes_on(tmp_path):
    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_saturn/saturn_bios.bin": 1}
    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), files)
    plan = b.step.plan(b.run, b.earlier)

    def full(command):
        b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin.reap-tmp"] = b""
        raise DeviceError("No space left on device")

    b.dev.on(f"cp {BIOS}/sega_cd/", full)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(False, f"retroarch: copying {BIOS}/sega_cd to {SYSTEM}: No space left on device; 0 files copied") in outcomes
    assert Outcome(True, f"retroarch: copied 1 file from {BIOS}/sega_saturn to {SYSTEM}") in outcomes
    assert not any("bios_CD_U" in path for path in b.dev.remote_files if path.startswith(SYSTEM))


def test_a_copy_that_comes_out_another_size_never_gets_the_name_and_the_others_go_on(tmp_path):
    cd = f"{BIOS}/sega_cd"
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{cd}/bios_CD_{region}.bin": 9 for region in "EJU"})
    handlers = list(b.dev._handlers)

    def short(command):
        b.dev.remote_files[f"{SYSTEM}/bios_CD_J.bin.reap-tmp"] = bytes(12)
        return "12\n"

    b.dev.on(f"cp {cd}/bios_CD_J.bin", short)
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert outcomes[-2:] == [
        Outcome(True, f"retroarch: copied 2 files from {cd} to {SYSTEM}"),
        Outcome(False, f"retroarch: bios_CD_J.bin not copied to {SYSTEM}: it came out as 12 bytes, not 9")]
    assert {f"{SYSTEM}/bios_CD_{region}.bin" for region in "EU"} == {path for path in b.dev.remote_files if path.startswith(SYSTEM)}
    b.dev._handlers = handlers
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(cd, SYSTEM, 1)] and about_files(plan) == []  # listed again, nothing to delete


def test_a_copy_that_goes_wrong_names_the_folder_its_core_looks_in(tmp_path):
    files = {f"{GEO}/neogeo.zip": 1, f"{BIOS}/snk_neo_geo_cd/neocd_z.rom": 1, f"{BIOS}/nintendo_64/x.bin": 1}
    b = retro_bench(tmp_path, enabled("snk_neo_geo", "snk_neo_geo_cd", "nintendo_64"), {**files, f"{SYSTEM}/fbneo/neogeo.zip/x": 1})
    plan = b.step.plan(b.run, b.earlier)
    del b.dev.remote_files[f"{BIOS}/nintendo_64/x.bin"]  # since the plan

    def lost(command):
        b.dev.on("true", refuse)
        refuse(command)

    b.dev.on(f"cp {BIOS}/snk_neo_geo_cd/", lost)
    outcomes = [outcome.message.removeprefix("retroarch: ") for outcome in b.step.apply(b.run, plan, b.earlier) if BIOS in outcome.message or "zip" in outcome.message]
    assert outcomes == [
        f"copying {BIOS}/nintendo_64 to {SYSTEM}/Mupen64plus: 1 file the plan listed can't be copied now, or needn't be; run plan again",
        f"neogeo.zip not copied to {SYSTEM}/fbneo: already there",
        f"copying {BIOS}/snk_neo_geo_cd to {SYSTEM}/neocd: Permission denied; 0 files copied"]


# Nothing is asked of a file's place before the copy, since what gives it its name looks for itself.
@pytest.mark.parametrize("there", [[], ["bios_CD_E.bin"], ["bios_CD_E.bin/inside.bin"]])  # nothing, a file, or a folder of that name
def test_a_files_place_is_looked_at_once_when_it_gets_its_name(tmp_path, there):
    cd = f"{BIOS}/sega_cd"
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{cd}/bios_CD_E.bin": 9, f"{cd}/bios_CD_U.bin": 9})
    plan = b.step.plan(b.run, b.earlier)
    asked, exists, shell = [], b.dev.exists, b.dev.shell

    def then(command):
        b.dev.exists = exists  # what the command itself looks for isn't reap's asking
        said = shell(command)
        b.dev.exists = asks
        if command.startswith(f"mkdir -p {SYSTEM}"):  # it comes once reap has listed the folder
            b.dev.remote_files.update({f"{SYSTEM}/{name}": b"theirs" for name in there})
        return said

    def asks(path):
        asked.append(path)
        return exists(path)

    b.dev.exists, b.dev.shell = asks, then
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert SYSTEM in asked and not any(path.startswith(f"{SYSTEM}/") for path in asked)
    if there:
        assert outcomes[-2:] == [
            Outcome(True, f"retroarch: copied 1 file from {cd} to {SYSTEM}"),
            Outcome(False, f"retroarch: bios_CD_E.bin not copied to {SYSTEM}: already there")]
        assert b.dev.remote_files[f"{SYSTEM}/{there[0]}"] == b"theirs"
    else:
        assert outcomes[-1] == Outcome(True, f"retroarch: copied 2 files from {cd} to {SYSTEM}")
    assert not any(path.endswith(".reap-tmp") for path in b.dev.remote_files)


@pytest.mark.parametrize("theirs", ["bios_CD_E.bin", "bios_CD_E.bin/inside.bin"])  # a file, or a folder of that name
def test_what_gets_the_name_while_yours_is_copied_is_left_alone(tmp_path, theirs):
    cd = f"{BIOS}/sega_cd"
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{cd}/bios_CD_E.bin": 9, f"{cd}/bios_CD_U.bin": 9})

    def meanwhile(command):
        b.dev.remote_files.update({f"{SYSTEM}/bios_CD_E.bin.reap-tmp": bytes(9), f"{SYSTEM}/{theirs}": b"theirs"})
        return "9\n"

    b.dev.on(f"cp {cd}/bios_CD_E.bin", meanwhile)
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert outcomes[-2:] == [
        Outcome(True, f"retroarch: copied 1 file from {cd} to {SYSTEM}"),
        Outcome(False, f"retroarch: bios_CD_E.bin not copied to {SYSTEM}: already there")]
    assert b.dev.remote_files[f"{SYSTEM}/{theirs}"] == b"theirs"
    assert not any(path.endswith(".reap-tmp") for path in b.dev.remote_files)


def test_what_went_wrong_before_the_device_refused_a_file_is_still_said(tmp_path):
    cd = f"{BIOS}/sega_cd"
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{cd}/bios_CD_E.bin": 9, f"{cd}/bios_CD_U.bin": 9})
    b.dev.on(f"cp {cd}/bios_CD_E.bin", lambda command: "3\n")
    b.dev.on(f"cp {cd}/bios_CD_U.bin", refuse)
    assert b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)[-2:] == [
        Outcome(False, f"retroarch: bios_CD_E.bin not copied to {SYSTEM}: it came out as 3 bytes, not 9"),
        Outcome(False, f"retroarch: copying {cd} to {SYSTEM}: Permission denied; 0 files copied")]


def test_each_folder_is_made_once(tmp_path):
    files = [f"{BIOS}/{name}" for name in ("sega_cd/a.bin", "sega_cd/b.bin", "sega_cd/sub/c.bin", "sega_saturn/d.bin")]
    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), {path: 1 for path in files})
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    made = [command for command in b.dev.commands if command.startswith(f"mkdir -p {SYSTEM}")]
    assert made == [f"mkdir -p {SYSTEM}", f"mkdir -p {SYSTEM}/sub"]


def test_a_lost_device_while_copying_marks_the_rest_not_attempted(tmp_path):
    files = {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_saturn/saturn_bios.bin": 1}
    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), files)
    plan = b.step.plan(b.run, b.earlier)

    def lost(command):
        raise DeviceError("device offline")

    def go(command):
        b.dev.on("true", lost)
        lost(command)

    b.dev.on(f"cp {BIOS}/sega_cd/", go)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[-2:] == [
        Outcome(False, f"retroarch: copying {BIOS}/sega_cd to {SYSTEM}: device offline; 0 files copied"),
        Outcome(False, f"retroarch: copying {BIOS}/sega_saturn to {SYSTEM}: {NOT_ATTEMPTED}")]


def test_a_file_the_plan_did_not_list_is_not_copied(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 1})
    plan = b.step.plan(b.run, b.earlier)
    b.dev.remote_files[f"{BIOS}/sega_cd/bios_CD_E.bin"] = b"e"
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(False, f"retroarch: copying {BIOS}/sega_cd/bios_CD_E.bin: not in the plan; run plan again") in outcomes
    assert f"{SYSTEM}/bios_CD_U.bin" in b.dev.remote_files and f"{SYSTEM}/bios_CD_E.bin" not in b.dev.remote_files


def test_many_files_already_there_are_compared_a_few_dozen_at_a_time(tmp_path):
    names = [f"{n}.bin" for n in range(120)]
    files = {f"{folder}/{name}": b"x" for folder in (f"{BIOS}/nintendo_snes", SYSTEM) for name in names}
    b = retro_bench(tmp_path, enabled("nintendo_snes"), {**files, f"{SYSTEM}/77.bin": b"y"})
    plan = b.step.plan(b.run, b.earlier)
    assert len([c for c in b.dev.commands if c.startswith("cmp ")]) == 3
    assert [note for note in plan.notes if "same file" in note] == [
        f"retroarch: {SYSTEM}/77.bin isn't the same file as {BIOS}/nintendo_snes/77.bin; reap leaves it. Delete it to have yours copied"]


# More than three files of one of your folders that aren't copied, for one reason, are one note.


@pytest.mark.parametrize("n", [3, 4])
def test_many_files_that_differ_from_the_apps_are_one_note(tmp_path, n):
    snes = f"{BIOS}/nintendo_snes"
    files = {f"{folder}/{i}.bin": data for folder, data in ((snes, b"x"), (SYSTEM, b"y")) for i in range(n)}
    b = retro_bench(tmp_path, enabled("nintendo_snes", "sega_cd"), {
        **files, f"{BIOS}/sega_cd/bios_CD_U.bin": b"x", f"{SYSTEM}/bios_CD_U.bin": b"y"})  # each of your folders by itself
    each = [left_as_it_is(f"{SYSTEM}/{i}.bin", f"{snes}/{i}.bin") for i in range(n)]
    one = (f"retroarch: {n} files in {snes} aren't the same as those in {SYSTEM}, {SYSTEM}/0.bin for one; reap leaves them."
           " Delete those to have yours copied")
    cd = left_as_it_is(f"{SYSTEM}/bios_CD_U.bin", f"{BIOS}/sega_cd/bios_CD_U.bin")
    assert about_files(b.step.plan(b.run, b.earlier)) == [*(each if n == 3 else [one]), cd]


@pytest.mark.parametrize("n", [3, 4])
def test_many_files_that_come_after_others_of_yours_are_one_note(tmp_path, n):
    files = {f"{GEO}/{folder}{i}.zip": data for folder, data in (("", b"x"), ("fbneo/", b"y")) for i in range(n)}
    b = retro_bench(tmp_path, enabled("snk_neo_geo"), {**files, f"{SYSTEM}/fbneo/neogeo.zip": 1})
    each = [comes_later(f"{GEO}/fbneo/{i}.zip", f"{GEO}/{i}.zip") for i in range(n)]
    one = f"retroarch: {n} files in {GEO} aren't copied: {GEO}/0.zip and others go to the same places, and come first"
    assert about_files(b.step.plan(b.run, b.earlier)) == (each if n == 3 else [one])


# An empty file is no BIOS.


def test_an_empty_file_is_not_copied_and_meets_no_need(tmp_path):
    cd = f"{BIOS}/sega_cd"
    empty = warned("retroarch", f"{cd}/bios_CD_U.bin is empty: not copied")
    b = retro_bench(tmp_path / "alone", enabled("sega_cd"), {f"{cd}/bios_CD_U.bin": 0})
    lacks = f"sega_cd may not work without bios_CD_U.bin, bios_CD_E.bin or bios_CD_J.bin: yours in {cd} isn't copied"
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [empty, warned("retroarch", lacks)]
    b = retro_bench(tmp_path / "beside", enabled("sega_cd"), {f"{cd}/bios_CD_U.bin": 0, f"{cd}/bios_CD_E.bin": 9})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(cd, SYSTEM, 1), empty]
    b = retro_bench(tmp_path / "any", enabled("nintendo_snes"), {f"{BIOS}/nintendo_snes/notes.txt": 0})  # no core looks for it
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [warned("retroarch", f"{BIOS}/nintendo_snes/notes.txt is empty: not copied")]


def test_an_empty_file_in_the_apps_folder_meets_no_need(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{SYSTEM}/bios_CD_U.bin": 0})
    lacks = f"sega_cd may not work without bios_CD_U.bin, bios_CD_E.bin or bios_CD_J.bin: none in {BIOS}/sega_cd or {SYSTEM}"
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [warned("retroarch", lacks)]


def test_an_empty_file_is_not_asked_for(tmp_path):
    empty = warned("armsx2", f"{PS2_BIOS}/bios.bin is empty")  # reap copies none to this app
    b = ps2_bench(tmp_path / "alone", {f"{PS2_BIOS}/bios.bin": 0})
    lacks = f"sony_playstation_2 may not work without a file of 4 MiB to 8 MiB: none in {PS2_BIOS} or {OWN}"
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [empty, warned("armsx2", lacks)]
    b = ps2_bench(tmp_path / "beside", {f"{PS2_BIOS}/bios.bin": 0, f"{PS2_BIOS}/good.bin": 4 * MIB})
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [ASKED, empty]
    b.dev.remote_files[f"{OWN}/good.bin"] = bytes(4 * MIB)  # it has all it needs, so yours no longer matter
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == []
    b = ps2_bench(tmp_path / "no need", {f"{PS2_BIOS}/bios.bin": 0}, block="system_files: {bios: {ask: in it, systems: {sony_playstation_2: {}}}}\n")
    assert of(b.step.plan(b.run, b.earlier), "pick", "warning") == [empty]


# Files a core looks for only beside its games: MAME 2003-Plus's sets.

MAME, ARCADE = f"{BIOS}/arcade_mame2003plus", f"{STORAGE}/ROMs/arcade"


def beside_games(files, them="them"):
    return (f"retroarch: {files} in {MAME} not copied: arcade_mame2003plus looks for {them} only beside its games;"
            f" put {them} in {ARCADE}")


def test_a_set_the_core_takes_only_from_beside_its_games_is_not_copied(tmp_path):
    b = retro_bench(tmp_path, enabled("arcade_mame2003plus"), {f"{MAME}/neogeo.zip": 3, f"{MAME}/PGM.ZIP": 3})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [] and about_files(plan) == [beside_games("2 files")]
    b.dev.remote_files[f"{ARCADE}/neogeo.zip"] = bytes(3)
    assert about_files(b.step.plan(b.run, b.earlier)) == [beside_games("1 file", "it")]
    b.dev.remote_files[f"{ARCADE}/PGM.ZIP"] = bytes(3)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [] and about_files(plan) == []


def test_what_else_that_core_reads_goes_in_its_own_folder(tmp_path):
    names = ["samples/x.zip", "artwork/y.zip", "hiscore.dat"]
    b = retro_bench(tmp_path, enabled("arcade_mame2003plus"), {f"{MAME}/{name}": 3 for name in names})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(MAME, f"{SYSTEM}/mame2003-plus", 3)] and about_files(plan) == []
    b.step.apply(b.run, plan, b.earlier)
    assert {f"{SYSTEM}/mame2003-plus/{name}" for name in names} == {path for path in b.dev.remote_files if path.startswith(SYSTEM)}


def test_the_rom_folder_you_set_for_the_app_is_the_one_named(tmp_path):
    config = enabled("arcade_mame2003plus") + "apps: {retroarch: {settings: {folders: {roms: Games}}}}\n"
    b = retro_bench(tmp_path, config, {f"{MAME}/neogeo.zip": 3})
    assert about_files(b.step.plan(b.run, b.earlier)) == [beside_games("1 file", "it").replace(ARCADE, f"{STORAGE}/Games")]
    b.dev.remote_files[f"{STORAGE}/Games/arcade/neogeo.zip"] = bytes(3)
    assert about_files(b.step.plan(b.run, b.earlier)) == []


def test_a_set_in_a_folder_named_as_the_cores_goes_beside_its_games_too(tmp_path):
    b = retro_bench(tmp_path, enabled("arcade_mame2003plus"), {f"{MAME}/mame2003-plus/neogeo.zip": 3})
    plan = b.step.plan(b.run, b.earlier)
    assert about_files(plan) == [beside_games("1 file", "it")] and not of(plan, "copy")
    b.dev.remote_files[f"{ARCADE}/neogeo.zip"] = bytes(3)
    assert about_files(b.step.plan(b.run, b.earlier)) == []


# Runs where the copies meet the rest of the step.


def test_a_file_added_after_the_setup_is_a_change_by_itself_and_closes_nothing(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"))
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert not b.step.plan(b.run, b.earlier).changes
    b.dev.remote_files[f"{BIOS}/sega_cd/bios_CD_U.bin"] = bytes(9)
    b.dev.commands.clear()
    plan = b.step.plan(b.run, b.earlier)
    assert plan.changes and plan.lines == [copied(f"{BIOS}/sega_cd", SYSTEM, 1)]
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, f"retroarch: copied 1 file from {BIOS}/sega_cd to {SYSTEM}")]
    assert not any(command.startswith("am force-stop") for command in b.dev.commands)


def test_an_app_with_nothing_but_a_copy_to_do_gets_it(tmp_path):  # no key, no pick, and no folder found to record
    places = {"bios": Place("folder", purpose="bios", at=(Alternative("shared", "Fly/bios"),))}
    block = "system_files: {bios: {systems: {sega_dreamcast: {}}}}\n"
    source, target = f"{BIOS}/sega_dreamcast", f"{STORAGE}/Fly/bios"
    b = system_bench(tmp_path, "flycast", places, block, enabled("sega_dreamcast"), {f"{source}/dc_boot.bin": 9})
    plan = b.step.plan(b.run, b.earlier)
    assert plan.changes and plan.lines == [copied(source, target, 1, app="flycast")]
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, f"flycast: copied 1 file from {source} to {target}")]


def test_a_device_lost_before_the_copies_marks_each_not_attempted(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd", "sega_saturn"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 1, f"{BIOS}/sega_saturn/saturn_bios.bin": 1})
    plan = b.step.plan(b.run, b.earlier)

    def lost(command):
        b.dev.on("true", refuse)
        refuse(command)

    b.dev.on(f"cp {CFG_PATH}.reap-tmp ", lost)
    assert b.step.apply(b.run, plan, b.earlier)[-2:] == [
        Outcome(False, f"retroarch: copying {BIOS}/{system} to {SYSTEM}: {NOT_ATTEMPTED}") for system in ("sega_cd", "sega_saturn")]


def test_retroarch_with_no_settings_file_yet_gets_its_files_in_the_default_folder(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    del b.dev.remote_files[CFG_PATH]
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_cd", SYSTEM, 1)] and about_files(plan) == []

    def first_run(command):
        b.dev.remote_files[CFG_PATH] = CFG
        return ""

    b.dev.on("monkey -p ", first_run)
    b.step.apply(b.run, plan, b.earlier)
    assert f"{SYSTEM}/bios_CD_U.bin" in b.dev.remote_files


def test_your_folders_under_sdcard_are_the_ones_retroarchs_key_names_in_full(tmp_path):
    config = enabled("snk_neo_geo", "sega_cd") + "settings: {folders: {system_files: /sdcard/BIOS}}\n"
    b = retro_bench(tmp_path, config, {f"{GEO}/neogeo.zip": 3, f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    b.dev.remote_files[CFG_PATH] = CFG + f'system_directory = "{GEO}"\n'.encode()
    b.dev.shared_storage = True
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_cd", GEO, 1)]  # Neo Geo's isn't copied into itself
    b.step.apply(b.run, plan, b.earlier)
    assert not any("/fbneo" in path for path in b.dev.remote_files) and of(b.step.plan(b.run, b.earlier), "copy") == []


def test_each_folder_only_the_app_makes_is_a_note(tmp_path):
    own = f"{STORAGE}/Android/data/{RETROARCH}/files/system"
    names = ("sub/x.bin", "sub/y.bin", "sub/deep/z.bin", "bios_CD_U.bin")
    b = retro_bench(tmp_path, enabled("sega_cd"), {**{f"{BIOS}/sega_cd/{name}": 1 for name in names}, f"{own}/readme": 1}, granted=())
    alone = "which isn't there, and only retroarch makes folders in its own storage"
    assert sorted(about_files(b.step.plan(b.run, b.earlier))) == [
        f"retroarch: 1 file in {BIOS}/sega_cd not copied: it goes in {own}/sub/deep, {alone}",
        f"retroarch: 2 files in {BIOS}/sega_cd not copied: they go in {own}/sub, {alone}"]


@pytest.mark.parametrize("n", [3, 4])
def test_many_folders_only_the_app_makes_are_one_note(tmp_path, n):
    own, coleco = f"{STORAGE}/Android/data/{RETROARCH}/files/system", f"{BIOS}/cbs_colecovision"
    files = {f"{coleco}/Machines/m{i}/{name}": 1 for i in range(n) for name in ("config.ini", "x.rom")}
    b = retro_bench(tmp_path, enabled("cbs_colecovision"), {**files, f"{own}/readme": 1}, granted=())
    each = [f"retroarch: 2 files in {coleco} not copied: they go in {own}/Machines/m{i}, which isn't there, and only retroarch makes"
            " folders in its own storage" for i in range(n)]
    one = (f"retroarch: 8 files in {coleco} not copied: they go in 4 folders that aren't there, {own}/Machines/m0 for one, and only"
           " retroarch makes folders in its own storage")
    assert about_files(b.step.plan(b.run, b.earlier)) == (each if n == 3 else [one])


# An app's own storage, where its first run makes the folder: a stand-in for Flycast, whose two systems share one.

DATA = f"{STORAGE}/Android/data/org.example.flycast/files/data"
SEGA = enabled("sega_dreamcast", "sega_naomi")
SEGA_FILES = {f"{BIOS}/sega_dreamcast/dc_boot.bin": 2 * MIB, f"{BIOS}/sega_dreamcast/dc/junk.bin": 1, f"{BIOS}/sega_naomi/naomi.zip": 1}
FEEDS = """system_files:
  bios:
    systems:
      sega_dreamcast: {}
      sega_naomi: {needs: [[{name: naomi.zip}, {name: naomi.7z}]], source: "naomi_cart.cpp:193", beside_rom: true}
"""


def sega_bench(tmp_path, files=SEGA_FILES, opened=None, holds=(BiosFile("dc_boot.bin", (2 * MIB,)), BiosFile("naomi.zip")), **kwargs):
    """`opened` is what the app's first run does to the device's files and folders, `holds` what it looks for in its folder."""
    bios = Place("folder", purpose="bios", at=(Alternative("app_external", "data"),), moved_by=(Mover("picker", kept="grant"),), holds=holds)
    b = system_bench(tmp_path, "flycast", {"bios": bios}, FEEDS, SEGA, files, **kwargs)
    b.opens = []

    def launch(command):
        b.opens.append(command)
        if opened is not None:
            opened(b.dev)
        return ""

    b.dev.on("monkey -p org.example.flycast ", launch)
    return b


def to_open(app, folder):
    return f"{app}: its system files are copied once it has made {folder}; open {app} once and leave it, then run again"


def not_looked_for(files, what="looks only for dc_boot.bin, naomi.zip and naomi.7z", system="sega_dreamcast"):
    return f"flycast: {files} in {BIOS}/{system} not copied: flycast {what} there"


def test_a_first_run_that_needs_no_taps_makes_the_folder_and_both_systems_are_copied(tmp_path):
    b = sega_bench(tmp_path, opened=lambda dev: dev.remote_dirs.add(DATA))
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_dreamcast", DATA, 1, "flycast"), copied(f"{BIOS}/sega_naomi", DATA, 1, "flycast")]
    assert plan.changes  # copies alone are a change
    assert closes(plan) == ["flycast"]  # it's opened and closed
    assert "flycast: its folders appear on its first run; apply opens it once and closes it" in plan.notes
    assert not_looked_for("1 file") in plan.notes and not any("makes folders" in note for note in plan.notes)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert all(outcome.ok and not outcome.pending for outcome in outcomes) and len(b.opens) == 1
    assert {f"{DATA}/dc_boot.bin", f"{DATA}/naomi.zip"} == {path for path in b.dev.remote_files if path.startswith(DATA)}
    assert "am force-stop org.example.flycast" in b.dev.commands and not any(c.startswith("mkdir") for c in b.dev.commands)
    assert not b.step.plan(b.run, b.earlier).changes


def test_an_app_that_does_not_make_the_folder_is_opened_once_and_you_are_asked(tmp_path):
    b = sega_bench(tmp_path)
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    waits = Outcome(True, f"flycast: {DATA} isn't there yet; open flycast once and leave it, then run again", pending=True)
    assert outcomes == [waits] and len(b.opens) == 1  # said once, though both systems wait for it


def test_a_first_run_that_needs_you_is_not_opened(tmp_path):
    b = sega_bench(tmp_path, first_run="tap")
    plan = b.step.plan(b.run, b.earlier)
    assert to_open("flycast", DATA) in plan.notes and closes(plan) == []
    assert [each.text for each in plan.asked if not each.unseen][0] == "open flycast once and leave it, then run reap apply"
    assert b.step.apply(b.run, plan, b.earlier)[0].pending and b.opens == []


def test_an_app_installed_in_this_run_is_planned_before_it_has_any_folder(tmp_path):
    plan = (b := sega_bench(tmp_path, outcome="install")).step.plan(b.run, b.earlier)
    assert len(of(plan, "copy")) == 2 and of(plan, "warning") == []


def test_a_folder_you_picked_in_the_app_is_not_where_reap_copies(tmp_path):  # Flycast looks in its list first, then in its own
    b = sega_bench(tmp_path, {**SEGA_FILES, f"{DATA}/emu": 1})
    b.dev.grant_table = f"  * UID 10160 holds:\n    UriPermission{{1a2b {TREE}primary%3ABIOS [user 0]}}\n"
    assert {line.split(" -> ")[1] for line in of(b.step.plan(b.run, b.earlier), "copy")} == {DATA}


def test_a_size_the_apps_stored_scan_says_it_refuses_is_not_copied(tmp_path):
    b = sega_bench(tmp_path, {**SEGA_FILES, f"{BIOS}/sega_dreamcast/dc_boot.bin": MIB, f"{DATA}/emu": 1})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [
        copied(f"{BIOS}/sega_naomi", DATA, 1, "flycast"),
        warned("flycast", f"{BIOS}/sega_dreamcast/dc_boot.bin is 1 MiB, not 2 MiB: not copied")]


# Where the stored scan says what the app looks for in its folder (`holds`), only that is copied.


def test_what_the_app_does_not_look_for_is_one_note_and_nothing_is_asked_about_it(tmp_path):
    dreamcast = f"{BIOS}/sega_dreamcast"
    yours = {f"{dreamcast}/dc_boot.bin": 2 * MIB, f"{dreamcast}/vmu_save_A1.bin": 3, f"{dreamcast}/notes.txt": 0}
    yours |= {f"{dreamcast}/dc/{n}.bin": 3 for n in range(42)}
    b = sega_bench(tmp_path, {**yours, f"{DATA}/vmu_save_A1.bin": 4, f"{DATA}/naomi.zip": 1})
    asked, exists = [], b.dev.exists
    b.dev.exists = lambda path: asked.append(path) or exists(path)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(dreamcast, DATA, 1, "flycast")] and about_files(plan) == [not_looked_for("44 files")]
    assert f"{DATA}/dc" not in asked and not any(command.startswith("cmp ") for command in b.dev.commands)
    b.step.apply(b.run, plan, b.earlier)
    assert about_files(b.step.plan(b.run, b.earlier)) == [not_looked_for("44 files")]


@pytest.mark.parametrize("yours, said", [
    (["a.bin"], not_looked_for("1 file", "doesn't look for it")),
    (["a.bin", "b.bin"], not_looked_for("2 files", "doesn't look for them")),
])
def test_an_app_that_looks_for_many_files_does_not_have_them_all_named(tmp_path, yours, said):
    holds = tuple(BiosFile(name) for name in ("dc_boot.bin", "dc_bios.bin", "naomi.zip"))  # and naomi.7z: four
    b = sega_bench(tmp_path, {f"{BIOS}/sega_dreamcast/{name}": 1 for name in yours} | {f"{DATA}/naomi.zip": 1}, holds=holds)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [] and about_files(plan) == [said]


def too_deep(yours, name, source=f"{BIOS}/sega_dreamcast"):
    return f"flycast: {source}/{yours} not copied: flycast looks for {name} only at the top of {source}; move it there"


THE_REST = {f"dc/{n}.bin": 3 for n in range(42)}
BOOT = 2 * MIB


@pytest.mark.parametrize("yours, theirs, copies, said", [
    ({"dc/dc_boot.bin": BOOT}, {}, 0, [too_deep("dc/dc_boot.bin", "dc_boot.bin")]),  # RetroArch's layout
    ({"dc/dc_boot.bin": BOOT, **THE_REST}, {}, 0, [too_deep("dc/dc_boot.bin", "dc_boot.bin"), not_looked_for("42 files")]),
    ({"DC/DC_BOOT.BIN": BOOT, "sets/old/naomi.7Z": 1}, {}, 0, [
        too_deep("DC/DC_BOOT.BIN", "dc_boot.bin"), too_deep("sets/old/naomi.7Z", "naomi.7z")]),
    ({"DC_Boot.bin": BOOT, "dc/DC_BOOT.BIN": BOOT}, {}, 1, [not_looked_for("1 file")]),  # a good one is at the top
    ({"dc_boot.bin": MIB, "dc/dc_boot.bin": BOOT}, {}, 0, [too_deep("dc/dc_boot.bin", "dc_boot.bin")]),  # not a good one
    ({"dc/dc_boot.bin": BOOT}, {"dc_boot.bin": BOOT}, 0, [not_looked_for("1 file")]),  # the app has a good one
    ({"dc/dc_boot.bin": BOOT}, {"dc_boot.bin": 0}, 0, [too_deep("dc/dc_boot.bin", "dc_boot.bin")]),
    ({"dc/dc_boot.bin": MIB, "dc/naomi.zip": 0}, {}, 0, [not_looked_for("2 files")]),  # no good where it would go either
])
def test_a_file_the_app_looks_for_in_a_deeper_folder_is_said_to_be_there(tmp_path, yours, theirs, copies, said):
    files = {f"{BIOS}/sega_dreamcast/{name}": size for name, size in yours.items()} | {f"{DATA}/{name}": size for name, size in theirs.items()}
    b = sega_bench(tmp_path, {**files, f"{DATA}/emu": 1, f"{STORAGE}/ROMs/naomi/naomi.zip": 1})
    plan = b.step.plan(b.run, b.earlier)
    assert about_files(plan) == said and len(of(plan, "copy")) == copies
    b.step.apply(b.run, plan, b.earlier)
    assert about_files(b.step.plan(b.run, b.earlier)) == said


@pytest.mark.parametrize("n", [3, 4])
def test_many_files_in_deeper_folders_are_one_note(tmp_path, n):
    names, source = [f"{i}/naomi.zip" for i in range(n)], f"{BIOS}/sega_dreamcast"
    b = sega_bench(tmp_path, {f"{source}/{name}": 1 for name in [*names, "notes.txt"]} | {f"{DATA}/emu": 1})
    one = (f"flycast: 4 files in {source} not copied: flycast looks for them only at the top of that folder, {source}/0/naomi.zip for"
           " one; move them there")
    each = [too_deep(name, "naomi.zip") for name in names]
    assert about_files(b.step.plan(b.run, b.earlier)) == [*(each if n == 3 else [one]), not_looked_for("1 file")]


def test_a_needed_file_in_a_deeper_folder_is_still_missed_and_said_to_be_there(tmp_path):
    naomi, rom = f"{BIOS}/sega_naomi", f"{STORAGE}/ROMs/naomi"
    b = sega_bench(tmp_path, {f"{naomi}/dc/naomi.zip": 1, f"{naomi}/dc/naomi.7z": 1, f"{DATA}/emu": 1}, holds=(BiosFile("dc_boot.bin"),))
    plan = b.step.plan(b.run, b.earlier)
    assert about_files(plan) == [too_deep(f"dc/{name}", name, naomi) for name in ("naomi.7z", "naomi.zip")]
    lacks = f"sega_naomi may not work without naomi.zip or naomi.7z: none in {naomi}, {DATA} or {rom}"
    assert of(plan, "copy", "warning") == [warned("flycast", lacks)]


def test_a_good_file_deeper_than_your_bad_one_is_said_once_where_it_has_a_note(tmp_path):
    naomi = f"{BIOS}/sega_naomi"
    b = sega_bench(tmp_path, {f"{naomi}/naomi.zip": 0, f"{naomi}/dc/naomi.zip": 1, f"{DATA}/emu": 1})
    plan = b.step.plan(b.run, b.earlier)
    assert about_files(plan) == [too_deep("dc/naomi.zip", "naomi.zip", naomi)]
    assert of(plan, "warning")[-1] == warned("flycast", f"sega_naomi may not work without naomi.zip or naomi.7z: yours in {naomi} isn't copied")


@pytest.mark.parametrize("deeper, top", [("sega_dreamcast", "sega_naomi"), ("sega_naomi", "sega_dreamcast")])
def test_a_deeper_file_is_not_to_be_moved_when_another_systems_good_one_goes_to_that_place(tmp_path, deeper, top):
    b = sega_bench(tmp_path, {f"{BIOS}/{deeper}/dc/naomi.zip": 1, f"{BIOS}/{top}/naomi.zip": 1, f"{DATA}/emu": 1})
    said = [not_looked_for("1 file").replace("sega_dreamcast", deeper)]
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/{top}", DATA, 1, "flycast")] and about_files(plan) == said
    b.step.apply(b.run, plan, b.earlier)
    assert about_files(b.step.plan(b.run, b.earlier)) == said


def test_a_zip_the_app_looks_for_may_be_a_7z(tmp_path):
    dreamcast, holds = f"{BIOS}/sega_dreamcast", (BiosFile("set.zip", (2,)), BiosFile("[BIOS] other.zip"))  # a name in it is no pattern
    files = {f"{dreamcast}/SET.7Z": 2, f"{dreamcast}/[BIOS] other.7z": 3, f"{DATA}/naomi.zip": 1}
    b = sega_bench(tmp_path, {**files, f"{dreamcast}/b other.zip": 1}, holds=holds)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(dreamcast, DATA, 2, "flycast")]
    assert about_files(plan) == [not_looked_for("1 file", "doesn't look for it")]  # `b other.zip`
    b.step.apply(b.run, plan, b.earlier)
    assert {f"{DATA}/set.7z", f"{DATA}/[BIOS] other.7z", f"{DATA}/naomi.zip"} == {path for path in b.dev.remote_files if path.startswith(DATA)}
    b = sega_bench(tmp_path / "size", {**files, f"{dreamcast}/SET.7Z": 3}, holds=holds)
    assert of(b.step.plan(b.run, b.earlier), "warning") == [warned("flycast", f"{dreamcast}/SET.7Z is 3 bytes, not 2 bytes: not copied")]


def test_a_file_only_the_system_needs_is_copied_for_that_system(tmp_path):
    """naomi.7z is a need of NAOMI's alone, where the scan lists neither name."""
    files = {f"{BIOS}/{name}": 1 for name in ("sega_dreamcast/naomi.7z", "sega_naomi/naomi.7z", "sega_naomi/notes.txt")}
    b = sega_bench(tmp_path / "need", {**files, f"{DATA}/emu": 1}, holds=(BiosFile("dc_boot.bin"),))
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/sega_naomi", DATA, 1, "flycast")]
    naomi = not_looked_for("1 file", system="sega_naomi")
    assert about_files(plan) == [not_looked_for("1 file", "looks only for dc_boot.bin"), naomi]
    b = sega_bench(tmp_path / "both", {**files, f"{DATA}/emu": 1})  # the scan lists naomi.zip too: still named once
    assert about_files(b.step.plan(b.run, b.earlier)) == [naomi]


# Files of yours in none of the folders an app takes them from.

DS = f"{BIOS}/nintendo_ds"


def ds_bench(tmp_path, config, files, places=("bios_ds", "bios_dsi")):
    """A stand-in for the DS apps: the DS set at the top of your folder and the DSi set in `dsi`, each in a folder you pick;
    `places` in the order the mapping lists them."""
    picked = Place("folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    feeds = {"bios_ds": "{}", "bios_dsi": "{from: dsi}"}
    block = "system_files:\n" + "".join(f"  {name}: {{systems: {{nintendo_ds: {feeds[name]}}}}}\n" for name in places)
    return system_bench(tmp_path, "melonds", {name: picked for name in places}, block, config, files)


def takes(plan):
    return [note for note in plan.notes if " takes " in note]


@pytest.mark.parametrize("places", [("bios_ds", "bios_dsi"), ("bios_dsi", "bios_ds")])
def test_a_place_that_takes_your_whole_folder_leaves_nothing_in_it_out(tmp_path, places):
    files = {f"{DS}/{name}": 1 for name in ("bios7.bin", "dsi/nand.bin", "old/bios7.bin")}
    b = ds_bench(tmp_path, enabled(nintendo_ds="melonds"), files, places)
    assert takes(b.step.plan(b.run, b.earlier)) == []


@pytest.mark.parametrize("bench_of, app", [
    (ds_bench, "melonds"),  # you pick the folders
    (lambda tmp_path, config, files: ps2_bench(tmp_path, files, config), "armsx2"),  # the app asks for them itself
])
def test_a_file_an_app_that_is_not_copied_to_does_not_take_is_not_used(tmp_path, bench_of, app):
    snes = f"{BIOS}/nintendo_snes"
    b = bench_of(tmp_path, enabled(nintendo_snes=app), {f"{snes}/a.bin": 1, f"{snes}/sub/b.bin": 1, f"{snes}/.nomedia": 1})
    assert takes(b.step.plan(b.run, b.earlier)) == [f"{app}: 2 files in {snes} not used: {app} takes none for nintendo_snes"]


def test_an_app_set_by_hand_or_with_no_block_says_nothing_of_what_it_does_not_take(tmp_path):
    files = {f"{BIOS}/nintendo_snes/a.bin": b"a", f"{BIOS}/sony_playstation/a.bin": bytes(512 * KIB)}
    b = rom_bench(tmp_path / "by hand", "duckstation", enabled("sony_playstation", nintendo_snes="duckstation"))
    b.dev.remote_files.update(files)
    assert takes(b.step.plan(b.run, b.earlier)) == []
    b = system_bench(tmp_path / "none", "dolphin", {}, "", enabled(nintendo_snes="dolphin"), {f"{BIOS}/nintendo_snes/a.bin": 1})
    assert takes(b.step.plan(b.run, b.earlier)) == []


# Files of yours in no system's folder, which reap never looks at.


def in_no_folder(files, root=BIOS, system="nintendo_ds"):  # the first in reap's order of those enabled
    are = "is" if files == "1 file" else "are"
    return f"{files} in {root} {are} in no system's folder: reap looks in one for each system, named by its id, such as {root}/{system}"


def strays(plan):
    return [note for note in plan.notes if "no system's folder" in note]


FLAT = {f"{BIOS}/bios_CD_U.bin": 1, f"{BIOS}/gc/USA/IPL.bin": 1, f"{BIOS}/ps2/scph.bin": 0, f"{BIOS}/.nomedia": 0, f"{BIOS}/.old/x.bin": 1}


def two_apps(tmp_path, files, config, cfg=CFG, retroarch_first=False):
    """WatermelonDS and RetroArch as shipped, in one run."""
    ds = rom_bench(tmp_path / "ds", "watermelonds", config)
    install(ds.dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    ds.dev.remote_files.update({CFG_PATH: cfg, **{path: bytes(size) for path, size in files.items()}})
    apps = [*ds.earlier["apps"].data, planned(tmp_path, "retroarch", RETROARCH)]
    return bench(tmp_path / "both", ds.dev, apps[::-1] if retroarch_first else apps, config=config, step=SettingsStep())


def test_files_in_no_systems_folder_are_one_note_for_the_whole_run(tmp_path):
    files = {**FLAT, f"{BIOS}/sega_cd/x.bin": 1, f"{BIOS}/sega_saturn/y.bin": 1, f"{BIOS}/SNK_Neo_Geo/z.zip": 1}  # Neo Geo isn't enabled
    b = two_apps(tmp_path, files, enabled("sega_cd", "sega_saturn", "nintendo_ds"))
    plan = b.step.plan(b.run, b.earlier)
    assert strays(plan) == [in_no_folder("3 files")] and plan.notes[-1] == in_no_folder("3 files")
    b.step.apply(b.run, plan, b.earlier)
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("3 files")]


def test_one_file_in_no_systems_folder_is_said_for_an_app_set_by_hand_too(tmp_path):
    b = rom_bench(tmp_path, "duckstation", enabled("sony_playstation"))
    b.dev.remote_files[f"{BIOS}/scph5501.bin"] = bytes(512 * KIB)
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("1 file", system="sony_playstation")]


@pytest.mark.parametrize("config", [
    enabled(sony_playstation_2="nethersx2"),  # its mapping says nothing of system files
    "apps: {nethersx2: {install: true}}\n",
])
def test_nothing_is_said_of_them_where_no_app_takes_system_files(tmp_path, config):
    b = rom_bench(tmp_path, "nethersx2", config)
    b.dev.remote_files.update({path: bytes(size) for path, size in FLAT.items()})
    assert strays(b.step.plan(b.run, b.earlier)) == [] and not any(command.startswith("find ") for command in b.dev.commands)


@pytest.mark.parametrize("retroarch_first", [True, False])  # what one app knows for its own isn't counted for the other
def test_what_an_app_keeps_in_your_folder_is_not_yours(tmp_path, retroarch_first):
    """RetroArch pointed at the folder you keep them all in: what it's given isn't counted, and a flat folder still is."""
    config = enabled("sega_cd", "snk_neo_geo", "nintendo_ds") + "settings: {folders: {saves: BIOS/saves}}\n"
    cfg = CFG + f'system_directory = "{BIOS}/"\n'.encode()
    files = {f"{BIOS}/sega_cd/BIOS_CD_U.bin": 1, f"{BIOS}/snk_neo_geo/neogeo.zip": 1, f"{BIOS}/saves/a.srm": 1}
    b = two_apps(tmp_path / "given", files, config, cfg, retroarch_first)
    for _run in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert strays(plan) == []
        b.step.apply(b.run, plan, b.earlier)
    assert {f"{BIOS}/bios_CD_U.bin", f"{BIOS}/fbneo/neogeo.zip"} <= set(b.dev.remote_files)
    b.dev.remote_files[f"{BIOS}/bios7.bin"] = b"7"
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("1 file")]
    ra = CFG + f'system_directory = "{BIOS}/ra"\n'.encode()
    b = two_apps(tmp_path / "inside", {f"{BIOS}/ra/dc/x.bin": 1, f"{BIOS}/y.bin": 1}, config, ra, retroarch_first)
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("1 file")]


def test_a_folder_in_yours_that_you_picked_in_an_app_is_not_loose(tmp_path):
    ds = {path.replace(NDS, f"{BIOS}/nds"): size for path, size in DS_FILES.items()}
    b = two_apps(tmp_path, {**ds, f"{BIOS}/a.bin": 1}, enabled("sega_cd", "nintendo_ds"))
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("4 files")]
    picks(b, "BIOS/nds")
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("1 file")]


def test_a_loose_file_is_counted_beside_one_of_that_name_in_its_systems_folder(tmp_path):
    """RetroArch's folder is elsewhere, so the loose one is no copy of reap's."""
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/bios_CD_U.bin": 9, f"{BIOS}/sega_cd/bios_CD_U.bin": 9})
    for _run in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert strays(plan) == [in_no_folder("1 file", system="sega_cd")]
        b.step.apply(b.run, plan, b.earlier)


def test_a_folder_of_its_own_for_an_app_is_counted_by_itself(tmp_path):
    mine = f"{BIOS}/mine"
    config = enabled("sega_cd", "nintendo_ds") + "apps: {watermelonds: {settings: {folders: {system_files: BIOS/mine}}}}\n"
    b = two_apps(tmp_path, {f"{BIOS}/a.bin": 1, f"{mine}/nintendo_ds/bios7.bin": 1, f"{mine}/b.bin": 1, f"{mine}/c.bin": 1}, config)
    assert strays(b.step.plan(b.run, b.earlier)) == [in_no_folder("2 files", mine), in_no_folder("1 file")]


REGIONS = ("USA", "EUR", "JAP")
GC = f"{STORAGE}/Android/data/org.example.dolphin/files/GC"


def gamecube_bench(tmp_path, files=()):
    """A stand-in for Dolphin: a folder for each region, none of them needed, so its scan can't say they're optional."""
    places = {f"bios_{region.lower()}": Place("folder", purpose="bios", at=(Alternative("app_external", f"GC/{region}"),)) for region in REGIONS}
    block = "system_files:\n" + "".join(f"  {name}: {{systems: {{nintendo_gamecube: {{from: {name[5:].upper()}}}}}}}\n" for name in places)
    return system_bench(tmp_path, "dolphin", places, block, enabled("nintendo_gamecube"), files)


def test_a_place_with_no_needs_is_silent_when_you_supplied_nothing(tmp_path):
    b = gamecube_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [] and not plan.changes and not any("system files" in note for note in plan.notes)
    b.dev.remote_dirs.update({f"{GC}/{region}" for region in REGIONS})
    b.dev.remote_files.update({f"{BIOS}/nintendo_gamecube/{region}/IPL.bin": region.encode() for region in ("USA", "JAP")})
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert (b.dev.remote_files[f"{GC}/USA/IPL.bin"], b.dev.remote_files[f"{GC}/JAP/IPL.bin"]) == (b"USA", b"JAP")


def test_a_subfolder_you_named_in_another_case_is_the_one_the_mapping_takes(tmp_path):
    yours = f"{BIOS}/nintendo_gamecube"
    b = gamecube_bench(tmp_path, {f"{yours}/usa/IPL.bin": 9, f"{yours}/Eur/ipl.BIN": 8, f"{GC}/eur/Card A/x.gci": 1})
    b.dev.shared_storage = True
    b.dev.remote_dirs.add(f"{GC}/USA")
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{yours}/{region}", f"{GC}/{region}", 1, "dolphin") for region in ("USA", "EUR")]
    assert takes(plan) == [] and all(outcome.ok and not outcome.pending for outcome in b.step.apply(b.run, plan, b.earlier))
    assert (len(b.dev.remote_files[f"{GC}/USA/IPL.bin"]), len(b.dev.remote_files[f"{GC}/eur/ipl.BIN"])) == (9, 8)
    again = b.step.plan(b.run, b.earlier)
    assert not again.changes and about_files(again) == []


# One first run, before anything is written, for all that waits for it.

SCOPED = f"{STORAGE}/Android/data/{RETROARCH}/files/system"  # RetroArch's system folder without its storage permission
CD = f"{BIOS}/sega_cd"
OPENING = "opening it once for its first run: Permission denied"


def scoped_retro(tmp_path, cfg=None, config=""):
    """RetroArch without its storage permission and with no system folder yet, `cfg` its retroarch.cfg, if it has one."""
    b = retro_bench(tmp_path, enabled("sega_cd") + config, {f"{CD}/bios_CD_U.bin": 1}, granted=())
    del b.dev.remote_files[CFG_PATH]
    if cfg is not None:
        b.dev.remote_files[CFG_PATH] = cfg
    return b


def first_run(b, monkeypatch, makes):
    """The app's first run makes each folder, or retroarch.cfg, after its number of seconds. Returns each wait's seconds."""
    waits = []

    def second(seconds):
        waits.append(seconds)
        for path in [path for path, after in makes.items() if seconds == 1 and after == len(waits)]:
            if path == CFG_PATH:
                b.dev.remote_files[path] = CFG
            else:
                b.dev.remote_dirs.add(path)

    monkeypatch.setattr(step_module, "sleep", second)
    return waits


def did(b, package):
    """What `apply` did for the app, in order: opened it, closed it, moved a file, wrote a file of its own, copied one of yours."""
    names = {f"monkey -p {package} ": "open", f"am force-stop {package}": "close", f"mv {STORAGE}/Android/": "move", f"cp {STORAGE}/Android/": "write", f"cp {BIOS}/": "copy"}
    return [name for command in b.dev.commands for start, name in names.items() if command.startswith(start)]


def refused(times):
    """A handler that refuses a command's first `times`."""
    left = [DeviceError("Permission denied")] * times

    def handler(command):
        if left:
            raise left.pop()
        return ""

    return handler


SYSTEM_WAITS = Outcome(True, f"retroarch: {SCOPED} isn't there yet; open retroarch once and leave it, then run again", pending=True)


@pytest.mark.parametrize("comes, last", [(5, Outcome(True, f"retroarch: copied 1 file from {CD} to {SCOPED}")), (None, SYSTEM_WAITS)])
def test_one_first_run_waits_for_the_settings_file_and_the_folder(tmp_path, monkeypatch, comes, last):
    waits = first_run(b := scoped_retro(tmp_path), monkeypatch, {CFG_PATH: 1, SCOPED: comes})
    plan = b.step.plan(b.run, b.earlier)
    assert closes(plan) == ["retroarch"]
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert waits == [1] * (comes or LAUNCH_WAIT) + [CLOSE_WAIT] and outcomes[-1] == last
    assert did(b, RETROARCH) == ["open", "close", "write", *(["copy"] if comes else [])]
    assert b.step.plan(b.run, b.earlier).changes == (comes is None)


def test_a_first_run_waits_for_each_of_an_apps_folders(tmp_path, monkeypatch):
    b = gamecube_bench(tmp_path, {f"{BIOS}/nintendo_gamecube/{region}/IPL.bin": 1 for region in REGIONS})
    waits = first_run(b, monkeypatch, {f"{GC}/USA": 1, f"{GC}/EUR": 5, f"{GC}/JAP": 3})
    plan = b.step.plan(b.run, b.earlier)
    assert closes(plan) == ["dolphin"]
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes == [Outcome(True, f"dolphin: copied 1 file from {BIOS}/nintendo_gamecube/{region} to {GC}/{region}") for region in REGIONS]
    assert waits == [1] * 5 + [CLOSE_WAIT] and did(b, "org.example.dolphin") == ["open", "close", "copy", "copy", "copy"]


def test_an_app_with_its_settings_file_is_opened_for_a_folder_before_the_file_is_written(tmp_path, monkeypatch):
    waits = first_run(b := scoped_retro(tmp_path, CFG), monkeypatch, {SCOPED: 2})
    plan = b.step.plan(b.run, b.earlier)
    assert closes(plan) == ["retroarch"] and of(plan, "set")
    b.step.apply(b.run, plan, b.earlier)
    assert did(b, RETROARCH) == ["open", "close", "write", "copy"] and waits == [1, 1, CLOSE_WAIT]


def test_a_per_core_file_reap_makes_is_not_one_the_first_run_does(tmp_path):
    own = SCOPED.removesuffix("/system")
    cfg = CFG + b'auto_overrides_enable = "true"\n'
    b = scoped_retro(tmp_path, cfg, "cores: {genesis_plus_gx: {settings: {controls: {layout: nintendo}}}}\n")
    b.dev.remote_dirs.add(f"{own}/config")
    plan = b.step.plan(b.run, b.earlier)
    assert any("Genesis Plus GX/Genesis Plus GX.cfg" in line and "(absent)" in line for line in of(plan, "set"))
    assert "retroarch: its folders appear on its first run; apply opens it once and closes it" in plan.notes


def busy(command):
    raise DeviceError("The app is busy")


@pytest.mark.parametrize("close", [lambda command: "", busy])  # what's said is the launch's failure, whatever the close does
def test_a_launch_the_device_refuses_is_said_once_and_the_rest_goes_on(tmp_path, close):
    b = scoped_retro(tmp_path)
    b.dev.on(f"monkey -p {RETROARCH} ", refuse)
    b.dev.on(f"am force-stop {RETROARCH}", close)
    plan = b.step.plan(b.run, b.earlier)
    cfg = "retroarch: retroarch.cfg doesn't exist yet; open retroarch once and leave it, then run again"
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(False, f"retroarch: {OPENING}"), Outcome(True, cfg, pending=True), SYSTEM_WAITS]
    assert did(b, RETROARCH) == ["open", "close"]  # it may be open all the same


@pytest.mark.parametrize("times, said", [(1, []), (2, [Outcome(False, f"flycast: {OPENING}")])])
def test_an_app_opened_for_a_copy_that_would_not_close_is_asked_once_more(tmp_path, times, said):
    b = sega_bench(tmp_path, opened=lambda dev: dev.remote_dirs.add(DATA))
    b.dev.on("am force-stop org.example.flycast", refused(times))
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert outcomes == said + [Outcome(True, f"flycast: copied 1 file from {BIOS}/{system} to {DATA}") for system in ("sega_dreamcast", "sega_naomi")]
    assert did(b, "org.example.flycast") == ["open", "close", "close", "copy", "copy"]


def test_an_app_that_would_not_close_after_its_first_run_is_closed_before_its_file_is_written(tmp_path, monkeypatch):
    first_run(b := scoped_retro(tmp_path), monkeypatch, {CFG_PATH: 1, SCOPED: 1})
    b.dev.on(f"am force-stop {RETROARCH}", refused(2))
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert outcomes[0] == Outcome(False, f"retroarch: {OPENING}") and all(outcome.ok for outcome in outcomes[1:])
    assert did(b, RETROARCH) == ["open", "close", "close", "close", "write", "copy"]


def test_a_device_lost_during_a_first_run_for_a_folder_stops_the_app(tmp_path):
    def lost(dev):
        dev.exists = refuse
        dev.on("true", refuse)

    b = sega_bench(tmp_path, opened=lost)
    assert b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier) == [Outcome(False, f"flycast: {OPENING}")] + [
        Outcome(False, f"flycast: copying {BIOS}/{system} to {DATA}: {NOT_ATTEMPTED}") for system in ("sega_dreamcast", "sega_naomi")]


@pytest.mark.parametrize("folder", [
    f"/storage/1234-ABCD/Android/data/{RETROARCH}/files/system",  # on a card that is out
    f"{STORAGE}/Android/data/com.retroarch/files/system",  # another build's
])
def test_an_app_is_never_opened_for_a_folder_a_key_names(tmp_path, folder):
    b = scoped_retro(tmp_path, CFG + f'system_directory = "{folder}"\n'.encode())
    for writes in (["close", "write"], []):  # its settings, on the first run alone
        b.dev.commands.clear()
        plan = b.step.plan(b.run, b.earlier)
        assert closes(plan) == ["retroarch"] * bool(writes) and copied(CD, folder, 1) in plan.lines
        assert to_open("retroarch", folder) in plan.notes
        assert not any("opens it once" in note for note in plan.notes)
        waits = Outcome(True, f"retroarch: {folder} isn't there yet; open retroarch once and leave it, then run again", pending=True)
        assert b.step.apply(b.run, plan, b.earlier)[-1] == waits and did(b, RETROARCH) == writes
    work = plan.data.apps[0]
    assert step_module._to_make(replace(work, first_run="launch")) == []  # nor waited for, when it's opened for a file


FLYCAST = f"{STORAGE}/Android/data/org.example.flycast/files"
INI = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.ini"),))
ONE_BIOS = "system_files: {bios: {systems: {sega_dreamcast: {}}}}\n"


def moving_bench(tmp_path):
    """An app with a file to write, whose key moves its saves, and a folder its first run is still to make for a copy."""
    saves = Mover("key", file="a.ini", key=("Dirs", "Saves"))
    places = {
        "a.ini": INI, "bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)),
        "saves": Place("folder", purpose="saves", at=(Alternative("app_external", "saves"),), moved_by=(saves,))}
    files = {f"{FLYCAST}/a.ini": 0, f"{FLYCAST}/saves/game.srm": 1, f"{BIOS}/sega_dreamcast/dc_boot.bin": 1}
    return system_bench(
        tmp_path, "flycast", places, ONE_BIOS, enabled("sega_dreamcast"), files, keys=(Key("a.ini", ("Dirs", "Saves"), "path"),),
        legacy=True, move_files=True)


def test_an_app_is_opened_before_its_files_move_and_is_closed_once(tmp_path, monkeypatch):
    first_run(b := moving_bench(tmp_path), monkeypatch, {f"{FLYCAST}/bios": 1})
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert all(outcome.ok and not outcome.pending for outcome in outcomes)
    assert did(b, "org.example.flycast") == ["open", "close", "move", "write", "copy"]


def test_an_app_whose_only_key_is_held_is_not_opened_nor_said_to_be(tmp_path):
    b = moving_bench(tmp_path)
    del b.dev.remote_files[f"{FLYCAST}/a.ini"]  # its first run would make it, but its one key waits
    b.dev.remote_dirs.add(f"{FLYCAST}/bios")
    b.dev.on(f"ls -A1 {FLYCAST}/saves", refuse)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.problems == [f"flycast: can't list {FLYCAST}/saves, so its saves folder stays as it is: Permission denied"]
    assert closes(plan) == [] and not any("opens it once" in note for note in plan.notes)
    b.step.apply(b.run, plan, b.earlier)
    assert did(b, "org.example.flycast") == ["copy"]


def test_a_device_lost_as_the_app_is_opened_marks_its_moves_not_attempted_too(tmp_path):
    b = moving_bench(tmp_path)

    def lost(command):
        b.dev.on("true", refuse)
        refuse(command)

    b.dev.on("monkey -p org.example.flycast ", lost)
    assert b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier) == [Outcome(False, f"flycast: {said}") for said in (
        OPENING, f"moving {FLYCAST}/saves to {STORAGE}/Save Files: {NOT_ATTEMPTED}", f"a.ini: {NOT_ATTEMPTED}",
        f"copying {BIOS}/sega_dreamcast to {FLYCAST}/bios: {NOT_ATTEMPTED}")]
    assert did(b, "org.example.flycast") == ["open"]  # nothing more is asked of it


def test_an_app_is_never_opened_for_a_folder_inside_one_a_key_names(tmp_path):
    data = Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=(Mover("key", file="a.ini", key=("Dirs", "Data")),))
    places = {"a.ini": INI, "data": data, "bios": Place("folder", purpose="bios", at=(Alternative("data", "bios"),))}
    card = "/storage/1234-ABCD/Android/data/org.example.flycast/files"  # out
    b = system_bench(
        tmp_path, "flycast", places, ONE_BIOS, enabled("sega_dreamcast"), {f"{BIOS}/sega_dreamcast/dc_boot.bin": 1},
        keys=(Key("a.ini", ("Dirs", "Data"), "path"),))
    b.dev.remote_files[f"{FLYCAST}/a.ini"] = f"[Dirs]\nData = {card}\n".encode()
    waits = Outcome(True, f"flycast: {card}/bios isn't there yet; open flycast once and leave it, then run again", pending=True)
    assert b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier) == [waits] and did(b, "org.example.flycast") == []


# Picks: WatermelonDS and melonDS, as shipped.

NDS = f"{BIOS}/nintendo_ds"
DS_FILES = {f"{NDS}/bios7.bin": 16 * KIB, f"{NDS}/bios9.bin": 4 * KIB, f"{NDS}/firmware.bin": 256 * KIB}
DSI_FILES = {f"{NDS}/dsi/bios7.bin": 64 * KIB, f"{NDS}/dsi/bios9.bin": 64 * KIB, f"{NDS}/dsi/firmware.bin": 128 * KIB, f"{NDS}/dsi/nand.bin": 1}
CUSTOM = "Settings > System > Custom BIOS and firmware"
DS_PICK = f"{NDS} as %s's bios folder ({CUSTOM}: DS BIOS directory, with Use custom BIOS and firmware on)"


DSI_PICKS = {
    "watermelonds": f"{NDS}/dsi as watermelonds's bios folder ({CUSTOM} > DSi profiles: Add profile; a DSi console needs the DS set picked too)",
    "melonds": f"{NDS}/dsi as melonds's bios folder ({CUSTOM}: DSi BIOS directory; a DSi console needs the DS set picked too)",
}
BOTH_APPS = pytest.mark.parametrize("app", DSI_PICKS)


def bios_picks(plan):
    return [line.split(" pick ")[-1] for line in of(plan, "pick") if "BIOS" in line]


def nds_bench(tmp_path, app, files, grants=(), config=""):
    b = rom_bench(tmp_path, app, enabled(nintendo_ds=app) + config)
    picks(b, *grants)
    b.dev.remote_files.update({path: bytes(size) for path, size in files.items()})
    return b


def picks(b, *folders):
    """You pick each of `folders`, under internal storage, in the app."""
    for folder in folders:
        b.dev.grant_table += f"    UriPermission{{1a2b {TREE}primary%3A{quote(folder, safe='')} [user 0]}}\n"


def but(files, folder, changes):
    """`files`, with those `changes` names in `folder` of another size, or gone (None)."""
    changed = {**files, **{f"{folder}/{name}": size for name, size in changes.items()}}
    return {path: size for path, size in changed.items() if size is not None}


def said_of(plan):
    """The picks, the warnings and the notes on your files."""
    return bios_picks(plan), of(plan, "warning"), [note for note in plan.notes if BIOS in note]


DSI_TOO = f"; the other set goes in {NDS}/dsi"  # how what is said of the DS folder's files ends


def incomplete(app, folder, what):
    return warned(app, f"{folder} isn't complete: {what}{DSI_TOO if folder == NDS else ''}")


def picked_but(app, folder, what):
    return warned(app, f"{folder} is picked, but {what}{DSI_TOO if folder == NDS else ''}")


@pytest.mark.parametrize("app, dsi", DSI_PICKS.items())
def test_each_set_you_supplied_is_asked_for_while_it_is_not_picked(tmp_path, app, dsi):
    b = rom_bench(tmp_path, app, enabled(nintendo_ds=app))
    assert bios_picks(b.step.plan(b.run, b.earlier)) == []  # DS games start without one, so there's nothing to say
    b.dev.remote_files.update({path: bytes(size) for path, size in {**DS_FILES, **DSI_FILES}.items()})
    plan = b.step.plan(b.run, b.earlier)
    assert bios_picks(plan) == [DS_PICK % app, dsi] and of(plan, "warning") == []  # nand.bin, the marker, is yours: no pick yet
    b.step.apply(b.run, plan, b.earlier)
    assert bios_picks(b.step.plan(b.run, b.earlier)) == [DS_PICK % app, dsi]


@pytest.mark.parametrize("grant, left", [
    ("primary%3ABIOS%2Fnintendo_ds%2Fdsi", [DS_PICK % "watermelonds"]),  # the DSi set, picked as told
    ("primary%3AMine", [DS_PICK % "watermelonds"]),  # one of your own that holds a nand.bin
    ("primary%3ABIOS%2Fnintendo_ds", None),  # the DS set
])
def test_a_folder_already_picked_is_left_alone(tmp_path, grant, left):
    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"), grants=[grant])
    b.dev.remote_files.update({path: bytes(size) for path, size in {**DS_FILES, **DSI_FILES}.items()})
    b.dev.remote_files[f"{STORAGE}/Mine/nand.bin"] = b"n"
    got = bios_picks(b.step.plan(b.run, b.earlier))
    assert got == left if left is not None else [pick.split(" as ")[0] for pick in got] == [f"{NDS}/dsi"]


@BOTH_APPS
def test_a_set_in_capitals_is_not_the_set_the_app_looks_for(tmp_path, app):  # it looks in the folder you pick by exact name
    b = nds_bench(tmp_path, app, {f"{NDS}/BIOS7.BIN": 16 * KIB, f"{NDS}/BIOS9.BIN": 4 * KIB, f"{NDS}/Firmware.bin": 256 * KIB})
    wrong = "BIOS7.BIN isn't named bios7.bin, BIOS9.BIN isn't named bios9.bin and Firmware.bin isn't named firmware.bin"
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [incomplete(app, NDS, wrong)], [])


def ppsspp_beside_melonds(tmp_path, old, data_folder, *folders):
    """PPSSPP, its data folder picked at `old` and wanted at `data_folder`, beside melonDS with `folders` picked; with --move-files."""
    config = enabled("sony_playstation_portable", nintendo_ds="melonds") + f"apps: {{ppsspp: {{data_folder: {data_folder}}}}}\n"
    melon = rom_bench(tmp_path / "melon", "melonds", config)
    picks(melon, *folders)
    dev = melon.dev
    install(dev, "org.example.ppsspp", 34, "1.0", uid=10161)
    dev.grant_table += "  * UID 10161 holds:\n"
    picks(melon, old)
    system = f"{STORAGE}/{old}/PSP/SYSTEM"
    dev.remote_files.update({f"{system}/ppsspp.ini": b"[General]\n", f"{system}/controls.ini": b"[ControlMapping]\n"})
    apps = [*melon.earlier["apps"].data, planned(tmp_path, "ppsspp", "org.example.ppsspp", target_sdk=34, permissions=())]
    return bench(tmp_path / "both", dev, apps, config=config, step=SettingsStep(move_files=True))


@pytest.mark.parametrize("folder, file, others, holds", [
    ("dsi", "nand.bin", [], "melonds's bios_dsi"),
    ("dsi", "nand.bin", ["BIOS/nintendo_ds"], f"{STORAGE}/Emulation/dsi, picked in melonds"),  # which holds a `nand.bin` too, so reap can't tell which is the DSi's
    ("ds", "bios7.bin", [], f"{STORAGE}/Emulation/ds, picked in melonds"),  # and nothing marks a DS set
])
def test_move_files_never_moves_a_data_folder_that_holds_a_folder_you_picked(tmp_path, folder, file, others, holds):
    """PPSSPP's data in `Emulation`, and one of melonDS's BIOS folders picked inside it."""
    theirs = f"{STORAGE}/Emulation/{folder}/{file}"
    b = ppsspp_beside_melonds(tmp_path, "Emulation", "Emulators/PPSSPP", f"Emulation/{folder}", *others)
    b.dev.remote_files.update({theirs: b"n", **{f"{STORAGE}/{other}/nand.bin": b"n" for other in others}})
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "move") == [] and any(f"also holds {holds}: " in note for note in plan.notes)
    b.step.apply(b.run, plan, b.earlier)
    assert theirs in b.dev.remote_files


@pytest.mark.parametrize("folders", [["Emulation/PPSSPP/ds"], []])
def test_a_data_folder_moves_up_into_its_parent_only_without_a_folder_you_picked(tmp_path, folders):
    old, new = f"{STORAGE}/Emulation/PPSSPP", f"{STORAGE}/Emulation"
    b = ppsspp_beside_melonds(tmp_path, "Emulation/PPSSPP", "Emulation", *folders)
    b.dev.remote_files.update({f"{STORAGE}/{folder}/bios7.bin": b"7" for folder in folders})
    plan = b.step.plan(b.run, b.earlier)
    note = f"ppsspp's data folder, {old}, also holds {old}/ds, picked in melonds: reap doesn't count or move what's in it"
    assert (note in plan.notes) == bool(folders)
    assert of(plan, "move") == ([] if folders else [f"  {'move':<16} {'ppsspp':<14} 1 item {old} -> {new}"])
    b.step.apply(b.run, plan, b.earlier)
    assert f"{old if folders else new}/PSP/SYSTEM/ppsspp.ini" in b.dev.remote_files
    assert all(f"{STORAGE}/{folder}/bios7.bin" in b.dev.remote_files for folder in folders)


SAVES, SAVE_FILES = f"{STORAGE}/Saves", f"{STORAGE}/Save Files"  # where the saves are, and where `folders.saves` has them now
OTHER_NAMES = ["/sdcard/Saves", f"{STORAGE}/saves", f"{SAVES}/", f"{STORAGE}//Saves"]


def shared_saves(tmp_path, app, old, *folders, config="", at=SAVES):
    """RetroArch, its saves in `at`, which its key calls `old`, beside a DS app with `folders` picked; with --move-files."""
    config = enabled("nintendo_snes", nintendo_ds=app) + config
    ds = rom_bench(tmp_path / "ds", app, config)
    picks(ds, *folders)
    dev = ds.dev
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files.update({CFG_PATH: CFG.replace(b'"default"', f'"{old}"'.encode()), f"{at}/a.srm": b"a", f"{at}/ds/bios7.bin": b"7"})
    dev.remote_dirs.add(SAVE_FILES)
    dev.shared_storage = True  # it knows the folder by each of those names
    apps = [*ds.earlier["apps"].data, planned(tmp_path, "retroarch", RETROARCH)]
    return bench(tmp_path / "both", dev, apps, config=config, step=SettingsStep(move_files=True))


def saves_move(old):
    return f"  {'move':<16} {'retroarch':<14} 2 items {old} -> {SAVE_FILES}"


@BOTH_APPS
@pytest.mark.parametrize("folders", [["Saves"], ["Saves", "Save Files"]])  # the second: picked since, with the old grant left
def test_a_shared_saves_folder_moves_though_a_ds_app_has_it_picked(tmp_path, app, folders):
    b = shared_saves(tmp_path, app, SAVES, *folders)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "move") == [saves_move(SAVES)] and not any("also holds" in note for note in plan.notes)
    b.step.apply(b.run, plan, b.earlier)
    assert {f"{SAVE_FILES}/a.srm", f"{SAVE_FILES}/ds/bios7.bin"} <= set(b.dev.remote_files)
    assert f'savefile_directory = "{SAVE_FILES}"'.encode() in b.dev.remote_files[CFG_PATH]


@pytest.mark.parametrize("old, config", [
    *((name, "") for name in OTHER_NAMES), (SAVES, "apps: {melonds: {settings: {folders: {saves: save files}}}}\n")])
def test_a_shared_saves_folder_is_the_one_picked_by_any_of_its_names(tmp_path, old, config):
    b = shared_saves(tmp_path, "melonds", old, "Saves", config=config)
    assert of(b.step.plan(b.run, b.earlier), "move") == [saves_move(old)]


@pytest.mark.parametrize("old", [SAVES, *OTHER_NAMES])
def test_a_folder_picked_inside_a_shared_saves_folder_keeps_it_where_it_is(tmp_path, old):
    b = shared_saves(tmp_path, "melonds", old, "Saves/ds")
    plan = b.step.plan(b.run, b.earlier)
    note = f"retroarch's saves folder, {old}, also holds {SAVES}/ds, picked in melonds: reap doesn't count or move what's in it"
    assert of(plan, "move") == [] and note in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert f"{SAVES}/ds/bios7.bin" in b.dev.remote_files and not any(c.startswith("mv ") for c in b.dev.commands)


@pytest.mark.parametrize("folders, yours, holds", [
    (["Saves/retro/ds"], "", f"{SAVES}/retro/ds, picked in melonds"),
    ([], ", system_files: Saves/retro/BIOS", "folders.system_files"),
])
def test_a_move_up_into_a_parent_folder_takes_nothing_else_along(tmp_path, folders, yours, holds):
    old = f"{SAVES}/retro"
    b = shared_saves(tmp_path, "melonds", old, *folders, config=f"settings: {{folders: {{saves: Saves{yours}}}}}\n", at=old)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "move") == []
    assert f"retroarch's saves folder, {old}, also holds {holds}: reap doesn't count or move what's in it" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert f"{old}/ds/bios7.bin" in b.dev.remote_files and not any(c.startswith("mv ") for c in b.dev.commands)


def test_a_folder_picked_in_an_app_whose_saves_go_elsewhere_stays_and_the_note_says_it_is_that_one(tmp_path):
    b = shared_saves(tmp_path, "melonds", SAVES, "Saves", config="apps: {melonds: {settings: {folders: {saves: DS Saves}}}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "move") == []
    assert f"retroarch's saves folder, {SAVES}, is also picked in melonds: reap doesn't count or move what's in it" in plan.notes


@BOTH_APPS
def test_folders_of_your_own_that_you_picked_are_left_alone(tmp_path, app):
    mine = ["One", "Two"]  # two DSi sets: WatermelonDS takes several profiles
    b = nds_bench(tmp_path / "two", app, {**DSI_FILES, **{f"{STORAGE}/{folder}/nand.bin": 1 for folder in mine}}, mine)
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [], [])
    inside = "BIOS/nintendo_ds/mine"  # one in the DS set's folder
    files = {path.replace(f"{NDS}/dsi", f"{STORAGE}/{inside}"): size for path, size in DSI_FILES.items()}
    b = nds_bench(tmp_path / "inside", app, files, [inside])
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [], [])


@BOTH_APPS
@pytest.mark.parametrize("folder, changes, wrong", [
    (NDS, {"bios9.bin": None}, "bios9.bin isn't there"),
    (NDS, {"bios7.bin": 64 * KIB}, "bios7.bin is 64 KiB, not 16 KiB"),  # the DSi's
    (NDS, {"firmware.bin": 0}, "firmware.bin is empty"),
    (NDS, {"bios7.bin": None, "BIOS7.BIN": 5}, "BIOS7.BIN isn't named bios7.bin"),  # its size isn't looked at
    (NDS, {"firmware.bin": 5, "bios9.bin": 0}, "bios9.bin is empty and firmware.bin is 5 bytes, not 128 KiB, 256 KiB or 512 KiB"),
    (NDS, {"bios9.bin": None, "firmware.bin": None}, "bios9.bin isn't there and firmware.bin isn't there"),
    (f"{NDS}/dsi", {"nand.bin": None}, "nand.bin isn't there"),
    (f"{NDS}/dsi", {"firmware.bin": 256 * KIB}, "firmware.bin is 256 KiB, not 128 KiB"),  # the DS's
    (f"{NDS}/dsi", {"nand.bin": 0}, "nand.bin is empty"),
    (f"{NDS}/dsi", {"nand.bin": None, "NAND.BIN": 1}, "NAND.BIN isn't named nand.bin"),
    (f"{NDS}/dsi", {"nand.bin": 0, "bios7.bin": None}, "bios7.bin isn't there and nand.bin is empty"),
    (f"{NDS}/dsi", {"bios7.bin": None, "bios9.bin": None, "firmware.bin": None}, "bios7.bin isn't there, bios9.bin isn't there and firmware.bin isn't there"),
])
def test_a_set_that_is_not_complete_is_not_asked_for_and_what_is_wrong_is_said(tmp_path, app, folder, changes, wrong):
    """Beside the other set, complete, which is asked for; then put right, and asked for too. Neither is ever picked."""
    b = nds_bench(tmp_path, app, but({**DS_FILES, **DSI_FILES}, folder, changes))
    ds, dsi = DS_PICK % app, DSI_PICKS[app]
    for _run in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert said_of(plan) == ([dsi if folder == NDS else ds], [incomplete(app, folder, wrong)], [])
        b.step.apply(b.run, plan, b.earlier)
    for name in changes:
        b.dev.remote_files.pop(f"{folder}/{name}", None)
    b.dev.remote_files.update({path: bytes(size) for path, size in {**DS_FILES, **DSI_FILES}.items()})
    plan = b.step.plan(b.run, b.earlier)
    assert said_of(plan) == ([ds, dsi], [], [])
    b.step.apply(b.run, plan, b.earlier)
    assert said_of(b.step.plan(b.run, b.earlier)) == ([ds, dsi], [], [])


@BOTH_APPS
@pytest.mark.parametrize("folder, gone", [(NDS, "bios9.bin"), (f"{NDS}/dsi", "nand.bin")])  # nand.bin is the DSi folder's marker
def test_a_folder_of_yours_already_picked_is_warned_about_once_a_file_is_gone(tmp_path, app, folder, gone):
    b = nds_bench(tmp_path, app, {**DS_FILES, **DSI_FILES}, grants=["BIOS/nintendo_ds", "BIOS/nintendo_ds/dsi"])
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [], [])
    del b.dev.remote_files[f"{folder}/{gone}"]
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [picked_but(app, folder, f"{gone} isn't there")], [])


@BOTH_APPS
def test_yours_picked_under_a_name_in_another_case_is_yours(tmp_path, app):  # Android's grant has the name as it is there
    b = nds_bench(tmp_path, app, {f"{NDS}/DSi/nand.bin": 1}, grants=["BIOS/nintendo_ds/DSi"])
    gone = "bios7.bin isn't there, bios9.bin isn't there and firmware.bin isn't there"
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [picked_but(app, f"{NDS}/dsi", gone)], [])


@BOTH_APPS
def test_a_folder_of_yours_already_picked_with_none_of_the_set_is_warned_about(tmp_path, app):  # the app may be set to use it
    b = nds_bench(tmp_path, app, {f"{NDS}/readme.txt": 1}, grants=["BIOS/nintendo_ds"])
    gone = "bios7.bin isn't there, bios9.bin isn't there and firmware.bin isn't there"
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [picked_but(app, NDS, gone)], [not_used(app, NDS, "1 file")])
    del b.dev.remote_files[f"{NDS}/readme.txt"]
    b.dev.remote_dirs.add(NDS)
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [picked_but(app, NDS, gone)], [])


@BOTH_APPS
@pytest.mark.parametrize("yours", [{f"{NDS}/dsi/bios7.bin": 5}, {f"{NDS}/dsi/junk.bin": 5}])
def test_nothing_is_said_of_yours_while_a_dsi_folder_of_your_own_is_picked(tmp_path, app, yours):
    b = nds_bench(tmp_path, app, {**DS_FILES, **yours, f"{STORAGE}/Mine/nand.bin": 1}, grants=["Mine"])
    assert said_of(b.step.plan(b.run, b.earlier)) == ([DS_PICK % app], [], [])


STRAY = {**DS_FILES, f"{NDS}/nand.bin": 1, **{path: size for path, size in DSI_FILES.items() if "nand" not in path}}


@BOTH_APPS
def test_the_ds_folder_picked_as_asked_is_not_a_dsi_folder_of_your_own(tmp_path, app):
    """Its `nand.bin`, the DSi folder's marker, was put in `nintendo_ds` and not in `dsi`."""
    b = nds_bench(tmp_path, app, STRAY)
    lacks, stray = [incomplete(app, f"{NDS}/dsi", "nand.bin isn't there")], [not_used(app, NDS, "1 file")]

    def run():
        plan = b.step.plan(b.run, b.earlier)
        b.step.apply(b.run, plan, b.earlier)
        return said_of(plan)

    assert run() == ([DS_PICK % app], lacks, stray)
    picks(b, "BIOS/nintendo_ds")
    assert run() == ([], lacks, stray)
    b.dev.remote_files[f"{NDS}/dsi/nand.bin"] = b"n"
    assert run() == ([DSI_PICKS[app]], [], stray)
    del b.dev.remote_files[f"{NDS}/nand.bin"]
    assert run() == ([DSI_PICKS[app]], [], [])


@BOTH_APPS
@pytest.mark.parametrize("ds", ["BIOS/nintendo_ds", "BIOS/Nintendo_DS"])  # as it's named on the device
def test_a_dsi_folder_of_your_own_is_seen_beside_the_ds_folder_picked_as_asked(tmp_path, app, ds):
    yours = {path.replace(NDS, f"{STORAGE}/{ds}"): size for path, size in {**STRAY, **DSI_FILES}.items()}
    b = nds_bench(tmp_path, app, {**yours, f"{STORAGE}/Mine/nand.bin": 1}, grants=[ds, "Mine"])
    assert DSI_PICKS[app] not in bios_picks(b.step.plan(b.run, b.earlier))


REFUSED = f"{STORAGE}/Android/data/org.example.files/BIOS"


@BOTH_APPS
@pytest.mark.parametrize("files", [
    {**DS_FILES, **DSI_FILES},
    {f"{NDS}/bios7.bin": 5, f"{NDS}/a.txt": 1, f"{NDS}/dsi/nand.bin": 1},  # what else is wrong there is no matter
])
def test_a_folder_the_picker_refuses_is_one_note_for_each_set_and_nothing_to_pick(tmp_path, app, files):
    config = f"settings: {{folders: {{system_files: {REFUSED}}}}}\n"
    b = nds_bench(tmp_path, app, {path.replace(BIOS, REFUSED): size for path, size in files.items()}, config=config)
    for _ in range(2):
        plan = b.step.plan(b.run, b.earlier)
        refused = [f"{app}'s bios folder can't be {REFUSED}/{folder}: the picker refuses it" for folder in ("nintendo_ds", "nintendo_ds/dsi")]
        assert [note for note in plan.notes if REFUSED in note] == refused
        assert bios_picks(plan) == [] and of(plan, "warning") == []
        b.step.apply(b.run, plan, b.earlier)


@BOTH_APPS
def test_a_folder_you_picked_is_picked_even_where_reap_takes_the_picker_to_refuse_it(tmp_path, app):
    folders = [f"{REFUSED}/nintendo_ds".removeprefix(f"{STORAGE}/"), f"{REFUSED}/nintendo_ds/dsi".removeprefix(f"{STORAGE}/")]
    files = {path.replace(BIOS, REFUSED): size for path, size in {**DS_FILES, **DSI_FILES}.items()}
    b = nds_bench(tmp_path, app, files, folders, f"settings: {{folders: {{system_files: {REFUSED}}}}}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert [note for note in plan.notes if REFUSED in note] == [] and bios_picks(plan) == [] and of(plan, "warning") == []


def not_used(app, folder, files, what="looks only for bios7.bin, bios9.bin and firmware.bin"):
    return f"{app}: {files} in {folder} not used: {app} {what} there{DSI_TOO if folder == NDS else ''}"


def deep(app, folder, file):
    name = file.split("/")[-1]
    return f"{app}: {folder}/{file} not used: {app} looks for {name} only at the top of {folder}; move it there"


def many_deep(app, folder, files, first):
    return f"{app}: {files} in {folder} not used: {app} looks for them only at the top of that folder, {folder}/{first} for one; move them there"


@BOTH_APPS
@pytest.mark.parametrize("files, notes", [
    ({f"{NDS}/nand.bin": 1}, [(not_used, NDS, "1 file")]),  # the DSi's, in the DS folder
    ({path.replace(NDS, f"{NDS}/ds"): size for path, size in DS_FILES.items()}, [
        (deep, NDS, "ds/bios7.bin"), (deep, NDS, "ds/bios9.bin"), (deep, NDS, "ds/firmware.bin")]),
    ({path.replace("/dsi/", "/dsi/x/"): size for path, size in DSI_FILES.items()}, [(many_deep, f"{NDS}/dsi", "4 files", "x/bios7.bin")]),
    ({f"{NDS}/DSI_bios7.bin": 1, f"{NDS}/DSI_nand.bin": 1}, [(not_used, NDS, "2 files")]),  # as copy-library's library has it
    ({f"{NDS}/a.txt": 1, f"{NDS}/dsi/b.txt": 1, f"{NDS}/dsi/c/nand.bin": 1, f"{NDS}/dsi/c/d.txt": 1}, [
        (not_used, NDS, "1 file"), (deep, f"{NDS}/dsi", "c/nand.bin"), (not_used, f"{NDS}/dsi", "2 files", "doesn't look for them")]),
])
def test_files_that_are_no_use_where_they_are_are_said_as_where_reap_copies(tmp_path, app, files, notes):
    b = nds_bench(tmp_path, app, files)
    for _ in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert said_of(plan) == ([], [], [note(app, *of_it) for note, *of_it in notes])
        b.step.apply(b.run, plan, b.earlier)


@BOTH_APPS
def test_files_that_are_no_use_are_said_beside_the_pick_the_warning_and_the_folder_picked(tmp_path, app):
    junk = {f"{NDS}/a.txt": 1, f"{NDS}/old/bios9.bin": 4 * KIB}
    b = nds_bench(tmp_path, app, {**DS_FILES, **junk})
    both = [not_used(app, NDS, "2 files")]  # a good bios9.bin is at the top
    assert said_of(b.step.plan(b.run, b.earlier)) == ([DS_PICK % app], [], both)
    b.dev.remote_files[f"{NDS}/bios9.bin"] = bytes(5)
    small = [incomplete(app, NDS, "bios9.bin is 5 bytes, not 4 KiB")]
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], small, [deep(app, NDS, "old/bios9.bin"), not_used(app, NDS, "1 file")])
    b.dev.remote_files[f"{NDS}/bios9.bin"] = bytes(4 * KIB)
    picks(b, "BIOS/nintendo_ds")
    assert said_of(b.step.plan(b.run, b.earlier)) == ([], [], both)


@BOTH_APPS
def test_the_dsi_set_is_not_counted_among_the_files_of_the_ds_folder(tmp_path, app):
    b = nds_bench(tmp_path, app, DSI_FILES)
    assert said_of(b.step.plan(b.run, b.earlier)) == ([DSI_PICKS[app]], [], [])


PICKED = "system_files: {bios: {systems: {sony_playstation_2: {}}}}\n"


def picked_bench(tmp_path, files, holds=None):
    """An app whose stored scan may not say what it looks for in the folder you pick."""
    bios = Place("folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), holds=holds)
    return system_bench(tmp_path, "armsx2", {"bios": bios}, PICKED, PS2, {f"{PS2_BIOS}/{name}": size for name, size in files.items()})


@pytest.mark.parametrize("others, goes", [
    (["b"], f"the other set goes in {PS2_BIOS}/b"),
    (["b", "c/d"], f"the other sets go in {PS2_BIOS}/b and {PS2_BIOS}/c/d"),
])
def test_what_is_said_of_a_set_names_the_folders_of_the_systems_other_sets(tmp_path, others, goes):
    def bench_of(name, holds, files):
        places = {"bios": [None, holds]} | {f"bios_{n}": [other, None] for n, other in enumerate(others)}
        block = "system_files:\n" + "".join(
            f"  {place}: {{systems: {{sony_playstation_2: {{{f'from: {other}' if other else ''}}}}}}}\n" for place, (other, _holds) in places.items())
        folders = {place: Place("folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), holds=looks)
                   for place, (_other, looks) in places.items()}
        b = system_bench(tmp_path / name, "armsx2", folders, block, PS2, {f"{PS2_BIOS}/{name}": 1 for name in files})
        return said_of(b.step.plan(b.run, b.earlier))

    a, b = BiosFile("a.bin"), BiosFile("b.bin")
    assert bench_of("holds", (a, b), ["a.bin", "x.bin", "sub/b.bin"]) == ([], [
        warned("armsx2", f"{PS2_BIOS} isn't complete: b.bin isn't there; {goes}")], [
        f"armsx2: {PS2_BIOS}/sub/b.bin not used: armsx2 looks for b.bin only at the top of {PS2_BIOS}; move it there",
        f"armsx2: 1 file in {PS2_BIOS} not used: armsx2 looks only for a.bin and b.bin there; {goes}"])
    assert bench_of("no holds", None, ["sub/x.bin"]) == ([], [], [
        f"armsx2: 1 file in {PS2_BIOS} not used: armsx2 looks for files at its top; {goes}"])


@pytest.mark.parametrize("files, holds, said", [
    ({"a.bin": 5, "b.bin": 0}, None, ([f"{PS2_BIOS} as armsx2's bios folder"], [], [])),
    ({"a.bin": 0}, None, ([], [incomplete("armsx2", PS2_BIOS, "a.bin is empty")], [])),
    ({"deep/a.bin": 5}, None, ([], [], [f"armsx2: 1 file in {PS2_BIOS} not used: armsx2 looks for files at its top"])),
    ({"a.7z": 5}, (BiosFile("a.zip"),), ([f"{PS2_BIOS} as armsx2's bios folder"], [], [])),
    ({"b.bin": 5}, (BiosFile("a.zip"), BiosFile("b.bin")), ([], [incomplete("armsx2", PS2_BIOS, "a.zip isn't there")], [])),
])
def test_a_folder_you_pick_for_an_app_whose_scan_names_no_file_or_a_zip(tmp_path, files, holds, said):
    b = picked_bench(tmp_path, files, holds)
    assert said_of(b.step.plan(b.run, b.earlier)) == said


def test_a_set_on_a_card_is_picked_there(tmp_path):
    card = "/storage/1234-ABCD/BIOS"
    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds") + f"settings: {{folders: {{system_files: {card}}}}}\n")
    b.dev.remote_files.update({path.replace(BIOS, card): bytes(size) for path, size in DS_FILES.items()})
    assert [pick.split(" as ")[0] for pick in bios_picks(b.step.plan(b.run, b.earlier))] == [f"{card}/nintendo_ds"]


def test_flycasts_two_systems_share_a_folder_and_naomi_needs_its_bios(tmp_path):
    """Flycast as shipped, with the folder its first run makes."""
    dev = nova_device()
    dev.switch = "1"
    install(dev, "org.example.flycast", 34, "1.0", uid=10160)
    own, yours = f"{STORAGE}/Android/data/org.example.flycast/files/data", f"{BIOS}/sega_dreamcast"
    dev.remote_dirs.add(own)
    dev.remote_files.update({f"{yours}/dc_boot.bin": bytes(2 * MIB), f"{yours}/dc/vmu.bin": b"v"})
    apps = [planned(tmp_path, "flycast", "org.example.flycast", target_sdk=34, permissions=())]
    b = bench(tmp_path, dev, apps, config=enabled("sega_dreamcast", "sega_naomi"), step=SettingsStep(apps=Apps()))
    folders = f"{BIOS}/sega_naomi, {own} or {STORAGE}/ROMs/naomi"
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [
        copied(yours, own, 1, "flycast"),
        warned("flycast", f"sega_naomi may not work without naomi.zip or naomi.7z: none in {folders}")]
    dev.remote_files[f"{STORAGE}/ROMs/naomi/naomi.zip"] = b"zip"  # beside the games
    assert of(b.step.plan(b.run, b.earlier), "warning") == []


@pytest.mark.parametrize("folder, holds, lacks", [
    ("MyBios", "naomi.zip", None),  # one it looks in for a BIOS
    ("Arcade", "naomi.7z", None),  # a game folder, of another name than reap asks for
    ("MyBios", "dc/naomi.zip", " or a folder you picked in flycast"),  # it looks at the top
    ("MyBios", None, ""),  # gone: the grant is left
])
def test_naomis_bios_in_a_folder_you_picked_in_flycast_is_found(tmp_path, folder, holds, lacks):
    dev = nova_device()
    dev.switch = "1"
    install(dev, "org.example.flycast", 34, "1.0", uid=10160)
    own, roms = f"{STORAGE}/Android/data/org.example.flycast/files/data", f"{STORAGE}/ROMs/naomi"
    dev.remote_dirs.add(own)
    dev.grant_table = "  * UID 10160 holds:\n"
    apps = [planned(tmp_path, "flycast", "org.example.flycast", target_sdk=34, permissions=())]
    b = bench(tmp_path, dev, apps, config=enabled("sega_naomi"), step=SettingsStep(apps=Apps()))
    picks(b, folder)
    if holds is not None:
        dev.remote_files[f"{STORAGE}/{folder}/{holds}"] = b"zip"
    looked = f"{BIOS}/sega_naomi, {own}, {roms}{lacks}" if lacks else f"{BIOS}/sega_naomi, {own} or {roms}"
    missed = [warned("flycast", f"sega_naomi may not work without naomi.zip or naomi.7z: none in {looked}")]
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == ([] if lacks is None else missed)


def test_a_flycast_that_has_not_run_gets_its_files_after_you_open_it(tmp_path):
    """Its first run asks for a tap, so reap doesn't open it for the folder."""
    dev = nova_device()
    dev.switch = "1"
    install(dev, "org.example.flycast", 34, "1.0", uid=10160)
    own, yours = f"{STORAGE}/Android/data/org.example.flycast/files/data", f"{BIOS}/sega_naomi"
    dev.remote_files[f"{yours}/naomi.zip"] = b"zip"
    apps = [planned(tmp_path, "flycast", "org.example.flycast", target_sdk=34, permissions=())]
    b = bench(tmp_path, dev, apps, config=enabled("sega_naomi"), step=SettingsStep(apps=Apps()))
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(yours, own, 1, "flycast")]
    assert to_open("flycast", own) in plan.notes
    waits = Outcome(True, f"flycast: {own} isn't there yet; open flycast once and leave it, then run again", pending=True)
    assert waits in b.step.apply(b.run, plan, b.earlier) and not any(c.startswith("monkey") for c in dev.commands)
    dev.remote_dirs.add(own)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert dev.remote_files[f"{own}/naomi.zip"] == b"zip"
