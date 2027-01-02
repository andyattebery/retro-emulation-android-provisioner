"""The settings step (docs/topics/writing.md#the-settings-step) on a made-up Retroid Pocket Nova (SDK 33): its apps
come from an apps plan and a grants plan, as the pipeline hands them over, and its files live in `remote_files`."""

import io
import json
import shlex
import shutil
from dataclasses import replace
from types import SimpleNamespace

import pytest

from reap.access import LEGACY, Access
from reap.apk.inspect import inspect_apk
from reap.appdata import (
    Alternative, Apps, Build, Condition, Facts, Input, Key, ListRule, Mover, Place, Source, StoredScan, Written, data_dir, save_stored,
)
from reap.commands.common import load_configs
from reap.config.resolve import resolve
from reap.context import Context
from reap.device.adb import MissingFile
from reap.device.facts import installed_packages, read_facts
from reap.errors import DeviceError
from reap.install.apply import NOT_ATTEMPTED
from reap.install.grants import Grant
from reap.install.plan import AppPlan
from reap.install.step import AppsPlan, AppsStep, GrantsStep
from reap.install.wanted import Want
from reap.pack.model import Pack
from reap.run import DeviceRun, Outcome, StepPlan
from reap.settings import step as step_module
from reap.settings.files import FileWork, Reads, rewrite, same
from reap.settings.places import AppContext
from reap.settings.step import CLOSE_WAIT, LAUNCH_WAIT, AppWork, SettingsStep, _Closing, _open_once, _to_make, _wait_for
from reap.settings.wanted import KeyChange, Scoped, app_wanted, rescope
from reap.state import DeviceState
from reap.workspace import Workspace
from tests.apkbuild import make_apk
from tests.fakes import FakeDevice, device_props
from tests.test_appdata import NOVA_SCREEN
from tests.test_settings_formats import CFG as TASK_1_CFG, ES

STORAGE = "/storage/emulated/0"
READ = "android.permission.READ_EXTERNAL_STORAGE"
WRITE = "android.permission.WRITE_EXTERNAL_STORAGE"
MANAGE = "android.permission.MANAGE_EXTERNAL_STORAGE"
TREE = "content://com.android.externalstorage.documents/tree/"
INSTALLED = "2026-10-20 10:00:00"
NOVA = device_props(**{
    "ro.serialno": "NOVA0001", "ro.product.manufacturer": "Retroid", "ro.product.model": "Retroid Pocket Nova",
    "ro.product.device": "kalama", "ro.build.version.sdk": "33",
})
MODE_LINE = "  controller mode  xbox           system flip_button_layout: 0 -> 1"

RETROARCH = "com.retroarch.aarch64"
CFG_PATH = f"{STORAGE}/Android/data/{RETROARCH}/files/retroarch.cfg"
CFG = TASK_1_CFG.replace(b'input_enable_hotkey_btn = "109"\n', b"")  # the modifier absent: 13 keys to write
assert CFG != TASK_1_CFG
CFG += b'aspect_ratio_index = "22"\n'  # RetroArch writes every key it has: display.aspect's default is its own
SNES = "systems: {nintendo_snes: {enabled: true}}\n"
NO_FOLDERS = "settings: {folders: {roms: none, saves: none, states: none}}\n"


def nova_device():
    """A Nova. `settings put` changes what `settings get` answers; `appops get` shows allow for each (package, op) in
    `allowed`; `dumpsys activity permissions` prints `grant_table`; opening and closing an app answer nothing."""
    dev = FakeDevice(props=NOVA)
    dev.switch, dev.allowed, dev.grant_table = "0", set(), ""

    def put(command):
        dev.switch = command.split()[-1]
        return ""

    def appops(command):
        package, op = command.split()[2:4]
        return f"{op}: allow\n" if (package, op) in dev.allowed else "No operations.\n"

    dev.on("settings get system flip_button_layout", lambda command: dev.switch + "\n")
    dev.on("settings put system flip_button_layout ", put)
    dev.on("appops get ", appops)
    dev.on("dumpsys activity permissions", lambda command: dev.grant_table)
    for prefix in ("input keyevent ", "am force-stop ", "monkey -p "):
        dev.on(prefix, lambda command: "")
    return dev


def install(dev, package, target_sdk, version, granted=(), uid=10100, first_install=INSTALLED, requested=()):
    """The app on the device, as `pm list packages` and `dumpsys package` show it."""
    dev.packages[package] = 1
    asks = "    requested permissions:\n" + "".join(f"      {name}\n" for name in requested) if requested else ""
    dev.dumpsys[package] = (
        f"    userId={uid}\n    versionCode=1 minSdk=21 targetSdk={target_sdk}\n    versionName={version}\n"
        f"    firstInstallTime={first_install}\n{asks}"
        + "".join(f"      {name}: granted=true, flags=[ ]\n" for name in granted)
    )


def planned(tmp_path, key, package, outcome="unchanged", target_sdk=28, permissions=(READ, WRITE)):
    """The apps step's plan for one app, with an APK asking for `permissions`."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / f"{key}.apk"
    path.write_bytes(make_apk(package, 1, target_sdk=target_sdk, permissions=tuple((name, None) for name in permissions)))
    installed = None if outcome == "install" else 1
    return AppPlan(Want(key, "pack", None, package, False, None), outcome, package, installed, inspect_apk(path), path, None)


def bench(tmp_path, dev, apps, config=SNES, grants=(), step=None, held=(1600, 1000)):
    """The step, a DeviceRun for `dev` with `config`, and the earlier plans: `apps` (AppPlans) and `grants`. The model's
    screen is `held` as it's held, whatever its shipped facts say: by default a made-up size at which none of these tests'
    systems nearly fills it in whole steps. None is a model whose screen hasn't been read, and `as shipped` leaves it the
    screen of its shipped facts."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "config.yaml").write_text(config, encoding="utf-8")
    ctx = Context(Workspace(tmp_path), None, io.StringIO(), io.StringIO())
    builtin, user = load_configs(ctx)
    facts = read_facts(dev)
    state = DeviceState.load(ctx.workspace.device_dir(facts.serial) / "state.json")
    resolved = resolve(builtin, user, facts)
    screen = {"name": "Built-in Screen", "held": list(held), "panel": list(held), "rates": [60]} if held and held != "as shipped" else None
    if held != "as shipped":
        resolved.values["screen"] = {**NOVA_SCREEN, "screens": [screen]} if screen else None
    run = DeviceRun(ctx, dev, facts, resolved, Pack("v7.19.0", ()), installed_packages(dev), state)
    earlier = {"apps": StepPlan("apps", data=AppsPlan(tuple(apps))), "grants": StepPlan("grants", data=list(grants))}
    return SimpleNamespace(dev=dev, run=run, earlier=earlier, step=step or SettingsStep(), ws=ctx.workspace)


def set_lines(plan):
    return [line for line in plan.lines if line.startswith("  set ")]


def key_of(line):
    """A set line's key, from its column (keys hold spaces)."""
    return line[59:89].strip()


def original_of(b, package, path):
    return b.ws.device_dir("NOVA0001") / "originals" / package / path.lstrip("/")


@pytest.fixture
def nova(tmp_path):
    """RetroArch installed with legacy storage granted, and its retroarch.cfg."""
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files[CFG_PATH] = CFG
    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)])


def test_plan_lists_the_mode_each_hotkey_the_face_binds_and_the_saves_key(nova):
    plan = nova.step.plan(nova.run, nova.earlier)
    assert MODE_LINE in plan.lines
    assert any(l.startswith("  set              retroarch      retroarch.cfg            input_enable_hotkey_btn") and l.endswith("(absent) -> '109'") for l in plan.lines)
    assert any("input_player1_a_btn" in l and l.endswith("-> '96'") for l in plan.lines)
    assert any("savefile_directory" in l and l.endswith("'default' -> '/storage/emulated/0/Save Files'") for l in plan.lines)
    assert plan.changes and not plan.failed and any(l.startswith("  warning          writing settings closes retroarch:") for l in plan.lines)
    assert not any("system files" in note for note in plan.notes)  # you supplied none, and SNES needs none
    assert len(set_lines(plan)) == 13  # 7 hotkeys, 4 face binds, savefile_directory, savestate_directory
    assert plan.lines[-1] == "  warning          writing settings closes retroarch: save any game in progress first"


def test_plan_says_which_core_options_of_yours_are_unused(tmp_path):
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files[CFG_PATH] = CFG
    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)],
              config="systems: {nintendo_snes: {enabled: true, options: {snes9x_region: pal, mgba_frameskip: auto}}}\n")
    assert [note for note in b.step.plan(b.run, b.earlier).notes if "unused" in note] == [
        "systems.nintendo_snes.options.mgba_frameskip is unused: it is an option of mgba, and the system runs on snes9x",
    ]
    b.run.resolved = replace(b.run.resolved, yours=frozenset())
    assert not any("is unused" in note for note in b.step.plan(b.run, b.earlier).notes)  # a built-in value's isn't yours to mend


def test_an_sd_card_storage_moves_your_folders_not_the_apps_own(tmp_path):
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE), requested=(READ, WRITE, MANAGE))
    dev.allowed.add((RETROARCH, "MANAGE_EXTERNAL_STORAGE"))  # all-files access: it can write the SD card
    dev.remote_files[CFG_PATH] = CFG
    dev.remote_files["/storage/1234-ABCD/BIOS/nintendo_snes/BS-X.bin"] = b"b"
    retroarch = planned(tmp_path, "retroarch", RETROARCH, permissions=(READ, WRITE, MANAGE))
    b = bench(tmp_path, dev, [retroarch], config=SNES + "device: {storage: /storage/1234-ABCD}\n")
    plan = b.step.plan(b.run, b.earlier)
    assert len(set_lines(plan)) == 13 and plan.problems == []  # retroarch.cfg found where Android keeps it
    assert any(l.endswith("'default' -> '/storage/1234-ABCD/Save Files'") for l in set_lines(plan))
    assert f"  copy             retroarch      1 file /storage/1234-ABCD/BIOS/nintendo_snes -> {STORAGE}/RetroArch/system" in plan.lines
    b.step.apply(b.run, plan, b.earlier)
    assert b'savefile_directory = "/storage/1234-ABCD/Save Files"\n' in dev.remote_files[CFG_PATH]


def test_apply_closes_writes_into_the_file_by_tmp_and_cp_keeps_the_original_and_a_second_plan_is_quiet(nova, monkeypatch):
    waits = []
    monkeypatch.setattr(step_module, "sleep", waits.append)
    outcomes = nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    assert [o.message for o in outcomes] == ["controller mode: system flip_button_layout = 1", "retroarch: wrote 13 keys in retroarch.cfg"]
    assert all(o.ok and not o.pending for o in outcomes) and waits == [CLOSE_WAIT]
    cmds = nova.dev.commands
    copy = cmds.index(f"cp {CFG_PATH}.reap-tmp {CFG_PATH}")  # no -f: a file it can't open fails, never replaced
    assert cmds.index("input keyevent KEYCODE_HOME") < cmds.index("am force-stop com.retroarch.aarch64") < copy
    assert cmds[copy + 1] == f"rm -f {CFG_PATH}.reap-tmp" and not any(c.startswith("mv ") for c in cmds)
    assert original_of(nova, RETROARCH, CFG_PATH).read_bytes() == CFG
    written = nova.dev.remote_files[CFG_PATH]
    kept = CFG.replace(b'"default"', b'"/storage/emulated/0/Save Files"')  # the one key it held changed in place
    assert written.startswith(kept) and b'input_player1_a_btn = "96"\n' in written and len(written.splitlines()) == 4 + 12
    assert f"{CFG_PATH}.reap-tmp" not in nova.dev.remote_files and list((nova.ws.var / "tmp").iterdir()) == []
    assert nova.dev.deleted == [f"{CFG_PATH}.reap-tmp"]  # the cfg written into, never replaced: it keeps the app's owner
    again = nova.step.plan(nova.run, nova.earlier)  # the device now answers "1" to settings get, and the file is the written one
    assert not again.changes and again.lines == []


def test_a_folder_a_key_moves_to_is_made_before_the_file_is_written(nova):
    nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    cmds = nova.dev.commands
    copy = cmds.index(f"cp {CFG_PATH}.reap-tmp {CFG_PATH}")
    assert cmds.index("mkdir -p '/storage/emulated/0/Save Files'") < copy
    assert cmds.index("mkdir -p '/storage/emulated/0/Save States'") < copy
    assert cmds.index("mkdir -p '/storage/emulated/0/Save States'") < cmds.index("input keyevent KEYCODE_HOME")  # before the close


def test_a_folder_a_key_moves_to_that_cannot_be_made_fails_that_file(nova):
    def refused(command):
        raise DeviceError(REFUSED)

    nova.dev.on("mkdir -p '/storage/emulated/0/Save Files'", refused)
    outcomes = nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    assert outcomes[-1] == Outcome(False, f"retroarch: retroarch.cfg: {REFUSED}") and not nova.dev.pushed
    assert nova.dev.commands[-1] == "true"  # the probe: the device answers, so only the file failed


RA_SAVES = f"{STORAGE}/RetroArch/saves"  # where RetroArch keeps its saves with savefile_directory unset
SAVE_FILES = f"{STORAGE}/Save Files"  # folders.saves
LEFT_BEHIND = (
    f"  {'warning':<16} {'retroarch':<14} 2 items in {RA_SAVES} won't be seen after the change; "
    "`reap apply --move-files` moves them"
)
SAVEFILE_UNSET = b'savefile_directory = "default"\n'  # the key the saves move waits for, unwritten


def moving(nova):
    """The Nova's RetroArch, its saves folder holding two saves, and a step with `--move-files`."""
    nova.dev.remote_files.update({f"{RA_SAVES}/a.srm": b"a", f"{RA_SAVES}/b.srm": b"old b"})
    nova.step = SettingsStep(move_files=True)
    return nova


def test_a_folder_change_warns_about_files_left_behind(nova):
    nova.dev.remote_files.update({f"{RA_SAVES}/a.srm": b"a", f"{RA_SAVES}/b.srm": b"b"})
    plan = nova.step.plan(nova.run, nova.earlier)
    assert LEFT_BEHIND in plan.lines and len(set_lines(plan)) == 13  # states: RetroArch/states isn't there
    assert plan.lines[-1].startswith("  warning          writing settings closes retroarch:")
    outcomes = nova.step.apply(nova.run, plan, nova.earlier)  # without the flag, nothing moves
    assert outcomes[-1] == Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")
    assert not any(c.startswith("mv ") for c in nova.dev.commands) and f"{RA_SAVES}/a.srm" in nova.dev.remote_files


def test_move_files_moves_them_before_the_key_is_written(nova):
    b = moving(nova)
    b.dev.remote_files[f"{SAVE_FILES}/b.srm"] = b"new b"  # a name taken in both folders
    plan = b.step.plan(b.run, b.earlier)
    assert f"  {'move':<16} {'retroarch':<14} 2 items {RA_SAVES} -> {SAVE_FILES}" in plan.lines and plan.changes
    assert LEFT_BEHIND not in plan.lines
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[1:] == [
        Outcome(True, f"retroarch: moved 1 item from {RA_SAVES} to {SAVE_FILES}"),
        Outcome(True, f"retroarch: 1 item left in {RA_SAVES}: already in {SAVE_FILES}: b.srm"),
        Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg"),
    ]
    cmds = b.dev.commands
    move = cmds.index(f"mv {RA_SAVES}/a.srm '{SAVE_FILES}/a.srm'")
    assert cmds.index("am force-stop com.retroarch.aarch64") < move < cmds.index(f"cp {CFG_PATH}.reap-tmp {CFG_PATH}")
    assert cmds.count("am force-stop com.retroarch.aarch64") == 1  # closed once, before anything moves
    assert [c for c in cmds if c.startswith("mv ")] == [f"mv {RA_SAVES}/a.srm '{SAVE_FILES}/a.srm'"]  # b.srm kept
    files = b.dev.remote_files
    assert files[f"{SAVE_FILES}/a.srm"] == b"a" and f"{RA_SAVES}/a.srm" not in files
    assert files[f"{RA_SAVES}/b.srm"] == b"old b" and files[f"{SAVE_FILES}/b.srm"] == b"new b"


def test_a_folder_whose_items_do_not_all_move_keeps_its_key_and_names_them(nova):
    b = moving(nova)
    b.dev.remote_files[f"{RA_SAVES}/c.srm"] = b"c"
    plan = b.step.plan(b.run, b.earlier)

    def refused(command):
        raise DeviceError(REFUSED)

    b.dev.on(f"mv {RA_SAVES}/b.srm ", refused)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[1:] == [
        Outcome(False, f"retroarch: moving {RA_SAVES} to {SAVE_FILES}: moved a.srm, c.srm; b.srm didn't move: {REFUSED}"),
        Outcome(True, "retroarch: wrote 12 keys in retroarch.cfg"),  # every key but savefile_directory
    ]
    assert SAVEFILE_UNSET in b.dev.remote_files[CFG_PATH]  # the app still looks where b.srm is
    assert sorted(p for p in b.dev.remote_files if p.endswith(".srm")) == [
        f"{RA_SAVES}/b.srm", f"{SAVE_FILES}/a.srm", f"{SAVE_FILES}/c.srm",
    ]
    assert b.dev.commands[b.dev.commands.index(f"mv {RA_SAVES}/b.srm '{SAVE_FILES}/b.srm'") + 1] == "true"  # the probe


def test_a_lost_device_while_moving_marks_the_rest_not_attempted(nova):
    b = moving(nova)
    plan = b.step.plan(b.run, b.earlier)
    lost = "NOVA0001: `mv` failed: adb: device 'NOVA0001' not found"

    def gone(command):
        raise DeviceError(lost)

    b.dev.on("mv ", gone)
    b.dev.on("true", gone)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[1:] == [
        Outcome(False, f"retroarch: moving {RA_SAVES} to {SAVE_FILES}: moved nothing; a.srm didn't move: {lost}"),
        Outcome(False, f"retroarch: retroarch.cfg: {NOT_ATTEMPTED}"),
    ]
    assert not b.dev.pushed and [c for c in b.dev.commands if c.startswith("mv ")] == [f"mv {RA_SAVES}/a.srm '{SAVE_FILES}/a.srm'"]


def test_a_close_the_device_refuses_is_its_own_failure_and_nothing_moves(nova):
    b = moving(nova)
    plan = b.step.plan(b.run, b.earlier)

    def refused(command):
        raise DeviceError(REFUSED)

    b.dev.on(f"am force-stop {RETROARCH}", refused)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[1:3] == [
        Outcome(False, f"retroarch: closing the app: {REFUSED}"),
        Outcome(False, f"retroarch: moving {RA_SAVES} to {SAVE_FILES}: {NOT_ATTEMPTED}"),
    ]
    assert not any(c.startswith(("mv ", "ls ")) for c in b.dev.commands[b.dev.commands.index("input keyevent KEYCODE_HOME"):])
    assert SAVEFILE_UNSET in b.dev.remote_files[CFG_PATH]


def test_a_move_the_plan_did_not_list_is_reported_not_made_and_keeps_its_key(nova):
    nova.step = SettingsStep(move_files=True)
    plan = nova.step.plan(nova.run, nova.earlier)  # nothing in RetroArch/saves yet
    assert not any(l.startswith(f"  {'move':<16}") for l in plan.lines)
    nova.dev.remote_files[f"{RA_SAVES}/a.srm"] = b"a"  # a save written between plan and apply
    outcomes = nova.step.apply(nova.run, plan, nova.earlier)
    assert Outcome(False, f"retroarch: moving {RA_SAVES} to {SAVE_FILES}: not in the plan; run plan again") in outcomes
    assert Outcome(True, "retroarch: wrote 12 keys in retroarch.cfg") in outcomes
    assert not any(c.startswith(("mv ", "ls ")) for c in nova.dev.commands[nova.dev.commands.index("input keyevent KEYCODE_HOME"):])
    assert SAVEFILE_UNSET in nova.dev.remote_files[CFG_PATH] and f"{RA_SAVES}/a.srm" in nova.dev.remote_files
    again = nova.step.plan(nova.run, nova.earlier)  # the save isn't stranded: the next plan lists the move
    assert f"  {'move':<16} {'retroarch':<14} 1 item {RA_SAVES} -> {SAVE_FILES}" in again.lines


def test_a_new_folder_inside_the_old_one_is_not_moved_into_itself(nova, tmp_path):
    inside = f"{RA_SAVES}/all"
    nova.dev.remote_files.update({f"{RA_SAVES}/a.srm": b"a", f"{inside}/b.srm": b"b"})
    b = bench(tmp_path / "inside", nova.dev, nova.earlier["apps"].data, config=SNES + "settings: {folders: {saves: RetroArch/saves/all}}\n",
              step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    assert f"  {'move':<16} {'retroarch':<14} 1 item {RA_SAVES} -> {inside}" in plan.lines
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(True, f"retroarch: moved 1 item from {RA_SAVES} to {inside}") in outcomes
    assert [c for c in b.dev.commands if c.startswith("mv ")] == [f"mv {RA_SAVES}/a.srm {inside}/a.srm"]


def test_a_new_folder_inside_the_old_one_is_not_moved_into_itself_by_another_name(nova, tmp_path):
    old, inside = "/sdcard/Kept", f"{STORAGE}/Kept/all"
    nova.dev.remote_files[f"{old}/all/b.srm"] = b"b"
    saves_at(nova, tmp_path, old, "settings: {folders: {saves: Kept/all}}\n")
    assert [c for c in nova.dev.commands if c.startswith("mv ")] == [f"mv {old}/{name} {inside}/{name}" for name in ("a.sfc", "a.srm")]


def test_a_folder_that_cannot_be_listed_is_a_note_or_with_the_flag_keeps_its_key(nova):
    nova.dev.remote_files[f"{RA_SAVES}/a.srm"] = b"a"

    def refused(command):
        raise DeviceError(REFUSED)

    nova.dev.on(f"ls -A1 {RA_SAVES}", refused)
    plan = nova.step.plan(nova.run, nova.earlier)
    note = f"retroarch: can't list {RA_SAVES}, so reap can't say what's left in it: {REFUSED}"
    assert note in plan.notes and not plan.failed and len(set_lines(plan)) == 13
    nova.step = SettingsStep(move_files=True)
    plan = nova.step.plan(nova.run, nova.earlier)
    assert plan.problems == [f"retroarch: can't list {RA_SAVES}, so its saves folder stays as it is: {REFUSED}"]
    assert not any("savefile_directory" in l for l in set_lines(plan)) and len(set_lines(plan)) == 12
    outcomes = nova.step.apply(nova.run, plan, nova.earlier)
    assert Outcome(True, "retroarch: wrote 12 keys in retroarch.cfg") in outcomes
    assert SAVEFILE_UNSET in nova.dev.remote_files[CFG_PATH]


SHARED = f"{STORAGE}/Shared"


def test_a_folder_another_place_uses_is_never_moved_from(tmp_path):
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files[CFG_PATH] = CFG.replace(b'"default"', f'"{SHARED}"'.encode()) + f'savestate_directory = "{SHARED}"\n'.encode()
    dev.remote_files.update({f"{SHARED}/a.srm": b"save", f"{SHARED}/a.state": b"state"})
    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], step=SettingsStep(move_files=True),
              config=SNES + "settings: {folders: {saves: Shared, states: Save States}}\n")
    plan = b.step.plan(b.run, b.earlier)  # the saves stay in Shared; only the states move away
    note = f"retroarch's states folder, {SHARED}, also holds folders.saves: reap doesn't count or move what's in it"
    assert note in plan.notes and not any(l.startswith((f"  {'move':<16}", f"  {'warning':<16} {'retroarch':<14}")) for l in plan.lines)
    assert any("savestate_directory" in l and l.endswith(f"-> '{STORAGE}/Save States'") for l in set_lines(plan))
    b.step.apply(b.run, plan, b.earlier)
    assert not any(c.startswith("mv ") for c in dev.commands)
    assert {f"{SHARED}/a.srm", f"{SHARED}/a.state"} <= set(dev.remote_files)
    assert f'savestate_directory = "{STORAGE}/Save States"'.encode() in dev.remote_files[CFG_PATH]


REFUSED = "NOVA0001: the command failed: Permission denied"


def refuse_push(dev, path):
    """`adb push` to `path`'s temporary copy exits non-zero while the device still answers."""
    push = dev.push

    def refused(local, remote):
        if remote == f"{path}.reap-tmp":
            raise DeviceError(REFUSED)
        push(local, remote)

    dev.push = refused


def with_ppsspp(nova, tmp_path):
    """The Nova's RetroArch, then PPSSPP with its data folder picked at Emulators/PPSSPP and its two files; the bench,
    and PPSSPP's SYSTEM folder."""
    install(nova.dev, PPSSPP, 37, "v2.0.2", uid=10123)
    nova.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
    system = f"{EMULATORS_PPSSPP}/PSP/SYSTEM"
    nova.dev.remote_files[f"{system}/ppsspp.ini"] = b"[General]\nFirstRun = False\n"
    nova.dev.remote_files[f"{system}/controls.ini"] = b"[ControlMapping]\nCross = 10-97\n"
    ppsspp = planned(tmp_path / "psp", "ppsspp", PPSSPP, target_sdk=37, permissions=())
    config = SNES + "apps: {ppsspp: {data_folder: Emulators/PPSSPP}}\n"
    return bench(tmp_path / "both", nova.dev, [*nova.earlier["apps"].data, ppsspp], config=config), system


REFUSED_CFG = [
    Outcome(True, "controller mode: system flip_button_layout = 1"),
    Outcome(False, f"retroarch: retroarch.cfg: {REFUSED}"),
    Outcome(True, "ppsspp: wrote 9 keys in controls.ini"),
    Outcome(True, f"ppsspp: pick {STORAGE}/ROMs as ppsspp's roms folder", pending=True),  # no system enabled runs on it
]


def test_a_refused_write_fails_that_file_and_the_next_app_is_written(nova, tmp_path):
    b, system = with_ppsspp(nova, tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    refuse_push(b.dev, CFG_PATH)
    assert b.step.apply(b.run, plan, b.earlier) == REFUSED_CFG
    assert b"Pause = 10-109:10-99\n" in b.dev.remote_files[f"{system}/controls.ini"]


def test_a_refused_copy_fails_that_file_leaves_it_as_it_was_and_the_next_app_is_written(nova, tmp_path):
    b, system = with_ppsspp(nova, tmp_path)
    plan = b.step.plan(b.run, b.earlier)

    def refused(command):  # as plain cp does for a file it can't open for writing
        raise DeviceError(REFUSED)

    b.dev.on(f"cp {CFG_PATH}.reap-tmp ", refused)
    assert b.step.apply(b.run, plan, b.earlier) == REFUSED_CFG
    cmds = b.dev.commands
    copy = cmds.index(f"cp {CFG_PATH}.reap-tmp {CFG_PATH}")
    assert cmds[copy + 1 : copy + 3] == [f"rm -f {CFG_PATH}.reap-tmp", "true"]  # its copy goes; the probe: the device answers
    assert b.dev.remote_files[CFG_PATH] == CFG  # neither written nor replaced
    assert f"{CFG_PATH}.reap-tmp" not in b.dev.remote_files
    assert b"Pause = 10-109:10-99\n" in b.dev.remote_files[f"{system}/controls.ini"]


def test_a_refused_settings_put_fails_the_mode_and_the_apps_are_written(nova):
    def refused(command):
        raise DeviceError(REFUSED)

    nova.dev.on("settings put system flip_button_layout 1", refused)
    outcomes = nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    assert outcomes == [Outcome(False, f"controller mode: {REFUSED}"), Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")]


def test_an_original_is_never_overwritten(nova):
    nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    edited = nova.dev.remote_files[CFG_PATH].replace(b'input_player1_a_btn = "96"', b'input_player1_a_btn = "97"')
    nova.dev.remote_files[CFG_PATH] = edited
    plan = nova.step.plan(nova.run, nova.earlier)
    assert [l.split()[3:] for l in set_lines(plan)] == [["input_player1_a_btn", "'97'", "->", "'96'"]]
    assert nova.step.apply(nova.run, plan, nova.earlier) == [Outcome(True, "retroarch: wrote 1 key in retroarch.cfg")]
    assert original_of(nova, RETROARCH, CFG_PATH).read_bytes() == CFG


def test_a_read_back_that_differs_fails_the_file(nova):
    nova.dev.on("cp ", lambda command: "")  # a copy that doesn't happen: the file keeps its old bytes
    outcomes = nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    assert outcomes[-1] == Outcome(False, "retroarch: retroarch.cfg read back differs after writing: input_enable_hotkey_btn")
    assert nova.dev.remote_files[CFG_PATH] == CFG


def test_a_read_back_whose_other_bytes_differ_fails_the_file(nova):
    def cp(command):  # the copy lands, but a line reap doesn't manage comes back changed
        _cp, tmp, path = shlex.split(command)
        nova.dev.remote_files[path] = nova.dev.remote_files[tmp].replace(b'video_driver = "gl"', b'video_driver = "vulkan"')
        return ""

    nova.dev.on("cp ", cp)
    outcomes = nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)
    assert outcomes[-1] == Outcome(False, "retroarch: retroarch.cfg read back differs after writing: bytes differ")


def installed_this_run(tmp_path, first_run_writes):
    """RetroArch planned for install, its two grants planned; then the apps and grants steps run, and, when
    `first_run_writes`, its first run writes retroarch.cfg."""
    dev = nova_device()
    grants = [Grant(RETROARCH, "permission", READ), Grant(RETROARCH, "permission", WRITE)]
    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH, outcome="install")], grants=grants)
    plan = b.step.plan(b.run, b.earlier)
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    b.run.installed = installed_packages(dev)
    if first_run_writes:
        dev.on(f"monkey -p {RETROARCH}", lambda command: dev.remote_files.update({CFG_PATH: CFG}) or "")
    return b, plan


def test_an_app_installed_this_run_is_planned_from_its_apk_and_launched_once(tmp_path, monkeypatch):  # Review Focus 3
    waits = []
    monkeypatch.setattr(step_module, "sleep", waits.append)
    b, plan = installed_this_run(tmp_path / "launched", first_run_writes=True)
    assert len(set_lines(plan)) == 14 and all(" (absent) -> " in l for l in set_lines(plan))  # and one at its default
    assert any("savefile_directory" in l for l in set_lines(plan))  # predicted from the APK: legacy storage, granted
    assert "retroarch: its files appear on its first run; apply opens it once and closes it" in plan.notes
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes[-1] == Outcome(True, "retroarch: wrote 14 keys in retroarch.cfg")
    assert [c for c in b.dev.commands if c.startswith("monkey -p ")] == ["monkey -p com.retroarch.aarch64 -c android.intent.category.LAUNCHER 1"]
    assert b.dev.commands.count("am force-stop com.retroarch.aarch64") == 1 and waits == [CLOSE_WAIT]
    waits.clear()
    b, plan = installed_this_run(tmp_path / "never", first_run_writes=False)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    message = "retroarch: retroarch.cfg doesn't exist yet; open retroarch once and leave it, then run again"
    assert outcomes[-1] == Outcome(True, message, pending=True) and not b.dev.pushed
    assert waits == [1] * LAUNCH_WAIT + [CLOSE_WAIT] and LAUNCH_WAIT == 30


def test_a_file_an_app_writes_only_as_it_closes_is_found_after_the_wait(tmp_path, monkeypatch):
    waits = []
    monkeypatch.setattr(step_module, "sleep", waits.append)
    b, plan = installed_this_run(tmp_path, first_run_writes=False)
    b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.update({CFG_PATH: CFG}) or "")
    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(True, "retroarch: wrote 14 keys in retroarch.cfg")
    assert waits == [1] * LAUNCH_WAIT + [CLOSE_WAIT]


def test_a_device_lost_while_it_waits_fails_the_first_run_and_stops(tmp_path, monkeypatch):
    waits = []
    monkeypatch.setattr(step_module, "sleep", waits.append)
    b, plan = installed_this_run(tmp_path, first_run_writes=False)
    lost = "NOVA0001: `[ -e ]` failed: adb: device 'NOVA0001' not found"

    def gone(*_args):
        raise DeviceError(lost)

    def launched(command):
        b.dev.exists = gone
        b.dev.on("true", gone)
        return ""

    b.dev.on(f"monkey -p {RETROARCH}", launched)
    assert b.step.apply(b.run, plan, b.earlier)[-2:] == [
        Outcome(False, f"retroarch: opening it once for its first run: {lost}"),
        Outcome(False, f"retroarch: retroarch.cfg: {NOT_ATTEMPTED}")]
    assert b.dev.commands[-1] == "true" and not b.dev.pushed and waits == []  # the first look failed, so no more


def first_run_of_two(tmp_path, monkeypatch, appears, refuse_look=None):
    """Dolphin's first run with both its files to write, each there after `appears[path]` waits; the `refuse_look`th look
    is refused. The outcomes, and the waits."""
    b, waits, looks = dolphin_bench(tmp_path), [], []
    del b.dev.remote_files[DOLPHIN_INI], b.dev.remote_files[GCPAD]
    work = b.step.plan(b.run, b.earlier).data.apps[0]
    work.files.insert(0, FileWork("Dolphin.ini", DOLPHIN_INI, "ini", [KeyChange("Dolphin.ini", ("General", "ISOPaths"), "0", "x")], False))
    exists = b.dev.exists

    def second(seconds):
        waits.append(seconds)
        b.dev.remote_files.update({path: b"" for path, after in appears.items() if after == len(waits)})

    def look(path):
        looks.append(path)
        if len(looks) == refuse_look:
            raise DeviceError(REFUSED)
        return exists(path)

    monkeypatch.setattr(step_module, "sleep", second)
    monkeypatch.setattr(b.dev, "exists", look)
    close = _Closing(b.dev, DOLPHIN)
    _open_once(b.dev, DOLPHIN, _to_make(work), close)
    outcomes, lost = b.step._write_files(b.run, work, close)
    assert not lost and b.dev.commands.count(f"am force-stop {DOLPHIN}") == 1
    return [outcome.message for outcome in outcomes], waits


@pytest.mark.parametrize("first, second", [(2, 5), (5, 2)])
def test_a_first_run_waits_for_every_file_reap_will_write(tmp_path, monkeypatch, first, second):
    messages, waits = first_run_of_two(tmp_path, monkeypatch, {DOLPHIN_INI: first, GCPAD: second})
    assert messages == ["dolphin: wrote 1 key in Dolphin.ini", "dolphin: wrote 23 keys in GCPadNew.ini"]
    assert waits == [1] * 5 + [CLOSE_WAIT]


def test_a_look_the_device_refuses_ends_the_wait_and_the_app_is_still_closed(tmp_path, monkeypatch):
    messages, waits = first_run_of_two(tmp_path, monkeypatch, {DOLPHIN_INI: 1, GCPAD: 2}, refuse_look=2)
    assert waits == [1, CLOSE_WAIT] and messages == [  # Dolphin.ini and, as it closed, GCPadNew.ini
        "dolphin: wrote 1 key in Dolphin.ini", "dolphin: wrote 23 keys in GCPadNew.ini",
    ]


def test_the_wait_takes_a_folder_as_well_as_files(monkeypatch):
    dev, waits = FakeDevice(), []

    def second(seconds):
        waits.append(seconds)
        dev.remote_dirs.add("/a/bios")

    monkeypatch.setattr(step_module, "sleep", second)
    dev.remote_files["/a/x.ini"] = b""
    _wait_for(dev, ["/a/x.ini", "/a/bios"])
    _wait_for(dev, [])
    assert waits == [1]


def test_an_app_whose_install_failed_gets_one_failed_outcome(tmp_path):
    b, plan = installed_this_run(tmp_path, first_run_writes=True)
    del b.dev.packages[RETROARCH]
    b.run.installed = installed_packages(b.dev)  # the apps step's install failed
    assert b.step.apply(b.run, plan, b.earlier)[-1] == Outcome(False, "retroarch: not installed, so its settings weren't written")
    assert not [c for c in b.dev.commands if c.startswith(("monkey -p ", "am force-stop "))]


def test_another_build_and_another_version_are_noted_and_written_anyway(nova):
    install(nova.dev, RETROARCH, 33, "1.23.0", granted=(READ, WRITE))
    plan = nova.step.plan(nova.run, nova.earlier)
    assert "retroarch: installed build targets SDK 33, the facts describe SDK 28; written anyway" in plan.notes
    assert "retroarch: 1.23.0 isn't the version its mapping describes (1.22.2); written anyway" in plan.notes
    assert len(set_lines(plan)) == 13
    install(nova.dev, RETROARCH, 28, "1.22.2_GIT", granted=(READ, WRITE))  # the version name the build reports
    assert not [n for n in nova.step.plan(nova.run, nova.earlier).notes if "written anyway" in n]


PPSSPP = "org.ppsspp.ppsspp"
EMULATORS_PPSSPP = f"{STORAGE}/Emulators/PPSSPP"
PSP = "systems: {sony_playstation_portable: {enabled: true}}\napps: {ppsspp: {data_folder: Emulators/PPSSPP}}\n"
PICK_PPSSPP = f"pick {EMULATORS_PPSSPP} as ppsspp's data folder"
PICK_PSP = f"pick {STORAGE}/ROMs/psp as ppsspp's roms folder"
WAITS = "ppsspp: controls.ini waits for ppsspp's data folder to be picked; its settings follow on a later run"


def ppsspp_bench(tmp_path, config=PSP):
    """PPSSPP, scoped storage (target 37), no grants; the controller mode already set."""
    dev = nova_device()
    dev.switch = "1"
    install(dev, PPSSPP, 37, "v2.0.2", uid=10123)
    return bench(tmp_path, dev, [planned(tmp_path, "ppsspp", PPSSPP, target_sdk=37, permissions=())], config=config)


def test_a_file_reap_can_place_nowhere_names_where_it_looked(tmp_path):
    b = ppsspp_bench(tmp_path)  # no data_folder, so no pick comes first, and no memstick anywhere reap knows
    b.run.values["apps"]["ppsspp"].pop("data_folder")
    plan = b.step.plan(b.run, b.earlier)
    files = f"{STORAGE}/Android/data/{PPSSPP}/files"  # its first-run default, the one folder the marker search has
    assert sorted(plan.problems) == [
        f"ppsspp: {file} is nowhere reap can see (looked in {files}); set apps.ppsspp.data_folder to where its data is"
        for file in ("controls.ini", "ppsspp.ini")
    ] and plan.failed


def test_a_version_with_or_without_a_leading_v_is_the_reviewed_one(tmp_path):
    b = ppsspp_bench(tmp_path)
    reviewed = Apps().mapping("ppsspp").reviewed.version
    assert reviewed.startswith("v")
    for version in (reviewed, reviewed[1:]):
        install(b.dev, PPSSPP, 37, version, uid=10123)
        assert not [n for n in b.step.plan(b.run, b.earlier).notes if "its mapping describes" in n]
    for version in ("99.0", "v1.20.4"):  # a newer one and an older one
        install(b.dev, PPSSPP, 37, version, uid=10123)
        assert f"ppsspp: {version} isn't the version its mapping describes ({reviewed}); written anyway" in b.step.plan(b.run, b.earlier).notes


def test_an_app_this_run_upgrades_is_judged_by_the_build_it_gets(tmp_path):
    def noted(new, sdk):
        folder = tmp_path / new
        app = planned(folder, "ppsspp", PPSSPP, outcome="upgrade", target_sdk=sdk, permissions=())
        app.apk_path.write_bytes(make_apk(PPSSPP, 2, new, target_sdk=sdk))
        dev = nova_device()
        install(dev, PPSSPP, 34, "v1.20.4", uid=10123)  # another version, of another build, than the mapping describes
        b = bench(folder, dev, [replace(app, apk=inspect_apk(app.apk_path))], config=PSP)
        return [note for note in b.step.plan(b.run, b.earlier).notes if note.endswith("written anyway")]

    assert noted("v2.0.2", 37) == []
    assert noted("v9.9", 38) == [
        "ppsspp: installed build targets SDK 38, the facts describe SDK 37; written anyway",
        "ppsspp: v9.9 isn't the version its mapping describes (v2.0.2); written anyway",
    ]


FIRST_RUN ="ppsspp: its first run asks you to pick its data folder; its settings follow on the next run"


def fresh_ppsspp(tmp_path, config):
    """PPSSPP planned for install, not on the device yet; the controller mode already set."""
    dev = nova_device()
    dev.switch = "1"
    return bench(tmp_path, dev, [planned(tmp_path, "ppsspp", PPSSPP, outcome="install", target_sdk=37, permissions=())], config=config)


def test_a_fresh_ppsspp_waits_for_its_first_run_instead_of_failing(tmp_path):
    b = fresh_ppsspp(tmp_path, "systems: {sony_playstation_portable: {enabled: true}}\n")  # no data_folder
    plan = b.step.plan(b.run, b.earlier)
    assert not plan.failed and plan.problems == [] and FIRST_RUN in plan.notes
    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PSP}"]
    install(b.dev, PPSSPP, 37, "v2.0.2", uid=10123)  # the apps step installs it
    b.run.installed = installed_packages(b.dev)
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, FIRST_RUN, pending=True), Outcome(True, f"ppsspp: {PICK_PSP}", pending=True)]
    assert not [c for c in b.dev.commands if c.startswith(("input keyevent ", "am force-stop ", "monkey -p "))]


def test_a_fresh_ppsspp_with_a_data_folder_lists_the_pick(tmp_path):
    b = fresh_ppsspp(tmp_path, PSP)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {pick}" for pick in (PICK_PPSSPP, PICK_PSP)]
    assert WAITS in plan.notes and FIRST_RUN not in plan.notes and plan.problems == []


def test_a_data_folder_in_two_places_says_so(tmp_path):
    b = ppsspp_bench(tmp_path)
    b.run.values["apps"]["ppsspp"].pop("data_folder")
    files = f"{STORAGE}/Android/data/{PPSSPP}/files"
    b.dev.remote_files[f"{files}/PSP/SYSTEM/ppsspp.ini"] = b"[General]\n"  # the marker in its first-run default
    b.dev.remote_files[f"{EMULATORS_PPSSPP}/PSP/SYSTEM/ppsspp.ini"] = b"[General]\n"  # and where reap last found it
    b.run.state.record_place("ppsspp", "data", EMULATORS_PPSSPP)
    plan = b.step.plan(b.run, b.earlier)
    assert sorted(plan.problems) == [
        f"ppsspp: {file}: its data folder is in two places ({files} and {EMULATORS_PPSSPP}); reap changes neither"
        for file in ("controls.ini", "ppsspp.ini")
    ] and plan.failed


def test_a_data_folder_in_two_places_says_so_on_the_next_run_too(tmp_path):
    b = ppsspp_bench(tmp_path)
    files = f"{STORAGE}/Android/data/{PPSSPP}/files"
    b.dev.remote_files.update({f"{folder}/PSP/SYSTEM/ppsspp.ini": b"[General]\n" for folder in (EMULATORS_PPSSPP, files)})
    for _run in range(2):  # on the second its pick is on record, and its files are in your folder
        plan = b.step.plan(b.run, b.earlier)
        assert sorted(plan.problems) == [
            f"ppsspp: {file}: its data folder is in two places ({EMULATORS_PPSSPP} and {files}); reap changes neither"
            for file in ("controls.ini", "ppsspp.ini")
        ]
        b.step.apply(b.run, plan, b.earlier)


def test_ppsspp_with_no_memstick_lists_the_pick_and_defers_its_keys(tmp_path):
    b = ppsspp_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == [f"  {'pick':<16} {'ppsspp':<14} {pick}" for pick in (PICK_PPSSPP, PICK_PSP)]
    assert WAITS in plan.notes and plan.problems == [] and not plan.failed and plan.changes
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert f"mkdir -p {EMULATORS_PPSSPP}" in b.dev.commands
    assert outcomes == [Outcome(True, f"ppsspp: {pick}", pending=True) for pick in (PICK_PPSSPP, PICK_PSP)]
    assert b.run.state.listed("ppsspp") == {"folders.roms.sony_playstation_portable": PICK_PSP, "data_folder": PICK_PPSSPP}
    again = b.step.plan(b.run, b.earlier)
    assert again.lines == plan.lines and again.changes and WAITS in again.notes and again.problems == []  # neither is made


def test_a_file_waiting_for_a_first_run_that_needs_you_closes_nothing(tmp_path):
    b = ppsspp_bench(tmp_path)  # the memstick picked, but PPSSPP hasn't written controls.ini yet
    b.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
    b.dev.remote_files[f"{EMULATORS_PPSSPP}/PSP/SYSTEM/ppsspp.ini"] = b"[General]\nFirstRun = False\n"
    plan = b.step.plan(b.run, b.earlier)
    assert len(set_lines(plan)) == 9 and plan.changes
    assert not any(l.startswith("  warning ") for l in plan.lines)  # apply won't close PPSSPP
    outcomes = b.step.apply(b.run, plan, b.earlier)
    message = "ppsspp: controls.ini doesn't exist yet; open ppsspp once and leave it, then run again"
    assert outcomes == [Outcome(True, message, pending=True), Outcome(True, f"ppsspp: {PICK_PSP}", pending=True)]
    assert not [c for c in b.dev.commands if c.startswith(("input keyevent ", "am force-stop ", "monkey -p "))]


def test_a_folder_that_cannot_be_made_fails_its_instruction_and_is_listed_again(tmp_path):
    b = ppsspp_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)

    def refused(command):
        raise DeviceError("NOVA0001: `mkdir` failed: Permission denied")

    b.dev.on("mkdir -p ", refused)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes == [
        Outcome(False, f"ppsspp: {pick}: NOVA0001: `mkdir` failed: Permission denied") for pick in (PICK_PPSSPP, PICK_PSP)
    ]
    assert b.run.state.listed("ppsspp") == {} and b.step.plan(b.run, b.earlier).lines == plan.lines


def test_ppsspp_with_its_memstick_picked_writes_controls_ini(tmp_path):
    b = ppsspp_bench(tmp_path)
    b.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulators%2FPPSSPP [user 0]}}\n"
    system = f"{EMULATORS_PPSSPP}/PSP/SYSTEM"
    b.dev.remote_files[f"{system}/ppsspp.ini"] = b"[General]\nFirstRun = False\n"
    b.dev.remote_files[f"{system}/controls.ini"] = b"[ControlMapping]\nCross = 10-97\nSave State = 10-109:10-103\n"
    plan = b.step.plan(b.run, b.earlier)
    assert [key_of(l) for l in set_lines(plan)] == [f"ControlMapping/{name}" for name in (
        "Pause", "Load State", "Fast-forward", "Exit App", "Cross", "Circle", "Square", "Triangle",
    )]  # Save State already holds its chord
    assert set_lines(plan)[0].endswith("(absent) -> '10-109:10-99'")  # an absent Pause reads as "", the unbound word
    assert [l for l in plan.lines if l.startswith(f"  {'pick':<16}")] == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PSP}"]
    assert plan.problems == []
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes == [Outcome(True, "ppsspp: wrote 8 keys in controls.ini"), Outcome(True, f"ppsspp: {PICK_PSP}", pending=True)]
    assert b"Pause = 10-109:10-99\n" in b.dev.remote_files[f"{system}/controls.ini"]
    assert b.run.state.places_found("ppsspp") == {"data": EMULATORS_PPSSPP}


@pytest.mark.parametrize("wanted, picked", [
    ("Emulators/PPSSPP", "emulators/PPSSPP"),  # the name it has on the device
    ("/sdcard/Emulators/PPSSPP", "Emulators/PPSSPP"),
])
def test_a_data_folder_picked_by_another_of_its_names_is_written_in_on_every_run(tmp_path, wanted, picked):
    b = ppsspp_bench(tmp_path, PSP.replace("Emulators/PPSSPP", wanted))
    b.dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3A{picked.replace('/', '%2F')} [user 0]}}\n"
    system, by_yours = f"{STORAGE}/{picked}/PSP/SYSTEM", wanted if wanted.startswith("/") else f"{STORAGE}/{wanted}"
    b.dev.remote_files.update({f"{folder}/ppsspp.ini": b"[General]\n" for folder in (system, f"{by_yours}/PSP/SYSTEM")})
    for _run in range(2):  # from the second on, a pick taken for one not made would hold its files back
        b.dev.remote_files[f"{system}/controls.ini"] = b"[ControlMapping]\nCross = 10-97\n"  # as you changed it in the app
        plan = b.step.plan(b.run, b.earlier)
        assert not any("pick it in the app before" in note for note in plan.notes)
        assert Outcome(True, "ppsspp: wrote 9 keys in controls.ini") in b.step.apply(b.run, plan, b.earlier)


@pytest.mark.parametrize("held, files, moving", [
    (["Old/PPSSPP"], f"{STORAGE}/Old/PPSSPP", True),
    ([], f"{STORAGE}/Android/data/{PPSSPP}/files", True),  # "Skip for now" in its setup
    ([], EMULATORS_PPSSPP, False),  # PPSSPP reinstalled, or a card from another handheld
], ids=["moved from another pick", "moved from its own folder", "there from before"])
def test_a_data_folder_with_its_files_in_it_is_listed_until_the_app_holds_it(tmp_path, held, files, moving):
    b = ppsspp_bench(tmp_path)
    b.step = SettingsStep(move_files=moving)
    b.dev.remote_dirs.update(f"{STORAGE}/{folder}" for folder in (*held, "ROMs/psp"))
    b.dev.remote_files[f"{files}/PSP/SYSTEM/ppsspp.ini"] = b"[General]\n"
    b.dev.remote_files[f"{files}/PSP/SYSTEM/controls.ini"] = b"[ControlMapping]\n"

    def plan(*picked):
        b.dev.grant_table = "  * UID 10123 holds:\n" + "".join(
            f"    UriPermission{{3f2a {TREE}primary%3A{folder.replace('/', '%2F')} [user 0]}}\n" for folder in picked)
        return b.step.plan(b.run, b.earlier)

    for run in range(3):
        got = plan(*held, "ROMs/psp")
        assert [line for line in got.lines if line.startswith("  pick ")] == [f"  {'pick':<16} {'ppsspp':<14} {PICK_PPSSPP}"]
        assert any("pick it in the app before its settings can be written" in note for note in got.notes) == (run > 0)
        b.step.apply(b.run, got, b.earlier)
    got = plan(*held, "ROMs/psp", "Emulators/PPSSPP")
    assert got.lines == [] and not got.changes


MELONDS = "me.magnum.melonds"
MELON = "apps: {melonds: {install: true}}\n"
MELON_NONE = "apps: {melonds: {install: true, settings: {hotkeys: {modifier: none}}}}\n"
MELON_LINES = [
    f"  {'by hand':<16} {'melonds':<14} controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = A on the south button, B east, X west, Y north",
    f"  {'pick':<16} {'melonds':<14} pick /storage/emulated/0/ROMs as melonds's roms folder",
    f"  {'pick':<16} {'melonds':<14} pick /storage/emulated/0/Save Files as melonds's saves folder; first set Save next to ROM file = off in the app",
]
MELON_STATES = "melonds keeps its states in its saves folder, unless Save state location in the app says otherwise"


def melonds_bench(tmp_path, config=MELON, dev=None):
    """melonDS, scoped storage, no grants; the controller mode already set."""
    if dev is None:
        dev = nova_device()
        dev.switch = "1"
        install(dev, MELONDS, 36, "2.0.1", uid=10130)
    return bench(tmp_path, dev, [planned(tmp_path, "melonds", MELONDS, target_sdk=36, permissions=())], config=config)


def test_melonds_with_the_default_modifier_is_one_note_and_with_none_is_by_hand(tmp_path):
    b = melonds_bench(tmp_path / "default")
    plan = b.step.plan(b.run, b.earlier)
    assert plan.notes[0].startswith("melonds can't hold select as a hotkey modifier; set apps.melonds.settings.hotkeys.modifier: none")
    assert not any("system files" in note for note in plan.notes)  # DS games start without any
    assert "melonds keeps saves for a game under its ROM folder beside the game; a folder it picks for the rest" in plan.notes
    assert plan.lines == MELON_LINES and plan.changes and not plan.failed
    assert MELON_STATES in plan.notes  # a choice of three places, none of them a folder of yours: nothing to ask for
    b = melonds_bench(tmp_path / "none", MELON_NONE)
    plan = b.step.plan(b.run, b.earlier)
    by_hand = [l for l in plan.lines if l.startswith(f"  {'by hand':<16} ")]
    assert (len(by_hand), len([l for l in plan.lines if l.startswith(f"  {'pick':<16} ")])) == (5, 2) == (5, len(plan.lines) - 5)
    assert f"  {'by hand':<16} {'melonds':<14} hotkeys.menu: Settings > Input > Key mapping: Pause = west" in plan.lines
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert "mkdir -p /storage/emulated/0/ROMs" in b.dev.commands and "mkdir -p '/storage/emulated/0/Save Files'" in b.dev.commands
    assert len(outcomes) == 7 and all(o.ok and o.pending for o in outcomes)
    assert len(b.run.state.listed("melonds")) == 7
    assert b.step.plan(b.run, b.earlier).lines == MELON_LINES[1:3]  # the picks, which reap can see aren't made
    b.run.state.save()
    b = melonds_bench(tmp_path / "none", MELON_NONE.replace("modifier: none", "modifier: none, menu: north"), dev=b.dev)
    assert b.step.plan(b.run, b.earlier).lines == [
        f"  {'by hand':<16} {'melonds':<14} hotkeys.menu: Settings > Input > Key mapping: Pause = north", *MELON_LINES[1:3]
    ]


@pytest.mark.parametrize("app, package", [("melonds", MELONDS), ("watermelonds", "me.magnum.melondualds")])
@pytest.mark.parametrize("model, layout, listed", [
    ("rp-nova", "xbox", True), ("rp-nova", "nintendo", False),  # its south sends A's keycode, which the DS apps start with on B
    ("thor", "xbox", False), ("thor", "nintendo", True),  # and the Thor's sends B's
])
def test_a_ds_apps_layout_is_by_hand_only_where_it_doesnt_start_with_it(tmp_path, app, package, model, layout, listed):
    dev = nova_device()
    dev.switch = "1"
    install(dev, package, 36, Apps().mapping(app).reviewed.version, uid=10130)
    config = "apps: {%s: {install: true, settings: {controls: {layout: %s}}}}\n" % (app, layout)
    b = bench(tmp_path, dev, [planned(tmp_path, app, package, target_sdk=36, permissions=())], config=config)
    b.run.values["controller"] = json.loads((data_dir() / "models" / f"{model}.json").read_text(encoding="utf-8"))["controller"]
    faces = {"xbox": "A on the south button, B east, X west, Y north", "nintendo": "A on the east button, B south, X north, Y west"}[layout]
    line = f"  {'by hand':<16} {app:<14} controls.layout: Settings > Input > Key mapping, after Clear on each of these rows: A, B, X, Y = {faces}"
    assert [each for each in b.step.plan(b.run, b.earlier).lines if "controls.layout" in each] == ([line] if listed else [])


def test_a_by_hand_value_the_app_starts_with_is_listed_only_to_go_back_to_it(tmp_path):
    def scale(value, dev=None):
        b = melonds_bench(tmp_path, "apps: {melonds: {install: true, settings: {display: {resolution_scale: %s, filter: nearest}}}}\n" % value, dev)
        plan = b.step.plan(b.run, b.earlier)
        b.step.apply(b.run, plan, b.earlier)
        b.run.state.save()
        return b.dev, [line.split("melonds", 1)[1].strip() for line in plan.lines if "display." in line], plan.notes

    where = "display.resolution_scale: Settings > Video: Internal resolution"
    dev, lines, notes = scale(1)  # melonDS starts at 1x, with no filter
    assert lines == [] and not any("display." in note for note in notes)
    assert scale(3, dev)[1] == [f"{where} = 3x native (768x576)"]
    assert scale(1, dev)[1] == [f"{where} = 1x native (256x192)"] and scale(1, dev)[1] == []


def test_a_ds_app_has_no_one_size_so_auto_asks_nothing(tmp_path):
    b = melonds_bench(tmp_path, "settings: {display: {resolution_scale: auto, backend: vulkan}}\n" + MELON)
    plan = b.step.plan(b.run, b.earlier)
    assert not any("display." in line for line in plan.lines)
    assert [note for note in plan.notes if "display." in note] == ["melonds display.backend: it has no vulkan"]


def test_a_reinstalled_app_is_listed_again(tmp_path):
    b = melonds_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    b.step.apply(b.run, plan, b.earlier)
    assert b.step.plan(b.run, b.earlier).lines == MELON_LINES[1:3]  # the picks: what is by hand is on record
    install(b.dev, MELONDS, 36, "2.0.1", uid=10130, first_install="2026-10-21 09:00:00")
    again = b.step.plan(b.run, b.earlier)
    assert again.lines == MELON_LINES
    b.step.apply(b.run, again, b.earlier)
    assert b.run.state.settings_first_install("melonds") == "2026-10-21 09:00:00" and len(b.run.state.listed("melonds")) == 3


def test_an_instruction_the_plan_didnt_list_is_reported_not_listed(tmp_path):
    b = melonds_bench(tmp_path)
    for label, line in zip(("folders.roms", "folders.saves"), MELON_LINES[1:]):
        b.run.state.record_listed("melonds", label, line[34:], INSTALLED)  # two of its three listed on an earlier run
    b.dev.remote_dirs.update({f"{STORAGE}/ROMs", SAVE_FILES})  # and done: both folders picked
    b.dev.grant_table = "  * UID 10130 holds:\n" + "".join(
        f"    UriPermission{{1a2b {TREE}primary%3A{folder} [user 0]}}\n" for folder in ("ROMs", "Save%20Files")
    )
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == MELON_LINES[:1]
    install(b.dev, MELONDS, 36, "2.0.1", uid=10130, first_install="2026-10-21 09:00:00")  # reinstalled before apply
    b.dev.grant_table = ""  # which takes its picks with it
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert [o for o in outcomes if not o.ok] == [Outcome(False, f"melonds: {l[34:]}: not in the plan; run plan again") for l in MELON_LINES[1:]]
    assert not [c for c in b.dev.commands if c.startswith("mkdir -p ")] and list(b.run.state.listed("melonds")) == ["controls.layout"]


HAKUX = "com.rfandango.haku_x"
XBOX = "systems: {microsoft_xbox: {enabled: true}}\napps: {hakux: {settings: {folders: {roms: ROMs/xbox}, controls: {layout: %s}}}}\n"


@pytest.mark.parametrize("model, layout, faces", [
    ("rp-nova", "xbox", None), ("rp-nova", "nintendo", "A on the east button, B south, X north, Y west"),  # its south sends A's keycode
    ("thor", "xbox", "A on the south button, B east, X west, Y north"), ("thor", "nintendo", None),  # and the Thor's sends B's
])
def test_hakux_is_one_pick_and_its_layout_by_hand_only_where_it_doesnt_start_with_it(tmp_path, model, layout, faces):
    dev = nova_device()
    dev.switch = "1"
    install(dev, HAKUX, 36, "1.3.0", uid=10140)
    b = bench(tmp_path, dev, [planned(tmp_path, "hakux", HAKUX, target_sdk=36, permissions=())], config=XBOX % layout)
    b.run.values["controller"] = json.loads((data_dir() / "models" / f"{model}.json").read_text(encoding="utf-8"))["controller"]
    plan = b.step.plan(b.run, b.earlier)
    where = "Settings > Physical controllers > your controller (check with Test, change with Swap A/B and X/Y)"
    by_hand = [f"  {'by hand':<16} {'hakux':<14} controls.layout: {where} = {faces}"] if faces else []
    assert plan.lines == [*by_hand, f"  {'pick':<16} {'hakux':<14} pick /storage/emulated/0/ROMs/xbox as hakux's roms folder"]
    assert [each.text for each in plan.asked if "controls.layout" in each.text] == [line[34:] for line in by_hand]
    assert plan.notes == [
        "hakux keeps its saves in a folder reap can't see", "hakux keeps its states in a folder reap can't see",
    ]
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert len(outcomes) == len(plan.lines) and all(o.ok and o.pending for o in outcomes)
    assert "mkdir -p /storage/emulated/0/ROMs/xbox" in dev.commands and dev.reads == []  # nothing of hakuX's is read or written
    assert not [c for c in dev.commands if c.startswith(("am force-stop ", "monkey -p "))]  # and it isn't closed or launched
    assert b.step.plan(b.run, b.earlier).lines == plan.lines[-1:]  # the pick, until it's made


def test_hakux_with_its_folder_picked_lists_no_pick(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    install(dev, HAKUX, 36, "1.3.0", uid=10140)
    dev.remote_dirs.add(f"{STORAGE}/ROMs/xbox")
    dev.grant_table = (  # the folder, and a game started from hakuX's library, whose own grant names no folder
        f"  * UID 10140 holds:\n    UriPermission{{1 {TREE}primary%3AROMs%2Fxbox [user 0]}}\n"
        f"    UriPermission{{2 {TREE}primary%3AROMs%2Fxbox/document/primary%3AROMs%2Fxbox%2FGame.iso [user 0]}}\n"
    )
    b = bench(tmp_path, dev, [planned(tmp_path, "hakux", HAKUX, target_sdk=36, permissions=())], config=XBOX % "xbox")
    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == []
    dev.grant_table = dev.grant_table.splitlines(True)[0] + dev.grant_table.splitlines(True)[2]  # the game's grant alone
    assert [line.split()[0] for line in b.step.plan(b.run, b.earlier).lines] == ["pick"]
    assert Apps().mapping("hakux").first_run.asks == "pick"


def test_a_by_hand_apps_system_settings_are_noted_and_its_instructions_keep_the_apps_values(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    install(dev, "com.github.stenzek.duckstation", 35, "0.1")
    config = "systems: {sony_playstation: {enabled: true, settings: {controls: {layout: nintendo}}}}\n"
    b = bench(tmp_path, dev, [planned(tmp_path, "duckstation", "com.github.stenzek.duckstation", target_sdk=35, permissions=())],
              config=config)
    plan = b.step.plan(b.run, b.earlier)
    assert "duckstation: has no file per folder, so systems.sony_playstation.settings don't apply to it" in plan.notes
    assert any(l.endswith("controls.layout = xbox, in DuckStation's settings") for l in plan.lines)


def test_an_app_with_no_mapping_is_one_note(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    b = bench(tmp_path, dev, [planned(tmp_path, "xendroid", "xendroid.compose", outcome="install")])
    before = len(dev.commands)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.notes == ["xendroid: reap has no facts about its settings"] and plan.lines == [] and not plan.changes
    assert dev.commands[before:] == ["settings get system flip_button_layout"]  # nothing asked about the app


def test_an_app_that_is_no_systems_emulator_gets_no_note(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    install(dev, "dev.imranr.obtainium", 35, "99.0.0", uid=10150)  # newer than reap's facts, which set nothing of it
    b = bench(tmp_path, dev, [planned(tmp_path, "obtainium", "dev.imranr.obtainium")])
    before = len(dev.commands)
    plan = b.step.plan(b.run, b.earlier)
    assert plan.notes == [] and plan.lines == [] and not plan.changes
    assert dev.commands[before:] == ["settings get system flip_button_layout"]  # nothing asked about the app


ESDE = "org.es_de.frontend"
ES_SETTINGS = f"{STORAGE}/ES-DE/settings/es_settings.xml"
ESDE_NINTENDO = "apps: {obtainium: {install: false}, esde: {settings: {controls: {layout: nintendo}}}}\n"


def test_esde_from_extra_apks_reaches_the_step_under_its_key(tmp_path):  # an extra APK, not in the pack
    dev = nova_device()
    dev.switch = "1"
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = (
        f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
        f"    UriPermission{{3c4d {TREE}primary%3AROMs [user 0]}}\n"
    )
    dev.remote_files[ES_SETTINGS] = ES  # the data place's marker, in the ES-DE grant
    dev.remote_files[f"{STORAGE}/ROMs/.nomedia"] = b""
    (tmp_path / "extra-apks").mkdir(parents=True)
    (tmp_path / "extra-apks" / "ES-DE.apk").write_bytes(make_apk(ESDE, 1, target_sdk=34, permissions=((MANAGE, None),)))
    b = bench(tmp_path, dev, [], config=ESDE_NINTENDO)
    apps = AppsStep(b.run.ctx.http).plan(b.run, {})
    assert apps.notes == ["extra-apks/ES-DE.apk is esde (org.es_de.frontend)"] and apps.problems == []
    b.earlier = {"apps": apps, "grants": GrantsStep().plan(b.run, {"apps": apps})}
    assert b.earlier["grants"].data == []  # its all-files app op is already allowed
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == [
        f"  {'set':<16} {'esde':<14} {'es_settings.xml':<24} {'InputSwapButtons':<30} 'false' -> 'true'",
        f"  {'warning':<16} writing settings closes esde: save any game in progress first",
    ]  # its roms folder is the ROMs grant already, so no pick
    assert plan.notes == [] and plan.problems == []
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, "esde: wrote 1 key in es_settings.xml")]
    assert b'<bool name="InputSwapButtons" value="true" />' in dev.remote_files[ES_SETTINGS]
    assert b.run.state.places_found("esde") == {"roms": f"{STORAGE}/ROMs"}


def test_a_folder_you_pick_gets_its_files_after_the_apps_files_are_written_and_waits_for_the_pick(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = (
        f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
        f"    UriPermission{{3c4d {TREE}primary%3AROMs [user 0]}}\n"
    )
    dev.remote_files.update({ES_SETTINGS: ES, f"{STORAGE}/ROMs/.nomedia": b""})
    config = "apps: {esde: {data_folder: Emulators/ES-DE, settings: {controls: {layout: nintendo}}}}\n"
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))], config=config,
              step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    new = f"{STORAGE}/Emulators/ES-DE"
    pick = f"pick {new} as esde's data folder"
    assert f"  {'move':<16} {'esde':<14} 1 item {STORAGE}/ES-DE -> {new}" in plan.lines  # its settings folder
    assert f"  {'pick':<16} {'esde':<14} {pick}" in plan.lines
    assert b.step.apply(b.run, plan, b.earlier) == [
        Outcome(True, "esde: wrote 1 key in es_settings.xml"),  # in the old folder, which then moves
        Outcome(True, f"esde: moved 1 item from {STORAGE}/ES-DE to {new}"),
        Outcome(True, f"esde: {pick}", pending=True),
    ]
    cmds = dev.commands
    assert cmds.index(f"cp {ES_SETTINGS}.reap-tmp {ES_SETTINGS}") < cmds.index(f"mv {STORAGE}/ES-DE/settings {new}/settings")
    assert cmds.count(f"am force-stop {ESDE}") == 1
    moved = f"{new}/settings/es_settings.xml"
    assert ES_SETTINGS not in dev.remote_files and b'<bool name="InputSwapButtons" value="true" />' in dev.remote_files[moved]
    again = b.step.plan(b.run, b.earlier)  # before you pick: its files are in the new folder, its grant on the old
    assert "esde: data's files are in /storage/emulated/0/Emulators/ES-DE; pick it in the app before its settings can be written" in again.notes
    assert again.lines == [f"  {'pick':<16} {'esde':<14} {pick}"] and again.changes and again.problems == []
    assert b.step.apply(b.run, again, b.earlier) == [Outcome(True, f"esde: {pick}", pending=True)]  # nothing opened or written
    dev.grant_table = dev.grant_table.replace("primary%3AES-DE", "primary%3AEmulators%2FES-DE")  # you pick it
    assert b.step.plan(b.run, b.earlier).lines == []  # the setting is already there


def test_a_memstick_that_holds_other_folders_is_never_moved_from(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    install(dev, PPSSPP, 37, "v2.0.2", uid=10123)
    emulation = f"{STORAGE}/Emulation"
    dev.grant_table = f"  * UID 10123 holds:\n    UriPermission{{3f2a {TREE}primary%3AEmulation [user 0]}}\n"
    dev.remote_files.update({
        f"{emulation}/PSP/SYSTEM/ppsspp.ini": b"[General]\nFirstRun = False\n",
        f"{emulation}/PSP/SYSTEM/controls.ini": b"[ControlMapping]\nCross = 10-97\n",
        f"{emulation}/roms/snes/a.sfc": b"rom", f"{emulation}/ES-DE/settings/es_settings.xml": ES,
    })
    config = PSP.replace("Emulators/PPSSPP", "Emulation/PPSSPP") + "settings: {folders: {roms: Emulation/roms}}\n"
    b = bench(tmp_path, dev, [planned(tmp_path, "ppsspp", PPSSPP, target_sdk=37, permissions=())], config=config,
              step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    note = f"ppsspp's data folder, {emulation}, also holds folders.roms: reap doesn't count or move what's in it"
    assert note in plan.notes and not any(l.startswith(f"  {'move':<16}") for l in plan.lines)
    assert f"  {'pick':<16} {'ppsspp':<14} pick {emulation}/PPSSPP as ppsspp's data folder" in plan.lines
    b.step.apply(b.run, plan, b.earlier)
    assert not any(c.startswith("mv ") for c in dev.commands) and f"{emulation}/roms/snes/a.sfc" in dev.remote_files


def test_a_place_at_a_volumes_root_is_never_moved_from(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    install(dev, PPSSPP, 37, "v2.0.2", uid=10123, requested=(MANAGE,))
    dev.allowed.add((PPSSPP, "MANAGE_EXTERNAL_STORAGE"))  # all-files access: its memstick is the volume's root
    dev.remote_files.update({f"{STORAGE}/PSP/SYSTEM/ppsspp.ini": b"[General]\n", f"{STORAGE}/notes.txt": b"mine"})
    ppsspp = planned(tmp_path, "ppsspp", PPSSPP, target_sdk=37, permissions=(MANAGE,))
    b = bench(tmp_path, dev, [ppsspp], config=PSP, step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    assert f"ppsspp's data folder, {STORAGE}, is a volume's root: reap doesn't count or move what's in it" in plan.notes
    assert f"  {'pick':<16} {'ppsspp':<14} {PICK_PPSSPP}" in plan.lines
    assert not any(l.startswith((f"  {'move':<16}", f"  {'warning':<16} {'ppsspp':<14}")) for l in plan.lines)
    b.step.apply(b.run, plan, b.earlier)
    assert not any(c.startswith(("ls ", "mv ")) for c in dev.commands)


def test_a_file_that_cannot_be_parsed_fails_that_file_only(nova, tmp_path):
    install(nova.dev, ESDE, 34, "3.5.0", uid=10140)
    nova.dev.remote_files[f"{STORAGE}/ES-DE/settings/es_settings.xml"] = b'<?xml version="1.0"?>\n<root>\n'
    esde = planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))
    nova.earlier["apps"] = StepPlan("apps", data=AppsPlan((*nova.earlier["apps"].data, esde)))
    nova.run.installed = installed_packages(nova.dev)
    plan = nova.step.plan(nova.run, nova.earlier)
    assert plan.failed and plan.problems == ["esde: es_settings.xml: es_settings_xml: can't follow line 2"]
    assert not any("es_settings.xml" in l for l in plan.lines) and len(set_lines(plan)) == 13  # RetroArch's lines
    assert plan.lines[-1] == "  warning          writing settings closes retroarch: save any game in progress first"
    outcomes = nova.step.apply(nova.run, plan, nova.earlier)
    assert outcomes[1] == Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")
    assert outcomes[-1] == Outcome(True, f"esde: pick {STORAGE}/ROMs as esde's roms folder", pending=True)  # after its problem
    assert list(nova.dev.pushed) == [f"{CFG_PATH}.reap-tmp"]


def test_a_file_that_is_there_but_cannot_be_read_is_a_problem_not_absent(nova):
    del nova.dev.remote_files[CFG_PATH]
    nova.dev.remote_dirs.add(CFG_PATH)  # there, but reading it fails, as for a file the shell can't read
    plan = nova.step.plan(nova.run, nova.earlier)
    assert plan.problems == [f"retroarch: retroarch.cfg is at {CFG_PATH}, but reap can't read it"]
    assert set_lines(plan) == [] and "retroarch: its files appear on its first run; apply opens it once and closes it" not in plan.notes


FAKEAPP = "org.example.fakeapp"
FAKE_FILES = f"{STORAGE}/Android/data/{FAKEAPP}/files"


def made_up_apps(tmp_path, saved=True, keeps_foreign=None, secret=False):
    """The shipped RetroArch, and `fakeapp`, whose two settings are in two files (controls.layout in a.ini,
    hotkeys.menu in b.ini) and whose saves folder moves by its picker."""
    apps_dir = tmp_path / "apps"
    apps_dir.mkdir(parents=True)
    for name in ("retroarch.scan.json", "retroarch.yaml"):
        shutil.copy(data_dir() / "apps" / name, apps_dir / name)
    places = {
        "a.ini": Place("file", format="ini", keys_from="own", keeps_foreign=keeps_foreign, at=(Alternative("app_external", "a.ini"),)),
        "b.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "b.ini"),)),
        "saves": Place("folder", purpose="saves", at=(Alternative("app_external", "saves"),), moved_by=(Mover("picker", kept="private"),)),
    }
    keys = (Key("a.ini", ("Input", "Layout"), "string", saved=saved, secret=secret), Key("b.ini", ("Hotkeys", "Menu"), "button"))
    held = Input("by_keycode", "hotkey_enable")  # a modifier app: its hotkeys are written
    save_stored(apps_dir, StoredScan("fakeapp", Source("r", "v1", "c"), Facts(Build(FAKEAPP, None, 34), "1.0", places, held, keys)))
    (apps_dir / "fakeapp.yaml").write_text(
        "reviewed: {release: v1, commit: c, version: '1.0'}\nunbound: ''\nsettings:\n"
        "  controls.layout: {route: file, file: a.ini, key: [Input, Layout], encoder: text, values: {xbox: '0', nintendo: '1'}}\n"
        "  hotkeys.menu: {route: file, file: b.ini, key: [Hotkeys, Menu], encoder: keycode}\n"
    )
    return Apps(apps_dir)


def fakeapp_bench(tmp_path, **made_up):
    """fakeapp, then RetroArch, both installed with their files; the controller mode already set."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    dev = nova_device()
    dev.switch = "1"
    install(dev, FAKEAPP, 34, "1.0")
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files.update({f"{FAKE_FILES}/a.ini": b"[Input]\nLayout = 1\n", f"{FAKE_FILES}/b.ini": b"[Hotkeys]\nMenu = 0\n", CFG_PATH: CFG})
    apps = [planned(tmp_path, "fakeapp", FAKEAPP, target_sdk=34, permissions=()), planned(tmp_path, "retroarch", RETROARCH)]
    return bench(tmp_path, dev, apps, step=SettingsStep(apps=made_up_apps(tmp_path, **made_up)))


def test_a_layout_the_app_starts_with_is_listed_only_to_go_back_to_it(tmp_path):
    apps_dir = tmp_path / "apps"
    apps_dir.mkdir()
    place = Place("file", format="preferences", keys_from="own", at=(Alternative("private", "shared_prefs/pad.xml"),))
    keys = (Key("pad.xml", ("a",), "button", default="96", label="A"), Key("pad.xml", ("b",), "button", default="97", label="B"))
    facts = Facts(Build(FAKEAPP, None, 34), "1.0", {"pad.xml": place}, None, keys)
    save_stored(apps_dir, StoredScan("fakeapp", Source("r", "v1", "c"), facts))
    (apps_dir / "fakeapp.yaml").write_text(
        "reviewed: {release: v1, commit: c, version: '1.0'}\n"
        "binds: {route: by_hand, where: Pad, file: pad.xml, encoder: keycode, slots: {south: [a], east: [b]}}\n"
    )
    dev = nova_device()
    dev.switch = "1"
    install(dev, FAKEAPP, 34, "1.0")

    def layout(value):
        """What a run lists and asks for under this layout, which it then records."""
        app = planned(tmp_path, "fakeapp", FAKEAPP, target_sdk=34, permissions=())
        b = bench(tmp_path, dev, [app], config=f"settings: {{controls: {{layout: {value}}}}}\n", step=SettingsStep(apps=Apps(apps_dir)))
        plan = b.step.plan(b.run, b.earlier)
        b.step.apply(b.run, plan, b.earlier)
        b.run.state.save()
        return [line[34:] for line in plan.lines], [each.text for each in plan.asked]

    xbox, nintendo = (f"controls.layout: Pad = A on the {a} button, B {b}" for a, b in (("south", "east"), ("east", "south")))
    assert layout("xbox") == ([], [])
    assert layout("nintendo") == ([nintendo], [nintendo]) and layout("nintendo") == ([], [nintendo])
    assert layout("xbox") == ([xbox], [xbox]) and layout("xbox") == ([], [xbox])


def test_a_lost_device_fails_the_file_and_marks_the_rest_not_attempted(tmp_path):
    b = fakeapp_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    assert [l.split()[1:3] for l in set_lines(plan)][:2] == [["fakeapp", "a.ini"], ["fakeapp", "b.ini"]]
    lost = "NOVA0001: `cp` failed: adb: device 'NOVA0001' not found"

    def gone(command):
        raise DeviceError(lost)

    for command in ("cp ", "rm -f ", "true"):  # the last is the probe: the device doesn't answer either
        b.dev.on(command, gone)
    outcomes = b.step.apply(b.run, plan, b.earlier)  # returns: the next step's installed_packages stops the device
    assert outcomes == [
        Outcome(False, f"fakeapp: a.ini: {lost}"),
        Outcome(False, f"fakeapp: b.ini: {NOT_ATTEMPTED}"),
        Outcome(False, f"fakeapp: {PICK_FAKE_SAVES}: {NOT_ATTEMPTED}"),  # its instruction doesn't vanish
        Outcome(False, f"retroarch: {NOT_ATTEMPTED}"),
    ]
    assert b.dev.commands[-3:] == [
        f"cp {FAKE_FILES}/a.ini.reap-tmp {FAKE_FILES}/a.ini", f"rm -f {FAKE_FILES}/a.ini.reap-tmp", "true",
    ]  # nothing sent after
    assert b.run.state.listed("fakeapp") == {}


def test_a_refused_command_in_the_recompute_fails_that_app_and_the_next_app_proceeds(tmp_path):
    b = fakeapp_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)

    def refused(command):
        raise DeviceError(REFUSED)

    b.dev.on(f"dumpsys package {FAKEAPP}", refused)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes == [Outcome(False, f"fakeapp: {REFUSED}"), Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg")]
    assert b.run.state.listed("fakeapp") == {}


def test_a_lost_device_in_the_recompute_marks_the_rest_not_attempted(tmp_path):
    b = fakeapp_bench(tmp_path)
    plan = b.step.plan(b.run, b.earlier)
    lost = "NOVA0001: `dumpsys` failed: adb: device 'NOVA0001' not found"

    def gone(command):
        raise DeviceError(lost)

    b.dev.on(f"dumpsys package {FAKEAPP}", gone)
    b.dev.on("true", gone)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert outcomes == [Outcome(False, f"fakeapp: {lost}"), Outcome(False, f"retroarch: {NOT_ATTEMPTED}")]


PICK_FAKE_SAVES = f"pick {STORAGE}/Save Files as fakeapp's saves folder"


def test_apply_touches_only_the_files_the_plan_listed(tmp_path):
    b = fakeapp_bench(tmp_path)
    b.dev.remote_files[f"{FAKE_FILES}/b.ini"] = b"[Hotkeys]\nMenu = 99\n"  # holds its value: nothing to plan for it
    plan = b.step.plan(b.run, b.earlier)
    assert [l.split()[2] for l in set_lines(plan) if l.split()[1] == "fakeapp"] == ["a.ini"]
    b.dev.remote_files[f"{FAKE_FILES}/b.ini"] = b"[Hotkeys]\nMenu = 0\n"  # changed between plan and apply
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert Outcome(False, "fakeapp: b.ini: not in the plan; run plan again") in outcomes
    assert Outcome(True, "fakeapp: wrote 1 key in a.ini") in outcomes
    assert b.dev.remote_files[f"{FAKE_FILES}/b.ini"] == b"[Hotkeys]\nMenu = 0\n" and f"{FAKE_FILES}/b.ini.reap-tmp" not in b.dev.pushed


def test_a_secret_key_prints_as_secret(tmp_path):
    b = fakeapp_bench(tmp_path, secret=True)
    plan = b.step.plan(b.run, b.earlier)
    [layout] = [l for l in set_lines(plan) if key_of(l) == "Input/Layout"]
    assert layout.endswith(" (another) -> (secret)") and "'1'" not in layout and "'0'" not in layout
    assert any(key_of(l) == "Hotkeys/Menu" and l.endswith("'0' -> '99'") for l in set_lines(plan))  # not secret



def test_a_key_the_app_never_saves_is_noted_unless_the_app_keeps_foreign_lines(tmp_path):
    note = "fakeapp: Input/Layout in a.ini lasts only until fakeapp next saves its settings; a later plan may list it again"
    b = fakeapp_bench(tmp_path / "rewrites", saved=False)
    assert note in b.step.plan(b.run, b.earlier).notes
    b = fakeapp_bench(tmp_path / "keeps", saved=False, keeps_foreign=True)
    assert note not in b.step.plan(b.run, b.earlier).notes


def test_a_mapping_that_does_not_load_is_that_apps_problem(tmp_path, nova):
    apps_dir = tmp_path / "broken"
    apps_dir.mkdir()
    shutil.copy(data_dir() / "apps" / "retroarch.scan.json", apps_dir / "retroarch.scan.json")
    (apps_dir / "retroarch.yaml").write_text("settings:\n  hotkeys.menu: {route: file, file: nope.cfg, key: x, encoder: keycode}\n")
    plan = SettingsStep(apps=Apps(apps_dir)).plan(nova.run, nova.earlier)
    assert plan.failed and len(plan.problems) == 1 and plan.problems[0].startswith("retroarch: retroarch.yaml:")
    assert plan.lines == [MODE_LINE]


def test_a_model_whose_screen_hasnt_been_read_is_noted_once(tmp_path):
    note = "no screen facts for this model: nothing that depends on the screen is worked out"
    for held, notes in ((None, [note]), ((1600, 1000), [])):
        b = bench(tmp_path, nova_device(), [], held=held)
        assert b.step.plan(b.run, b.earlier).notes == notes


def test_the_mode_alone_is_a_change_on_a_device_with_nothing_else(tmp_path):
    b = bench(tmp_path, nova_device(), [])
    plan = b.step.plan(b.run, b.earlier)
    assert plan.lines == [MODE_LINE] and plan.changes and plan.notes == [] and not plan.failed
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, "controller mode: system flip_button_layout = 1")]


# Scoped files, through the pieces directly, through a core's settings in the config, or with `per_core` standing in
# for a core's changes the config can't ask for alone (one bind on its own, another core's file). A stand-in's file
# that is there is also managed from the config (design decision 4), so no test plans one again once it's written.

SNES9X, GAMBATTE = Scoped(library_name="Snes9x"), Scoped(library_name="Gambatte")
RA_CONFIG = f"{STORAGE}/RetroArch/config"  # RetroArch's config folder with legacy storage: under its shared data folder
SNES9X_CFG, GAMBATTE_CFG = f"{RA_CONFIG}/Snes9x/Snes9x.cfg", f"{RA_CONFIG}/Gambatte/Gambatte.cfg"


def core_file(scoped, present):
    """A core_override instance that sets input_player1_a_btn to 97."""
    path = f"{RA_CONFIG}/{scoped.library_name}/{scoped.library_name}.cfg"
    change = KeyChange("core_override", ("input_player1_a_btn",), "97", "bind south", scoped=scoped)
    return FileWork("core_override", path, "retroarch_cfg", [change], present=present, scoped=scoped)


def per_core(monkeypatch, values, scoped=SNES9X):
    """A core's changes, stood in for: each of RetroArch's wanted keys named in `values` wanted in core_override for
    `scoped` at that value, with retroarch.cfg's wanted value below it."""

    def wanted(app, *args, **kwargs):
        got = app_wanted(app, *args, **kwargs)
        changes = [item for item in got if isinstance(item, KeyChange)]
        below = {(change.file, change.key): change.value for change in changes}
        core = [replace(change, value=values[change.key[0]]) for change in changes if change.key[0] in values]
        return got + rescope(core, Apps().stored(app).facts, "core", scoped, below)

    monkeypatch.setattr(step_module, "app_wanted", wanted)


def test_a_folders_key_stays_out_of_a_cores_file():
    folder = KeyChange("retroarch.cfg", ("savefile_directory",), "/x", "folders.saves", folder="/x")
    button = KeyChange("retroarch.cfg", ("input_player1_a_btn",), "97", "bind south")
    moved = rescope([folder, button], Apps().stored("retroarch").facts, "core", SNES9X, {})
    assert [change.key for change in moved] == [button.key]


def test_same_reads_an_absent_key_as_the_value_below():
    assert same(None, "97", None, None, below="97") and not same(None, "97", None, None, below="96")
    button = Key("retroarch.cfg", ("input_player1_a_btn",), "button")
    assert same(None, "", button, "", below=None) and not same(None, "", button, "", below="96")  # below comes first
    assert same("97", "97", None, None, below="96")  # a key the file holds is compared as it is


def test_rewrite_creates_a_scoped_file_and_keeps_no_original(tmp_path, nova):
    path = f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg"
    file = FileWork("core_override", path, "retroarch_cfg", [KeyChange("core_override", ("input_player1_a_btn",), "97", "bind south", scoped=Scoped(library_name="Snes9x"))], present=False, scoped=Scoped(library_name="Snes9x"))
    sent, read = len(nova.dev.commands), len(nova.dev.reads)
    assert rewrite(nova.dev, file, Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp", bytes) is None
    assert nova.dev.remote_files[path] == b'input_player1_a_btn = "97"\n' and not (tmp_path / "orig").exists()
    assert nova.dev.commands[sent:] == [f"cp {path}.reap-tmp {path}", f"rm -f {path}.reap-tmp"]  # cp makes the file
    assert nova.dev.reads[read:] == [path]  # the read-back only


def test_rewrite_reads_a_scoped_file_that_appeared_since_it_was_planned(tmp_path, nova):  # closing the app made it
    nova.dev.remote_files[SNES9X_CFG] = b'video_driver = "gl"\n'
    assert rewrite(nova.dev, core_file(SNES9X, False), Apps().stored("retroarch").facts, tmp_path / "orig", tmp_path / "tmp", bytes) is None
    assert nova.dev.remote_files[SNES9X_CFG] == b'video_driver = "gl"\ninput_player1_a_btn = "97"\n'
    assert (tmp_path / "orig").read_bytes() == b'video_driver = "gl"\n'  # read like any file: its original kept


def test_a_scoped_file_that_cant_be_read_fails_only_that_instance(nova):  # Review Focus 5
    nova.dev.remote_dirs.add(GAMBATTE_CFG)  # there, but reading it fails, as for a file the shell can't read
    facts = Apps().stored("retroarch").facts
    reads = Reads(nova.dev, "retroarch", facts)
    reads.ctx = AppContext("retroarch", RETROARCH, facts, Access(LEGACY, True, False), 33, None, {}, reads.read_key, [],
                           reads.exists, {})
    assert reads.document("core_override", GAMBATTE) is None and reads.document("core_override", SNES9X) is None
    assert reads.problems == {"Gambatte/Gambatte.cfg": f"retroarch: Gambatte/Gambatte.cfg is at {GAMBATTE_CFG}, but reap can't read it"}
    assert reads.located("core_override", SNES9X).path == SNES9X_CFG and reads.found() == {"retroarch.cfg": CFG_PATH}  # no instance
    work = AppWork("retroarch", RETROARCH, Apps().mapping("retroarch"), files=[core_file(GAMBATTE, True), core_file(SNES9X, False)],
                   instructions=[], folders=[], found={}, notes=[], problems=[], first_run=None, first_install_time=INSTALLED)
    outcomes, lost = nova.step._write_files(nova.run, work, step_module._Closing(nova.dev, RETROARCH))
    assert not lost and outcomes == [
        Outcome(False, f"retroarch: Gambatte/Gambatte.cfg: FAKE1: {GAMBATTE_CFG} doesn't exist"),
        Outcome(True, "retroarch: wrote 1 key in Snes9x/Snes9x.cfg"),
    ]
    assert nova.dev.remote_files[SNES9X_CFG] == b'input_player1_a_btn = "97"\n'
    assert nova.dev.commands.index(f"mkdir -p {RA_CONFIG}/Snes9x") < nova.dev.commands.index(f"cp {SNES9X_CFG}.reap-tmp {SNES9X_CFG}")


def test_a_scoped_file_is_listed_by_its_instance_created_by_apply_and_quiet_after(nova, tmp_path):
    menu_east = SNES + "cores: {snes9x: {settings: {hotkeys: {menu: east}}}}\n"
    b = bench(tmp_path / "core", nova.dev, nova.earlier["apps"].data, config=menu_east)
    plan = b.step.plan(b.run, b.earlier)
    assert [l for l in set_lines(plan) if "Snes9x" in l] == [
        f"  {'set':<16} {'retroarch':<14} {'Snes9x/Snes9x.cfg':<24} {'input_menu_toggle_btn':<30} (absent) -> '97'"
    ]  # an absent key compares as the file below's: the core's other keys, retroarch.cfg's values, aren't added
    assert len(set_lines(plan)) == 14 and plan.problems == [] and not any("first run" in note for note in plan.notes)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert [o.message for o in outcomes] == [
        "controller mode: system flip_button_layout = 1", "retroarch: wrote 13 keys in retroarch.cfg",
        "retroarch: wrote 1 key in Snes9x/Snes9x.cfg",
    ] and all(o.ok and not o.pending for o in outcomes)
    assert nova.dev.remote_files[SNES9X_CFG] == b'input_menu_toggle_btn = "97"\n'
    cmds = nova.dev.commands
    assert cmds.index(f"mkdir -p {RA_CONFIG}/Snes9x") < cmds.index(f"cp {SNES9X_CFG}.reap-tmp {SNES9X_CFG}")
    assert cmds.count("input keyevent KEYCODE_HOME") == 1  # one close for both files
    assert original_of(b, RETROARCH, CFG_PATH).exists() and not original_of(b, RETROARCH, SNES9X_CFG).exists()
    assert b.step.plan(b.run, b.earlier).lines == []


def test_apply_keeps_to_the_scoped_instances_the_plan_listed(nova, monkeypatch):
    per_core(monkeypatch, {"input_player1_a_btn": "97"})
    plan = nova.step.plan(nova.run, nova.earlier)  # Snes9x's file
    per_core(monkeypatch, {"input_player1_a_btn": "97"}, scoped=GAMBATTE)  # the same place, another core, by apply
    outcomes = nova.step.apply(nova.run, plan, nova.earlier)
    assert Outcome(False, "retroarch: Gambatte/Gambatte.cfg: not in the plan; run plan again") in outcomes
    assert Outcome(True, "retroarch: wrote 13 keys in retroarch.cfg") in outcomes and len(outcomes) == 3
    assert GAMBATTE_CFG not in nova.dev.remote_files and SNES9X_CFG not in nova.dev.remote_files


def test_a_scoped_instance_reap_cannot_place_is_a_problem_never_a_wait(nova, monkeypatch):
    nova.dev.remote_files[CFG_PATH] = CFG + b'auto_overrides_enable = "false"\n'  # RetroArch reads no override
    per_core(monkeypatch, {"input_player1_a_btn": "97"})
    plan = nova.step.plan(nova.run, nova.earlier)
    assert plan.problems == ["retroarch: core_override for Snes9x is nowhere reap can see"] and plan.failed
    assert not any("Snes9x" in l for l in plan.lines) and not any("first run" in note for note in plan.notes)
    assert len(set_lines(plan)) == 13  # retroarch.cfg's own keys still listed


# ES-DE's emulator for each enabled system, in gamelists/<system>/gamelist.xml under its data folder.

ESDE_SYSTEMS = (
    "systems: {nintendo_snes: {enabled: true, emulator: retroarch, core: snes9x2010}, sony_playstation: {enabled: true}}\n"
    "cores: {snes9x2010: {}}\n"  # a core ES-DE's scan lists that reap's defaults don't; its builds default to its key
)
GAMELISTS = f"{STORAGE}/ES-DE/gamelists"


def esde_bench(tmp_path, config):
    """ES-DE with its all-files op allowed, its ES-DE and ROMs folders picked, es_settings.xml written and the
    controller mode already set; no gamelists folder yet."""
    dev = nova_device()
    dev.switch = "1"
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    dev.grant_table = (
        f"  * UID 10140 holds:\n    UriPermission{{1a2b {TREE}primary%3AES-DE [user 0]}}\n"
        f"    UriPermission{{3c4d {TREE}primary%3AROMs [user 0]}}\n"
    )
    dev.remote_files.update({ES_SETTINGS: ES, f"{STORAGE}/ROMs/.nomedia": b""})
    return bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))], config=config)


@pytest.fixture
def esde(tmp_path):
    return esde_bench(tmp_path, ESDE_SYSTEMS)


@pytest.fixture
def esde_default(tmp_path):
    return esde_bench(tmp_path, SNES)


def gamelists(dev):
    return [path for path in [*dev.remote_files, *dev.remote_dirs] if path.startswith(GAMELISTS)]


def test_plan_lists_one_gamelist_label_per_enabled_system_and_apply_creates_the_files(esde):
    plan = esde.step.plan(esde.run, esde.earlier)
    lines = [l for l in set_lines(plan) if "gamelist.xml" in l]
    assert any(l.startswith("  set              esde           snes/gamelist.xml        alternativeEmulator/label") and l.endswith("(absent) -> 'Snes9x 2010'") for l in lines)
    assert any("psx/gamelist.xml" in l and l.endswith("(absent) -> 'DuckStation (Standalone)'") for l in lines) and len(lines) == 2
    assert plan.problems == [] and plan.lines[-1] == "  warning          writing settings closes esde: save any game in progress first"
    outcomes = esde.step.apply(esde.run, plan, esde.earlier)
    assert esde.dev.remote_files[f"{STORAGE}/ES-DE/gamelists/snes/gamelist.xml"] == b'<?xml version="1.0"?>\n<alternativeEmulator>\n\t<label>Snes9x 2010</label>\n</alternativeEmulator>\n<gameList />\n'
    assert [o.ok for o in outcomes if "gamelist" in o.message] == [True, True]
    assert f"mkdir -p {GAMELISTS}/psx" in esde.dev.commands and esde.dev.commands.count(f"am force-stop {ESDE}") == 1
    assert set_lines(esde.step.plan(esde.run, esde.earlier)) == []   # a second plan lists nothing


def test_a_gamelist_that_is_there_gets_its_label_and_keeps_its_games(esde):
    games = b'<?xml version="1.0"?>\n<gameList>\n\t<game>\n\t\t<path>./a.sfc</path>\n\t</game>\n</gameList>\n'
    esde.dev.remote_files[f"{GAMELISTS}/snes/gamelist.xml"] = games
    plan = esde.step.plan(esde.run, esde.earlier)
    assert [l for l in set_lines(plan) if "snes/gamelist.xml" in l][0].endswith("(absent) -> 'Snes9x 2010'")
    esde.step.apply(esde.run, plan, esde.earlier)
    written = esde.dev.remote_files[f"{GAMELISTS}/snes/gamelist.xml"]
    assert b"<label>Snes9x 2010</label>" in written and b"<path>./a.sfc</path>" in written
    assert original_of(esde, ESDE, f"{GAMELISTS}/snes/gamelist.xml").read_bytes() == games


def test_a_default_emulator_whose_gamelist_is_absent_isnt_listed(esde_default):  # snes9x: ES-DE's own default command
    plan = esde_default.step.plan(esde_default.run, esde_default.earlier)
    assert set_lines(plan) == [] and plan.problems == []
    esde_default.step.apply(esde_default.run, plan, esde_default.earlier)
    assert gamelists(esde_default.dev) == []


def test_a_system_with_no_folder_known_gets_a_note(esde, monkeypatch):
    monkeypatch.setattr(esde.step.apps, "folders", lambda: {})
    plan = esde.step.plan(esde.run, esde.earlier)
    assert "esde: no folder known for nintendo_snes; reap-scan folders import" in plan.notes
    assert "esde: no folder known for sony_playstation; reap-scan folders import" in plan.notes
    assert set_lines(plan) == [] and plan.problems == []


def test_a_fresh_esde_whose_first_run_is_pending_gets_no_gamelists(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome="install", target_sdk=34, permissions=(MANAGE,))],
              config=ESDE_SYSTEMS)
    plan = b.step.plan(b.run, b.earlier)
    assert "esde: its own files aren't there yet; its per-core and per-system files follow on a later run" in plan.notes
    assert not any("gamelist.xml" in l for l in plan.lines)
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))  # the apps step installs it
    b.run.installed = installed_packages(dev)
    b.step.apply(b.run, plan, b.earlier)
    assert gamelists(dev) == [] and not dev.pushed


def test_a_fresh_esde_on_its_default_emulators_gets_no_note_and_no_gamelist(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, outcome="install", target_sdk=34, permissions=(MANAGE,))],
              config="systems: {nintendo_snes: {enabled: true}}\n")  # snes9x: ES-DE's default command, nothing to write
    plan = b.step.plan(b.run, b.earlier)
    assert not any("aren't there yet" in note for note in plan.notes)
    assert not any("gamelist.xml" in l for l in plan.lines)
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))  # the apps step installs it
    b.run.installed = installed_packages(dev)
    b.step.apply(b.run, plan, b.earlier)
    assert gamelists(dev) == [] and not dev.pushed


def test_a_pending_data_folder_holds_back_the_gamelists_without_a_false_note(tmp_path):  # Task 4's leftover
    b = esde_bench(tmp_path, ESDE_SYSTEMS + "apps: {esde: {data_folder: Emulators/ES-DE}}\n")
    b.step = SettingsStep(move_files=True)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)  # the gamelists written, then moved with the folder
    again = b.step.plan(b.run, b.earlier)  # before you pick: es_settings.xml is in the new folder, the grant on the old
    assert "esde: data's files are in /storage/emulated/0/Emulators/ES-DE; pick it in the app before its settings can be written" in again.notes
    assert not any("aren't there yet" in note for note in again.notes) and again.problems == []
    assert again.lines == [f"  {'pick':<16} {'esde':<14} pick {STORAGE}/Emulators/ES-DE as esde's data folder"]


# RetroArch's per-core and per-system settings, in its override files under config/<library_name>/.

SNES_NINTENDO = SNES + "cores: {snes9x: {settings: {controls: {layout: nintendo}}}}\n"
CORE_CFG = f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg"
OVERRIDES_ON = CFG + b'auto_overrides_enable = "true"\n'
OVERRIDES_OFF = CFG + b'auto_overrides_enable = "false"\n'


def nova_bench(tmp_path, config=SNES, cfg=OVERRIDES_ON):
    """RetroArch on the Nova with legacy storage granted, so its data folder is /storage/emulated/0/RetroArch, with its
    config folder; `cfg` is its retroarch.cfg, overrides on unless a test says otherwise."""
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files[CFG_PATH] = cfg
    dev.remote_dirs.add(RA_CONFIG)
    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=config)


def test_an_existing_core_file_is_managed_without_a_config_entry_and_a_stale_key_is_rewritten(tmp_path):  # decision 4
    b = nova_bench(tmp_path, config=SNES)
    b.dev.remote_files[CORE_CFG] = b'input_player1_a_btn = "97"\nvideo_driver = "gl"\n'
    plan = b.step.plan(b.run, b.earlier)
    core = [l for l in set_lines(plan) if "Snes9x/Snes9x.cfg" in l]
    assert [key_of(l) for l in core] == ["input_player1_a_btn"] and core[0].endswith("'97' -> '96'")
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[CORE_CFG] == b'input_player1_a_btn = "96"\nvideo_driver = "gl"\n'


def test_two_systems_on_one_core_get_their_own_folder_files_and_no_core_file(tmp_path):  # Review Focus 4
    config = (
        "systems: {nintendo_game_boy: {enabled: true, settings: {controls: {layout: nintendo}}},"
        " nintendo_game_boy_color: {enabled: true, settings: {hotkeys: {menu: north}}}}\n"
    )
    b = nova_bench(tmp_path, config=config)
    plan = b.step.plan(b.run, b.earlier)
    shown = {line[34:58].strip() for line in set_lines(plan)}
    assert shown == {"retroarch.cfg", "Gambatte/gb.cfg", "Gambatte/gbc.cfg"}
    assert [key_of(l) for l in set_lines(plan) if "gbc.cfg" in l] == ["input_menu_toggle_btn"]
    assert len([l for l in set_lines(plan) if "Gambatte/gb.cfg" in l]) == 4
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[f"{RA_CONFIG}/Gambatte/gbc.cfg"] == b'input_menu_toggle_btn = "100"\n'
    assert f"{RA_CONFIG}/Gambatte/Gambatte.cfg" not in b.dev.remote_files
    assert set_lines(b.step.plan(b.run, b.earlier)) == []  # both files found in the core's folder, each as wanted


def test_overrides_switched_off_with_no_core_or_system_settings_is_no_note(tmp_path):
    b = nova_bench(tmp_path, cfg=OVERRIDES_OFF)
    plan = b.step.plan(b.run, b.earlier)
    assert not any("won't take effect" in note for note in plan.notes) and plan.problems == []


def test_overrides_switched_off_name_every_core_and_system_with_settings_in_one_note(tmp_path):
    config = (
        "systems: {nintendo_snes: {enabled: true, settings: {hotkeys: {menu: north}}},"
        " nintendo_game_boy: {enabled: true, settings: {controls: {layout: nintendo}}}, nintendo_game_boy_color: {enabled: true}}\n"
        "cores: {snes9x: {settings: {controls: {layout: nintendo}}}}\n"
    )
    b = nova_bench(tmp_path, config=config, cfg=OVERRIDES_OFF)
    plan = b.step.plan(b.run, b.earlier)
    notes = [note for note in plan.notes if "won't take effect" in note]
    assert notes == [  # by core (gambatte, snes9x), each core before its systems; gbc and gambatte set nothing
        "retroarch: auto_overrides_enable is false, so the settings for nintendo_game_boy, snes9x and nintendo_snes"
        " won't take effect"
    ]
    assert not any("Gambatte" in l or "Snes9x" in l for l in plan.lines) and plan.problems == []


MINI_CFG = f"{STORAGE}/RetroArch/config/PokeMini/PokeMini.cfg"
MINI = (  # its content folder is `pokemini`, its core's library_name `PokeMini`
    "systems: {nintendo_pokemon_mini: {enabled: true, settings: {controls: {layout: nintendo}}}}\n"
    "cores: {pokemini: {settings: {controls: {layout: xbox}, hotkeys: {menu: north}}}}\n"
)


class IgnoresCase(dict):
    """Files on storage that ignores case: a name found by any spelling, kept as it was first made."""

    def _held(self, path):
        return next((held for held in self if held.casefold() == path.casefold()), path)

    def __contains__(self, path):
        return dict.__contains__(self, self._held(path))

    def __getitem__(self, path):
        return dict.__getitem__(self, self._held(path))

    def __setitem__(self, path, data):
        dict.__setitem__(self, self._held(path), data)

    def get(self, path, default=None):
        return dict.get(self, self._held(path), default)


@pytest.mark.parametrize("files, there", [(dict, None), (IgnoresCase, None), (IgnoresCase, "pokemini.cfg")])
def test_a_system_and_core_whose_names_differ_only_by_case_share_the_cores_file(tmp_path, files, there):
    b = nova_bench(tmp_path, config=MINI)
    b.dev.remote_files = files(b.dev.remote_files)
    if there:  # RetroArch saved a content-folder override there: the one file, by its other spelling
        b.dev.remote_files[MINI_CFG.replace("PokeMini.cfg", there)] = b'input_player1_a_btn = "96"\n'
    plan = b.step.plan(b.run, b.earlier)
    mini = [line for line in set_lines(plan) if "PokeMini" in line or "pokemini" in line]
    assert len(mini) == 5 and all("PokeMini/PokeMini.cfg" in line for line in mini)  # the system's faces, the core's menu
    assert not any("for the games it covers" in note for note in plan.notes) and plan.problems == []
    b.step.apply(b.run, plan, b.earlier)
    assert b'input_player1_a_btn = "97"\n' in b.dev.remote_files[MINI_CFG]
    assert b'input_menu_toggle_btn = "100"\n' in b.dev.remote_files[MINI_CFG]
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_a_stale_key_in_the_shared_file_is_put_right_by_its_other_spelling(tmp_path):
    b = nova_bench(tmp_path, config="systems: {nintendo_pokemon_mini: {enabled: true}}\n")  # wants only what applies anyway
    b.dev.remote_files = IgnoresCase(b.dev.remote_files)
    b.dev.remote_files[MINI_CFG.replace("PokeMini.cfg", "pokemini.cfg")] = b'input_player1_a_btn = "97"\n'
    lines = [line for line in set_lines(b.step.plan(b.run, b.earlier)) if "PokeMini" in line]
    assert len(lines) == 1 and lines[0].endswith("'97' -> '96'")


def test_a_systems_value_the_app_has_already_needs_no_file_where_its_cores_cannot_be_encoded(tmp_path):
    config = "systems: {nintendo_snes: {enabled: true, settings: {hotkeys: {menu: west}}}}\ncores: {snes9x: {settings: {hotkeys: {menu: up}}}}\n"
    b = nova_bench(tmp_path, config=config)
    assert not any("Snes9x" in line for line in b.step.plan(b.run, b.earlier).lines)


def test_a_file_that_differs_only_by_case_is_another_one_where_case_counts(tmp_path):
    b = nova_bench(tmp_path, config=MINI)
    other = MINI_CFG.replace("PokeMini.cfg", "pokemini.cfg")
    b.dev.remote_files[other] = b'input_player1_a_btn = "96"\n'  # RetroArch reads it over the core's
    assert f"retroarch: {other} sets input_player1_a_btn for the games it covers; reap leaves it" in b.step.plan(b.run, b.earlier).notes


def test_a_core_or_system_set_to_what_applies_anyway_gets_no_file_and_loses_nothing_with_overrides_off(tmp_path):
    config = SNES + "cores: {snes9x: {settings: {controls: {layout: xbox}}}}\n"  # the default
    for cfg in (OVERRIDES_ON, OVERRIDES_OFF):
        b = nova_bench(tmp_path / str(len(cfg)), config=config, cfg=cfg)
        plan = b.step.plan(b.run, b.earlier)
        assert not any("Snes9x" in line for line in plan.lines) and not any("won't take effect" in note for note in plan.notes)


def test_an_existing_system_file_is_managed_without_its_settings_and_a_stale_key_takes_the_cores_value(tmp_path):
    b = nova_bench(tmp_path, config=SNES_NINTENDO)  # the core swaps the face binds; the system sets nothing
    folder_file = f"{RA_CONFIG}/Snes9x/snes.cfg"
    b.dev.remote_files[folder_file] = b'input_player1_a_btn = "96"\nvideo_driver = "gl"\n'  # retroarch.cfg's, stale here
    plan = b.step.plan(b.run, b.earlier)
    assert [l for l in set_lines(plan) if "Snes9x/snes.cfg" in l] == [
        f"  {'set':<16} {'retroarch':<14} {'Snes9x/snes.cfg':<24} {'input_player1_a_btn':<30} '96' -> '97'"
    ]  # its other keys are absent: they compare as the core file's, so nothing else is added
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[folder_file] == b'input_player1_a_btn = "97"\nvideo_driver = "gl"\n'
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


def test_a_core_or_system_value_that_cannot_be_encoded_is_noted_at_its_level(tmp_path):
    axis = "hotkeys.menu: up sends only an axis on this model; probe it with reap-scan models probe --slots up"
    core = nova_bench(tmp_path / "core", config=SNES + "cores: {snes9x: {settings: {hotkeys: {menu: up}}}}\n")
    core.dev.remote_files[f"{RA_CONFIG}/Snes9x/snes.cfg"] = b""  # the system's file: managed, its menu the core's
    plan = core.step.plan(core.run, core.earlier)
    assert [note for note in plan.notes if "sends only an axis" in note] == [f"retroarch (cores.snes9x) {axis}"]
    assert not any("Snes9x" in l for l in set_lines(plan))  # the menu key isn't written for the core
    system = nova_bench(tmp_path / "system", config="systems: {nintendo_snes: {enabled: true, settings: {hotkeys: {menu: up}}}}\n")
    plan = system.step.plan(system.run, system.earlier)
    assert [note for note in plan.notes if "sends only an axis" in note] == [f"retroarch (systems.nintendo_snes) {axis}"]
    assert not any("Snes9x" in l for l in set_lines(plan))


def test_a_game_override_that_sets_a_managed_key_is_noted_and_left(tmp_path):  # decision 7
    b = nova_bench(tmp_path, config=SNES_NINTENDO)
    game = f"{STORAGE}/RetroArch/config/Snes9x/Super Mario World.cfg"
    b.dev.remote_files[game] = b'input_player1_a_btn = "99"\n'
    b.dev.remote_files[f"{RA_CONFIG}/Snes9x/Super Mario World.opt"] = b'input_player1_a_btn = "99"\n'  # core options: not read
    b.dev.remote_files[f"{RA_CONFIG}/Snes9x/Zelda.cfg"] = b'savefile_directory = "/elsewhere"\n'  # a folder: the app's, not the core's
    plan = b.step.plan(b.run, b.earlier)
    assert any(key_of(l) == "savefile_directory" for l in set_lines(plan))  # reap writes it in retroarch.cfg
    assert f"retroarch: {game} sets input_player1_a_btn for the games it covers; reap leaves it" in plan.notes
    assert len([note for note in plan.notes if "for the games it covers" in note]) == 1 and plan.problems == []
    assert f"{RA_CONFIG}/Snes9x/Super Mario World.opt" not in b.dev.reads
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[game] == b'input_player1_a_btn = "99"\n'


def test_a_layered_file_reap_cannot_read_is_a_note_not_a_problem(tmp_path):  # decision 7
    b = nova_bench(tmp_path, config=SNES_NINTENDO)
    odd = f"{RA_CONFIG}/Snes9x/Odd.cfg"
    b.dev.remote_dirs.update({f"{RA_CONFIG}/Snes9x", odd})  # a folder named like a file: listed, but reading it fails
    plan = b.step.plan(b.run, b.earlier)
    assert f"retroarch: can't read {odd} to see what it sets: FAKE1: {odd} doesn't exist" in plan.notes
    assert plan.problems == [] and len([l for l in set_lines(plan) if "Snes9x/Snes9x.cfg" in l]) == 4


def test_a_core_folder_that_cannot_be_listed_is_a_note_and_the_configs_core_file_is_still_written(tmp_path):
    b = nova_bench(tmp_path, config=SNES_NINTENDO)
    b.dev.remote_files[CORE_CFG] = b'input_player1_a_btn = "97"\n'

    def refused(command):
        raise DeviceError(REFUSED)

    b.dev.on("ls -A1 ", refused)
    plan = b.step.plan(b.run, b.earlier)
    assert f"retroarch: can't list {RA_CONFIG}/Snes9x, so reap can't see the files in it: {REFUSED}" in plan.notes
    assert [key_of(l) for l in set_lines(plan) if "Snes9x/Snes9x.cfg" in l] == [
        "input_player1_b_btn", "input_player1_x_btn", "input_player1_y_btn",
    ] and plan.problems == []  # a_btn holds 97 already


def test_a_core_without_stored_facts_is_noted_only_when_its_settings_are_set(tmp_path, monkeypatch):  # Apps.core -> None
    system = "systems: {nintendo_snes: {enabled: true, settings: {controls: {layout: nintendo}}}}\n"
    for name, config, noted in (("core", SNES_NINTENDO, True), ("system", system, True), ("none", SNES, False)):
        b = nova_bench(tmp_path / name, config=config)
        monkeypatch.setattr(b.step.apps, "core", lambda core: None)
        plan = b.step.plan(b.run, b.earlier)
        assert [n for n in plan.notes if "no facts" in n] == (
            ["retroarch: no facts for core snes9x; its settings aren't written"] if noted else []
        ), name
        assert not any("Snes9x" in l for l in plan.lines) and plan.problems == [] and len(set_lines(plan)) == 13, name


def test_a_fresh_retroarch_gets_no_core_file_until_its_own_file_is_there(tmp_path):
    b = nova_bench(tmp_path, config=SNES_NINTENDO)
    del b.dev.remote_files[CFG_PATH]  # its first run writes retroarch.cfg
    game = f"{RA_CONFIG}/Snes9x/Super Mario World.cfg"
    b.dev.remote_files[game] = b'input_player1_a_btn = "99"\n'
    plan = b.step.plan(b.run, b.earlier)
    assert "retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run" in plan.notes
    assert not any("Snes9x" in l for l in plan.lines) and plan.problems == []
    assert not any(c.startswith("ls -A1 ") for c in b.dev.commands) and game not in b.dev.reads  # nothing looked at


def test_system_settings_for_an_app_with_no_folder_file_are_noted(tmp_path):
    config = PSP.replace("enabled: true}", "enabled: true, settings: {controls: {layout: nintendo}}}")
    assert config != PSP
    b = ppsspp_bench(tmp_path, config=config)
    note = "ppsspp: has no file per folder, so systems.sony_playstation_portable.settings don't apply to it"
    assert note in b.step.plan(b.run, b.earlier).notes
    plain = ppsspp_bench(tmp_path / "plain")
    assert note not in plain.step.plan(plain.run, plain.earlier).notes


def test_a_library_name_with_spaces_is_quoted_in_commands_and_shown_plain(tmp_path):  # Review Focus 1
    config = "systems: {sega_genesis: {enabled: true}}\ncores: {genesis_plus_gx: {settings: {controls: {layout: nintendo}}}}\n"
    b = nova_bench(tmp_path, config=config)
    folder = f"{RA_CONFIG}/Genesis Plus GX"
    path = f"{folder}/Genesis Plus GX.cfg"
    b.dev.remote_dirs.add(folder)  # there already, so plan lists it
    plan = b.step.plan(b.run, b.earlier)
    assert len([l for l in set_lines(plan) if "Genesis Plus GX/Genesis Plus GX.cfg" in l]) == 4
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[path].startswith(b'input_player1_a_btn = "97"\n')
    naming = [c for c in b.dev.commands if "Genesis Plus GX" in c]
    quoted = [shlex.quote(p) for p in (folder, path, f"{path}.reap-tmp")]
    assert f"ls -A1 {shlex.quote(folder)}" in naming and all(any(q in c for q in quoted) for c in naming)


# A stand-in for Dolphin: the places and keys of its design's excerpt, with its mapping's binds, on the Nova, whose
# triggers send a key and an axis.

DOLPHIN = "org.dolphinemu.dolphinemu"
DOLPHIN_CONFIG = f"{STORAGE}/Android/data/{DOLPHIN}/files/Config"
DOLPHIN_INI, GCPAD = f"{DOLPHIN_CONFIG}/Dolphin.ini", f"{DOLPHIN_CONFIG}/GCPadNew.ini"
GAMECUBE = "systems: {nintendo_gamecube: {enabled: true}}\n"
PAD_SLOTS = {  # Dolphin's 20 slots; a trigger has two keys
    "south": ["Buttons/A"], "east": ["Buttons/B"], "west": ["Buttons/X"], "north": ["Buttons/Y"], "r1": ["Buttons/Z"],
    "start": ["Buttons/Start"], "l2": ["Triggers/L", "Triggers/L-Analog"], "r2": ["Triggers/R", "Triggers/R-Analog"],
    **{way: [f"D-Pad/{way.title()}"] for way in ("up", "down", "left", "right")},
    **{f"{stick}_stick_{way}": [f"{group}/{way.title()}"] for stick, group in (("left", "Main Stick"), ("right", "C-Stick"))
       for way in ("up", "down", "left", "right")},
}


def dolphin_apps(tmp_path):
    """The shipped folder table, and `dolphin`: Dolphin.ini with its ROM folder list, GCPadNew.ini with pad 1."""
    apps_dir = tmp_path / "data" / "apps"
    apps_dir.mkdir(parents=True)
    shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
    places = {
        "Dolphin.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "Config/Dolphin.ini"),)),
        "GCPadNew.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "Config/GCPadNew.ini"),)),
        "data": Place("folder", purpose="data", at=(Alternative("shared", "dolphin-emu", when="path_access"), Alternative("app_external"))),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),),
                      moved_by=(Mover("picker", kept="key", file="Dolphin.ini", key=("General", "ISOPath{n}")),)),
    }
    keys = [Key("Dolphin.ini", ("General", "ISOPath{n}"), "picker_uri", default="", list_=ListRule(0, ("General", "ISOPaths")))]
    keys += [Key("Dolphin.ini", ("General", "ISOPaths"), "int", default="0"), Key("GCPadNew.ini", ("GCPad1", "Device"), "string", default="")]
    keys += [Key("GCPadNew.ini", ("GCPad1", name), "binding", default="") for names in PAD_SLOTS.values() for name in names]
    facts = Facts(Build(DOLPHIN, None, 37), "2609b", places, Input("none", None), tuple(keys))
    save_stored(apps_dir, StoredScan("dolphin", Source("r", "2609b", "c"), facts))
    slots = "".join(f"    {slot}: [{', '.join(f'[GCPad1, {name}]' for name in names)}]\n" for slot, names in PAD_SLOTS.items())
    (apps_dir / "dolphin.yaml").write_text(
        "reviewed: {release: 2609b, commit: c, version: 2609b}\nfirst_run: {asks: nothing, checked_on: 2609b}\n"
        "binds:\n  file: GCPadNew.ini\n  encoder: dolphin_expression\n"
        f"  slots:\n{slots}pad: {{written_as: 'Android/1/{{name}}', keys: {{GCPadNew.ini: [GCPad1, Device]}}}}\nsettings: {{}}\n"
    )
    return Apps(apps_dir)


def dolphin_bench(tmp_path, config=GAMECUBE, outcome="unchanged"):
    """Dolphin on the Nova, scoped storage; the controller mode already set. Installed with its files as its first run
    leaves them, or, with `outcome="install"`, planned for install and not on the device yet."""
    dev = nova_device()
    dev.switch = "1"
    if outcome == "unchanged":
        install(dev, DOLPHIN, 37, "2609b", uid=10150)
        dev.remote_files.update({DOLPHIN_INI: b"[Analytics]\nID = 1\n", GCPAD: b""})
    apps = [planned(tmp_path, "dolphin", DOLPHIN, outcome=outcome, target_sdk=37, permissions=())]
    return bench(tmp_path, dev, apps, config=config, step=SettingsStep(apps=dolphin_apps(tmp_path)))


# The ROM folder each app is asked for (writing.md#the-rom-folder-an-app-is-asked-for).

ROMS = f"{STORAGE}/ROMs"


def rom_lines(plan):
    return [l for l in plan.lines if " roms folder" in l or "folders.roms" in l]


def pick_line(app, folder):
    return f"  {'pick':<16} {app:<14} pick {folder} as {app}'s roms folder"


def by_hand_line(app, folder, where):
    return f"  {'by hand':<16} {app:<14} folders.roms = {folder}, in {where}'s settings"


def rom_bench(tmp_path, app, config, grants=()):
    """`app` installed with scoped storage and `grants` picked, the controller mode already set: from its shipped facts,
    or, for an app that ships none yet, a stand-in whose one place is a ROM folder kept in the grant table."""
    apps = Apps()
    if app == "dolphin":
        apps = dolphin_apps(tmp_path)
    elif apps.mapping(app) is None:
        apps_dir = tmp_path / "data" / "apps"
        apps_dir.mkdir(parents=True)
        shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
        roms = Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
        facts = Facts(Build(f"org.example.{app}", None, 34), "1.0", {"roms": roms}, None, ())
        save_stored(apps_dir, StoredScan(app, Source("r", "v1", "c"), facts))
        (apps_dir / f"{app}.yaml").write_text("reviewed: {release: v1, commit: c, version: '1.0'}\nsettings: {}\n")
        apps = Apps(apps_dir)
    dev = nova_device()
    dev.switch = "1"
    package = f"org.example.{app}"
    install(dev, package, 34, "1.0", uid=10160)
    held = "".join(f"    UriPermission{{1a2b {TREE}{grant} [user 0]}}\n" for grant in grants)
    dev.grant_table = f"  * UID 10160 holds:\n{held}"
    dev.remote_dirs.update({ROMS, *(f"{ROMS}/{name}" for name in ("nds", "gc", "wii", "naomi"))})
    return bench(tmp_path, dev, [planned(tmp_path, app, package, target_sdk=34, permissions=())], config=config, step=SettingsStep(apps=apps))


def enabled(*systems, **emulators):
    entries = [f"{system}: {{enabled: true}}" for system in systems]
    entries += [f"{system}: {{enabled: true, emulator: {emulator}}}" for system, emulator in emulators.items()]
    return f"systems: {{{', '.join(entries)}}}\n"


@pytest.mark.parametrize("app, config, lines", [
    ("dolphin", enabled("nintendo_gamecube"), [pick_line("dolphin", f"{ROMS}/gc")]),
    ("dolphin", enabled("nintendo_gamecube", "nintendo_wii"), [pick_line("dolphin", f"{ROMS}/gc"), pick_line("dolphin", f"{ROMS}/wii")]),
    ("watermelonds", enabled("nintendo_ds"), [pick_line("watermelonds", f"{ROMS}/nds")]),
    ("melonds", enabled(nintendo_ds="melonds"), [pick_line("melonds", f"{ROMS}/nds")]),
    ("ppsspp", enabled("sony_playstation_portable"), [pick_line("ppsspp", f"{ROMS}/psp")]),
    ("duckstation", enabled("sony_playstation"), [by_hand_line("duckstation", f"{ROMS}/psx", "DuckStation")]),
    ("nethersx2", enabled(sony_playstation_2="nethersx2"), [by_hand_line("nethersx2", f"{ROMS}/ps2", "NetherSX2")]),
    ("armsx2", enabled("sony_playstation_2"), [pick_line("armsx2", f"{ROMS}/ps2")]),
    ("hakux", enabled("microsoft_xbox"), [pick_line("hakux", f"{ROMS}/xbox")]),
    ("flycast", enabled("sega_dreamcast", "sega_naomi"), [pick_line("flycast", f"{ROMS}/dreamcast"), pick_line("flycast", f"{ROMS}/naomi")]),
    ("esde", enabled("nintendo_gamecube"), [pick_line("esde", ROMS)]),  # it runs no system: ROMs, though that's its default
    ("esde", enabled("nintendo_gamecube") + "settings: {folders: {roms: Games}}\n", [pick_line("esde", f"{STORAGE}/Games")]),
])
def test_each_app_is_asked_for_its_enabled_systems_own_rom_folders(tmp_path, app, config, lines):
    b = rom_bench(tmp_path, app, config)
    plan = b.step.plan(b.run, b.earlier)
    assert sorted(rom_lines(plan)) == sorted(lines)
    b.step.apply(b.run, plan, b.earlier)
    assert all(f"mkdir -p {l.split('pick ')[-1].split(' as ')[0]}" in b.dev.commands for l in lines if "by hand" not in l)
    again = rom_lines(b.step.plan(b.run, b.earlier))
    assert sorted(again) == sorted(line for line in lines if "by hand" not in line)  # each pick until it's made


def test_a_rom_folder_set_for_the_app_or_one_with_no_system_enabled_is_the_folder_as_written(tmp_path):
    own = enabled("nintendo_ds") + "apps: {watermelonds: {settings: {folders: {roms: ROMs/ds}}}}\n"
    for name, config, folder in (("own", own, f"{ROMS}/ds"), ("none", "apps: {watermelonds: {install: true}}\n", ROMS)):
        b = rom_bench(tmp_path / name, "watermelonds", config)
        plan = b.step.plan(b.run, b.earlier)
        assert rom_lines(plan) == [pick_line("watermelonds", folder)], name
        b.step.apply(b.run, plan, b.earlier)
        assert "folders.roms" in b.run.state.listed("watermelonds"), name


def test_a_pick_of_roms_made_as_told_before_gets_the_systems_folder_and_its_grant_settles_it(tmp_path):
    b = rom_bench(tmp_path, "watermelonds", enabled("nintendo_ds"), grants=["primary%3AROMs"])
    b.run.state.record_listed("watermelonds", "folders.roms", f"pick {ROMS} as watermelonds's roms folder", INSTALLED)
    plan = b.step.plan(b.run, b.earlier)
    assert rom_lines(plan) == [pick_line("watermelonds", f"{ROMS}/nds") + " (it has ROMs)"]
    assert not any("ROMs won't be seen" in l for l in plan.lines)
    b.dev.grant_table += f"    UriPermission{{3c4d {TREE}primary%3AROMs%2Fnds [user 0]}}\n"  # you pick it: it adds a folder
    assert rom_lines(b.step.plan(b.run, b.earlier)) == []


@pytest.mark.parametrize("app, config, picked, lines", [
    ("watermelonds", enabled("nintendo_ds"), ["ROMs"], [
        pick_line("watermelonds", f"{ROMS}/nds") + " (it has ROMs)",
        f"  {'pick':<16} {'watermelonds':<14} pick {SAVE_FILES} as watermelonds's saves folder; first set Save next to ROM file = off in the app",
    ]),
    ("ppsspp", enabled("sony_playstation_portable") + "apps: {ppsspp: {data_folder: ROMs}}\nsettings: {folders: {saves: ROMs/gc}}\n",
     ["ROMs", "ROMs%2Fgc"], [pick_line("ppsspp", f"{ROMS}/psp") + " (it has ROMs/gc)"]),  # its saves can't move: no pick is for them
])
def test_only_a_rom_pick_names_a_wrong_folder_and_never_one_picked_for_another_place(tmp_path, app, config, picked, lines):
    b = rom_bench(tmp_path, app, config, grants=[f"primary%3A{folder}" for folder in picked])
    assert [line for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")] == lines


def test_a_folder_in_dolphins_list_is_picked_and_the_other_systems_is_still_asked_for(tmp_path):
    b = dolphin_bench(tmp_path, config=enabled("nintendo_gamecube", "nintendo_wii"))
    b.dev.remote_files[DOLPHIN_INI] = f"[General]\nISOPaths = 2\nISOPath0 = {TREE}primary%3AMine\nISOPath1 = {TREE}primary%3AROMs%2Fgc\n".encode()
    plan = b.step.plan(b.run, b.earlier)
    assert rom_lines(plan) == [pick_line("dolphin", f"{ROMS}/wii")]
    b.step.apply(b.run, plan, b.earlier)
    assert list(b.run.state.listed("dolphin")) == ["folders.roms.nintendo_wii"]
    assert DOLPHIN_INI not in [path.removesuffix(".reap-tmp") for path in b.dev.pushed]  # read, never written


def roms_left(app, count, folder):
    return f"  {'warning':<16} {app:<14} {count} in {folder} won't be seen after the change; reap never moves ROMs"


def test_a_changed_rom_folder_warns_and_is_never_moved(tmp_path):
    b = esde_bench(tmp_path, SNES + "settings: {folders: {roms: Games}}\n")
    b.dev.remote_files[f"{ROMS}/snes/a.sfc"] = b"rom"
    for step in (SettingsStep(), SettingsStep(move_files=True)):
        plan = step.plan(b.run, b.earlier)
        assert plan.lines == [roms_left("esde", "2 items", ROMS), pick_line("esde", f"{STORAGE}/Games")]  # .nomedia, snes
    step.apply(b.run, plan, b.earlier)
    again = step.plan(b.run, b.earlier)
    assert again.lines == plan.lines and again.changes  # until you pick
    assert step.apply(b.run, again, b.earlier) == [Outcome(True, f"esde: pick {STORAGE}/Games as esde's roms folder", pending=True)]
    assert f"{ROMS}/snes/a.sfc" in b.dev.remote_files
    assert not any(c.startswith(("mv ", "am force-stop ")) for c in b.dev.commands)  # nothing moved, so nothing closed


def test_a_rom_folder_that_cannot_be_listed_is_still_asked_for_with_move_files(tmp_path):
    b = esde_bench(tmp_path, SNES + "settings: {folders: {roms: Games}}\n")

    def refused(command):
        raise DeviceError(REFUSED)

    b.dev.on(f"ls -A1 {ROMS}", refused)
    plan = SettingsStep(move_files=True).plan(b.run, b.earlier)
    assert plan.lines == [pick_line("esde", f"{STORAGE}/Games")] and plan.problems == []
    assert f"esde: can't list {ROMS}, so reap can't say what's left in it: {REFUSED}" in plan.notes


def test_a_rom_folder_a_key_moves_warns_and_is_never_moved(tmp_path):  # no shipped app has one
    apps_dir = tmp_path / "data" / "apps"
    apps_dir.mkdir(parents=True)
    places = {
        "a.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.ini"),)),
        "roms": Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=(Mover("key", file="a.ini", key=("Paths", "Roms")),)),
    }
    facts = Facts(Build(FAKEAPP, None, 28), "1.0", places, None, (Key("a.ini", ("Paths", "Roms"), "path"),))
    save_stored(apps_dir, StoredScan("xendroid", Source("r", "v1", "c"), facts))
    shutil.copy(data_dir() / "folders.json", apps_dir.parent / "folders.json")
    (apps_dir / "xendroid.yaml").write_text("reviewed: {release: v1, commit: c, version: '1.0'}\nsettings: {}\n")
    dev = nova_device()
    dev.switch = "1"
    install(dev, FAKEAPP, 28, "1.0", granted=(READ, WRITE))
    dev.remote_files.update({f"{FAKE_FILES}/a.ini": b"[Paths]\nRoms =\n", f"{ROMS}/a.sfc": b"rom"})
    config = enabled(microsoft_xbox_360="xendroid") + "settings: {folders: {roms: Games}}\n"  # it runs a system, by path
    b = bench(tmp_path, dev, [planned(tmp_path, "xendroid", FAKEAPP)], config=config,
              step=SettingsStep(apps=Apps(apps_dir), move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    assert roms_left("xendroid", "1 item", ROMS) in plan.lines
    assert b.step.apply(b.run, plan, b.earlier) == [Outcome(True, "xendroid: wrote 1 key in a.ini")]
    assert dev.remote_files[f"{FAKE_FILES}/a.ini"] == f"[Paths]\nRoms = {STORAGE}/Games\n".encode()
    assert f"{ROMS}/a.sfc" in dev.remote_files and not any(c.startswith("mv ") for c in dev.commands)


def saves_at(nova, tmp_path, folder, config, others=()):
    """The plan with --move-files, and apply run, for RetroArch with its saves in `folder`, which holds two files."""
    nova.dev.remote_files[CFG_PATH] = CFG.replace(b'"default"', f'"{folder}"'.encode())
    nova.dev.remote_files.update({f"{folder}/a.sfc": b"rom", f"{folder}/a.srm": b"save"})
    apps = [*nova.earlier["apps"].data, *others]
    b = bench(tmp_path / "saves", nova.dev, apps, config=SNES + config, step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    b.step.apply(b.run, plan, b.earlier)
    return plan


@pytest.mark.parametrize("folder, config, why", [
    (f"{ROMS}/megadrive", "", f"is in the ROM folder {ROMS}"),  # a folder ES-DE scans and the folder table doesn't name
    (f"{ROMS}/snes", "settings: {folders: {saves: ROMs}}\n", f"is in the ROM folder {ROMS}"),  # up, into the ROM folder
    (f"{STORAGE}/Emu/RA", "settings: {folders: {saves: Emu, roms: Emu/RA/ROMs}}\n", "also holds folders.roms"),  # up, into its parent
    (f"{STORAGE}/Mix/snes", "settings: {folders: {states: Mix}}\napps: {duckstation: {settings: {folders: {roms: Mix}}}}\n",
     f"is in the ROM folder {STORAGE}/Mix"),  # one app's own, which is another of your folders too
    (f"{ROMS}/snes", "settings: {folders: {roms: Games}}\n", "has the name of a system's ROM folder"),  # a former one
    (f"{ROMS}/snes", "device: {storage: /storage/1234-ABCD}\nsettings: {folders: {saves: /storage/emulated/0/Kept}}\n",
     "has the name of a system's ROM folder"),
])
def test_nothing_moves_out_of_a_rom_folder_or_takes_one_along(nova, tmp_path, folder, config, why):
    plan = saves_at(nova, tmp_path, folder, config)
    assert f"retroarch's saves folder, {folder}, {why}: reap doesn't count or move what's in it" in plan.notes
    assert not any(c.startswith("mv ") for c in nova.dev.commands) and f"{folder}/a.sfc" in nova.dev.remote_files


MINE = "settings: {folders: {system_files: Emulation/BIOS}}\n"


@pytest.mark.parametrize("folder, config, why", [
    (f"{STORAGE}/emulation", MINE, "also holds folders.system_files"),
    ("/sdcard/Emulation", MINE, "also holds folders.system_files"),
    (f"{STORAGE}/Emulation/", MINE, "also holds folders.system_files"),
    ("/sdcard/ROMs/megadrive", "", f"is in the ROM folder {ROMS}"),
    (f"{STORAGE}/Old/snes/", "", "has the name of a system's ROM folder"),
])
def test_a_folder_is_never_moved_from_by_any_of_its_names(nova, tmp_path, folder, config, why):
    nova.dev.remote_dirs.add(folder)
    nova.dev.remote_files[f"{folder.rstrip('/')}/b.srm"] = b"save"
    plan = saves_at(nova, tmp_path, folder, config)
    assert f"retroarch's saves folder, {folder}, {why}: reap doesn't count or move what's in it" in plan.notes
    assert not any(c.startswith("mv ") for c in nova.dev.commands)


@pytest.mark.parametrize("old", ["/sdcard/Save Files", f"{STORAGE}/save files", f"{SAVE_FILES}/"])
def test_a_folder_leaves_nothing_behind_for_another_of_its_names(nova, tmp_path, old):
    nova.dev.remote_dirs.add(old)
    nova.dev.remote_files[f"{old.rstrip('/')}/b.srm"] = b"save"
    plan = saves_at(nova, tmp_path, old, "")
    assert not [line for line in plan.lines if line.split()[0] in ("move", "warning") and old in line]
    assert not any(c.startswith("mv ") for c in nova.dev.commands)
    assert f'savefile_directory = "{SAVE_FILES}"'.encode() in nova.dev.remote_files[CFG_PATH]


def test_a_folder_inside_the_one_it_leaves_may_hold_the_rom_folder(nova, tmp_path):  # that entry stays where it is
    old = f"{STORAGE}/Emu"
    saves_at(nova, tmp_path, old, "settings: {folders: {saves: Emu/all, roms: Emu/all/ROMs}}\n")
    assert f"mv {old}/a.srm {old}/all/a.srm" in nova.dev.commands


def esde_picked(dev, *folders):
    """ES-DE on `dev`, all-files access, with `folders` picked."""
    install(dev, ESDE, 34, "3.5.0", uid=10140, requested=(MANAGE,))
    dev.allowed.add((ESDE, "MANAGE_EXTERNAL_STORAGE"))
    grants = "".join(f"    UriPermission{{1a2b {TREE}primary%3A{folder} [user 0]}}\n" for folder in folders)
    dev.grant_table = f"  * UID 10140 holds:\n{grants}"


def test_the_rom_folder_a_frontend_still_has_is_never_moved_from_and_is_warned_about(nova, tmp_path):
    esde_picked(nova.dev, "ES-DE", "ROMs")
    nova.dev.remote_files.update({ES_SETTINGS: ES, f"{ROMS}/.nomedia": b""})
    esde = planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))
    plan = saves_at(nova, tmp_path, f"{ROMS}/snes", "settings: {folders: {roms: Games}}\n", others=[esde])
    assert f"retroarch's saves folder, {ROMS}/snes, is in the ROM folder {ROMS}: reap doesn't count or move what's in it" in plan.notes
    assert roms_left("esde", "2 items", ROMS) in plan.lines  # though the folder holds another app's saves
    assert not any(c.startswith("mv ") for c in nova.dev.commands)


def test_a_data_folder_that_is_the_rom_folder_too_is_never_moved_from(tmp_path):
    dev = nova_device()
    dev.switch = "1"
    esde_picked(dev, "ROMs")
    dev.remote_files.update({f"{ROMS}/settings/es_settings.xml": ES, f"{ROMS}/.nomedia": b"", f"{ROMS}/snes/a.sfc": b"rom"})
    config = SNES + "settings: {folders: {roms: New}}\napps: {esde: {data_folder: New}}\n"
    b = bench(tmp_path, dev, [planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))], config=config,
              step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)
    assert f"esde's data folder, {ROMS}, is in the ROM folder {ROMS}: reap doesn't count or move what's in it" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert f"{ROMS}/snes/a.sfc" in dev.remote_files and not any(c.startswith("mv ") for c in dev.commands)


def test_two_places_leaving_one_folder_for_one_other_both_move(tmp_path):
    dev = nova_device()
    install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
    dev.remote_files[CFG_PATH] = CFG.replace(b'"default"', f'"{SHARED}"'.encode()) + f'savestate_directory = "{SHARED}"\n'.encode()
    dev.remote_files.update({f"{SHARED}/a.srm": b"save", f"{SHARED}/a.state": b"state"})
    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], step=SettingsStep(move_files=True),
              config=SNES + "settings: {folders: {saves: Kept, states: Kept}}\n")
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert {f"{STORAGE}/Kept/a.srm", f"{STORAGE}/Kept/a.state"} <= set(dev.remote_files)


def test_a_new_rom_folder_with_a_marker_of_its_own_doesnt_hide_the_warning(tmp_path):
    b = esde_bench(tmp_path, SNES + "settings: {folders: {roms: Games}}\n")
    b.dev.remote_files[f"{STORAGE}/Games/.nomedia"] = b""
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    again = b.step.plan(b.run, b.earlier)  # listed, not picked yet
    assert again.lines == [roms_left("esde", "1 item", ROMS), pick_line("esde", f"{STORAGE}/Games")]
    assert not any("pick it in the app before" in n for n in again.notes)


@pytest.mark.parametrize("picked, lines", [
    ("snes", [pick_line("esde", ROMS) + " (it has ROMs/snes)"]),  # ES-DE finds these games from ROMs too
    ("old", [roms_left("esde", "2 items", f"{ROMS}/old"), pick_line("esde", ROMS)]),
])
def test_a_rom_folder_inside_the_new_one_is_warned_about_unless_it_is_a_systems(tmp_path, picked, lines):
    b = esde_bench(tmp_path, SNES)
    b.dev.grant_table = b.dev.grant_table.replace("primary%3AROMs", f"primary%3AROMs%2F{picked}")
    b.dev.remote_files.update({f"{ROMS}/{picked}/.nomedia": b"", f"{ROMS}/{picked}/a.sfc": b"rom"})
    assert b.step.plan(b.run, b.earlier).lines == lines


def test_going_back_to_the_first_way_of_asking_lists_its_pick_again(tmp_path, monkeypatch):
    """With a pick reap can't read back, so lists once: melonDS's ROM folder, as if the app kept the pick privately."""
    root = enabled(nintendo_ds="melonds") + "apps: {melonds: {settings: {folders: {roms: ROMs}}}}\n"
    b = rom_bench(tmp_path / "a", "melonds", root)
    stored = b.step.apps.stored("melonds")
    roms = replace(stored.facts.places["roms"], moved_by=(Mover("picker", kept="private"),))
    private = replace(stored, facts=replace(stored.facts, places={**stored.facts.places, "roms": roms}))
    monkeypatch.setattr(b.step.apps, "stored", lambda app: private)
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    own = bench(tmp_path / "b", b.dev, b.earlier["apps"].data, config=enabled(nintendo_ds="melonds"), step=b.step)
    own.run.state = b.run.state
    for run, pick in ((own, f"{ROMS}/nds"), (b, ROMS), (own, f"{ROMS}/nds")):  # each listed again after the other
        plan = run.step.plan(run.run, run.earlier)
        assert rom_lines(plan) == [pick_line("melonds", pick)]
        run.step.apply(run.run, plan, run.earlier)
        assert rom_lines(run.step.plan(run.run, run.earlier)) == []


def test_a_system_the_folder_table_lacks_is_a_note_and_the_others_are_asked_for(tmp_path, monkeypatch):
    b = dolphin_bench(tmp_path, config=enabled("nintendo_gamecube", "nintendo_wii"))
    monkeypatch.setattr(b.step.apps, "folders", lambda: {"nintendo_gamecube": "gc"})
    plan = b.step.plan(b.run, b.earlier)
    assert rom_lines(plan) == [pick_line("dolphin", f"{ROMS}/gc")]
    assert "dolphin: no folder known for nintendo_wii; reap-scan folders import" in plan.notes


# A folder set to `none` stays where the app keeps it (settings.md#folders).


def test_none_leaves_a_folder_where_the_app_keeps_it(nova, tmp_path):
    b = bench(tmp_path, nova.dev, [planned(tmp_path, "retroarch", RETROARCH)], config=SNES + NO_FOLDERS)
    plan = b.step.plan(b.run, b.earlier)
    assert not [line for line in plan.lines if "savefile_directory" in line or "savestate_directory" in line]
    nova.step.apply(nova.run, nova.step.plan(nova.run, nova.earlier), nova.earlier)  # with both folders set
    assert b.step.plan(b.run, b.earlier).lines == []  # the keys reap wrote for them stay as they are


@pytest.mark.parametrize("system, yours, said", [
    ("snk_neo_geo", ["neogeo.zip"], f"  {'copy':<16} {'retroarch':<14} 1 file {STORAGE}/BIOS/snk_neo_geo -> {STORAGE}/RetroArch/system/fbneo"),
    ("snk_neo_geo", [], f"  {'warning':<16} {'retroarch':<14} snk_neo_geo may not work without neogeo.zip: none in"
     f" {STORAGE}/BIOS/snk_neo_geo or {STORAGE}/RetroArch/system/fbneo"),  # the ROM folders looked in come last, where there are any
    ("arcade_mame2003plus", ["neogeo.zip"], f"retroarch: 1 file in {STORAGE}/BIOS/arcade_mame2003plus not copied: arcade_mame2003plus"
     " looks for it only beside its games"),  # and so does the ROM folder to put it in
], ids=["copied", "missing", "only beside its games"])
def test_none_is_never_a_folders_name(nova, tmp_path, system, yours, said):
    nova.dev.remote_files.update({f"{STORAGE}/BIOS/{system}/{name}": b"zip" for name in yours})
    b = bench(tmp_path, nova.dev, [planned(tmp_path, "retroarch", RETROARCH)], config=enabled(system) + NO_FOLDERS)
    plan = b.step.plan(b.run, b.earlier)
    b.step.apply(b.run, plan, b.earlier)
    assert said in [*plan.lines, *plan.notes]
    assert not any("/none" in text for text in [*plan.lines, *plan.notes, *nova.dev.commands])


def test_a_by_hand_app_is_told_nothing_of_a_folder_set_to_none(tmp_path):
    b = rom_bench(tmp_path, "duckstation", enabled("sony_playstation") + NO_FOLDERS)
    named = [line.split()[3] for line in b.step.plan(b.run, b.earlier).lines if " folders." in line]
    assert named == ["folders.system_files"]


def test_a_folder_that_holds_a_place_set_to_none_is_never_moved_from(nova, tmp_path):
    shared = f'"{SHARED}"'.encode()
    nova.dev.remote_files[CFG_PATH] = CFG.replace(b'"default"', shared) + b"savestate_directory = " + shared + b"\n"
    nova.dev.remote_files.update({f"{SHARED}/a.srm": b"save", f"{SHARED}/a.state": b"state"})
    b = bench(tmp_path, nova.dev, nova.earlier["apps"].data, config=SNES + "settings: {folders: {saves: none}}\n",
              step=SettingsStep(move_files=True))
    plan = b.step.plan(b.run, b.earlier)  # only the states move away
    assert f"retroarch's states folder, {SHARED}, also holds retroarch's saves: reap doesn't count or move what's in it" in plan.notes
    b.step.apply(b.run, plan, b.earlier)
    assert {f"{SHARED}/a.srm", f"{SHARED}/a.state"} <= set(nova.dev.remote_files)
    assert not any(c.startswith("mv ") for c in nova.dev.commands)
    assert list(b.run.state.places_found("retroarch")) == ["states"]  # where the saves are is looked at, not recorded


def test_the_rom_folder_a_frontend_has_is_never_moved_from_with_yours_set_to_none(nova, tmp_path):
    games = f"{STORAGE}/Games"  # not its default: reap has to read the pick
    esde_picked(nova.dev, "ES-DE", "Games")
    nova.dev.remote_files.update({ES_SETTINGS: ES, f"{games}/.nomedia": b""})
    esde = planned(tmp_path, "esde", ESDE, target_sdk=34, permissions=(MANAGE,))
    plan = saves_at(nova, tmp_path, f"{games}/megadrive", "settings: {folders: {roms: none}}\n", others=[esde])
    assert f"retroarch's saves folder, {games}/megadrive, is in the ROM folder {games}: reap doesn't count or move what's in it" in plan.notes
    assert not any(c.startswith("mv ") for c in nova.dev.commands)


@pytest.mark.parametrize("folder, moves", [(ROMS, False), (RA_SAVES, True)], ids=["your games' folder", "its default"])
def test_with_roms_set_to_none_files_leave_only_a_folder_the_app_uses_by_default(nova, tmp_path, folder, moves):
    nova.dev.remote_files[CFG_PATH] = CFG.replace(b'"default"', f'"{folder}"'.encode())  # RetroArch writes its default out too
    nova.dev.remote_files.update({f"{folder}/snes/a.sfc": b"rom", f"{folder}/a.srm": b"save"})
    note = f"retroarch's saves folder, {folder}, may hold your games too, since folders.roms is none: reap doesn't count or move what's in it"
    for step, config in (
        (SettingsStep(), "settings: {folders: {roms: Games}}\napps: {retroarch: {settings: {folders: {roms: none}}}}\n"),  # its own alone
        (SettingsStep(move_files=True), "settings: {folders: {roms: none}}\n"),
    ):
        b = bench(tmp_path, nova.dev, nova.earlier["apps"].data, config=SNES + config, step=step)
        plan = b.step.plan(b.run, b.earlier)
        told = [line for line in plan.lines if line.split()[0] in ("move", "warning") and folder in line]  # a warning recommends --move-files
        assert (bool(told), note in plan.notes) == (moves, not moves)
    b.step.apply(b.run, plan, b.earlier)
    assert any(c.startswith("mv ") for c in nova.dev.commands) == moves
    assert f'savefile_directory = "{SAVE_FILES}"'.encode() in nova.dev.remote_files[CFG_PATH]  # the change is still made


def test_with_roms_set_to_none_files_still_leave_the_apps_own_storage(tmp_path):
    b = ppsspp_bench(tmp_path, PSP + "settings: {folders: {roms: none}}\n")
    b.step = SettingsStep(move_files=True)
    b.dev.remote_files[f"{STORAGE}/Android/data/{PPSSPP}/files/PSP/SYSTEM/ppsspp.ini"] = b"[General]\n"  # "Skip for now" in its setup
    b.step.apply(b.run, b.step.plan(b.run, b.earlier), b.earlier)
    assert f"{EMULATORS_PPSSPP}/PSP/SYSTEM/ppsspp.ini" in b.dev.remote_files


def test_on_screen_controls_are_left_alone_until_set_and_one_system_can_keep_its_own(tmp_path):
    def lines(plan):
        return [(l[34:58].strip(), l.split(" -> ")[1]) for l in set_lines(plan) if key_of(l) == "input_overlay_enable"]

    b = nova_bench(tmp_path / "unset")
    assert lines(b.step.plan(b.run, b.earlier)) == []
    config = (
        "settings: {controls: {on_screen: hidden}}\n"
        "systems: {nintendo_snes: {enabled: true}, nintendo_nes: {enabled: true, settings: {controls: {on_screen: shown}}}}\n"
    )
    b = nova_bench(tmp_path / "set", config=config)
    plan = b.step.plan(b.run, b.earlier)
    assert lines(plan) == [("retroarch.cfg", "'false'"), ("Mesen/nes.cfg", "'true'")]
    b.step.apply(b.run, plan, b.earlier)
    assert b'input_overlay_enable = "false"\n' in b.dev.remote_files[CFG_PATH]
    assert set_lines(b.step.plan(b.run, b.earlier)) == []


PS2 = "systems: {sony_playstation_2: {enabled: true}}\n"
ARMSX2_DATA = f"{STORAGE}/Android/data/org.example.armsx2/files"
ASPECT = "display.aspect: All Settings > Renderer > Display & Resolution: Display Mode = "


def copy_bench(tmp_path, display="aspect: '4:3'", extra="", copy=None, grants=()):
    """ARMSX2 from its shipped facts, with these `display` settings and its settings copy holding `copy`."""
    config = PS2 + f"apps: {{armsx2: {{install: true, settings: {{display: {{{display}}}}}{extra}}}}}\n"
    b = rom_bench(tmp_path, "armsx2", config, grants=grants)
    copied(b, copy)
    return b


def copied(b, copy, folder=ARMSX2_DATA):
    """The app's settings copy now holds `copy`: bytes as they are, anything else as JSON, None for no file."""
    path = f"{folder}/armsx2-settings.json"
    if copy is None:
        b.dev.remote_files.pop(path, None)
    else:
        b.dev.remote_files[path] = copy if isinstance(copy, bytes) else json.dumps(copy).encode()


def display_run(b, apply=True):
    """A plan's by-hand lines for a display setting, and what `reap by-hand` asks for one, as (text, unseen, told); then,
    by default, its apply."""
    plan = b.step.plan(b.run, b.earlier)
    assert not plan.problems and not plan.failed
    asked = [(each.text, each.unseen, each.told) for each in plan.asked if each.text.startswith("display.")]
    if apply:
        b.step.apply(b.run, plan, b.earlier)
    return [line[34:] for line in plan.lines if line[34:].startswith("display.")], asked


def built_in(monkeypatch):
    """Every value in effect as one reap ships."""
    real = step_module.effective
    monkeypatch.setattr(
        step_module, "effective",
        lambda *args, **kwargs: {name: each._replace(yours=False) for name, each in real(*args, **kwargs).items()},
    )


def test_with_no_settings_copy_a_step_is_listed_once_and_nothing_is_said_of_the_copy(tmp_path):
    b = copy_bench(tmp_path)
    assert not [note for note in b.step.plan(b.run, b.earlier).notes if "own copy" in note]
    assert display_run(b) == ([ASPECT + "4:3"], [(ASPECT + "4:3", True, False)])
    assert display_run(b) == ([], [(ASPECT + "4:3", True, True)])


@pytest.mark.parametrize("yours", [True, False])
def test_a_step_the_settings_copy_shows_done_is_neither_listed_nor_asked_and_stays_on_record(tmp_path, monkeypatch, yours):
    if not yours:
        built_in(monkeypatch)
    assert display_run(copy_bench(tmp_path / "never told", copy={"global": {"aspectRatio": 2}})) == ([], [])
    b = copy_bench(tmp_path / "told")
    display_run(b)
    copied(b, {"global": {"aspectRatio": 2}})
    assert display_run(b) == ([], [])
    assert b.run.state.listed("armsx2")["display.aspect"] == ASPECT + "4:3"


@pytest.mark.parametrize("copy, has", [
    ({"global": {"aspectRatio": 3}}, "16:9"),
    ({"global": {}}, "Auto"), ({}, "Auto"),  # the key isn't there: what ARMSX2 starts with
    ({"global": {"aspectRatio": ""}}, "(empty)"), ({"global": {"aspectRatio": 99}}, "99"),
])
def test_a_step_of_yours_the_settings_copy_shows_undone_is_listed_on_every_run_with_what_the_app_has(tmp_path, copy, has):
    b = copy_bench(tmp_path, copy=copy)
    line = f"{ASPECT}4:3 (it has {has})"
    for _run in range(2):
        plan = b.step.plan(b.run, b.earlier)
        assert display_run(b, apply=False) == ([line], [(line, False, False)])
        assert Outcome(True, f"armsx2: {ASPECT}4:3", pending=True) in b.step.apply(b.run, plan, b.earlier)
        assert b.run.state.listed("armsx2")["display.aspect"] == ASPECT + "4:3"  # without what the app has
    copied(b, {"global": {"aspectRatio": 2}})
    assert display_run(b) == ([], [])


def test_a_value_of_yours_that_the_app_starts_with_is_listed_once_the_app_no_longer_has_it(tmp_path):
    b = copy_bench(tmp_path, display="aspect: original")
    for copy in (None, {"global": {}}, {"global": {"aspectRatio": 1}}):
        copied(b, copy)
        assert display_run(b) == ([], [])
    copied(b, {"global": {"aspectRatio": 2}})
    line = ASPECT + "Auto (it has 4:3)"
    assert display_run(b) == display_run(b) == ([line], [(line, False, False)])


def test_a_built_in_value_the_settings_copy_shows_undone_is_listed_as_if_there_were_no_copy(tmp_path, monkeypatch):
    built_in(monkeypatch)
    starts = copy_bench(tmp_path / "starts with it", display="aspect: original", copy={"global": {"aspectRatio": 2}})
    assert display_run(starts) == ([], [])
    b = copy_bench(tmp_path / "another", copy={"global": {"aspectRatio": 3}})
    assert display_run(b) == ([ASPECT + "4:3"], [(ASPECT + "4:3", True, False)])
    assert display_run(b) == ([], [(ASPECT + "4:3", True, True)])


@pytest.mark.parametrize("copy", [
    *({"global": {"aspectRatio": value}} for value in ({"x": 1}, {}, [2], None)),  # at the key, but no one value
    *({"global": value} for value in (5, "2", None, [], [1])),  # and above it
])
def test_a_settings_copy_with_no_one_value_for_the_key_says_nothing(tmp_path, copy):
    b = copy_bench(tmp_path, copy=copy)
    assert display_run(b) == ([ASPECT + "4:3"], [(ASPECT + "4:3", True, False)])
    assert display_run(b) == ([], [(ASPECT + "4:3", True, True)])


def with_facts(monkeypatch, change):
    """ARMSX2's stored scan as `change` makes its facts."""
    stored = Apps().stored("armsx2")
    monkeypatch.setattr(Apps, "stored", lambda self, app: replace(stored, facts=change(stored.facts)))


def test_a_key_with_no_stored_default_that_the_settings_copy_lacks_says_nothing(tmp_path, monkeypatch):
    with_facts(monkeypatch, lambda facts: replace(facts, keys=tuple(
        replace(key, default=None) if key.key[-1] == "aspectRatio" else key for key in facts.keys
    )))
    b = copy_bench(tmp_path, copy={"global": {}})
    assert display_run(b) == ([ASPECT + "4:3"], [(ASPECT + "4:3", True, False)])


@pytest.mark.parametrize("value", [2, 3])
def test_a_settings_copy_written_only_under_conditions_isnt_read_back(tmp_path, monkeypatch, value):
    written = Written("key", (Condition("ARMSX2.xml", ("bios",), "x"),))
    with_facts(monkeypatch, lambda facts: replace(facts, places={
        name: replace(place, written=written) if place.written is not None else place for name, place in facts.places.items()
    }))
    b = copy_bench(tmp_path, copy={"global": {"aspectRatio": value}})
    assert display_run(b) == ([ASPECT + "4:3"], [(ASPECT + "4:3", True, False)])
    assert not [command for command in b.dev.commands if "armsx2-settings.json" in command]


@pytest.mark.parametrize("unreadable, why", [(False, "armsx2-settings.json: not JSON ("), (True, "but reap can't read it")])
def test_a_settings_copy_reap_cant_read_is_one_note_and_no_problem(tmp_path, monkeypatch, unreadable, why):
    b = copy_bench(tmp_path, display="aspect: '4:3', filter: nearest", copy=b"{nope")
    if unreadable:
        real = b.dev.read

        def refused(path):
            if path.endswith("armsx2-settings.json"):
                raise MissingFile(path)
            return real(path)

        monkeypatch.setattr(b.dev, "read", refused)
    plan = b.step.plan(b.run, b.earlier)
    (note,) = [note for note in plan.notes if "armsx2-settings.json" in note]
    assert note.startswith("armsx2: armsx2-settings.json") and why in note
    assert note.endswith("; it is armsx2's own copy of its settings, so what is by hand is listed as if it weren't there")
    listed, _asked = display_run(b)
    assert len(listed) == 2 and not any("it has" in line for line in listed)
    assert display_run(b)[0] == []


def test_a_number_in_the_settings_copy_is_compared_as_the_app_holds_it(tmp_path):
    b = copy_bench(tmp_path, display="resolution_scale: 2", copy={"global": {"upscaleFloat": 2.0}})
    assert display_run(b) == ([], [])
    copied(b, {"global": {"upscaleFloat": 1.0}})
    line = "display.resolution_scale: All Settings > Renderer > Display & Resolution: Upscale = 2x (it has {})"
    assert display_run(b)[0] == [line.format("Native")]
    copied(b, {"global": {"upscaleFloat": 1.100000023841858}})  # a custom scale of 110%
    assert display_run(b)[0] == [line.format("1.1")]


def test_the_settings_copy_is_read_from_the_data_folder_the_app_holds(tmp_path):
    extra = ", data_folder: Emulators/ARMSX2"
    folder = f"{STORAGE}/Emulators/ARMSX2"
    held = copy_bench(tmp_path / "held", extra=extra, copy={"global": {"aspectRatio": 3}}, grants=["primary%3AEmulators%2FARMSX2"])
    held.dev.remote_files[f"{folder}/PCSX2-Android.ini"] = b"[Folders]\n"
    copied(held, {"global": {"aspectRatio": 2}}, folder)
    plan = held.step.plan(held.run, held.earlier)
    assert display_run(held) == ([], [])
    (work,) = plan.data.apps
    assert work.located["armsx2-settings.json"] == f"{folder}/armsx2-settings.json"
    assert work.found == held.run.state.places_found("armsx2") == {"data": folder}  # a file is no folder to record
    assert work.picked == []
    not_held = copy_bench(tmp_path / "not held", extra=extra, copy={"global": {"aspectRatio": 3}})
    copied(not_held, {"global": {"aspectRatio": 2}}, folder)
    assert display_run(not_held)[0] == [ASPECT + "4:3 (it has 16:9)"]


def test_apply_goes_by_what_the_settings_copy_shows_then_and_keeps_to_the_plan(tmp_path):
    def outcomes(b, then):
        plan = b.step.plan(b.run, b.earlier)
        copied(b, then)
        return [outcome for outcome in b.step.apply(b.run, plan, b.earlier) if "display.aspect" in outcome.message]

    done, undone = {"global": {"aspectRatio": 2}}, {"global": {"aspectRatio": 3}}
    assert outcomes(copy_bench(tmp_path / "done since", copy=undone), done) == []
    assert outcomes(copy_bench(tmp_path / "undone since", copy=done), undone) == [
        Outcome(False, f"armsx2: {ASPECT}4:3: not in the plan; run plan again")
    ]
