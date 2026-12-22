"""System files (docs/topics/writing.md#system-files) in the settings step: what each app is asked for, given or warned
about, on a made-up Retroid Pocket Nova whose files live in `remote_files`."""

import shutil

import pytest

from reap.appdata import Alternative, Apps, Build, Facts, Mover, Place, Source, StoredScan, data_dir, save_stored
from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.run import Outcome
from reap.settings.step import SettingsStep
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


def ps2_bench(tmp_path, files=(), config=PS2, at=("app_external", "bios"), block=ASK, **kwargs):
    places = {"bios": Place("folder", purpose="bios", at=(Alternative(*at),))}
    return system_bench(tmp_path, "armsx2", places, block, config, files, **kwargs)


def of(plan, *actions):
    """The plan's lines with one of `actions`, but for the one on closing apps."""
    return [line for line in plan.lines if line.split()[0] in actions and "closes" not in line]


def warned(app, text):
    return f"  {'warning':<16} {app:<14} {text}"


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
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/{system}", SYSTEM, len(files))]
    b.step.apply(b.run, plan, b.earlier)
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


def test_two_systems_with_the_same_file_copy_it_once(tmp_path):
    both = {f"{BIOS}/{system}/neogeo.zip": b"zip" for system in ("arcade_finalburnneo", "snk_neo_geo")}
    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), both)
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", SYSTEM, 1)]
    b.step.apply(b.run, plan, b.earlier)
    again = b.step.plan(b.run, b.earlier)
    assert not again.changes and not any("same file" in note for note in [*plan.notes, *again.notes])


def test_a_file_that_comes_with_one_system_meets_anothers_need(tmp_path):
    config = "systems: {snk_neo_geo: {enabled: true}, arcade_finalburnneo: {enabled: true}}\n"  # Neo Geo first
    b = retro_bench(tmp_path, config, {f"{BIOS}/arcade_finalburnneo/neogeo.zip": 1})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", SYSTEM, 1)]


def test_two_of_your_files_that_want_one_place_and_differ_are_a_note(tmp_path):
    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
    for name, other in (("size", b"longer"), ("bytes", b"yyy")):
        b = retro_bench(tmp_path / name, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: other})
        note = f"retroarch: {arcade} and {geo} go to one place and aren't the same file; reap uses the first"
        plan = b.step.plan(b.run, b.earlier)
        assert note in plan.notes and of(plan, "copy", "warning") == [copied(f"{BIOS}/arcade_finalburnneo", SYSTEM, 1)]
        b.step.apply(b.run, plan, b.earlier)
        again = b.step.plan(b.run, b.earlier)
        assert not again.changes and not any("same file" in each for each in again.notes)


def test_a_wrong_file_from_one_system_does_not_take_the_place_of_anothers_good_one(tmp_path):
    snes, sgb = f"{BIOS}/nintendo_snes/SGB1.sfc", f"{BIOS}/nintendo_super_game_boy/SGB1.sfc"
    both = enabled("nintendo_snes", "nintendo_super_game_boy")
    wrong = warned("retroarch", f"{snes} is 100 bytes, not 256 KiB: not copied")
    b = retro_bench(tmp_path / "both", both, {snes: 100, sgb: 256 * KIB})
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [copied(f"{BIOS}/nintendo_super_game_boy", SYSTEM, 1), wrong]
    b = retro_bench(tmp_path / "wrong", both, {snes: 100})
    lacks = f"nintendo_super_game_boy may not work without SGB1.sfc of 256 KiB: none in {BIOS}/nintendo_super_game_boy or {SYSTEM}"
    assert of(b.step.plan(b.run, b.earlier), "copy", "warning") == [wrong, warned("retroarch", lacks)]


def test_the_app_holding_the_second_of_two_rivals_is_one_note(tmp_path):
    arcade, geo = (f"{BIOS}/{system}/neogeo.zip" for system in ("arcade_finalburnneo", "snk_neo_geo"))
    b = retro_bench(tmp_path, enabled("arcade_finalburnneo", "snk_neo_geo"), {arcade: b"xxx", geo: b"yyy", f"{SYSTEM}/fbneo/neogeo.zip": b"yyy"})
    assert [note for note in b.step.plan(b.run, b.earlier).notes if "same file" in note] == [
        f"retroarch: {SYSTEM}/fbneo/neogeo.zip isn't the same file as {arcade}; reap leaves it. Delete it to have yours copied"]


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
    exists, shell = b.dev.exists, b.dev.shell

    def real(text):  # as Android's shared storage finds it: in any case, keeping the case it was made with
        return text.replace(f"{BIOS}/snk_neo_geo", f"{BIOS}/Snk_Neo_Geo").replace(f"{SYSTEM}/fbneo", f"{SYSTEM}/FBNeo")

    b.dev.exists = lambda path: exists(real(path))
    b.dev.shell = lambda command: shell(real(command))
    plan = b.step.plan(b.run, b.earlier)
    assert of(plan, "warning") == [] and bool(of(plan, "copy")) == ("other" in theirs)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert all(outcome.ok for outcome in outcomes) and not b.step.plan(b.run, b.earlier).changes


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
    assert f"retroarch: 1 file in {BIOS}/sega_cd not copied: only retroarch makes folders in {own}" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert f"{own}/bios_CD_U.bin" in b.dev.remote_files and not any(own in c for c in b.dev.commands if c.startswith("mkdir"))
    b = retro_bench(tmp_path / "fresh", enabled("sega_cd"), files, granted=())  # it hasn't made the folder yet
    plan = b.step.plan(b.run, b.earlier)
    assert f"retroarch: its system files are copied once it has made {own}" in plan.notes
    waits = Outcome(True, f"retroarch: {own} isn't there yet; open retroarch once and leave it, then run again", pending=True)
    assert waits in b.step.apply(b.run, plan, b.earlier) and f"{own}/bios_CD_U.bin" not in b.dev.remote_files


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


def test_a_copy_that_comes_out_another_size_fails(tmp_path):
    b = retro_bench(tmp_path, enabled("sega_cd"), {f"{BIOS}/sega_cd/bios_CD_U.bin": 9})

    def short(command):
        b.dev.remote_files[f"{SYSTEM}/bios_CD_U.bin.reap-tmp"] = b"123"
        return ""

    b.dev.on(f"cp {BIOS}/sega_cd/", short)
    outcomes = b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert Outcome(False, f"retroarch: {SYSTEM}/bios_CD_U.bin isn't the size of yours after copying") in outcomes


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
