"""Whole-number scaling where a core's own options decide the size it draws at (docs/topics/settings.md#values-reap-works-out), through
the settings step: a made-up handheld with a 1920x1080 screen, where seven steps of a Game Gear's picture reach 93.3% of it."""

import re

import pytest

from reap.errors import DeviceError
from reap.settings.step import SettingsStep
from tests.test_settings_options import (
    APPS, CFG, CFG_PATH, CONFIG, GAME_GEAR, GENESIS, NONE, ONE_FILE, READ, RETROARCH, WRITE, bench, install, lines, nova_device, opt, planned,
)

GG = f"{CONFIG}/Genesis Plus GX/gamegear.cfg"
OVERSCAN, TINT = "genesis_plus_gx_overscan", "genesis_plus_gx_lcd_filter"
ON = ("Genesis Plus GX/gamegear.cfg", "'true'   (7x is 93.3% of the screen)")
UNKNOWN = "the size genesis_plus_gx draws sega_game_gear at isn't known"
FULL = f"{UNKNOWN} with {OVERSCAN} at 'full'"
OVERRIDES = b'auto_overrides_enable = "true"\n'


def game_gear(own="", core="", settings=""):
    """A Game Gear alone, with options for it (`own`) and for its core, and settings of its own."""
    system = f"enabled: true, options: {{{own}}}, settings: {{display: {{{settings}}}}}"
    return NONE + f"systems: {{sega_game_gear: {{{system}}}}}\ncores: {{genesis_plus_gx: {{options: {{{core}}}}}}}\n"


def handheld(tmp_path, config, files=None, cfg=b"", dev=None, held=(1920, 1080)):
    if dev is None:
        dev = nova_device()
        install(dev, RETROARCH, 28, "1.22.2", granted=(READ, WRITE))
        dev.remote_files[CFG_PATH] = CFG + OVERRIDES + cfg
        dev.remote_dirs.add(CONFIG)
    dev.remote_files.update(files or {})
    return bench(tmp_path, dev, [planned(tmp_path, "retroarch", RETROARCH)], config=config, step=SettingsStep(apps=APPS), held=held)


def whole(plan):
    """The plan's lines for RetroArch's whole-number key: each file, and what follows the change."""
    found = [re.match(r"  set +retroarch +(\S.*\.cfg) +video_scale_integer .* -> (.*)", line) for line in plan.lines]
    return [each.groups() for each in found if each]


def plan_of(b):
    return b.step.plan(b.run, b.earlier)


def said(plan):
    return [note for note in plan.notes if "display.integer_scale" in note]


def note(text, system="sega_game_gear"):
    return [f"retroarch (systems.{system}) display.integer_scale: {text}"]


def test_whole_steps_are_on_where_every_option_is_as_the_size_was_read(tmp_path):
    for index, (config, files) in enumerate([
        (game_gear(), {}),
        (game_gear(), {GENESIS: opt(**{OVERSCAN: "disabled", TINT: "enabled"})}),  # an option that changes no size is no matter
        (game_gear(own=f"{TINT}: enabled", core=f"{OVERSCAN}: disabled"), {}),
        (game_gear(own=f"{OVERSCAN}: disabled"), {GENESIS: opt(**{OVERSCAN: "full"})}),  # the wanted value, over the device's
    ]):
        plan = plan_of(handheld(tmp_path / str(index), config, files))
        assert (whole(plan), said(plan)) == ([ON], []), index


@pytest.mark.parametrize("own, core", [(f"{OVERSCAN}: full", ""), ("", f"{OVERSCAN}: full"), (f"{OVERSCAN}: full", f"{OVERSCAN}: left/right")])
def test_an_option_in_the_config_leaves_the_system_with_no_size_and_a_second_plan_says_only_so(tmp_path, own, core):
    files = {GG: b'video_scale_integer = "true"\n'}  # from before the option was named
    b = handheld(tmp_path, game_gear(own, core), files)
    plan = plan_of(b)
    assert whole(plan) == [("Genesis Plus GX/gamegear.cfg", f"'false'   ({FULL})")] and said(plan) == note(FULL)
    b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    assert b.dev.remote_files[GG] == b'video_scale_integer = "false"\n'
    plan = plan_of(handheld(tmp_path, game_gear(own, core), dev=b.dev))
    assert (whole(plan), lines(plan), said(plan)) == ([], [], note(FULL)) and not plan.changes


@pytest.mark.parametrize("files, cfg, found", [
    ({GENESIS: opt(**{OVERSCAN: "full"})}, b"", FULL),
    ({GAME_GEAR: opt(**{OVERSCAN: "full"}), GENESIS: opt(**{OVERSCAN: "disabled"})}, b"", FULL),
    ({GAME_GEAR: b"", GENESIS: opt(**{OVERSCAN: "full"})}, b"", None),  # RetroArch reads the first file alone, and a line it lacks is the default
    ({GAME_GEAR: opt(**{OVERSCAN: "full"})}, b'game_specific_options = "false"\n', None),
    ({ONE_FILE: opt(**{OVERSCAN: "full"})}, b"", FULL),  # what a core's first file starts from
    ({ONE_FILE: opt(**{OVERSCAN: "full"}), GENESIS: b""}, b"", None),
    ({ONE_FILE: opt(**{OVERSCAN: "full"}), GENESIS: b""}, b'global_core_options = "true"\n', FULL),
    ({ONE_FILE: b"", GAME_GEAR: opt(**{OVERSCAN: "full"})}, b'global_core_options = "true"\n', FULL),  # a folder's file is read all the same
    ({GAME_GEAR: opt(**{OVERSCAN: "full", "genesis_plus_gx_gg_extra": "enabled"})}, b"", f"{UNKNOWN} with genesis_plus_gx_gg_extra at 'enabled' and {OVERSCAN} at 'full'"),
])
def test_an_option_set_in_retroarchs_menu_counts_the_same_from_the_file_its_games_use(tmp_path, files, cfg, found):
    plan = plan_of(handheld(tmp_path, game_gear(), files, cfg))
    assert (whole(plan), said(plan)) == (([], note(found)) if found else ([ON], []))
    assert lines(plan) == [] and not plan.failed


def test_an_option_reap_leaves_or_doesnt_write_counts_as_the_device_has_it(tmp_path):
    config = game_gear(core=f"{OVERSCAN}: disabled")
    b = handheld(tmp_path, config)
    b.step.apply(b.run, plan_of(b), b.earlier)
    b.run.state.save()
    plan = plan_of(handheld(tmp_path, config, {GENESIS: opt(**{OVERSCAN: "full"})}, dev=b.dev))
    assert "was changed on the device ('full'" in " ".join(plan.notes) and said(plan) == note(FULL)
    plan = plan_of(handheld(tmp_path / "one", game_gear(core=f"{OVERSCAN}: full"), cfg=b'global_core_options = "true"\n'))
    assert (whole(plan), said(plan)) == ([ON], [])  # reap writes no option there


@pytest.mark.parametrize("held, wanted, found", [("disabled", "full", FULL), ("full", "disabled", None)])
def test_a_systems_own_file_counts_as_this_run_leaves_it(tmp_path, held, wanted, found):
    config, files = game_gear(own=f"{OVERSCAN}: {wanted}"), {GAME_GEAR: opt(**{OVERSCAN: held})}
    b = handheld(tmp_path, config, files)
    plan = plan_of(b)
    assert (whole(plan), said(plan)) == (([], note(found)) if found else ([ON], []))
    b.step.apply(b.run, plan, b.earlier)
    b.run.state.save()
    plan = plan_of(handheld(tmp_path, config, dev=b.dev))
    assert (whole(plan), lines(plan), said(plan)) == ([], [], note(found) if found else []) and not plan.changes


@pytest.mark.parametrize("switch, now, yours, path", [("global_core_options", "true", "false", GENESIS), ("game_specific_options", "false", "true", GAME_GEAR)])
def test_a_switch_this_run_changes_decides_which_file_counts(tmp_path, switch, now, yours, path):
    config = game_gear() + f"apps: {{retroarch: {{raw: {{retroarch.cfg: {{{switch}: {yours}}}}}}}}}\n"
    plan = plan_of(handheld(tmp_path, config, {path: opt(**{OVERSCAN: "full"})}, f'{switch} = "{now}"\n'.encode()))
    assert (whole(plan), said(plan)) == ([], note(FULL))


def test_each_system_on_a_core_goes_by_the_options_its_own_size_was_read_at(tmp_path):
    config = NONE + "systems: {sega_game_gear: {enabled: true}, sega_genesis: {enabled: true}, sega_master_system: {enabled: true}}\n"
    b = handheld(tmp_path, config, {GENESIS: opt(genesis_plus_gx_gg_extra="enabled", genesis_plus_gx_left_border="left border")})
    assert said(plan_of(b)) == note(f"{UNKNOWN} with genesis_plus_gx_gg_extra at 'enabled'") + note(
        "the size genesis_plus_gx draws sega_master_system at isn't known with genesis_plus_gx_left_border at 'left border'", "sega_master_system")


def test_a_system_that_shares_its_cores_file_goes_by_that_file(tmp_path):
    path, scale = f"{CONFIG}/PokeMini/PokeMini.opt", "pokemini_video_scale"
    config = NONE + "systems: {nintendo_pokemon_mini: {enabled: true, options: {%s}}}\n"
    for index, (own, files) in enumerate([(f"{scale}: 5x", {}), ("", {path: opt(**{scale: "5x"})})]):
        plan = plan_of(handheld(tmp_path / str(index), config % own, files))
        assert whole(plan) == [] and said(plan) == note(
            f"the size pokemini draws nintendo_pokemon_mini at isn't known with {scale} at '5x'", "nintendo_pokemon_mini")


@pytest.mark.parametrize("own, one, cfg, found", [
    ("5x", "4x", "", "5x"), ("4x", "5x", "", None), ("5x", "4x", 'game_specific_options = "false"\n', None), ("4x", "5x", 'game_specific_options = "false"\n', "5x"),
])
def test_a_shared_file_is_its_folders_where_the_app_keeps_every_cores_options_in_one(tmp_path, own, one, cfg, found):
    path, scale = f"{CONFIG}/PokeMini/PokeMini.opt", "pokemini_video_scale"
    files = {path: opt(**{scale: own}), ONE_FILE: opt(**{scale: one})}
    b = handheld(tmp_path, NONE + "systems: {nintendo_pokemon_mini: {enabled: true}}\n", files, f'global_core_options = "true"\n{cfg}'.encode())
    plan = plan_of(b)
    assert said(plan) == (note(f"the size pokemini draws nintendo_pokemon_mini at isn't known with {scale} at '5x'", "nintendo_pokemon_mini") if found else [])
    assert len(whole(plan)) == (0 if found else 1)


def test_a_shared_file_counts_as_this_run_leaves_it(tmp_path):
    path, scale = f"{CONFIG}/PokeMini/PokeMini.opt", "pokemini_video_scale"
    config = NONE + f"systems: {{nintendo_pokemon_mini: {{enabled: true, options: {{{scale}: 4x}}}}}}\n"
    plan = plan_of(handheld(tmp_path, config, {path: opt(**{scale: "5x"})}))
    assert len(whole(plan)) == len(lines(plan)) == 1 and said(plan) == []


def test_a_system_with_no_one_size_says_so_only_where_an_option_gives_it_another(tmp_path):
    path, mode = f"{CONFIG}/YabaSanshiro/YabaSanshiro.opt", "yabasanshiro_resolution_mode"
    config = NONE + "systems: {sega_saturn: {enabled: true}}\n"
    assert said(plan_of(handheld(tmp_path / "own", config))) == []
    assert said(plan_of(handheld(tmp_path / "set", config, {path: opt(**{mode: "1080p"})}))) == note(
        f"the size yabasanshiro draws sega_saturn at isn't known with {mode} at '1080p'", "sega_saturn")


@pytest.mark.parametrize("settings", ["integer_scale_share: 0", "aspect: stretch", "integer_scale: false"])
def test_where_no_size_is_needed_nothing_is_said_of_one(tmp_path, settings):
    plan = plan_of(handheld(tmp_path, game_gear(core=f"{OVERSCAN}: full", settings=settings)))
    assert said(plan) == [] and [change for _file, change in whole(plan)] == (["'true'   (a share of 0 is always)"] if "share" in settings else [])


@pytest.mark.parametrize("settings, held", [("integer_scale: false", (1920, 1080)), ("", None)])
def test_no_options_file_is_read_where_nothing_goes_by_a_size(tmp_path, settings, held):
    b = handheld(tmp_path, game_gear(settings=settings), {GENESIS: opt(**{OVERSCAN: "full"})}, held=held)
    plan_of(b)
    assert not any(path.endswith(".opt") or path == ONE_FILE for path in b.dev.reads)


@pytest.mark.parametrize("path, shown", [(GENESIS, "Genesis Plus GX/Genesis Plus GX.opt"), (GAME_GEAR, "Genesis Plus GX/gamegear.opt"), (ONE_FILE, "retroarch-core-options.cfg")])
def test_an_options_file_reap_cant_read_leaves_no_size_and_fails_nothing_of_its_own(tmp_path, monkeypatch, path, shown):
    config = game_gear().replace("systems: {", "systems: {atari_lynx: {enabled: true}, ")
    b = handheld(tmp_path, config, {path: b"x"})
    read = b.dev.read
    monkeypatch.setattr(b.dev, "read", lambda remote: (_ for _ in ()).throw(DeviceError("denied")) if remote == path else read(remote))
    plan = plan_of(b)
    lynx = note(f"the size handy draws atari_lynx at isn't known: reap can't read {shown}", "atari_lynx") if path == ONE_FILE else []
    assert sorted(said(plan)) == sorted(lynx + note(f"{UNKNOWN}: reap can't read {shown}")) and not plan.failed
    assert [file for file, _why in whole(plan)] == ([] if lynx else ["Handy/atarilynx.cfg"])  # another core's file is no matter


def test_before_retroarchs_first_run_nothing_is_said_of_a_size(tmp_path):
    b = handheld(tmp_path, game_gear(core=f"{OVERSCAN}: full"), {GENESIS: opt(**{OVERSCAN: "left/right"})})
    del b.dev.remote_files[CFG_PATH]
    plan = plan_of(b)
    assert GENESIS not in b.dev.reads
    assert said(plan) == [] and sum("follow on a later run" in each for each in plan.notes) == 1
