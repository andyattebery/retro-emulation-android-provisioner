"""What `reap plan` lists for ARMSX2: every setting by hand, the ROM folder to pick, and where the rest goes."""

from tests.test_settings_step import bench, install, nova_device, planned

ARMSX2 = "com.armsx2"
ALL_FILES = "android.permission.MANAGE_EXTERNAL_STORAGE"
OWN = "/storage/emulated/0/Android/data/com.armsx2/files"


def armsx2_bench(tmp_path, app="install: true"):
    dev = nova_device()
    dev.switch = "1"
    install(dev, ARMSX2, 37, "3.0.5", uid=10140)
    return bench(tmp_path, dev, [planned(tmp_path, "armsx2", ARMSX2, target_sdk=37, permissions=(ALL_FILES,))], config=f"apps: {{armsx2: {{{app}}}}}\n")


def test_a_first_plan_lists_each_hand_step_once(tmp_path):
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
        f"armsx2 expects its system files in {OWN}/bios",
    ]
    assert not plan.failed and not plan.problems
    b.step.apply(b.run, plan, b.earlier)
    assert b.step.plan(b.run, b.earlier).lines == []


def test_a_data_folder_is_a_pick_and_the_bios_folder_stays(tmp_path):
    b = armsx2_bench(tmp_path, "install: true, data_folder: Emulators/ARMSX2")
    plan = b.step.plan(b.run, b.earlier)
    assert f"  {'pick':<16} {'armsx2':<14} pick /storage/emulated/0/Emulators/ARMSX2 as armsx2's data folder" in plan.lines
    assert f"armsx2 expects its system files in {OWN}/bios" in plan.notes
