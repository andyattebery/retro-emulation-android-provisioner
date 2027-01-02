"""A setting that reaches a core's own option (docs/topics/settings.md#a-setting-that-reaches-a-cores-option), through the settings step:
a made-up handheld with RetroArch set up, the shipped cores' facts and mappings, and a screen of the test's choosing."""

import re

import pytest

from reap.config.builtin import load_builtin
from reap.errors import DeviceError
from reap.settings.mapped import reached
from reap.settings.step import SettingsStep
from tests.test_settings_options import (
    APPS, CFG, CFG_PATH, CONFIG, NONE, READ, RETROARCH, WRITE, bench, install, lines, nova_device, opt, planned,
)

N64, JAGUAR, SATURN, SNES = "nintendo_64", "atari_jaguar", "sega_saturn", "nintendo_snes"
SIZE, INTERNAL, MODE = "mupen64plus-43screensize", "virtualjaguar_internal_resolution", "yabasanshiro_resolution_mode"
N64_OPT, JAGUAR_OPT, SATURN_OPT = (f"{CONFIG}/{name}/{name}.opt" for name in ("Mupen64Plus-Next", "Virtual Jaguar", "YabaSanshiro"))
N64_SHOWN, JAGUAR_SHOWN, SATURN_SHOWN = (f"{name}/{name}.opt" for name in ("Mupen64Plus-Next", "Virtual Jaguar", "YabaSanshiro"))
FULL_HD, NOVA_SCREEN = (1920, 1080), (1280, 960)
RP5 = {"resolution_scale": "auto", "resolution_target": 0.95, "resolution_scale_max": 2}  # as on an 865
GEN_2 = {"resolution_scale": "auto", "resolution_target": 1.5, "resolution_scale_max": 4}  # and on an 8 Gen 2


def config(display=None, own=None, cores="", systems=(N64, JAGUAR, SATURN)):
    """The systems enabled, `display` settings for every app, `own` what a system's entry holds beside, by system, and `cores`."""
    entries = ", ".join(f"{system}: {{enabled: true{', ' + own[system] if own and system in own else ''}}}" for system in systems)
    folders = "folders: {roms: ROMs, saves: none, states: none}"
    shown = "".join(f", {name}: {value}" for name, value in (display or {}).items())
    return f"system_set: none\nsettings: {{{folders}, display: {{aspect: original{shown}}}}}\nsystems: {{{entries}}}\ncores: {{{cores}}}\n"


def scale(value):
    return f"settings: {{display: {{resolution_scale: {value}}}}}"


def handheld(tmp_path, text, files=None, cfg=b"", dev=None, held=FULL_HD, built_in=("settings",)):
    """`built_in`: the levels whose resolution settings count as built in, as a chipset's profile gives them."""
    if dev is None:
        dev = nova_device()
        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
        dev.remote_files[CFG_PATH] = CFG + b'auto_overrides_enable = "true"\n' + cfg
        dev.remote_dirs.add(CONFIG)
    dev.remote_files.update(files or {})
    b = bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=text, step=SettingsStep(apps=APPS), held=held)
    theirs = {path for path in b.run.resolved.yours if path[-1].startswith("resolution_") and ".".join(path[:-2]) in built_in}
    object.__setattr__(b.run.resolved, "yours", b.run.resolved.yours - theirs)
    return b


def again(b, text, files=None, **how):
    return handheld(b.ws.root, text, files, dev=b.dev, **how)


def plan_of(b):
    return b.step.plan(b.run, b.earlier)


def apply(b):
    plan = plan_of(b)
    b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    return plan


def said(plan):
    """The notes on an option or the resolution."""
    return [note for note in plan.notes if ".opt" in note or "resolution" in note or "option" in note]


def quiet(plan):
    return (lines(plan), said(plan)) == ([], []) and not plan.failed


# What `auto` comes to

def test_auto_on_an_865_doubles_the_jaguar_and_leaves_the_n64_and_the_saturn(tmp_path):
    b = handheld(tmp_path, config(RP5))
    plan = apply(b)
    assert lines(plan) == [f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x' (5 reaches 0.95 of 1080 lines; ceiling 2)"]
    assert said(plan) == [] and [path for path in b.dev.remote_files if path.endswith(".opt")] == [JAGUAR_OPT]
    assert b.dev.remote_files[JAGUAR_OPT] == opt(**{INTERNAL: "2x"})
    assert quiet(plan_of(again(b, config(RP5))))


def test_auto_on_an_8_gen_2_goes_up_to_each_cores_most_and_the_ceiling(tmp_path):
    plan = plan_of(handheld(tmp_path, config(GEN_2), held=NOVA_SCREEN))
    assert lines(plan) == [
        f"set retroarch {N64_SHOWN} (new) {SIZE} (absent) -> '1280x960' (6 reaches 1.5 of 960 lines; ceiling 4)",
        f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x' (6 reaches 1.5 of 960 lines; it goes up to 2)",
    ]


@pytest.mark.parametrize("profile, held, sizes", [
    ("snapdragon-865", FULL_HD, {INTERNAL: "2x"}), ("snapdragon-8-gen-2", NOVA_SCREEN, {SIZE: "1280x960", INTERNAL: "2x"}),
    ("snapdragon-8-gen-2", FULL_HD, {SIZE: "1280x960", INTERNAL: "2x"}),
])
def test_the_built_in_profiles_give_the_sizes_defaults_md_tables(tmp_path, profile, held, sizes):
    display = next(each for each in load_builtin().profiles if each["name"] == profile)["settings"]["display"]
    b = handheld(tmp_path, config(display), held=held)
    apply(b)
    assert b"".join(data for path, data in sorted(b.dev.remote_files.items()) if path.endswith(".opt")) == b"".join(
        opt(**{name: value}) for name, value in sizes.items())


@pytest.mark.parametrize("display", [RP5, GEN_2, {}])
def test_with_no_screen_read_or_no_setting_nothing_reaches_a_core(tmp_path, display):
    b = handheld(tmp_path, config(display), held=None if display else FULL_HD)
    assert quiet(plan_of(b)) and not any(path.endswith(".opt") for path in b.dev.reads)


def test_a_ceiling_for_one_core_or_one_system_bounds_auto_there(tmp_path):
    one = "settings: {display: {resolution_scale_max: 1}}"
    assert quiet(plan_of(handheld(tmp_path, config(RP5, cores=f"virtualjaguar: {{{one}}}"))))
    plan = plan_of(handheld(tmp_path / "system", config(RP5, own={JAGUAR: one})))  # its own file goes back to 1x
    assert [line.split(" (for")[0].split(" (starts")[0] for line in lines(plan)] == [
        f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x' (5 reaches 0.95 of 1080 lines; ceiling 2)",
        f"set retroarch Virtual Jaguar/atarijaguar.opt (new) {INTERNAL} '2x' -> '1x'",
    ]


def test_a_worked_out_size_never_goes_over_one_chosen_on_the_device(tmp_path):
    config_, chosen = config(GEN_2, systems=(N64,)), opt(**{SIZE: "960x720"})
    b = handheld(tmp_path, config_, {N64_OPT: chosen}, held=NOVA_SCREEN)
    left = f"retroarch: {N64_SHOWN} {SIZE} is '960x720' on the device (reap works out '1280x960'); reap leaves it"
    assert lines(apply(b)) == [] and said(plan_of(again(b, config_, held=NOVA_SCREEN))) == [left]
    b = again(b, config_, {N64_OPT: opt(**{SIZE: "640x480"})}, held=NOVA_SCREEN)  # the default: nobody's choice
    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '640x480' -> '1280x960' (6 reaches 1.5 of 960 lines; ceiling 4)"]
    assert quiet(plan_of(again(b, config_, held=NOVA_SCREEN)))
    b = again(b, config_, {N64_OPT: chosen}, held=NOVA_SCREEN)  # and then changed there
    assert lines(plan_of(b)) == [] and "was changed on the device ('960x720'; reap works out '1280x960')" in said(plan_of(b))[0]


@pytest.mark.parametrize("files", [None, {N64_OPT: opt(**{SIZE: "640x480"})}])
def test_a_size_retroarch_saves_as_it_closes_isnt_written_over(tmp_path, files):
    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), files, held=NOVA_SCREEN)
    b.dev.on(f"am force-stop {RETROARCH}", lambda command: b.dev.remote_files.update({N64_OPT: opt(**{SIZE: "960x720"})}) or "")
    plan = plan_of(b)
    assert any(SIZE in line for line in lines(plan))
    failed = [each.message for each in b.step.apply(b.run, plan, b.earlier) if not each.ok]
    assert failed == [f"retroarch: Mupen64Plus-Next/Mupen64Plus-Next.opt: {SIZE} changed on the device since it was read; run plan again"]
    assert b.dev.remote_files[N64_OPT] == opt(**{SIZE: "960x720"})
    b.run.state.save()
    plan = plan_of(again(b, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN))
    assert not any(SIZE in line for line in lines(plan)) and any(f"{SIZE} is '960x720' on the device" in note for note in plan.notes)


def test_a_ceiling_corrected_later_changes_reaps_own_value(tmp_path):
    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
    apply(b)
    lower = config({**GEN_2, "resolution_scale_max": 2}, systems=(N64,))
    b = again(b, lower, held=NOVA_SCREEN)
    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '1280x960' -> '640x480' (6 reaches 1.5 of 960 lines; ceiling 2)"]
    b = again(b, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
    assert len(lines(apply(b))) == 1 and b.dev.remote_files[N64_OPT] == opt(**{SIZE: "1280x960"})  # back up again: still reap's


def test_naming_the_option_writes_it_over_a_size_reap_left(tmp_path):
    """Though the value named is the one reap wrote before: nobody had typed it."""
    b = handheld(tmp_path, config(RP5, systems=(JAGUAR,)))
    apply(b)
    b = again(b, config(RP5, systems=(JAGUAR,)), {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})
    assert "is back at its default ('1x'; reap works out '2x')" in said(plan_of(b))[0] and lines(plan_of(b)) == []
    named = config(RP5, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 2x}}}}")
    b = again(b, named)
    assert lines(apply(b)) == [f"set retroarch {JAGUAR_SHOWN} {INTERNAL} '1x' -> '2x'"]
    b = again(b, named, {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})  # yours now, so a change there is left
    assert lines(plan_of(b)) == [] and "your config gives '2x'" in said(plan_of(b))[0]


def test_a_value_reap_worked_out_and_you_then_name_goes_on_record_as_yours(tmp_path):
    b = handheld(tmp_path, config(RP5, systems=(JAGUAR,)))
    apply(b)
    named = config(RP5, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 2x}}}}")
    b = again(b, named)
    assert lines(apply(b)) == [f"record retroarch {JAGUAR_SHOWN}: 1 option is as wanted already; reap records it"]
    b = again(b, named, {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})
    assert lines(plan_of(b)) == [] and len(said(plan_of(b))) == 1


# A number you set

def test_a_number_for_every_app_reaches_the_cores_that_have_it(tmp_path):
    b = handheld(tmp_path, config({"resolution_scale": 3}, systems=(N64, JAGUAR, SATURN, SNES)), built_in=())
    plan = apply(b)
    assert lines(plan) == [f"set retroarch {N64_SHOWN} (new) {SIZE} (absent) -> '960x720'"]
    assert said(plan) == [f"retroarch (cores.{core}) display.resolution_scale: it has no 3" for core in ("virtualjaguar", "yabasanshiro")]
    assert lines(plan_of(again(b, config({"resolution_scale": 3}), built_in=()))) == []


def test_a_number_is_written_with_no_screen_and_with_no_one_size(tmp_path):
    b = handheld(tmp_path, config(cores=f"yabasanshiro: {{{scale(4)}}}"), held=None)
    assert lines(plan_of(b)) == [f"set retroarch {SATURN_SHOWN} (new) {MODE} (absent) -> '4x'"]


def test_a_number_goes_past_the_ceiling_and_over_the_devices_size_the_first_time(tmp_path):
    text = config(RP5, systems=(N64,), cores=f"mupen64plus_next: {{{scale(5)}}}")
    b = handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "960x720"})})
    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '960x720' -> '1600x1200'"]
    b = again(b, text, {N64_OPT: opt(**{SIZE: "960x720"})})
    assert lines(plan_of(b)) == [] and "was changed on the device ('960x720'; your config gives '1600x1200')" in said(plan_of(b))[0]


@pytest.mark.parametrize("own, cores, systems, notes", [
    (None, "", (SNES,), ["retroarch display.resolution_scale: no key for it"]),  # nothing here takes it
    (None, "", (SNES, N64), []),  # it reaches a core, and is set for neither the SNES nor its core
    (None, f"snes9x: {{{scale(2)}}}", (SNES, N64), ["retroarch (cores.snes9x) display.resolution_scale: no key for it"]),
    ({SNES: scale(2)}, "", (SNES, N64), [f"retroarch (systems.{SNES}) display.resolution_scale: no key for it"]),
])
def test_a_core_with_no_mapping_says_so_only_for_a_value_set_for_it(tmp_path, own, cores, systems, notes):
    assert said(plan_of(handheld(tmp_path, config({"resolution_scale": 2}, own, cores, systems), built_in=()))) == notes


# Which wins

OPTION = f"options: {{{SIZE}: 1440x1080}}"
CORES = "mupen64plus_next: {%s}"
WINS = [  # the system's entry, the core's, the scale for every app: what the core's file and the system's hold, None for no file, and the notes
    (OPTION, scale(2), 3, None, "1440x1080", [("systems.nintendo_64", "systems.nintendo_64.options")]),
    (scale(4), OPTION, 3, "1440x1080", "1280x960", [("cores.mupen64plus_next", "cores.mupen64plus_next.options")]),
    ("", OPTION, 3, "1440x1080", None, [("cores.mupen64plus_next", "cores.mupen64plus_next.options")]),
    ("", scale(4), 3, "1280x960", None, []),
    ("", "", 3, "960x720", None, []),
    (scale(4), "", 3, "960x720", "1280x960", []),
    (f"{OPTION}, {scale(4)}", "", 3, "960x720", "1440x1080", [("systems.nintendo_64", "systems.nintendo_64.options")]),
]


@pytest.mark.parametrize("own, core, every, cores_file, systems_file, notes", WINS)
def test_the_more_specific_level_wins_and_at_one_level_the_option(tmp_path, own, core, every, cores_file, systems_file, notes):
    text = config({"resolution_scale": every}, {N64: own} if own else None, CORES % core if core else "", (N64,))
    b = handheld(tmp_path, text, built_in=())
    plan = apply(b)
    held = {path: content.decode() for path, content in b.dev.remote_files.items() if path.endswith(".opt")}
    folders = f"{CONFIG}/Mupen64Plus-Next/n64.opt"
    assert held == {path: f'{SIZE} = "{value}"\n' for path, value in ((N64_OPT, cores_file), (folders, systems_file)) if value}
    assert said(plan) == [f"retroarch ({level}) display.resolution_scale: {option} sets {SIZE} instead" for level, option in notes]
    assert lines(plan_of(again(b, text, built_in=()))) == []


def test_an_option_of_yours_beats_a_built_in_setting_at_any_level_with_no_note(tmp_path):
    text = config(RP5, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 1x}}}}")
    plan = plan_of(handheld(tmp_path, text))
    assert [line.split()[0] for line in lines(plan)] == ["record"] and said(plan) == []
    text = config(own={JAGUAR: scale(2)}, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 1x}}}}")
    assert [line.split()[0] for line in lines(plan_of(handheld(tmp_path / "s", text, built_in=("systems.atari_jaguar.settings",))))] == ["record"]


def test_a_scale_the_core_hasnt_got_leaves_an_option_named_less_specifically(tmp_path):
    text = config(own={JAGUAR: scale(3)}, systems=(JAGUAR,), cores=f"virtualjaguar: {{options: {{{INTERNAL}: 2x}}}}")
    plan = plan_of(handheld(tmp_path, text))
    assert lines(plan) == [f"set retroarch {JAGUAR_SHOWN} (new) {INTERNAL} (absent) -> '2x'"]
    assert said(plan) == ["retroarch (systems.atari_jaguar) display.resolution_scale: it has no 3"]


# The frame at a mapped scale

def whole(plan):
    found = [re.match(r"  set +retroarch +(\S.*\.cfg) +video_scale_integer .* -> (.*)", line) for line in plan.lines]
    return [each.groups() for each in found if each]


def whole_notes(plan):
    return [note for note in plan.notes if "integer_scale" in note]


def test_whole_steps_go_on_working_as_the_resolution_changes(tmp_path):
    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
    plan = plan_of(b)
    assert whole(plan) == [("Mupen64Plus-Next/n64.cfg", "'true'   (1x is 100.0% of the screen)")] and whole_notes(plan) == []
    wide = f"mupen64plus_next: {{{scale(3)}}}"
    plan = plan_of(handheld(tmp_path / "3", config(RP5, systems=(N64,), cores=wide), cfg=b'video_scale_integer = "true"\n'))
    assert whole(plan) == [("Mupen64Plus-Next/n64.cfg", "'false'   (1x is 66.7% of the screen)")] and whole_notes(plan) == []


def test_a_size_chosen_on_the_device_counts_where_it_is_a_scale(tmp_path):
    text = config(systems=(N64,))
    plan = plan_of(handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "1280x960"})}, held=NOVA_SCREEN))
    assert whole(plan) == [("Mupen64Plus-Next/n64.cfg", "'true'   (1x is 100.0% of the screen)")]
    unknown = "retroarch (systems.nintendo_64) display.integer_scale: the size mupen64plus_next draws nintendo_64 at isn't known with "
    for index, (values, why) in enumerate([
        ({SIZE: "1440x1080"}, f"{SIZE} at '1440x1080'"),  # a choice that is no scale
        ({SIZE: "1280x960", "mupen64plus-aspect": "16:9"}, "mupen64plus-aspect at '16:9'"),  # another option the size goes by
    ]):
        plan = plan_of(handheld(tmp_path / str(index), text, {N64_OPT: opt(**values)}, held=NOVA_SCREEN))
        assert (whole(plan), whole_notes(plan)) == ([], [unknown + why])


def test_the_saturn_at_a_scale_still_has_a_size_for_each_game(tmp_path):
    share = "settings: {display: {integer_scale: true}}"
    text = config(own={SATURN: share}, systems=(SATURN,), cores=f"yabasanshiro: {{{scale(2)}}}")
    plan = plan_of(handheld(tmp_path, text, cfg=b'video_scale_integer = "true"\n'))
    assert whole(plan) == [("YabaSanshiro/saturn.cfg", "'false'   (its games each have their own size)")] and whole_notes(plan) == []


# Where no option is written

def test_with_one_file_for_every_core_only_a_value_that_would_be_written_is_said(tmp_path):
    one = b'global_core_options = "true"\n'
    assert said(plan_of(handheld(tmp_path, config(RP5, systems=(N64,)), cfg=one))) == []
    (note,) = said(plan_of(handheld(tmp_path / "jaguar", config(RP5), cfg=one)))
    assert note.startswith("retroarch: global_core_options is true, so the options for virtualjaguar aren't written")


def test_with_one_file_for_every_core_a_system_is_named_only_for_a_value_that_would_be_written(tmp_path):
    aspect = "mupen64plus_next: {options: {mupen64plus-aspect: '16:9'}}"
    text = config({"resolution_target": 0.95, "resolution_scale_max": 2}, {N64: scale("auto")}, aspect, (N64,))
    (note,) = said(plan_of(handheld(tmp_path, text, cfg=b'global_core_options = "true"\n')))
    assert "so the options for mupen64plus_next aren't written" in note


@pytest.mark.parametrize("most, named", [(2, "nintendo_64"), (3, "mupen64plus_next and nintendo_64")])
def test_a_system_with_a_ceiling_of_its_own_is_named_for_what_it_loses(tmp_path, most, named):
    own = {N64: "settings: {display: {resolution_scale_max: 4}}"}
    text = config({**GEN_2, "resolution_scale_max": most}, own, systems=(N64,))
    (note,) = said(plan_of(handheld(tmp_path, text, cfg=b'global_core_options = "true"\n', held=NOVA_SCREEN)))
    assert f"so the options for {named} aren't written" in note


def test_a_games_own_file_is_no_news_where_reap_wants_nothing_but_the_default(tmp_path):
    files = {f"{CONFIG}/Mupen64Plus-Next/Mario.opt": b"", f"{CONFIG}/Virtual Jaguar/Tempest.opt": b""}
    plan = plan_of(handheld(tmp_path, config(RP5), files))
    assert said(plan) == [f"retroarch: {CONFIG}/Virtual Jaguar/Tempest.opt is the options file for the games it covers; reap leaves it"]


def test_reaps_value_in_a_copy_of_the_cores_file_is_still_reaps(tmp_path):
    """The core's own scale, in the file a system's starts as, is no choice of yours once a rule wants another there."""
    aspect = "options: {mupen64plus-aspect: '16:9'}"
    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
    apply(b)
    off = {**GEN_2}
    del off["resolution_scale"]  # nothing wants a size while the system's file is made
    b = again(b, config(off, {N64: aspect}, systems=(N64,)), held=NOVA_SCREEN)
    apply(b)
    folders = f"{CONFIG}/Mupen64Plus-Next/n64.opt"
    assert b.dev.remote_files[folders] == opt(**{SIZE: "1280x960", "mupen64plus-aspect": "16:9"})
    b = again(b, config({**GEN_2, "resolution_scale_max": 3}, {N64: aspect}, systems=(N64,)), held=NOVA_SCREEN)
    plan = apply(b)
    assert sum(f"{SIZE} '1280x960' -> '960x720'" in line for line in lines(plan)) == 2 and said(plan) == []


# When the device, the config and the record disagree

def test_a_size_put_back_to_the_default_is_left_for_a_system_with_a_ceiling_of_its_own(tmp_path):
    text = config(RP5, {JAGUAR: "settings: {display: {resolution_scale_max: 2}}"}, systems=(JAGUAR,))
    b = handheld(tmp_path, text)
    apply(b)
    b = again(b, text, {JAGUAR_OPT: opt(**{INTERNAL: "1x"})})  # in RetroArch's menu
    assert lines(plan_of(b)) == [] and len(said(plan_of(b))) == 1


def test_reaps_value_for_the_core_is_no_choice_of_yours_once_only_a_system_wants_one(tmp_path):
    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)
    apply(b)
    own = {N64: "settings: {display: {resolution_scale: auto}}"}
    rest = {"resolution_target": 1.5, "resolution_scale_max": 3}
    plan = plan_of(again(b, config(rest, own, systems=(N64,)), held=NOVA_SCREEN))
    assert len(lines(plan)) == 1 and f"{SIZE} '1280x960' -> '960x720'" in lines(plan)[0] and said(plan) == []


def test_a_default_reap_works_out_ends_an_older_record_of_the_file(tmp_path):
    hle = "yabasanshiro_force_hle_bios"
    b = handheld(tmp_path, config(own={SATURN: scale(4)}, systems=(SATURN,)), {SATURN_OPT: opt(**{MODE: "4x"})}, built_in=())
    apply(b)
    text = config(own={SATURN: f"options: {{{hle}: disabled}}"}, cores=f"yabasanshiro: {{options: {{{MODE}: original}}}}", systems=(SATURN,))
    files = {f"{CONFIG}/YabaSanshiro/saturn.opt": opt(**{MODE: "original", hle: "disabled"}), SATURN_OPT: opt(**{MODE: "original"})}
    b = again(b, text, files, built_in=())
    apply(b)
    assert quiet(plan_of(again(b, text, built_in=())))


def test_auto_you_typed_yourself_is_still_worked_out(tmp_path):
    text = config({"resolution_scale": "auto"}, systems=(N64, SATURN))
    b = handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "960x720"})}, held=NOVA_SCREEN, built_in=())
    plan = plan_of(b)
    assert lines(plan) == [] and len(said(plan)) == 1 and "reap works out '1280x960'" in said(plan)[0]


def test_auto_you_typed_for_one_system_leaves_a_size_chosen_in_its_cores_file(tmp_path):
    text = config({"resolution_target": 1.5}, {N64: scale("auto")}, systems=(N64,))
    b = handheld(tmp_path, text, {N64_OPT: opt(**{SIZE: "960x720"})}, held=NOVA_SCREEN, built_in=())
    assert lines(plan_of(b)) == [] and len(said(plan_of(b))) == 1


def test_naming_a_size_reap_worked_out_writes_it_after_a_write_cut_off(tmp_path):
    b = handheld(tmp_path, config(GEN_2, systems=(N64,)), held=NOVA_SCREEN)

    def lost(command):
        raise DeviceError("no device")

    b.dev.on(f"rm -f {N64_OPT}", lost)  # the copy landed, and then adb lost the device
    apply(b)
    b.dev._handlers = [each for each in b.dev._handlers if not each[0].startswith("rm -f ")]
    assert b.dev.remote_files[N64_OPT] == opt(**{SIZE: "1280x960"})
    chosen = {N64_OPT: opt(**{SIZE: "960x720"})}
    assert lines(plan_of(again(b, config(GEN_2, systems=(N64,)), chosen, held=NOVA_SCREEN))) == []  # chosen after: left
    named = config(GEN_2, systems=(N64,), cores=f"mupen64plus_next: {{options: {{{SIZE}: 1280x960}}}}")
    b = again(b, named, held=NOVA_SCREEN)
    assert lines(apply(b)) == [f"set retroarch {N64_SHOWN} {SIZE} '960x720' -> '1280x960'"]
    assert quiet(plan_of(again(b, named, held=NOVA_SCREEN)))


def test_a_core_left_from_another_emulator_isnt_reached(tmp_path):
    values = {"systems": {N64: {"enabled": True, "emulator": "dolphin", "core": "mupen64plus_next"}}}
    assert reached(APPS, values, "dolphin", APPS.stored("dolphin").facts) == frozenset()
    values["systems"][N64]["emulator"] = "retroarch"
    assert reached(APPS, values, "retroarch", APPS.stored("retroarch").facts) == {"display.resolution_scale"}
