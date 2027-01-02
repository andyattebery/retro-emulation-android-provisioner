"""A core's own options in RetroArch's options files, through the settings step (docs/topics/writing.md#retroarchs-core-options-
files): a made-up Nova with RetroArch set up, the shipped scan and mapping, and the shipped cores' options."""

import json
from dataclasses import replace

import pytest

from reap.appdata import Apps
from reap.errors import DeviceError
from reap.settings.on_record import decide
from reap.settings.step import SettingsStep
from tests.test_settings_step import (
    CFG, CFG_PATH, INSTALLED, READ, RETROARCH, STORAGE, WRITE, bench, install, nova_device, original_of, planned,
)

APPS = Apps()  # one load of the shipped facts for the file
CONFIG = f"{STORAGE}/RetroArch/config"
GAMBATTE = f"{CONFIG}/Gambatte/Gambatte.opt"
GENESIS, GAME_GEAR = f"{CONFIG}/Genesis Plus GX/Genesis Plus GX.opt", f"{CONFIG}/Genesis Plus GX/gamegear.opt"
ONE_FILE = f"{STORAGE}/Android/data/{RETROARCH}/files/retroarch-core-options.cfg"
COLOR, PALETTE, FILTER, SPRITES = (
    "gambatte_gb_colorization", "gambatte_gb_internal_palette", "genesis_plus_gx_lcd_filter", "genesis_plus_gx_no_sprite_limit",
)
NONE = "system_set: none\nsettings: {folders: {roms: ROMs, saves: none, states: none}}\n"
GB = NONE + "systems: {nintendo_game_boy: {enabled: true}}\n"
SEGA = "sega_genesis: {enabled: true}"
LATER = "retroarch: its own files aren't there yet; its per-core and per-system files follow on a later run"


def gambatte(palette="GB - Pocket"):
    return GB + f"cores: {{gambatte: {{options: {{{COLOR}: internal, {PALETTE}: {palette}}}}}}}\n"


def genesis(own=f"{FILTER}: enabled", core=""):
    """The Game Gear and the Genesis on one core, with options for the Game Gear (`own`) and for the core."""
    cores = f"cores: {{genesis_plus_gx: {{options: {{{core}}}}}}}\n" if core else ""
    return NONE + f"systems: {{{SEGA}, sega_game_gear: {{enabled: true, options: {{{own}}}}}}}\n" + cores


def opt(**values):
    return "".join(f'{name} = "{value}"\n' for name, value in sorted(values.items())).encode()


def handheld(tmp_path, config, files=None, cfg=b"", dev=None):
    """RetroArch installed and set up, with `files` on the device and `cfg` added to its retroarch.cfg."""
    if dev is None:
        dev = nova_device()
        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
        dev.remote_files[CFG_PATH] = CFG + cfg
    dev.remote_files.update(files or {})
    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=config, step=SettingsStep(apps=APPS))


def again(b, config, files=None):
    """The same device and state, with another config or other files."""
    return handheld(b.ws.root, config, files, dev=b.dev)


def lines(plan):
    """The plan's lines for options files, their columns closed up."""
    return [" ".join(line.split()) for line in plan.lines if ".opt" in line]


def notes(plan):
    return [note for note in plan.notes if "option" in note or ".opt" in note]


def apply(b):
    plan = plan_of(b)
    outcomes = b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    return plan, [outcome for outcome in outcomes if ".opt" in outcome.message]


def plan_of(b):
    return b.step.plan(b.run, b.earlier)


def quiet(b):
    """A plan that has nothing to say of options."""
    plan = plan_of(b)
    return lines(plan) == [] and notes(plan) == [] and not plan.changes and not plan.failed


def test_a_cores_options_make_its_file_and_a_second_plan_is_quiet(tmp_path):
    b = handheld(tmp_path, gambatte())
    plan, outcomes = apply(b)
    assert [line for line in plan.lines if ".opt" in line] == [
        f"  {'set':<16} {'retroarch':<14} {'Gambatte/Gambatte.opt (new)':<24} {COLOR:<30} (absent) -> 'internal'",
        f"  {'set':<16} {'retroarch':<14} {'Gambatte/Gambatte.opt (new)':<24} {PALETTE:<30} (absent) -> 'GB - Pocket'",
    ]
    assert [(each.ok, each.message) for each in outcomes] == [(True, "retroarch: wrote 2 keys in Gambatte/Gambatte.opt")]
    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "internal", PALETTE: "GB - Pocket"})
    assert f"mkdir -p '{CONFIG}/Gambatte'" in b.dev.commands or f"mkdir -p {CONFIG}/Gambatte" in b.dev.commands
    b = again(b, gambatte())
    assert quiet(b)
    b.dev.remote_files[GAMBATTE] += opt(gambatte_audio_resampler="sinc")  # RetroArch wrote every option as the core closed
    assert quiet(again(b, gambatte()))


def test_a_file_that_is_there_has_only_the_named_options_changed(tmp_path):
    before = b'# mine\r\ngambatte_audio_resampler = "cc"\r\n' + COLOR.encode() + b' = "auto"\r\n'
    b = handheld(tmp_path, gambatte(), {GAMBATTE: before})
    plan, _outcomes = apply(b)
    assert lines(plan)[0].endswith(f"Gambatte/Gambatte.opt {COLOR} 'auto' -> 'internal'")  # nothing on record: yours goes in
    assert b.dev.remote_files[GAMBATTE] == before.replace(b'"auto"', b'"internal"') + f'{PALETTE} = "GB - Pocket"\r\n'.encode()
    assert original_of(b, RETROARCH, GAMBATTE).read_bytes() == before
    assert "writing settings closes retroarch" in "".join(plan.lines)


def test_an_option_with_a_hyphen_is_read_and_changed_in_place(tmp_path):
    path, name = f"{CONFIG}/Mupen64Plus-Next/Mupen64Plus-Next.opt", "mupen64plus-43screensize"
    config = NONE + f"systems: {{nintendo_64: {{enabled: true}}}}\ncores: {{mupen64plus_next: {{options: {{{name}: 960x720}}}}}}\n"
    b = handheld(tmp_path, config, {path: opt(**{name: "640x480"})})
    assert lines(apply(b)[0]) == [f"set retroarch Mupen64Plus-Next/Mupen64Plus-Next.opt {name} '640x480' -> '960x720'"]
    assert b.dev.remote_files[path] == opt(**{name: "960x720"}) and quiet(again(b, config))


def test_a_wanted_default_makes_no_file_and_is_put_on_record_once(tmp_path):
    config = GB + f"cores: {{gambatte: {{options: {{{COLOR}: disabled}}}}}}\n"
    b = handheld(tmp_path, config)
    plan, outcomes = apply(b)
    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt isn't needed: 1 option is as wanted without it; reap records it"]
    assert [each.message for each in outcomes] == ["retroarch: 1 option of Gambatte/Gambatte.opt on record"]
    assert GAMBATTE not in b.dev.remote_files and quiet(again(b, config))
    b = again(b, config, {GAMBATTE: opt(**{COLOR: "auto"})})  # then chosen in RetroArch's menu
    assert lines(plan_of(b)) == [] and "was changed on the device ('auto'" in notes(plan_of(b))[0]


def test_with_no_options_in_the_config_no_file_is_read_for_a_core_whose_size_goes_by_none(tmp_path):
    b = handheld(tmp_path, GB, {GAMBATTE: opt(**{COLOR: "auto"})})
    apply(b)
    assert not any(path.endswith(".opt") for path in b.dev.reads) and b.run.state.data["options"] == {}


# When the device and the config disagree

@pytest.mark.parametrize("held, wanted, typed, record, verdict", [
    # a value you typed for that file
    ("b", "b", True, None, "right"), (None, "d", True, None, "right"),
    ("a", "b", True, None, "write"), (None, "b", True, None, "write"),
    ("a", "b", True, "c", "write"), ("c", "b", True, "c", "write"),
    ("a", "b", True, "b", "leave"), ("d", "b", True, "b", "leave"), (None, "b", True, "b", "leave"),
    # a value nobody typed for it
    ("b", "b", False, None, "right"),
    (None, "b", False, None, "write"), ("d", "b", False, None, "write"),
    ("c", "b", False, "c", "write"),
    ("a", "b", False, None, "leave"), ("a", "b", False, "c", "leave"), ("a", "b", False, "b", "leave"), ("d", "b", False, "b", "leave"),
])
def test_the_two_tables(held, wanted, typed, record, verdict):
    assert decide(held, "d", wanted, typed, record) == verdict


def test_an_option_changed_on_the_device_is_left_until_the_config_changes(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    on_device = opt(**{COLOR: "internal", PALETTE: "GB - Light"})
    b = again(b, gambatte(), {GAMBATTE: on_device})
    note = (f"retroarch: Gambatte/Gambatte.opt {PALETTE} was changed on the device ('GB - Light'; your config gives 'GB - Pocket');"
            " reap leaves it")
    for _run in range(2):  # on every run, and nothing is written
        plan, outcomes = apply(b)
        assert (lines(plan), notes(plan), outcomes, plan.changes) == ([], [note], [], False)
    assert b.dev.remote_files[GAMBATTE] == on_device
    b = again(b, gambatte("GB - DMG"))  # the config changed: its value is written, over the device's
    plan, _outcomes = apply(b)
    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - DMG'"] and notes(plan) == []
    assert quiet(again(b, gambatte("GB - DMG")))


def test_an_option_back_at_its_default_is_left_with_the_two_reasons(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
    assert notes(plan_of(b)) == [
        f"retroarch: Gambatte/Gambatte.opt {PALETTE} is back at its default ('GB - DMG'; your config gives 'GB - Pocket'): set on the"
        " device, or the installed core doesn't take 'GB - Pocket'; reap leaves it"
    ]


def test_the_devices_value_written_in_the_config_ends_the_note_and_is_on_record(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - Light"})})
    plan, _outcomes = apply(b)
    assert lines(plan) == ["record retroarch Gambatte/Gambatte.opt: 1 option is as wanted already; reap records it"]
    assert plan.changes and notes(plan) == [] and quiet(again(b, gambatte("GB - Light")))  # a record alone is a change to apply
    b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
    assert lines(plan_of(b)) == []  # changed again after: left


def test_a_reinstalled_app_has_no_record(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    install(b.dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE), first_install="2026-12-26 09:00:00")
    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - Light"})})
    plan, _outcomes = apply(b)
    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - Pocket'"]
    record = json.loads((b.ws.device_dir("NOVA0001") / "state.json").read_text())["options"]["retroarch"]
    assert record["first_install_time"] == "2026-12-26 09:00:00" != INSTALLED
    assert record["files"][GAMBATTE]["values"] == {COLOR: "internal", PALETTE: "GB - Pocket"}


def test_a_file_you_removed_is_made_again(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    del b.dev.remote_files[GAMBATTE]
    assert len(lines(plan_of(again(b, gambatte())))) == 2


@pytest.mark.parametrize("gone", [GAME_GEAR, GENESIS])
def test_a_systems_value_is_written_again_once_the_file_that_held_it_is_removed(tmp_path, gone):
    """Its own file, there before reap, or its core's, where its value was right with no file of its own."""
    held = opt(**{FILTER: "disabled"})
    b = handheld(tmp_path, genesis(), {GENESIS: held, GAME_GEAR: held} if gone == GAME_GEAR else {GENESIS: opt(**{FILTER: "enabled"})})
    apply(b)
    del b.dev.remote_files[gone]
    b = again(b, genesis())
    plan, _outcomes = apply(b)
    (line,) = lines(plan)
    was = "'disabled'" if gone == GAME_GEAR else "(absent)"
    assert line.startswith(f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} {was} -> 'enabled'")
    assert notes(plan) == [] and quiet(again(b, genesis()))


def test_a_systems_file_saved_from_the_menu_and_removed_again_is_made(tmp_path):
    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{FILTER: "enabled"})})
    apply(b)  # right with no file of its own, and on record so
    b = again(b, genesis(), {GAME_GEAR: opt(**{FILTER: "enabled"})})
    assert [line.split()[0] for line in lines(apply(b)[0])] == ["record"]  # and with one
    del b.dev.remote_files[GAME_GEAR]
    b = again(b, genesis(), {GENESIS: opt(**{FILTER: "disabled"})})
    assert "gamegear.opt (new)" in lines(plan_of(b))[0] and notes(plan_of(b)) == []


def test_a_value_left_stays_left_after_a_run_that_couldnt_read_its_file(tmp_path):
    config = genesis(core=f"{SPRITES}: enabled")
    b = handheld(tmp_path, config)
    apply(b)
    changed = b.dev.remote_files.pop(GAME_GEAR).replace(f'{SPRITES} = "enabled"'.encode(), f'{SPRITES} = "disabled"'.encode())
    b.dev.remote_dirs.add(GAME_GEAR)  # there, but reading it fails
    b.dev.remote_files[CFG_PATH] = CFG  # something else for apply to write
    b = again(b, config)
    apply(b)
    b.dev.remote_dirs.discard(GAME_GEAR)
    b = again(b, config, {GAME_GEAR: changed})
    assert lines(plan_of(b)) == [] and len(notes(plan_of(b))) == 1


def refusing_to_write(b, config):
    """An apply whose copy onto Gambatte's file the device refuses."""
    def refuse(command):
        raise DeviceError("cp: denied")

    b = again(b, config)
    b.dev.on(f"cp {GAMBATTE}", refuse)
    apply(b)
    b.dev._handlers = [each for each in b.dev._handlers if not each[0].startswith("cp ")]
    return b


def test_a_first_write_that_never_landed_is_made_after_a_game(tmp_path):
    b = refusing_to_write(handheld(tmp_path, gambatte()), gambatte())
    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "disabled", PALETTE: "GB - DMG"})})  # RetroArch's own, every option at its default
    assert len(lines(plan_of(b))) == 2 and notes(plan_of(b)) == []


def test_an_option_put_back_is_new_whatever_became_of_a_write_of_it(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    b = refusing_to_write(b, gambatte("GB - Light"))
    b = again(b, GB + f"cores: {{gambatte: {{options: {{{COLOR}: auto}}}}}}\n")
    apply(b)  # the palette out of the config, and something else to write
    b = again(b, gambatte("GB - Light"), {GAMBATTE: opt(**{COLOR: "auto", PALETTE: "GB - DMG"})})
    assert f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - DMG' -> 'GB - Light'" in lines(plan_of(b))


def test_a_config_that_goes_back_after_a_write_cut_off(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    b = again(b, gambatte("GB - Light"))

    def lost(command):
        raise DeviceError("no device")

    b.dev.on(f"rm -f {GAMBATTE}", lost)
    apply(b)  # it landed, unconfirmed
    b.dev._handlers = [each for each in b.dev._handlers if not each[0].startswith("rm -f ")]
    landed = b.dev.remote_files[GAMBATTE]
    assert lines(plan_of(again(b, gambatte()))) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - Pocket'"]
    b = again(b, gambatte(), {GAMBATTE: landed.replace(b"GB - Light", b"GB - Pocket")})  # or it never did: right, and recorded so
    assert [line.split()[0] for line in lines(apply(b)[0])] == ["record"]
    b = again(b, gambatte(), {GAMBATTE: landed.replace(b"GB - Light", b"GB - DMG")})
    assert lines(plan_of(b)) == [] and "is back at its default" in notes(plan_of(b))[0]


OVERSCAN = "genesis_plus_gx_overscan"
AGAIN = "wasn't written: changed on the device since the plan; run plan again"


def test_an_option_changed_between_plan_and_apply_is_left_and_apply_says_so(tmp_path):
    config = genesis(own="", core="genesis_plus_gx_overscan: full")
    b = handheld(tmp_path, config, {GAME_GEAR: opt(genesis_plus_gx_overscan="disabled")})
    plan = plan_of(b)
    b.dev.remote_files[GAME_GEAR] = opt(genesis_plus_gx_overscan="top/bottom")
    outcomes = b.step.apply(b.run, plan, b.earlier)
    assert [each.message for each in outcomes if not each.ok] == [f"retroarch: Genesis Plus GX/gamegear.opt {OVERSCAN} {AGAIN}"]
    assert b.dev.remote_files[GAME_GEAR] == opt(genesis_plus_gx_overscan="top/bottom")
    b = handheld(tmp_path / "right", config, {GAME_GEAR: opt(genesis_plus_gx_overscan="disabled")})
    plan = plan_of(b)
    b.dev.remote_files[GAME_GEAR] = opt(genesis_plus_gx_overscan="full")  # set to what the config wants: nothing wrong
    assert all(each.ok for each in b.step.apply(b.run, plan, b.earlier) if "gamegear" in each.message)


def carry_out(b, plan):
    """A plan of before, carried out: what `apply` says of options files."""
    outcomes = b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    return [(each.ok, each.message) for each in outcomes if ".opt" in each.message]


def test_an_option_plan_didnt_list_isnt_written(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
    plan = plan_of(b)
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "auto", PALETTE: "GB - DMG"})  # right when `plan` looked, and not on record yet
    assert carry_out(b, plan) == [
        (False, f"retroarch: Gambatte/Gambatte.opt {COLOR}: not in the plan; run plan again"),
        (True, "retroarch: wrote 1 key in Gambatte/Gambatte.opt"),
    ]
    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "auto", PALETTE: "GB - Pocket"})
    plan = plan_of(again(b, gambatte()))
    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {COLOR} 'auto' -> 'internal'"] and notes(plan) == []


def test_a_built_in_value_plan_didnt_list_is_listed_by_the_next(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
    plan = built_in(b)
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "disabled", PALETTE: "GB - DMG"})  # its default, and nothing is on record of it
    assert [ok for ok, _message in carry_out(b, plan)] == [False, True]
    plan = built_in(again(b, gambatte()))
    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {COLOR} 'disabled' -> 'internal'"] and notes(plan) == []


def test_an_option_isnt_written_over_a_value_plan_didnt_show(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "disabled", PALETTE: "GB - DMG"})})
    plan = plan_of(b)
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "disabled", PALETTE: "GB - Light"})
    assert carry_out(b, plan) == [
        (False, f"retroarch: Gambatte/Gambatte.opt {PALETTE} {AGAIN}"), (True, "retroarch: wrote 1 key in Gambatte/Gambatte.opt"),
    ]
    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "internal", PALETTE: "GB - Light"})
    plan = plan_of(again(b, gambatte()))
    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - Pocket'"] and notes(plan) == []


def test_an_option_reap_now_leaves_is_named_beside_those_it_writes(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "disabled", PALETTE: "GB - DMG"})})
    plan = built_in(b)  # values nobody typed: one chosen on the device is left
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "disabled", PALETTE: "GB - Light"})
    assert carry_out(b, plan) == [
        (False, f"retroarch: Gambatte/Gambatte.opt {PALETTE} {AGAIN}"), (True, "retroarch: wrote 1 key in Gambatte/Gambatte.opt"),
    ]
    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "internal", PALETTE: "GB - Light"})


def test_an_option_set_as_wanted_since_the_plan_is_no_change(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "disabled", PALETTE: "GB - DMG"})})
    plan = plan_of(b)
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "disabled", PALETTE: "GB - Pocket"})
    assert carry_out(b, plan) == [(True, "retroarch: wrote 1 key in Gambatte/Gambatte.opt")] and quiet(again(b, gambatte()))


def test_a_file_retroarch_made_since_the_plan_has_its_options_written_where_they_are_as_plan_showed(tmp_path):
    b = handheld(tmp_path, gambatte())
    plan = plan_of(b)
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "auto", PALETTE: "GB - DMG"})  # one at its default, and one chosen
    assert [ok for ok, _message in carry_out(b, plan)] == [False, True]
    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "auto", PALETTE: "GB - Pocket"})


def test_a_systems_new_file_isnt_made_over_a_value_plan_didnt_show(tmp_path):
    config = genesis(own=f"{OVERSCAN}: full", core=f"{SPRITES}: enabled")
    b = handheld(tmp_path, config, {GENESIS: opt(**{OVERSCAN: "disabled"})})
    plan = plan_of(b)
    b.dev.remote_files[GENESIS] = opt(**{OVERSCAN: "top/bottom"})  # in a Game Gear game, which goes by the core's file
    assert carry_out(b, plan) == [
        (False, f"retroarch: Genesis Plus GX/gamegear.opt {OVERSCAN} {AGAIN}"),
        (True, "retroarch: wrote 1 key in Genesis Plus GX/Genesis Plus GX.opt"),
    ]
    assert GAME_GEAR not in b.dev.remote_files  # with nothing of its own to hold
    assert f"gamegear.opt (new) {OVERSCAN} 'top/bottom' -> 'full'" in lines(plan_of(again(b, config)))[0]


def test_what_is_held_back_in_the_cores_file_is_held_back_in_a_systems_new_one(tmp_path):
    config = genesis(core=f"{OVERSCAN}: full")
    b = handheld(tmp_path, config, {GENESIS: opt(**{OVERSCAN: "disabled"})})
    plan = plan_of(b)
    b.dev.remote_files[GENESIS] = opt(**{OVERSCAN: "top/bottom"})
    assert carry_out(b, plan) == [
        (False, f"retroarch: Genesis Plus GX/Genesis Plus GX.opt {OVERSCAN} {AGAIN}"),
        (False, f"retroarch: Genesis Plus GX/gamegear.opt {OVERSCAN} {AGAIN}"),
        (True, "retroarch: wrote 1 key in Genesis Plus GX/gamegear.opt"),
    ]
    assert b.dev.remote_files[GENESIS] == opt(**{OVERSCAN: "top/bottom"})
    assert b.dev.remote_files[GAME_GEAR] == opt(**{OVERSCAN: "top/bottom"}) + opt(**{FILTER: "enabled"})
    assert [line.split(".opt ")[1] for line in lines(plan_of(again(b, config)))] == [f"{OVERSCAN} 'top/bottom' -> 'full'"] * 2


def closing_saves(b, path, **values):
    """RetroArch saves these options as `apply` closes it."""
    b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.update({path: opt(**values)}) or "")


def test_an_option_retroarch_saves_as_it_closes_isnt_written_over(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: "GB - DMG"})})
    closing_saves(b, GAMBATTE, **{COLOR: "internal", PALETTE: "GB - Light"})
    _plan, outcomes = apply(b)
    assert [(each.ok, each.message) for each in outcomes] == [
        (False, f"retroarch: Gambatte/Gambatte.opt: {PALETTE} changed on the device since it was read; run plan again"),
    ]
    assert b.dev.remote_files[GAMBATTE] == opt(**{COLOR: "internal", PALETTE: "GB - Light"})
    assert not original_of(b, RETROARCH, GAMBATTE).exists() and b.run.state.data["options"] == {}
    assert lines(plan_of(again(b, gambatte()))) == [f"set retroarch Gambatte/Gambatte.opt {PALETTE} 'GB - Light' -> 'GB - Pocket'"]


def test_a_line_retroarch_drops_as_it_closes_is_a_change_unless_it_stood_at_the_default(tmp_path):
    for name, held, ok in (("default", "GB - DMG", True), ("chosen", "GB - Light", False)):
        b = handheld(tmp_path / name, gambatte(), {GAMBATTE: opt(**{COLOR: "internal", PALETTE: held})})
        closing_saves(b, GAMBATTE, **{COLOR: "internal"})
        assert [each.ok for each in apply(b)[1]] == [ok]


def test_a_systems_new_file_isnt_made_over_what_retroarch_saves_in_its_cores_as_it_closes(tmp_path):
    b = handheld(tmp_path, genesis(own=f"{OVERSCAN}: full"), {GENESIS: opt(**{OVERSCAN: "disabled"})})
    closing_saves(b, GENESIS, **{OVERSCAN: "top/bottom"})
    assert [each.ok for each in apply(b)[1]] == [False] and GAME_GEAR not in b.dev.remote_files


def test_a_systems_new_file_isnt_started_from_a_cores_file_that_is_gone(tmp_path):
    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{SPRITES: "enabled"})})
    b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.pop(GENESIS, None) and "")
    _plan, outcomes = apply(b)
    assert [(each.ok, each.message) for each in outcomes] == [
        (False, f"retroarch: Genesis Plus GX/gamegear.opt: {GENESIS} is gone since it was read; run plan again"),
    ]
    assert GAME_GEAR not in b.dev.remote_files


@pytest.mark.parametrize("closing", [False, True])
def test_a_value_chosen_for_a_system_isnt_taken_for_the_one_its_cores_file_is_to_have(tmp_path, closing):
    config = genesis(own=f"{OVERSCAN}: full", core=f"{OVERSCAN}: left/right")
    b = handheld(tmp_path, config)
    plan = plan_of(b)
    assert "'left/right' -> 'full'" in lines(plan)[1]
    if closing:
        closing_saves(b, GAME_GEAR, **{OVERSCAN: "left/right"})
    else:
        b.dev.remote_files[GAME_GEAR] = opt(**{OVERSCAN: "left/right"})
    assert sorted(ok for ok, _message in carry_out(b, plan)) == [False, True]  # the core's is written
    assert b.dev.remote_files[GAME_GEAR] == opt(**{OVERSCAN: "left/right"})


def test_a_systems_file_is_made_where_the_write_of_its_cores_was_refused(tmp_path):
    """Its own value was to go over the core's new one; the core's file still has the one from before, and nobody changed that."""
    config = genesis(own=f"{OVERSCAN}: full", core=f"{OVERSCAN}: left/right")
    b = handheld(tmp_path, config, {GENESIS: opt(**{OVERSCAN: "top/bottom"})})

    def refuse(command):
        raise DeviceError("cp: denied")

    b.dev.on(f"cp '{GENESIS}", refuse)
    assert [each.ok for each in apply(b)[1]] == [False, True] and b.dev.remote_files[GAME_GEAR] == opt(**{OVERSCAN: "full"})


def test_a_file_reap_no_longer_writes_to_is_refused_as_one(tmp_path):
    b = handheld(tmp_path, gambatte())
    plan = plan_of(b)
    b.dev.remote_files[CFG_PATH] += b'global_core_options = "true"\n'  # every core's options in one file from now on
    assert carry_out(b, plan) == [
        (False, "retroarch: Gambatte/Gambatte.opt wasn't written: what is on the device changed since the plan; run plan again"),
    ]
    assert GAMBATTE not in b.dev.remote_files


def test_a_listed_option_set_as_wanted_since_isnt_said_to_have_failed_for_another_that_is_left(tmp_path):
    b = handheld(tmp_path, gambatte())
    apply(b)
    b = again(b, gambatte("GB - Light"))
    plan = plan_of(b)
    b.dev.remote_files[GAMBATTE] = opt(**{COLOR: "auto", PALETTE: "GB - Light"})  # the other one changed by you, and left
    assert all(ok for ok, _message in carry_out(b, plan))


def test_a_write_cut_off_before_it_was_read_back_isnt_repeated_over_a_change(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "auto", PALETTE: "GB - DMG"})})

    def lost(command):
        raise DeviceError("no device")

    b.dev.on(f"rm -f {GAMBATTE}", lost)  # the copy landed, and then adb lost the device
    _plan, (outcome,) = apply(b)
    assert not outcome.ok and b"GB - Pocket" in b.dev.remote_files[GAMBATTE]
    b.dev._handlers = [each for each in b.dev._handlers if not each[0].startswith("rm -f ")]
    landed = b.dev.remote_files[GAMBATTE]
    assert [line.split()[0] for line in lines(plan_of(again(b, gambatte())))] == ["record"]
    b = again(b, gambatte(), {GAMBATTE: landed.replace(b"GB - Pocket", b"GB - Light")})
    assert not any(PALETTE in line for line in lines(plan_of(b))) and "was changed on the device ('GB - Light'" in notes(plan_of(b))[0]
    b = again(b, gambatte(), {GAMBATTE: opt(**{COLOR: "auto", PALETTE: "GB - DMG"})})  # or it never landed: written
    assert len(lines(plan_of(b))) == 2


def built_in(b):
    b.run.resolved = replace(b.run.resolved, yours=frozenset())
    return plan_of(b)


def test_a_built_in_value_goes_over_the_default_and_never_over_a_choice(tmp_path):
    b = handheld(tmp_path, gambatte(), {GAMBATTE: opt(**{COLOR: "disabled", PALETTE: "GB - Light"})})
    plan = built_in(b)
    assert lines(plan) == [f"set retroarch Gambatte/Gambatte.opt {COLOR} 'disabled' -> 'internal'"]
    assert notes(plan) == [f"retroarch: Gambatte/Gambatte.opt {PALETTE} is 'GB - Light' on the device (the built-in value is"
                           " 'GB - Pocket'); reap leaves it"]


def test_a_built_in_value_that_goes_and_comes_back_as_another_is_still_reaps(tmp_path):
    def run_with(b, value):
        b = again(b, genesis(core=f"genesis_plus_gx_overscan: {value}, {SPRITES}: enabled" if value else f"{SPRITES}: enabled", own=""))
        b.run.resolved = replace(b.run.resolved, yours=frozenset())
        plan = plan_of(b)
        b.step.apply(b.run, plan, b.earlier)
        b.run.state.save()
        return b, plan

    b, _plan = run_with(handheld(tmp_path, NONE), "full")
    b.dev.remote_files[CFG_PATH] = CFG  # something else to write, so that the next apply looks at RetroArch at all
    b, _plan = run_with(b, None)
    b, plan = run_with(b, "top/bottom")
    assert lines(plan) == ["set retroarch Genesis Plus GX/Genesis Plus GX.opt genesis_plus_gx_overscan 'full' -> 'top/bottom'"]
    assert notes(plan) == []


# A system's file

def test_a_new_systems_file_starts_as_its_cores_on_the_device(tmp_path):
    core = opt(**{FILTER: "disabled", SPRITES: "enabled", "someone_elses": "1"})
    b = handheld(tmp_path, genesis(), {GENESIS: core})
    plan, _outcomes = apply(b)
    assert lines(plan) == [
        f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} 'disabled' -> 'enabled' (starts as Genesis Plus GX.opt; for the"
        " games directly in ROMs/gamegear)"
    ]
    assert b.dev.remote_files[GAME_GEAR] == core.replace(b'filter = "disabled"', b'filter = "enabled"')
    assert b.dev.remote_files[GENESIS] == core and quiet(again(b, genesis()))
    b.dev.remote_files[GENESIS] = opt(**{FILTER: "disabled", SPRITES: "disabled"})  # it is on its own from here
    assert quiet(again(b, genesis()))


def test_a_new_systems_file_holds_its_cores_options_too(tmp_path):  # with no file for the core yet: made in the same run
    config = genesis(core=f"{SPRITES}: enabled")
    b = handheld(tmp_path, config)
    plan, _outcomes = apply(b)
    assert [line.split(".opt ")[1].split(" (starts")[0] for line in lines(plan)] == [
        f"(new) {SPRITES} (absent) -> 'enabled'", f"(new) {FILTER} (absent) -> 'enabled'", f"(new) {SPRITES} (absent) -> 'enabled'",
    ]
    assert b.dev.remote_files[GENESIS] == opt(**{SPRITES: "enabled"})
    assert b.dev.remote_files[GAME_GEAR] == f'{SPRITES} = "enabled"\n{FILTER} = "enabled"\n'.encode()
    assert quiet(again(b, config))
    b = again(b, genesis(core=f"{SPRITES}: disabled"))  # the core's option in the config still reaches both
    assert [line.split()[2:] for line in lines(plan_of(b))] == [
        f"Genesis Plus GX/Genesis Plus GX.opt {SPRITES} 'enabled' -> 'disabled'".split(),
        f"Genesis Plus GX/gamegear.opt {SPRITES} 'enabled' -> 'disabled'".split(),
    ]


def test_what_was_left_in_the_cores_file_is_left_in_a_new_systems_file(tmp_path):
    core = genesis(own="", core=f"{SPRITES}: enabled")
    b = handheld(tmp_path, core)
    apply(b)
    config = genesis(core=f"{SPRITES}: enabled")
    b = again(b, core, {GENESIS: opt(**{SPRITES: "disabled"})})
    assert GAME_GEAR not in b.dev.remote_files and lines(plan_of(b)) == []  # the Game Gear wants what the core wants
    b = again(b, config)
    plan, _outcomes = apply(b)
    assert [line.split(" (starts")[0] for line in lines(plan)] == [
        f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} (absent) -> 'enabled'"
    ]
    assert b.dev.remote_files[GAME_GEAR] == opt(**{SPRITES: "disabled"}) + opt(**{FILTER: "enabled"})
    b = again(b, config)
    assert lines(plan_of(b)) == []  # and stays left, in both
    assert len([note for note in notes(plan_of(b)) if "back at its default" in note]) == 2


@pytest.mark.parametrize("more", ["", f", {SPRITES}: enabled"])
@pytest.mark.parametrize("before", [None, "enabled"])
def test_a_systems_own_value_holds_while_its_cores_changes_in_the_same_run(tmp_path, before, more):
    """The Game Gear's is the core's default, or what its file has now; the core's own is another from this run on."""
    own, core = ("disabled", "enabled") if before is None else ("enabled", "disabled")
    config = genesis(own=f"{FILTER}: {own}{more}", core=f"{FILTER}: {core}")
    b = handheld(tmp_path, config, {GENESIS: opt(**{FILTER: before})} if before else None)
    plan, _outcomes = apply(b)
    assert f"Genesis Plus GX/gamegear.opt (new) {FILTER} '{core}' -> '{own}'" in lines(plan)[1]
    assert opt(**{FILTER: own}).strip() in b.dev.remote_files[GAME_GEAR] and opt(**{FILTER: core}) == b.dev.remote_files[GENESIS]
    assert quiet(again(b, config))


def test_a_systems_value_on_record_is_left_once_its_cores_file_is_changed_on_the_device(tmp_path):
    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{FILTER: "enabled"})})
    assert lines(apply(b)[0]) == [
        "record retroarch Genesis Plus GX/gamegear.opt isn't needed: 1 option is as wanted without it; reap records it"
    ]
    b = again(b, genesis(), {GENESIS: opt(**{FILTER: "disabled"})})  # in the menu, in a game on this core
    plan, _outcomes = apply(b)
    assert lines(plan) == [] and len(notes(plan)) == 1 and GAME_GEAR not in b.dev.remote_files
    assert notes(plan)[0].startswith(f"retroarch: Genesis Plus GX/Genesis Plus GX.opt {FILTER} is back at its default ('disabled';"
                                     " systems.sega_game_gear.options gives 'enabled')")
    b = again(b, genesis(core=f"{FILTER}: disabled"))  # and once your config is what changes the core's, the system's own is written
    assert any("gamegear.opt (new)" in line for line in lines(plan_of(b)))


def test_a_systems_value_with_no_file_stays_on_record_through_an_apply_with_other_work(tmp_path):
    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{FILTER: "enabled"})})
    apply(b)
    b.dev.remote_files[CFG_PATH] = CFG  # something else to write
    b = again(b, genesis())
    apply(b)
    b = again(b, genesis(), {GENESIS: opt(**{FILTER: "disabled"})})
    assert lines(plan_of(b)) == [] and len(notes(plan_of(b))) == 1


def test_an_option_taken_out_of_the_config_is_new_when_it_is_put_back(tmp_path):  # the device never touched
    b = handheld(tmp_path, genesis(core=f"{FILTER}: enabled"))
    apply(b)  # the Game Gear's is right with no file, and on record
    b = again(b, genesis(own="", core=f"{FILTER}: disabled"))
    apply(b)
    b = again(b, genesis())
    plan, _outcomes = apply(b)
    assert lines(plan)[0].startswith(f"set retroarch Genesis Plus GX/gamegear.opt (new) {FILTER} 'disabled' -> 'enabled'") and notes(plan) == []
    assert quiet(again(b, genesis()))


def test_a_cores_option_counts_as_typed_in_a_systems_file_reap_made(tmp_path):
    b = handheld(tmp_path, genesis())
    apply(b)
    b = again(b, genesis(core=f"{SPRITES}: enabled, genesis_plus_gx_overscan: full"),
              {GAME_GEAR: opt(**{FILTER: "enabled", "genesis_plus_gx_overscan": "top/bottom"})})
    assert "set retroarch Genesis Plus GX/gamegear.opt genesis_plus_gx_overscan 'top/bottom' -> 'full'" in lines(plan_of(b))


def test_a_system_that_wants_what_its_core_gives_gets_no_file(tmp_path):
    config = genesis(core=f"{FILTER}: enabled")
    b = handheld(tmp_path, config)
    plan, _outcomes = apply(b)
    assert [line for line in lines(plan) if line.startswith("set")] == [
        f"set retroarch Genesis Plus GX/Genesis Plus GX.opt (new) {FILTER} (absent) -> 'enabled'"
    ]
    assert GAME_GEAR not in b.dev.remote_files and quiet(again(b, config))


def test_a_systems_file_from_before_reap_keeps_what_was_chosen_there(tmp_path):
    config = genesis(own="", core=f"{SPRITES}: enabled, {FILTER}: enabled, genesis_plus_gx_overscan: full")
    b = handheld(tmp_path, config, {GAME_GEAR: opt(**{SPRITES: "disabled", "genesis_plus_gx_overscan": "top/bottom"})})
    plan, _outcomes = apply(b)
    theirs = [line for line in lines(plan) if "gamegear" in line]
    assert theirs == [f"set retroarch Genesis Plus GX/gamegear.opt {SPRITES} 'disabled' -> 'enabled'",
                      f"set retroarch Genesis Plus GX/gamegear.opt {FILTER} (absent) -> 'enabled'"]
    left = ("retroarch: Genesis Plus GX/gamegear.opt genesis_plus_gx_overscan is 'top/bottom' on the device"
            " (cores.genesis_plus_gx.options gives 'full'); reap leaves it")
    assert notes(plan) == [left] and notes(plan_of(again(b, config))) == [left]
    named = genesis(own="genesis_plus_gx_overscan: full", core=f"{SPRITES}: enabled, {FILTER}: enabled")
    b = again(b, named)  # named for the system: yours goes in
    assert lines(plan_of(b)) == ["set retroarch Genesis Plus GX/gamegear.opt genesis_plus_gx_overscan 'top/bottom' -> 'full'"]


def test_a_built_in_value_for_a_system_makes_no_file_over_a_choice_in_its_cores(tmp_path):
    overscan = genesis(own="genesis_plus_gx_overscan: full")
    plan = built_in(handheld(tmp_path, overscan, {GENESIS: opt(genesis_plus_gx_overscan="top/bottom")}))
    assert lines(plan) == [] and len(notes(plan)) == 1 and "is 'top/bottom' on the device (the built-in value is 'full')" in notes(plan)[0]


def test_a_built_in_value_left_in_the_cores_file_is_left_in_a_new_systems(tmp_path, monkeypatch):
    core = f"{SPRITES}: enabled"
    ours = ("cores", "genesis_plus_gx", "options", SPRITES)

    def with_built_in(b):  # the core's option built in, the Game Gear's yours
        b.run.resolved = replace(b.run.resolved, yours=b.run.resolved.yours - {ours})
        return b

    b = with_built_in(handheld(tmp_path, genesis(own="", core=core)))
    apply(b)
    b = with_built_in(again(b, genesis(core=core), {GENESIS: opt(**{SPRITES: "disabled"})}))
    apply(b)
    assert opt(**{SPRITES: "disabled"}) in b.dev.remote_files[GAME_GEAR]
    assert lines(plan_of(with_built_in(again(b, genesis(core=core))))) == []


def test_a_system_whose_folder_is_its_cores_name_has_one_file(tmp_path):  # PokeMini's folder is pokemini
    config = (NONE + "systems: {nintendo_pokemon_mini: {enabled: true, options: {pokemini_lcdfilter: scanline}}}\n"
              "cores: {pokemini: {options: {pokemini_lcdmode: 2shades}}}\n")
    b = handheld(tmp_path, config)
    apply(b)
    assert [path for path in b.dev.remote_files if path.endswith(".opt")] == [f"{CONFIG}/PokeMini/PokeMini.opt"]
    assert b.dev.remote_files[f"{CONFIG}/PokeMini/PokeMini.opt"].count(b"\n") == 2 and quiet(again(b, config))


# RetroArch's one file for every core, and its two switches

def test_a_new_cores_file_starts_from_the_one_file_for_every_core(tmp_path):
    one = opt(**{COLOR: "auto", "gambatte_audio_resampler": "cc", "snes9x_region": "pal"})
    b = handheld(tmp_path, gambatte(), {ONE_FILE: one})
    plan, _outcomes = apply(b)
    assert lines(plan) == [
        f"set retroarch Gambatte/Gambatte.opt (new) {COLOR} 'auto' -> 'internal' (starts from retroarch-core-options.cfg)",
        f"set retroarch Gambatte/Gambatte.opt (new) {PALETTE} (absent) -> 'GB - Pocket'",
    ]
    assert b.dev.remote_files[GAMBATTE] == opt(gambatte_audio_resampler="cc", **{COLOR: "internal"}) + opt(**{PALETTE: "GB - Pocket"})
    assert b.dev.remote_files[ONE_FILE] == one and quiet(again(b, gambatte()))


def test_with_one_file_for_every_core_nothing_is_written_and_one_note_says_so(tmp_path):
    b = handheld(tmp_path, genesis(core=f"{SPRITES}: enabled"), cfg=b'global_core_options = "true"\n')
    plan = plan_of(b)
    assert lines(plan) == [] and notes(plan) == [
        "retroarch: global_core_options is true, so the options for genesis_plus_gx and sega_game_gear aren't written: reap doesn't"
        " write the one file that then holds every core's"
    ]


def test_one_file_for_every_core_is_no_news_to_a_config_with_no_options(tmp_path):
    assert notes(plan_of(handheld(tmp_path, GB, cfg=b'global_core_options = "true"\n'))) == []


@pytest.mark.parametrize("key, held, raw, files", [
    ("global_core_options", "true", "false", [GENESIS, GAME_GEAR]), ("global_core_options", "false", "true", []),
    ("game_specific_options", "false", "true", [GENESIS, GAME_GEAR]), ("game_specific_options", "true", "false", [GENESIS]),
])
def test_a_switch_your_config_changes_counts_in_the_run_that_writes_it(tmp_path, key, held, raw, files):
    config = genesis(core=f"{SPRITES}: enabled") + f"apps: {{retroarch: {{raw: {{retroarch.cfg: {{{key}: {raw}}}}}}}}}\n"
    b = handheld(tmp_path, config, cfg=f'{key} = "{held}"\n'.encode())
    apply(b)
    assert sorted(path for path in b.dev.remote_files if path.endswith(".opt")) == sorted(files)
    assert lines(plan_of(again(b, config))) == []


def test_with_folder_files_off_only_the_cores_is_written(tmp_path):
    off = b'game_specific_options = "false"\n'
    b = handheld(tmp_path, genesis(core=f"{SPRITES}: enabled"), {GAME_GEAR: opt(**{FILTER: "disabled"})}, cfg=off)
    plan, _outcomes = apply(b)
    assert lines(plan) == [f"set retroarch Genesis Plus GX/Genesis Plus GX.opt (new) {SPRITES} (absent) -> 'enabled'"]
    assert notes(plan) == ["retroarch: game_specific_options is false, so sega_game_gear can't have options of its own: the core's apply"]
    assert b.dev.remote_files[GAME_GEAR] == opt(**{FILTER: "disabled"})
    b = handheld(tmp_path / "same", genesis(own=f"{SPRITES}: enabled", core=f"{SPRITES}: enabled"), cfg=off)
    assert notes(plan_of(b)) == []  # the Game Gear wants what the core's file gives it


# What else plan says

def test_an_open_option_is_written_as_typed_and_noted_by_the_plan_that_writes_it(tmp_path):
    config = NONE + "systems: {snk_neo_geo_cd: {enabled: true}}\ncores: {neocd: {options: {neocd_bios: My own BIOS}}}\n"
    b = handheld(tmp_path, config)
    plan, _outcomes = apply(b)
    assert lines(plan) == ["set retroarch NeoCD/NeoCD.opt (new) neocd_bios (absent) -> 'My own BIOS'"]
    assert notes(plan) == [
        "retroarch: NeoCD/NeoCD.opt neocd_bios: reap can't check this value; the core makes its list when it runs"
    ]
    assert b.dev.remote_files[f"{CONFIG}/NeoCD/NeoCD.opt"] == opt(neocd_bios="My own BIOS") and quiet(again(b, config))
    b = again(b, config, {f"{CONFIG}/NeoCD/NeoCD.opt": opt(neocd_region="USA")})  # its line gone, and the core gives no default
    assert "neocd_bios was changed on the device (no line for it; your config gives 'My own BIOS')" in notes(plan_of(b))[0]


def test_a_file_made_in_the_apps_own_storage_is_said_not_to_keep_what_its_menu_changes(tmp_path):
    b = handheld(tmp_path, gambatte(), cfg=f'rgui_config_directory = "{STORAGE}/Android/data/{RETROARCH}/files/config"\n'.encode())
    said = ("retroarch: Gambatte/Gambatte.opt will be in retroarch's own folder under Android/data, where it can't save over a file reap"
            " makes: an option you change in its menu won't last there")
    plan, _outcomes = apply(b)
    assert notes(plan) == [said] and quiet(again(b, gambatte()))


def test_another_options_file_in_the_cores_folder_is_noted_where_reap_wants_options(tmp_path):
    files = {f"{CONFIG}/Gambatte/Tetris.opt": b"", f"{CONFIG}/Gambatte/gbc.opt": b"", f"{CONFIG}/Gambatte/Tetris.cfg": b"",
             f"{CONFIG}/Snes9x/Chrono Trigger.opt": b""}
    snes = NONE + "systems: {nintendo_game_boy: {enabled: true}, nintendo_snes: {enabled: true}}\n"
    said = [f"retroarch: {CONFIG}/Gambatte/{name}.opt is the options file for the games it covers; reap leaves it" for name in ("Tetris", "gbc")]
    b = handheld(tmp_path, snes + gambatte().removeprefix(GB), files)
    assert notes(plan_of(b)) == said  # the Game Boy Color isn't enabled
    assert notes(plan_of(handheld(tmp_path / "none", snes, files))) == []
    many = {f"{CONFIG}/Gambatte/Game {n}.opt": b"" for n in range(4)}
    assert notes(plan_of(handheld(tmp_path / "many", gambatte(), many))) == [
        f"retroarch: 4 other options files in {CONFIG}/Gambatte are for the games they cover; reap leaves them"
    ]


def test_before_retroarch_has_made_its_files_options_wait_with_one_note(tmp_path):
    b = handheld(tmp_path, gambatte())
    del b.dev.remote_files[CFG_PATH]
    plan = plan_of(b)
    assert lines(plan) == [] and plan.notes.count(LATER) == 1
    plain = "systems: {sega_master_system: {enabled: true}}\nsettings: {display: {integer_scale: false}}\n"  # nothing else that waits
    b = handheld(tmp_path / "default", f"system_set: none\n{plain}cores: {{genesis_plus_gx: {{options: {{{FILTER}: disabled}}}}}}\n")
    del b.dev.remote_files[CFG_PATH]
    assert LATER not in plan_of(b).notes  # the core starts there anyway


@pytest.mark.parametrize("broken, left", [(GENESIS, []), (GAME_GEAR, [GENESIS]), (ONE_FILE, [])])
def test_a_file_that_cannot_be_read_is_its_own_problem_and_never_replaced(tmp_path, broken, left):
    b = handheld(tmp_path, genesis(core=f"{SPRITES}: enabled"))
    b.dev.remote_dirs.add(broken)  # there, but reading it fails
    plan, _outcomes = apply(b)
    (problem,) = plan.problems
    assert f"is at {broken}, but reap can't read it" in problem
    assert [path for path in b.dev.remote_files if path.endswith(".opt")] == left  # nor is a system's made from what isn't known


def test_apply_starts_a_systems_file_from_the_cores_as_closing_retroarch_left_it(tmp_path):
    b = handheld(tmp_path, genesis(), {GENESIS: opt(**{SPRITES: "disabled"})})
    plan = plan_of(b)

    def closed(_command):
        b.dev.remote_files[GENESIS] = opt(**{SPRITES: "enabled"})
        return ""

    b.dev.on(f"am force-stop {RETROARCH}", closed)
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[GAME_GEAR] == opt(**{SPRITES: "enabled"}) + opt(**{FILTER: "enabled"})


def test_a_file_retroarch_saved_as_it_closed_isnt_one_reap_made(tmp_path):
    b = handheld(tmp_path, genesis())
    plan = plan_of(b)

    def closed(_command):
        b.dev.remote_files[GAME_GEAR] = opt(**{FILTER: "disabled", SPRITES: "enabled"})
        return ""

    b.dev.on(f"am force-stop {RETROARCH}", closed)
    b.step.apply(b.run, plan, b.earlier)
    assert b.dev.remote_files[GAME_GEAR] == opt(**{FILTER: "enabled", SPRITES: "enabled"})
    b.run.state.save()
    b = again(b, genesis(core=f"{SPRITES}: disabled"))
    assert not any("gamegear" in line for line in lines(plan_of(b)))  # what was chosen there stays: nobody typed the core's for it


def test_a_write_the_device_refuses_is_listed_again(tmp_path):
    b = handheld(tmp_path, gambatte())

    def refuse(command):
        raise DeviceError("cp: denied")

    b.dev.on(f"cp {GAMBATTE}", refuse)
    _plan, (outcome,) = apply(b)
    assert not outcome.ok and len(lines(plan_of(again(b, gambatte())))) == 2
