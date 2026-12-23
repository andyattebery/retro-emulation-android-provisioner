"""Dolphin's shipped facts through the settings step, on a made-up Retroid Pocket 5: the whole path from its stored
scan and mapping to the file its pad's binds are in and the ROM folder it's asked for. The step's rules have their own
tests (test_settings_step.py, test_settings_wanted.py); these hold Dolphin's data to them."""

import pytest

from reap.device.facts import installed_packages
from reap.scan.apps import dolphin
from reap.settings.encoders import DOLPHIN_KEYS
from tests.fakes import device_props
from tests.test_settings_step import NOVA, STORAGE, TREE, bench, install, nova_device, planned, set_lines

DOLPHIN = "org.dolphinemu.dolphinemu"
CONFIG = f"{STORAGE}/Android/data/{DOLPHIN}/files/Config"
PADS, INI = f"{CONFIG}/GCPadNew.ini", f"{CONFIG}/Dolphin.ini"
GAMECUBE = "systems: {nintendo_gamecube: {enabled: true}}\n"
RP5 = device_props(**{
    "ro.serialno": "NOVA0001", "ro.product.manufacturer": "Retroid", "ro.product.model": "Retroid Pocket 5",
    "ro.product.device": "kona", "ro.build.version.sdk": "33",
})
PAD = """\
[GCPad1]
Device = Android/1/Xbox Wireless Controller
Buttons/A = `Button A`
Buttons/B = `Button B`
Buttons/X = `Button X`
Buttons/Y = `Button Y`
Buttons/Z = `Button R1`
Buttons/Start = `Start`
Triggers/L = `Axis 17+`
Triggers/L-Analog = `Axis 17+`
Triggers/R = `Axis 18+`
Triggers/R-Analog = `Axis 18+`
D-Pad/Up = `Axis 16-`
D-Pad/Down = `Axis 16+`
D-Pad/Left = `Axis 15-`
D-Pad/Right = `Axis 15+`
Main Stick/Up = `Axis 1-`
Main Stick/Down = `Axis 1+`
Main Stick/Left = `Axis 0-`
Main Stick/Right = `Axis 0+`
C-Stick/Up = `Axis 14-`
C-Stick/Down = `Axis 14+`
C-Stick/Left = `Axis 11-`
C-Stick/Right = `Axis 11+`
"""


def on(tmp_path, props=RP5, config=GAMECUBE, **files):
    """The step with Dolphin on the device: its settings files as its first launch leaves them, or `files`."""
    dev = nova_device()
    dev.props.update(props)
    install(dev, DOLPHIN, 37, "2609b")
    dev.remote_files.update({INI: files.get("ini", b"[Analytics]\nID = 1\n"), PADS: files.get("pads", b"")})
    return bench(tmp_path, dev, [planned(tmp_path, "dolphin", DOLPHIN, target_sdk=37)], config=config)


def wanted(plan):
    """What the plan would write, by key, as `key -> value` from its set lines."""
    return {line.split("GCPad1/")[1].split("  ")[0]: line.rpartition(" -> ")[2].strip("'") for line in set_lines(plan)}


def test_a_fresh_install_gets_the_whole_pad_and_one_pick(tmp_path):
    dev = nova_device()
    dev.props.update(RP5)

    def launch(command):  # the first launch makes the files, GCPadNew.ini empty
        dev.remote_files.update({INI: b"[Analytics]\nID = 1\n", PADS: b""})
        return ""

    dev.on(f"monkey -p {DOLPHIN} ", launch)
    b = bench(tmp_path, dev, [planned(tmp_path, "dolphin", DOLPHIN, outcome="install", target_sdk=37)], config=GAMECUBE)
    plan = b.step.plan(b.run, b.earlier)
    assert len(set_lines(plan)) == 23
    pick = f"  pick             dolphin        pick {STORAGE}/ROMs/gc as dolphin's roms folder"
    assert pick in plan.lines
    assert "dolphin: no hotkey keys" in plan.notes and not any("bind" in note for note in plan.notes)
    install(dev, DOLPHIN, 37, "2609b")  # what the apps step did
    b.run.installed = installed_packages(dev)  # and what the pipeline reads again after it
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert [outcome.message for outcome in outcomes if not outcome.ok] == []
    assert dev.remote_files[PADS] == PAD.encode()
    assert dev.remote_files[INI] == b"[Analytics]\nID = 1\n"  # nothing of reap's goes there
    assert b.step.plan(b.run, b.earlier).lines == [pick]  # it isn't in Dolphin's list yet


def test_dolphins_own_save_leaves_nothing_to_write(tmp_path):
    saved = PAD.replace("[GCPad1]\n", "[GCPad1]\nRumble/Motor = `Android/0/Device Sensors:Motor 0`\n") + "[GCPad2]\nDevice = Android/2/Pad\n"
    b = on(tmp_path, pads=saved.encode())
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_the_nintendo_layout_swaps_the_face_buttons(tmp_path):
    b = on(tmp_path, config=GAMECUBE + "apps: {dolphin: {settings: {controls: {layout: nintendo}}}}\n")
    got = wanted(b.step.plan(b.run, b.earlier))
    assert {key: got[key] for key in ("Buttons/A", "Buttons/B", "Buttons/X", "Buttons/Y")} == {
        "Buttons/A": "`Button B`", "Buttons/B": "`Button A`", "Buttons/X": "`Button Y`", "Buttons/Y": "`Button X`",
    }


@pytest.mark.parametrize("props, mode, name, left, right", [
    (RP5, "retro", "Retroid Pocket Controller", "`Axis 23+`", "`Axis 22+`"),
    (NOVA, "xbox", "Xbox Wireless Controller", "`Axis 23+`", "`Axis 22+`"),  # its triggers send a key too: the axis is written
])
def test_the_pads_name_and_triggers_follow_the_model_and_its_mode(tmp_path, props, mode, name, left, right):
    b = on(tmp_path, props=props, config=GAMECUBE + f"device: {{controller_mode: {mode}}}\n")
    got = wanted(b.step.plan(b.run, b.earlier))
    assert got["Device"] == f"Android/1/{name}"
    assert got["Triggers/L"] == got["Triggers/L-Analog"] == left and got["Triggers/R"] == got["Triggers/R-Analog"] == right


def test_a_picked_folder_is_found_anywhere_in_dolphins_list(tmp_path):
    def picks(*folders):
        listed = "".join(f"ISOPath{n} = {TREE}primary%3A{folder}\n" for n, folder in enumerate(folders))
        b = on(tmp_path / str(len(folders)), ini=f"[General]\nISOPaths = {len(folders)}\n{listed}".encode(), pads=PAD.encode())
        return [line for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")]

    assert picks("Other", "ROMs%2Fgc") == []
    got = picks("ROMs")
    assert len(got) == 1 and got[0].endswith(" (it has ROMs)")  # the folder that holds it isn't it


@pytest.mark.parametrize("picked, listed", [(None, 1), ("ROMs%2Fgc", 0), ("roms%2FGC", 0)])
def test_a_pick_is_listed_until_it_is_in_dolphins_list(tmp_path, picked, listed):
    b = on(tmp_path)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    if picked:
        b.dev.remote_files[INI] = f"[General]\nISOPaths = 1\nISOPath0 = {TREE}primary%3A{picked}\n".encode()
    plan = b.step.plan(b.run, b.earlier)
    assert len([line for line in plan.lines if line.startswith("  pick ")]) == listed
    assert plan.changes == bool(listed)


def test_every_name_the_encoder_writes_is_one_the_scanner_checks():
    assert DOLPHIN_KEYS and DOLPHIN_KEYS.items() <= dolphin.CONTROL_NAMES.items()


def test_your_ipls_are_copied_each_to_its_region_and_nothing_is_said_without_them(tmp_path):
    b = on(tmp_path)
    gc, yours = f"{STORAGE}/Android/data/{DOLPHIN}/files/GC", f"{STORAGE}/BIOS/nintendo_gamecube"
    b.dev.remote_dirs.update(f"{gc}/{region}" for region in ("USA", "EUR", "JAP"))  # its first launch makes them

    def said():
        plan = b.step.plan(b.run, b.earlier)
        return [line for line in plan.lines if "BIOS" in line] + [note for note in plan.notes if "system files" in note]

    assert said() == []  # a game starts without one, though the stored scan can't say so
    b.dev.remote_files.update({f"{yours}/USA/IPL.bin": b"usa", f"{yours}/JAP/IPL.bin": b"jap"})
    assert said() == [f"  {'copy':<16} {'dolphin':<14} 1 file {yours}/{region} -> {gc}/{region}" for region in ("USA", "JAP")]
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert (b.dev.remote_files[f"{gc}/USA/IPL.bin"], b.dev.remote_files[f"{gc}/JAP/IPL.bin"]) == (b"usa", b"jap") and said() == []


YOURS, GC = f"{STORAGE}/BIOS/nintendo_gamecube", f"{STORAGE}/Android/data/{DOLPHIN}/files/GC"
BOTH = "systems: {nintendo_gamecube: {enabled: true}, nintendo_wii: {enabled: true}}\n"


def played(tmp_path, files, config=GAMECUBE):
    """Dolphin in use, with the region folders each start makes, and `files`, each with its bytes."""
    b = on(tmp_path, config=config)
    b.dev.remote_dirs.update(f"{GC}/{region}" for region in ("USA", "EUR", "JAP"))
    b.dev.remote_files.update(files)
    return b


def about_yours(plan):
    """What the plan copies, and its notes that name a file or a folder of your system files."""
    return [line for line in plan.lines if line.startswith("  copy ")] + [note for note in plan.notes if "/BIOS/" in note]


@pytest.mark.parametrize("yours, theirs, left", [
    ({"USA/gc-ntsc-12.bin": b"another revision"}, {}, "1 file"),
    ({"USA/Card A/x.gci": b"older", "USA/Card A/y.gci": b"y"}, {"USA/Card A/x.gci": b"newer"}, "2 files"),  # a PC Dolphin's GC folder
])
def test_only_an_ipl_is_copied_from_a_regions_folder_and_a_save_is_never_compared(tmp_path, yours, theirs, left):
    b = played(tmp_path, {f"{YOURS}/USA/IPL.bin": b"usa", **{f"{YOURS}/{name}": data for name, data in yours.items()},
                          **{f"{GC}/{name}": data for name, data in theirs.items()}})
    held = dict(b.dev.remote_files)
    note = f"dolphin: {left} in {YOURS}/USA not copied: dolphin looks only for IPL.bin there"
    plan = b.step.plan(b.run, b.earlier)
    assert about_yours(plan) == [f"  {'copy':<16} {'dolphin':<14} 1 file {YOURS}/USA -> {GC}/USA", note]
    b.step.apply(b.run, plan, b.earlier)
    assert {path: data for path, data in b.dev.remote_files.items() if path.startswith(GC)} == {
        f"{GC}/USA/IPL.bin": b"usa", **{path: data for path, data in held.items() if path.startswith(GC)}}
    assert about_yours(b.step.plan(b.run, b.earlier)) == [note]


def test_an_ipl_one_folder_too_deep_is_said_to_be(tmp_path):
    b = played(tmp_path, {f"{YOURS}/USA/GC/IPL.bin": b"usa"})
    assert about_yours(b.step.plan(b.run, b.earlier)) == [
        f"dolphin: {YOURS}/USA/GC/IPL.bin not copied: dolphin looks for IPL.bin only at the top of {YOURS}/USA; move it there"]


@pytest.mark.parametrize("names, left", [
    (["IPL.bin"], "1 file"),
    (["JPN/IPL.bin", "PAL/IPL.bin", "MemoryCardA.USA.raw"], "3 files"),
    (["usa/IPL.bin"], None),  # the same folder in Android's shared storage
])
def test_an_ipl_in_no_regions_folder_is_said(tmp_path, names, left):
    plan = (b := played(tmp_path, {f"{YOURS}/{name}": b"ipl" for name in names})).step.plan(b.run, b.earlier)
    notes = [note for note in plan.notes if "takes" in note]
    assert notes == ([f"dolphin: {left} in {YOURS} not copied: dolphin takes only what is in USA, EUR and JAP there"] if left else [])
    assert any(line.startswith("  copy ") for line in plan.lines) == (left is None)


@pytest.mark.parametrize("config", [BOTH, "systems: {nintendo_wii: {enabled: true}}\n"])
def test_a_file_for_a_system_dolphin_takes_none_for_is_said(tmp_path, config):
    wii = f"{STORAGE}/BIOS/nintendo_wii"
    b = played(tmp_path, {f"{wii}/keys.bin": b"k", f"{YOURS}/USA/IPL.bin": b"usa"}, config)
    said = f"dolphin: 1 file in {wii} not copied: dolphin takes none for nintendo_wii"
    assert [note for note in b.step.plan(b.run, b.earlier).notes if "/BIOS/" in note] == [said]
    del b.dev.remote_files[f"{wii}/keys.bin"]
    assert [note for note in b.step.plan(b.run, b.earlier).notes if "/BIOS/" in note] == []
