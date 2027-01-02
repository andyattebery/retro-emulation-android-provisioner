import re
from dataclasses import replace

import pytest

from reap.access import LEGACY, SCOPED, Access
from reap.appdata import Alternative, Apps, Build, Condition, Facts, Key, ListRule, Mover, Place, data_dir
from reap.settings.places import (
    AppContext, Located, absolute, conditions, locate, move, named_after_pad, switched_off, system_files, volume_of,
)
from reap.settings.wanted import Instruction, KeyChange, Note, Scoped

apps = Apps()
STORAGE = "/storage/emulated/0"
PPSSPP_FILES = f"{STORAGE}/Android/data/org.ppsspp.ppsspp/files"
EMULATORS_PPSSPP = f"{STORAGE}/Emulators/PPSSPP"
PPSSPP_MARKER = "PSP/SYSTEM/ppsspp.ini"


def context(app, access=Access(SCOPED, False, False), *, facts=None, sdk=33, data_folder=None, folders=None,
            read_key=None, grants=(), exists=(), last_found=None, controller=None):
    """An AppContext for `app` on a made-up device: the shipped stored scan's facts unless `facts` is given; `exists`
    is the set of device paths that are there, and answers as FakeDevice.exists does: a path listed, or a folder
    holding one."""
    facts = facts if facts is not None else apps.stored(app).facts
    there = set(exists)
    return AppContext(
        app=app, package=facts.build.package, facts=facts, access=access, device_sdk=sdk,
        data_folder=data_folder, folders=dict(folders or {}), read_key=read_key or (lambda file, key: None),
        grants=list(grants), exists=lambda path: path in there or any(p.startswith(path + "/") for p in there),
        last_found=dict(last_found or {}), controller=controller,
    )


def retroarch_ctx(access=Access(LEGACY, True, False), **kwargs):
    return context("retroarch", access, **kwargs)


def ppsspp_ctx(access=Access(SCOPED, False, False), **kwargs):
    return context("ppsspp", access, **kwargs)


def esde_ctx(**kwargs):
    return context("esde", **kwargs)


def melonds_ctx(**kwargs):
    return context("melonds", **kwargs)


def made_up(**places):
    return Facts(build=Build("org.example.app", None, None), version="1", places=places, input=None, keys=())


def test_absolute_and_volume_of():
    assert absolute(STORAGE, "ROMs") == f"{STORAGE}/ROMs" and absolute(STORAGE, "/storage/1234-ABCD/ROMs") == "/storage/1234-ABCD/ROMs"
    assert volume_of(f"{STORAGE}/ROMs") == volume_of(STORAGE) == volume_of("/sdcard/ROMs") == "primary"
    assert volume_of("/storage/1234-ABCD/ROMs") == volume_of("/storage/emulated/01") == "removable"


def test_retroarch_cfg_is_always_in_android_data_and_saves_follow_the_key():
    ctx = retroarch_ctx(Access(LEGACY, True, False))
    assert locate(ctx, "retroarch.cfg").path.endswith("/files/retroarch.cfg")
    ctx.read_key = lambda f, k: "/storage/emulated/0/Save Files" if k == ("savefile_directory",) else "default"
    assert locate(ctx, "saves") == Located("saves", "/storage/emulated/0/Save Files", "primary", "key")
    ctx.read_key = lambda f, k: "default"
    assert locate(ctx, "saves").path == "/storage/emulated/0/RetroArch/saves"
    ctx.read_key = lambda f, k: ""
    assert locate(ctx, "saves").path == "/storage/emulated/0/RetroArch/saves"
    ctx.read_key = lambda f, k: "my saves"  # a relative value is under the data place
    assert locate(ctx, "saves") == Located("saves", "/storage/emulated/0/RetroArch/my saves", "primary", "key")


def test_retroarch_saves_move_by_key_when_it_can_write_the_folder():
    ctx = retroarch_ctx(Access(LEGACY, True, False))
    got = move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/Save Files")
    saves = "/storage/emulated/0/Save Files"
    assert got == KeyChange("retroarch.cfg", ("savefile_directory",), saves, "folders.saves", folder=saves)  # made first
    ctx = retroarch_ctx(Access(LEGACY, True, False))  # legacy storage reads an SD card but can't write it
    got = move(ctx, "saves", locate(ctx, "saves"), "/storage/1234-ABCD/Save Files")
    assert got == Note("retroarch keeps its saves in /storage/emulated/0/RetroArch/saves")
    ctx = retroarch_ctx(Access(LEGACY, False, True))
    got = move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/Save Files")
    assert got == Note("retroarch keeps its saves in /storage/emulated/0/Android/data/com.retroarch.aarch64/files/saves")
    ctx = retroarch_ctx(Access(LEGACY, True, False))
    assert move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/RetroArch/saves") is None  # already there


def test_where_an_app_expects_its_system_files_names_each_folder_once():
    ctx = retroarch_ctx(Access(LEGACY, True, False))
    assert system_files("retroarch", [locate(ctx, "bios")]) == Note("retroarch expects its system files in /storage/emulated/0/RetroArch/system")
    ctx = melonds_ctx()
    in_bios = Located("bios_ds", f"{STORAGE}/BIOS", "primary", "grant")
    assert system_files("melonds", [in_bios, locate(ctx, "bios_ds"), in_bios, locate(ctx, "bios_dsi")]) == Note(
        "melonds expects its system files in /storage/emulated/0/BIOS and a folder you pick in the app"
    )


def test_ppsspp_data_on_android_13_has_no_default_and_is_found_by_its_marker():
    ctx = ppsspp_ctx(Access(SCOPED, False, False), data_folder="/storage/emulated/0/Emulators/PPSSPP", exists={"/storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/SYSTEM/ppsspp.ini"})
    got = locate(ctx, "data")
    assert got.path.endswith("/Android/data/org.ppsspp.ppsspp/files") and got.how == "marker" and "not yet in /storage/emulated/0/Emulators/PPSSPP" in got.note
    assert got.note == f"ppsspp's data is in {PPSSPP_FILES}, not yet in {EMULATORS_PPSSPP}"
    assert locate(ctx, "controls.ini").path == f"{PPSSPP_FILES}/PSP/SYSTEM/controls.ini"
    ctx = ppsspp_ctx(data_folder=EMULATORS_PPSSPP, exists={f"{EMULATORS_PPSSPP}/{PPSSPP_MARKER}"})
    assert locate(ctx, "data") == Located("data", EMULATORS_PPSSPP, "primary", "marker")  # in your folder: no note
    ctx = ppsspp_ctx(data_folder=EMULATORS_PPSSPP, last_found={"data": "/storage/emulated/0/Old"}, exists={f"{STORAGE}/Old/{PPSSPP_MARKER}"})
    assert locate(ctx, "data").path == "/storage/emulated/0/Old"  # where state.json last saw it


def test_its_marker_in_your_folder_is_enough_for_a_private_pick_and_for_the_apps_own_folder():
    ctx = ppsspp_ctx(data_folder=PPSSPP_FILES, exists={f"{PPSSPP_FILES}/{PPSSPP_MARKER}"})
    assert move(ctx, "data", locate(ctx, "data"), PPSSPP_FILES) is None  # nor would the picker take it
    data = Place("folder", purpose="data", at=(Alternative("none"),), moved_by=(Mover("picker", kept="private"),), marker="app.ini")
    ctx = context("example", facts=made_up(data=data), data_folder=f"{STORAGE}/Example", exists={f"{STORAGE}/Example/app.ini"})
    assert move(ctx, "data", locate(ctx, "data"), f"{STORAGE}/Example") is None  # reap could never see it made


def test_melonds_picked_folders_are_labelled_by_their_setting():
    ctx = melonds_ctx(folders={"roms": f"{STORAGE}/ROMs", "saves": f"{STORAGE}/Save Files"})
    roms = move(ctx, "roms", locate(ctx, "roms"), f"{STORAGE}/ROMs")
    saves = move(ctx, "saves", locate(ctx, "saves"), f"{STORAGE}/Save Files")
    assert (roms.label, saves.label) == ("folders.roms", "folders.saves")
    two = made_up(
        saves_a=Place("folder", purpose="saves", at=(Alternative("app_external", "a"),), moved_by=(Mover("picker", kept="private"),)),
        saves_b=Place("folder", purpose="saves", at=(Alternative("app_external", "b"),), moved_by=(Mover("picker", kept="private"),)),
    )
    ctx = context("example", facts=two)
    got = move(ctx, "saves_b", locate(ctx, "saves_b"), f"{STORAGE}/Save Files")
    assert got == Instruction("folders.saves.saves_b", "pick /storage/emulated/0/Save Files as example's saves folder", folder=f"{STORAGE}/Save Files")


def test_a_grant_on_the_wanted_folder_is_that_place_and_a_marker_names_the_rest():
    ctx = esde_ctx(grants=["/storage/emulated/0/ES-DE", "/storage/emulated/0/ROMs"], exists={"/storage/emulated/0/ES-DE/settings/es_settings.xml", "/storage/emulated/0/ROMs/.nomedia"}, folders={"roms": "/storage/emulated/0/ROMs"})
    assert locate(ctx, "data").path == "/storage/emulated/0/ES-DE" and locate(ctx, "roms").how == "grant"
    assert locate(ctx, "es_settings.xml").path == "/storage/emulated/0/ES-DE/settings/es_settings.xml"
    ctx = esde_ctx(grants=["/storage/emulated/0/ES-DE", "/storage/emulated/0/Games"], exists={"/storage/emulated/0/Games/.nomedia"}, folders={"roms": "/storage/emulated/0/ROMs"})
    assert locate(ctx, "roms") == Located("roms", "/storage/emulated/0/Games", "primary", "grant")  # not yet the folder you set


BESIDE = "keeps saves for a game under its ROM folder beside the game"


def test_melonds_grants_with_no_marker_match_the_wanted_folder_or_stay_unknown():
    ctx = melonds_ctx(grants=["/storage/emulated/0/ROMs", "/storage/emulated/0/Other"], exists={"/storage/emulated/0/ROMs", "/storage/emulated/0/Other"}, folders={"roms": "/storage/emulated/0/ROMs", "saves": "/storage/emulated/0/Save Files"})
    assert locate(ctx, "roms").path == "/storage/emulated/0/ROMs" and locate(ctx, "saves").how == "unknown"
    assert move(ctx, "saves", locate(ctx, "saves"), "/storage/emulated/0/Save Files").text == "pick /storage/emulated/0/Save Files as melonds's saves folder; first set Save next to ROM file = off in the app"
    # use_rom_dir lives in a private file, so saves' Android/data default is never taken as where they are
    assert locate(ctx, "saves") == Located("saves", None, "primary", "unknown", f"melonds {BESIDE}; a folder it picks for the rest")
    ctx = context("watermelonds", folders={"saves": f"{STORAGE}/Save Files"})
    assert locate(ctx, "saves").note == f"watermelonds {BESIDE}; a folder it picks for the rest"


@pytest.mark.parametrize("app", ["melonds", "watermelonds"])
def test_a_preference_that_is_a_choice_of_the_apps_own_places_is_a_note_and_never_asks_for_a_folder(app):
    folders = {"saves": f"{STORAGE}/Save Files", "states": f"{STORAGE}/Save States"}

    def states(**more):
        ctx = context(app, folders=folders, **more)
        return move(ctx, "states", locate(ctx, "states"), folders["states"])

    other = ", unless Save state location in the app says otherwise"
    assert states() == Note(f"{app} keeps its states in its saves folder{other}")
    picked = {"grants": [folders["saves"]], "exists": {folders["saves"]}}
    assert states(**picked) == Note(f"{app} keeps its states in {folders['saves']}{other}")


def test_a_preference_that_takes_a_folder_is_asked_for():
    for keys in ((), (Key("prefs", ("where",), "path", label="Where"),)):
        facts = replace(made_up(
            prefs=Place("file", format="preferences", keys_from="own", at=(Alternative("private", "prefs.xml"),)),
            states=Place("folder", purpose="states", at=(Alternative("app_external", "states"),), moved_by=(Mover("preference", name="where"),)),
        ), keys=keys)
        ctx = context("example", facts=facts)
        got = move(ctx, "states", locate(ctx, "states"), f"{STORAGE}/Save States")
        assert got == Instruction("folders.states", f"set example's where to {STORAGE}/Save States in the app", ref=("prefs", ("where",)) if keys else None)


@pytest.mark.parametrize("key, is_, said", [
    (Key("prefs", ("beside",), "bool", "true", label="Save beside the game"), "false", "Save beside the game = off"),
    (Key("prefs", ("beside",), "bool", "false", label="Save beside the game"), "true", "Save beside the game = on"),
    (Key("prefs", ("beside",), "enum", "a", values=(("a", "Beside it"), ("b", "In a folder")), label="Saves go"), "b", "Saves go = In a folder"),
    (Key("prefs", ("beside",), "bool", "true"), "false", "beside = false"),  # no name on screen that reap knows
])
def test_what_to_set_before_a_pick_is_said_as_the_app_shows_it(key, is_, said):
    facts = replace(made_up(
        prefs=Place("file", format="preferences", keys_from="own", at=(Alternative("private", "prefs.xml"),)),
        saves=Place("folder", purpose="saves", at=(Alternative("none"),), moved_by=(
            Mover("picker", kept="private", needs=(Condition("prefs", ("beside",), is_),)),)),
    ), keys=(key,))
    ctx = context("example", facts=facts)
    got = move(ctx, "saves", locate(ctx, "saves"), f"{STORAGE}/Save Files")
    assert got.text == f"pick {STORAGE}/Save Files as example's saves folder; first set {said} in the app"


def test_a_place_beside_the_rom_says_both_where_its_next_alternative_holds():
    roms = Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),))
    beside = made_up(roms=roms, saves=Place(
        "folder", purpose="saves", at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
    ))
    files = f"{STORAGE}/Android/data/org.example.app/files"
    assert locate(context("example", facts=beside), "saves") == Located(
        "saves", f"{files}/saves", "primary", "at", f"example {BESIDE}; {files}/saves for the rest",
    )
    marked = made_up(roms=roms, saves=Place(
        "folder", purpose="saves", marker="x.sav", moved_by=(Mover("preference", name="where"),),
        at=(Alternative("beside_rom", when="in_roms"), Alternative("none")),
    ))
    ctx = context("example", facts=marked, folders={"saves": f"{STORAGE}/Save Files"}, exists={f"{files}/x.sav"},
                  last_found={"saves": files})
    assert locate(ctx, "saves").note == (
        f"example's saves is in {files}, not yet in {STORAGE}/Save Files; example {BESIDE}; {files} for the rest"
    )  # joined to the marker search's own note


def test_a_marker_in_a_folder_the_app_cannot_reach_is_stale():
    ctx = ppsspp_ctx(Access(SCOPED, False, False), data_folder=EMULATORS_PPSSPP, exists={f"{STORAGE}/{PPSSPP_MARKER}"})
    # not the root: scoped PPSSPP can't reach it, so the search never looks there
    assert locate(ctx, "data") == Located("data", None, "primary", "unknown", looked=(EMULATORS_PPSSPP, PPSSPP_FILES))
    private_switch = made_up(
        prefs=Place("file", format="preferences", keys_from="own", at=(Alternative("private", "prefs.xml"),)),
        data=Place(
            "folder", purpose="data", marker="app.ini", moved_by=(Mover("preference", name="where"),),
            at=(Alternative("shared", "Example", when="key", if_=(Condition("prefs", ("on",), "true"),)), Alternative("none")),
        ),
    )
    ctx = context("example", facts=private_switch, exists={f"{STORAGE}/Example/app.ini"})
    assert locate(ctx, "data") == Located("data", f"{STORAGE}/Example", "primary", "marker")  # reap can't tell: still looked in


def test_a_folder_with_a_trailing_slash_matches_its_grant():
    assert absolute(STORAGE, "ROMs/") == f"{STORAGE}/ROMs" and absolute(STORAGE, "/storage/1234-ABCD/ROMs//") == "/storage/1234-ABCD/ROMs"
    assert absolute(f"{STORAGE}/", "ROMs") == f"{STORAGE}/ROMs" == absolute("/storage/emulated/0//", "ROMs/")  # device.storage too
    ctx = esde_ctx(grants=[f"{STORAGE}/ROMs"], exists={f"{STORAGE}/ROMs"}, folders={"roms": absolute(STORAGE, "ROMs/")})
    located = locate(ctx, "roms")
    assert located == Located("roms", f"{STORAGE}/ROMs", "primary", "grant")
    assert move(ctx, "roms", located, absolute(STORAGE, "ROMs/")) is None


def test_a_picker_refuses_a_volume_root_download_and_android_data():
    ctx = ppsspp_ctx(data_folder=EMULATORS_PPSSPP)
    located = locate(ctx, "data")
    refused = (
        STORAGE, "/storage/1234-ABCD", f"{STORAGE}/Download", f"{STORAGE}/Android/data", f"{STORAGE}/Android/obb",
        f"{PPSSPP_FILES}", f"{STORAGE}/Android/obb/org.ppsspp.ppsspp", "/storage/1234-ABCD/Android/data/x", f"{STORAGE}/Download/",
    )
    got = [move(ctx, "data", located, folder) for folder in refused]
    assert got == [Note(f"ppsspp's data folder can't be {folder}: the picker refuses it") for folder in refused]
    for allowed in (f"{STORAGE}/Download/PPSSPP", f"{STORAGE}/Android", f"{STORAGE}/Android/media", f"{STORAGE}/Downloads"):
        assert isinstance(move(ctx, "data", located, allowed), Instruction), allowed


def test_a_first_run_pick_is_an_instruction_only_before_the_app_has_run():
    ctx = ppsspp_ctx(data_folder=EMULATORS_PPSSPP, grants=[])
    located = locate(ctx, "data")
    assert located.how == "unknown"
    assert move(ctx, "data", located, EMULATORS_PPSSPP) == Instruction("data_folder", f"pick {EMULATORS_PPSSPP} as ppsspp's data folder", folder=EMULATORS_PPSSPP, repeats=True)
    only_first_run = made_up(data=Place("folder", purpose="data", at=(Alternative("none"),), moved_by=(Mover("first_run", to="app_external"),), marker="app.ini"))
    ctx = context("example", facts=only_first_run, data_folder=f"{STORAGE}/Example")
    located = locate(ctx, "data")
    assert located.how == "unknown"
    assert move(ctx, "data", located, f"{STORAGE}/Example") == Instruction("data_folder", "when example first runs, choose /storage/emulated/0/Example as its data folder", folder=f"{STORAGE}/Example")
    files = f"{STORAGE}/Android/data/org.example.app/files"
    ctx = context("example", facts=only_first_run, data_folder=f"{STORAGE}/Example", exists={f"{files}/app.ini"})
    located = locate(ctx, "data")
    assert (located.path, located.how) == (files, "marker")
    assert move(ctx, "data", located, f"{STORAGE}/Example") == Note(f"example's data folder is {files} and can't move: reap never clears an app's data")


def test_places_referring_to_each_other_in_a_loop_are_one_note():
    loop = made_up(a=Place("folder", at=(Alternative("b", "x"),)), b=Place("folder", at=(Alternative("a", "y"),)))
    ctx = context("example", facts=loop)
    for name in ("a", "b"):
        assert locate(ctx, name) == Located(name, None, "primary", "unknown", "example's places refer to each other in a loop")


def test_a_scoped_place_is_located_with_its_placeholders_filled():
    ctx = retroarch_ctx(read_key=lambda file, key: "true" if key == ("auto_overrides_enable",) else None)
    located = locate(ctx, "core_override", scoped=Scoped(library_name="Snes9x"))
    assert located.path == f"{STORAGE}/RetroArch/config/Snes9x/Snes9x.cfg" and located.how == "at"
    assert located.scoped == Scoped(library_name="Snes9x")
    with pytest.raises(ValueError):
        locate(ctx, "core_override")


def test_a_file_named_after_the_pad_is_located_by_the_pads_name():
    pads = made_up(
        pad=Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "maps/Android_{controller}.cfg"),)),
        cfg=Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.ini"),)),
    )
    assert [named_after_pad(pads.places[name]) for name in ("pad", "cfg")] == [True, False]
    located = locate(context("example", facts=pads, controller="Xbox Wireless Controller"), "pad")
    assert (located.path, located.how) == (f"{STORAGE}/Android/data/org.example.app/files/maps/Android_Xbox Wireless Controller.cfg", "at")
    unknown = locate(context("example", facts=pads), "pad")
    assert (unknown.path, unknown.how) == (None, "unnamed")
    assert unknown.note == "example: pad is named after the pad, and there are no controller facts for this model"
    for name in ("8BitDo/Pro", 'Pad "2"', "a:b"):  # each app puts a character of its own in these
        odd = locate(context("example", facts=pads, controller=name), "pad")
        assert (odd.path, odd.how) == (None, "unnamed") and odd.note.endswith("isn't a file name")
    assert locate(context("example", facts=pads), "cfg").path is not None  # no pad in its name, none needed


def test_a_place_a_key_switches_off_names_the_key_and_the_value_read():
    off = retroarch_ctx(read_key=lambda file, key: "false" if key == ("auto_overrides_enable",) else None)
    condition, value = switched_off(off, "core_override")
    assert (condition.file, condition.key, value) == ("retroarch.cfg", ("auto_overrides_enable",), "false")
    assert switched_off(retroarch_ctx(), "core_override") is None  # absent: its stored default, true, holds
    remaps_off = retroarch_ctx(read_key=lambda file, key: "false" if key == ("auto_remaps_enable",) else None)
    assert switched_off(remaps_off, "core_remap")[0].key == ("auto_remaps_enable",)  # the first key alternative's
    assert switched_off(retroarch_ctx(), "core_remap") is None  # sorting by controller off: the second one holds
    no_default = made_up(
        cfg=Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.ini"),)),
        extra=Place("file", format="ini", keys_from="own",
                    at=(Alternative("app_external", "extra.ini", when="key", if_=(Condition("cfg", ("on",), "true"),)),)),
    )
    assert switched_off(context("example", facts=no_default), "extra") is None  # absent, no default: reap can't tell
    assert switched_off(context("example", facts=no_default, read_key=lambda f, k: "true"), "extra") is None  # holds
    assert switched_off(context("example", facts=no_default, read_key=lambda f, k: "false"), "extra")[1] == "false"
    private = made_up(
        prefs=Place("file", format="preferences", keys_from="own", at=(Alternative("private", "prefs.xml"),)),
        extra=Place("file", format="ini", keys_from="own",
                    at=(Alternative("app_external", "extra.ini", when="key", if_=(Condition("prefs", ("on",), "true"),)),)),
    )
    assert switched_off(context("example", facts=private, read_key=lambda f, k: "false"), "extra") is None  # private


def test_a_condition_is_judged_by_the_value_given_for_its_level():
    # retroarch.cfg as a device has it: shaders off for the app, and the gl driver
    held = {("video_shader_enable",): "false", ("video_driver",): "gl"}
    ctx = retroarch_ctx(read_key=lambda file, key: held.get(key))
    snes = Scoped(library_name="Snes9x", content_folder="snes")
    switch, auto, driver = (("retroarch.cfg", (key,)) for key in ("video_shader_enable", "auto_shaders_enable", "video_driver"))
    assert [(c.file, c.key, c.is_) for c in conditions(ctx, "content_folder_preset")] == [
        (*switch, "true"), (*auto, "true"), (*driver, "vulkan")]
    assert locate(ctx, "content_folder_preset", scoped=snes).path is None
    assert switched_off(ctx, "content_folder_preset")[0].key == ("video_shader_enable",)
    level = {switch: "true", driver: "vulkan"}  # what the folder's override will hold; auto_shaders_enable reads as its default
    assert locate(ctx, "content_folder_preset", scoped=snes, given=level).path == f"{STORAGE}/RetroArch/config/Snes9x/snes.slangp"
    assert switched_off(ctx, "content_folder_preset", level) is None
    condition, value = switched_off(ctx, "content_folder_preset", {switch: "true"})
    assert (condition.key, value) == (("video_driver",), "gl")
    condition, value = switched_off(ctx, "content_folder_preset", {**level, auto: "false"})
    assert (condition.key, value) == (("auto_shaders_enable",), "false")
    assert locate(ctx, "global_preset", given=level).path == f"{STORAGE}/RetroArch/config/global.slangp"


def test_given_values_change_nothing_for_a_place_without_them():
    ctx = retroarch_ctx()
    core = Scoped(library_name="Snes9x")
    assert locate(ctx, "core_override", scoped=core, given={("retroarch.cfg", ("video_driver",)): "vulkan"}) == locate(ctx, "core_override", scoped=core)
    assert conditions(ctx, "retroarch.cfg") == ()


def test_every_shipped_scoped_path_is_filled_or_refused():  # no path is used with a placeholder left in it
    scoped = Scoped(library_name="Snes9x", content_folder="snes", system="snes")
    filled, refused = [], []
    for scan in sorted((data_dir() / "apps").glob("*.scan.json")):
        app = scan.name.removesuffix(".scan.json")
        for name, place in apps.stored(app).facts.places.items():
            for index, alternative in enumerate(place.at if place.scope is not None else ()):
                holds = {(c.file, c.key): c.is_ for c in alternative.if_}  # this alternative's conditions, and no more
                ctx = context(app, Access(LEGACY, True, False), read_key=lambda file, key: holds.get((file, key)))
                try:
                    path = locate(ctx, name, scoped=scoped).path
                except ValueError as exc:
                    assert re.search(r"no value for \{(game|game_id|controller)\}$", str(exc)), exc
                    refused.append(f"{name}.{index}")
                else:
                    assert path is not None and "{" not in path, (app, name, path)
                    filled.append(f"{name}.{index}")
    # 18 alternatives of 15 places in 3 apps: the remaps' first alternative holds {controller}, a game place {game}
    # (RetroArch) or {game_id} (PPSSPP)
    assert sorted(refused) == ["content_folder_remap.0", "core_remap.0", "game_config.0", "game_controls.0",
                               "game_options.0", "game_override.0", "game_preset.0", "game_remap.0", "game_remap.1"]
    assert sorted(filled) == ["content_folder_options.0", "content_folder_override.0", "content_folder_preset.0",
                              "content_folder_remap.1", "core_options.0", "core_override.0", "core_preset.0",
                              "core_remap.1", "gamelist.xml.0"]


def test_a_grant_whose_folder_is_gone_is_ignored():  # design decision 9: a renamed or re-picked folder
    # your data_folder is the stale grant: today's rule takes it (a grant on the wanted folder is the place); the new one skips it
    ctx = esde_ctx(data_folder=f"{STORAGE}/Old-ES-DE", grants=[f"{STORAGE}/Old-ES-DE", f"{STORAGE}/ES-DE"],
                   exists={f"{STORAGE}/ES-DE", f"{STORAGE}/ES-DE/settings/es_settings.xml"})
    assert locate(ctx, "data").path == f"{STORAGE}/ES-DE"


def listing(count, held, wanted=f"{STORAGE}/ROMs/gc"):
    """Where a ROM folder whose picks are kept in a list key is, for `held`, the list's file as `{name: value}`."""
    path = ("General", "ISOPath{n}")
    facts = Facts(
        build=Build("org.example.app", None, None), version="1", input=None,
        places={
            "app.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "app.ini"),)),
            "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="key", file="app.ini", key=path),)),
        },
        keys=(Key("app.ini", path, "picker_uri", default="", list_=ListRule(0, count)), Key("app.ini", ("General", "ISOPaths"), "int")),
    )
    ctx = context("example", facts=facts, folders={"roms": wanted}, read_key=lambda file, key: held.get(key[1]))
    return locate(ctx, "roms")


def test_a_pick_kept_in_a_list_is_found_among_its_entries():
    tree = "content://com.android.externalstorage.documents/tree/"
    gc, wii, card = f"{tree}primary%3AROMs%2Fgc", f"{tree}primary%3AROMs%2Fwii", f"{tree}1234-ABCD%3AROMs%2Fgc"
    found, unknown = Located("roms", f"{STORAGE}/ROMs/gc", "primary", "key"), Located("roms", None, "primary", "unknown")
    counted = ("General", "ISOPaths")
    assert listing(counted, {"ISOPaths": "2", "ISOPath0": wii, "ISOPath1": gc}) == found  # in any order
    assert listing(counted, {"ISOPaths": "2", "ISOPath1": gc}) == found  # past a number that isn't there
    assert listing(counted, {"ISOPaths": "1", "ISOPath0": wii, "ISOPath1": gc}) == unknown  # past the count: not in the list
    assert listing(counted, {"ISOPaths": "1", "ISOPath0": f"{tree}primary%3AROMs"}) == unknown  # the folder above isn't it
    for held in ({}, {"ISOPath0": gc}, {"ISOPaths": "", "ISOPath0": gc}, {"ISOPaths": "-1", "ISOPath0": gc}, {"ISOPaths": "abc"}):
        assert listing(counted, held) == unknown, held  # no count reap can read
    assert listing(counted, {"ISOPaths": "1", "ISOPath0": card}, wanted="/storage/1234-ABCD/ROMs/gc").volume == "removable"
    assert listing(2, {"ISOPath1": gc}) == found and listing(1, {"ISOPath1": gc}) == unknown  # a fixed number of them
    assert listing(None, {"ISOPath0": wii, "ISOPath1": gc}) == found  # no count: up to the first that isn't there
    assert listing(None, {"ISOPath1": gc}) == unknown
