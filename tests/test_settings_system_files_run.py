"""System files (docs/topics/writing.md#system-files) in one run of five shipped apps on a made-up Retroid Pocket 5: RetroArch,
Dolphin and Flycast, which reap copies to, ARMSX2, which asks for a BIOS itself, and WatermelonDS, whose folder you pick. The
whole of what `plan`, `apply` and a second `plan` say of them. Each rule has its own tests in test_settings_system_files.py."""

from collections import Counter

from reap.appdata import Apps
from reap.run import Outcome
from tests.test_settings_dolphin import GFX, HOTKEYS, PADS, RP5
from tests.test_settings_flycast import DEFAULT, HOME, pad_file
from tests.test_settings_step import CFG, CFG_PATH, READ, STORAGE, WRITE, bench, install, nova_device, planned

KIB, MIB = 1 << 10, 1 << 20
BIOS, DATA = f"{STORAGE}/BIOS", f"{STORAGE}/Android/data"
SYSTEM = f"{STORAGE}/RetroArch/system"
GC, FLYCAST = f"{DATA}/org.dolphinemu.dolphinemu/files/GC", f"{HOME}/data"
APPS = {"retroarch": (READ, WRITE), "armsx2": ("android.permission.MANAGE_EXTERNAL_STORAGE",), "dolphin": (), "flycast": (), "watermelonds": ()}
SYSTEMS = (
    "sony_playstation_2", "sega_cd", "sega_saturn", "snk_neo_geo", "nintendo_gamecube", "sega_dreamcast", "sega_naomi", "nintendo_ds")
YOURS = {
    "sony_playstation_2/scph90001.bin": 4 * MIB, "sega_cd/bios_CD_U.bin": 128 * KIB, "sega_cd/bios_CD_E.bin": 128 * KIB,
    "sega_saturn/jp/sega_101.bin": 512 * KIB, "snk_neo_geo/neogeo.zip": 5, "nintendo_gamecube/USA/IPL.bin": 2 * MIB,
    "nintendo_gamecube/IPL.bin": 2 * MIB, "sega_dreamcast/dc_boot.bin": 2 * MIB, "sega_naomi/roms/naomi.zip": 6,
    "nintendo_ds/bios7.bin": 16 * KIB, "nintendo_ds/bios9.bin": 4 * KIB, "nintendo_ds/firmware.bin": 256 * KIB,
    "nintendo_ds/dsi/nand.bin": 7, "ps2/scph39001.bin": 4 * MIB, "readme.txt": 8,
}


def five_apps(tmp_path):
    """The apps as their mappings know them, each opened once, and your files."""
    dev = nova_device()
    dev.props.update(RP5)
    dev.switch, dev.shared_storage = "1", True
    apps = []
    for n, (app, permissions) in enumerate(APPS.items()):
        facts = Apps().stored(app).facts
        granted = permissions if app == "retroarch" else ()
        install(dev, facts.build.package, facts.build.target_sdk, facts.version, uid=10100 + n, granted=granted)
        apps.append(planned(tmp_path, app, facts.build.package, target_sdk=facts.build.target_sdk, permissions=permissions))
    dev.remote_files.update({CFG_PATH: CFG, PADS: b"", GFX: b"", f"{HOME}/emu.cfg": b"", pad_file(): DEFAULT, f"{FLYCAST}/dc_nvmem.bin": b"n"})
    dev.remote_dirs.update(f"{GC}/{region}" for region in ("USA", "EUR", "JAP"))
    dev.remote_files.update({f"{BIOS}/{name}": bytes(size) for name, size in YOURS.items()})
    config = "systems: {" + ", ".join(f"{system}: {{enabled: true}}" for system in SYSTEMS) + "}\n"
    return bench(tmp_path, dev, apps, config=config)


def said(lines):
    """Each line with its columns run together and `~` for internal storage."""
    return [" ".join(line.split()).replace(STORAGE, "~") for line in lines]


def about_files(plan):
    """The plan's lines but for the settings', and its notes on your files."""
    assert plan.problems == [] and not plan.failed
    lines = [line for line in said(plan.lines) if not line.startswith(("set ", "by hand "))]
    return lines, [note for note in said(plan.notes) if "~/BIOS" in note]


SATURN = ("warning retroarch sega_saturn may not work without saturn_bios.bin, sega_101.bin or mpr-17933.bin: none in ~/BIOS/sega_saturn"
          " or ~/RetroArch/system; ~/BIOS/sega_saturn/jp/sega_101.bin would do as ~/BIOS/sega_saturn/sega_101.bin")
PS2 = "armsx2 pick ~/BIOS/sony_playstation_2 on the BIOS page of ARMSX2's setup"
NAOMI = ("warning flycast sega_naomi may not work without naomi.zip or naomi.7z: none in ~/BIOS/sega_naomi,"
         " ~/Android/data/com.flycast.emulator/files/data or ~/ROMs/naomi")
DS = ("watermelonds pick ~/BIOS/nintendo_ds as watermelonds's bios folder (Settings > System > Custom BIOS and firmware: DS BIOS"
      " directory, with Use custom BIOS and firmware on)")
DSI = ("warning watermelonds ~/BIOS/nintendo_ds/dsi isn't complete: bios7.bin isn't there, bios9.bin isn't there and firmware.bin"
       " isn't there")
ROMS = {"armsx2": ["ps2"], "dolphin": ["gc"], "flycast": ["dreamcast", "naomi"], "watermelonds": ["nds"]}
PICKS = {app: [f"{app} pick ~/ROMs/{folder} as {app}'s roms folder" for folder in folders] for app, folders in ROMS.items()}
SAVES = "watermelonds pick ~/Save Files as watermelonds's saves folder; first set use_rom_dir = false in the app"
COPIES = {  # each app's: how many files, from which of your folders, to where
    "retroarch": [("2 files", "sega_cd", SYSTEM), ("1 file", "sega_saturn", SYSTEM), ("1 file", "snk_neo_geo", f"{SYSTEM}/fbneo")],
    "dolphin": [("1 file", "nintendo_gamecube/USA", f"{GC}/USA")], "flycast": [("1 file", "sega_dreamcast", FLYCAST)],
}
NOTES = [
    "dolphin: 1 file in ~/BIOS/nintendo_gamecube not copied: dolphin takes only what is in USA, EUR and JAP there",
    "flycast: ~/BIOS/sega_naomi/roms/naomi.zip not copied: flycast looks for naomi.zip only at the top of ~/BIOS/sega_naomi; move it there",
    "2 files in ~/BIOS are in no system's folder: reap looks in one for each system, named by its id, such as ~/BIOS/nintendo_ds",
]


def test_a_copy_a_pick_and_an_ask_in_one_run(tmp_path):
    b = five_apps(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    copies = {app: said(f"copy {app} {n} {BIOS}/{yours} -> {theirs}" for n, yours, theirs in each) for app, each in COPIES.items()}
    assert about_files(plan) == ([
        *copies["retroarch"], SATURN,
        *(f"pick {pick}" for pick in [*PICKS["armsx2"], PS2]),
        *copies["dolphin"], *(f"pick {pick}" for pick in PICKS["dolphin"]),
        *copies["flycast"], *(f"pick {pick}" for pick in PICKS["flycast"]), NAOMI,
        *(f"pick {pick}" for pick in [*PICKS["watermelonds"], SAVES, DS]), DSI,
        "warning writing settings closes retroarch, dolphin and flycast: save any game in progress first",
    ], NOTES)

    before = dict(b.dev.remote_files)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert all(outcome.ok for outcome in outcomes)
    asked = [outcome for outcome in outcomes if outcome.pending and " = " not in outcome.message.replace(SAVES.split("; ")[1], "")]
    assert said(outcome.message.replace(": ", " ", 1) for outcome in asked) == [
        *PICKS["armsx2"], PS2, *PICKS["dolphin"], *PICKS["flycast"], *PICKS["watermelonds"], SAVES,
        "watermelonds set watermelonds's save_state_location to ~/Save States in the app", DS]
    wrote = Counter(outcome.message.split(":")[0] for outcome in outcomes if ": wrote " in outcome.message)
    assert wrote == Counter(["retroarch", "dolphin", "dolphin", "flycast"])  # Dolphin's pad, and its hotkeys
    assert [outcome for outcome in outcomes if ": copied " in outcome.message] == [
        Outcome(True, f"{app}: copied {n} from {BIOS}/{yours} to {theirs}") for app, each in COPIES.items() for n, yours, theirs in each]
    files = b.dev.remote_files
    new = {path: len(data) for path, data in files.items() if path not in before and path != HOTKEYS}
    assert new == {
        f"{SYSTEM}/bios_CD_E.bin": 128 * KIB, f"{SYSTEM}/bios_CD_U.bin": 128 * KIB, f"{SYSTEM}/jp/sega_101.bin": 512 * KIB,
        f"{SYSTEM}/fbneo/neogeo.zip": 5, f"{GC}/USA/IPL.bin": 2 * MIB, f"{FLYCAST}/dc_boot.bin": 2 * MIB}
    assert all(files[path] == data for path, data in before.items() if path not in (CFG_PATH, PADS, pad_file()))

    again = b.step.plan(b.run, b.earlier)  # what is left is yours to do, and reap can see it isn't done
    assert about_files(again) == ([
        SATURN, *(f"pick {pick}" for pick in [*PICKS["armsx2"], PS2, *PICKS["dolphin"], *PICKS["flycast"]]), NAOMI,
        *(f"pick {pick}" for pick in [*PICKS["watermelonds"], SAVES, DS]), DSI], NOTES)
    assert not any(line.startswith(("  set ", "  by hand ")) for line in again.lines)
