import json
import re
from dataclasses import replace

import pytest

from reap.appdata import (
    BUTTONS,
    CORE_FORMAT,
    FORMAT,
    SLOTS,
    Alternative,
    Apps,
    BiosFile,
    Build,
    Carried,
    Chords,
    Command,
    CoreFrame, CoreOption,
    CoreSource,
    Emulator,
    FirstRun,
    Folders,
    Mover,
    Condition,
    Input,
    Facts,
    ListRule,
    Mapping,
    Native,
    NeededFile,
    PadName,
    Place,
    Read,
    Refusal,
    Reviewed,
    Screen,
    Setting,
    Signal,
    Key,
    Source,
    StoredCore,
    StoredScan,
    System,
    SystemFeed,
    SystemFiles,
    TurnsOff,
    Written,
    check_mapping,
    check_raw_value,
    controller_from,
    data_dir,
    dump_core,
    dump_stored,
    find_key,
    key_json,
    load_core,
    load_folders,
    load_mapping,
    load_model,
    load_settings,
    load_stored,
    model_from,
    native_from,
    native_json,
    place_json,
    save_core,
    save_folders,
    save_model,
    save_reviewed,
    save_stored,
    screen_from,
    spelled,
    stored_rate,
    system_item,
    text,
    written_copies,
)
from reap.config.builtin import load_builtin
from reap.errors import ConfigError
from reap.settings.wanted import your_folder

CFG = "retroarch.cfg"
PLACES = {
    "data": Place(
        "folder",
        purpose="data",
        at=(
            Alternative("shared", "RetroArch", "path_access"),
            Alternative("app_external"),
            Alternative("private", when="fallback"),
        ),
        moved_by=(Mover("launcher", name="SDCARD"), Mover("launcher", name="EXTERNAL")),
    ),
    CFG: Place(
        "file",
        format="retroarch_cfg",
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    ),
    "saves": Place(
        "folder",
        purpose="saves",
        at=(Alternative("data", "saves"),),
        moved_by=(Mover("key", CFG, ("savefile_directory",)),),
    ),
    "config": Place("folder", at=(Alternative("data", "config"),), moved_by=(Mover("key", CFG, ("rgui_config_directory",)),)),
    "core_options": Place(
        "file",
        format="retroarch_cfg",
        keys_from="cores",
        takes="all",
        scope="core",
        layering="first",
        at=(
            Alternative(
                "config", "{library_name}/{library_name}.opt", "key", if_=(Condition(CFG, ("global_core_options",), "false"),)
            ),
        ),
    ),
    "roms": Place("folder", purpose="roms", at=(Alternative("shared", "ROMs"),), moved_by=(Mover("picker", kept="grant"),), marker=".nomedia"),
    "gamelist.xml": Place(
        "file",
        format="es_gamelist_xml",
        keys_from="own",
        scope="system",
        layering="first",
        at=(Alternative("data", "gamelists/{system}/gamelist.xml"),),
    ),
    "controls.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/controls.ini"),)),
    "game_controls": Place(
        "file", format="ini", keys_from="controls.ini", takes="all", scope="game", layering="first", at=(Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini"),)
    ),
    "ppsspp.ini": Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", "PSP/SYSTEM/ppsspp.ini"),)),
    "game_config": Place(
        "file", format="ini", keys_from="ppsspp.ini", takes="per_game", scope="game", layering="stack", at=(Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini"),)
    ),
    "memstick": Place(
        "folder",
        at=(Alternative("shared", when="path_access"), Alternative("none", sdk=(30, None))),
        moved_by=(Mover("picker", kept="grant"), Mover("first_run", to="app_external")),
        marker="PSP/SYSTEM/ppsspp.ini",
    ),
    "bios_dsi": Place(
        "folder",
        purpose="bios",
        at=(Alternative("none"),),
        moved_by=(Mover("picker", kept="grant"),),
        marker="nand.bin",
        holds=(BiosFile("bios7.bin", (65536,)), BiosFile("firmware.bin", (131072,)), BiosFile("nand.bin")),
    ),
    "sram": Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=(Condition(CFG, ("use_rom_dir",), "false"),)),),
    ),
}
KEYS = (
    Key(CFG, ("video_smooth",), "bool", "false"),
    Key(CFG, ("aspect_ratio_index",), "enum", "22", values=(("0", "4:3"), ("22", "Core provided"))),
    Key(CFG, ("input_player1_a_btn",), "button"),
    Key(CFG, ("input_save_state_btn",), "button"),
    Key(CFG, ("cheevos_password",), "string", secret=True),
    Key(CFG, ("savefile_directory",), "path"),
    Key(CFG, ("rgui_config_directory",), "path"),
    Key(CFG, ("global_core_options",), "bool", "false"),
    Key(CFG, ("screen_width",), "int", "0", saved=False),
    Key("gamelist.xml", ("alternativeEmulator", "label"), "enum", values_from="systems"),
    Key("controls.ini", ("ControlMapping", "Cross"), "binding"),
    Key("ppsspp.ini", ("General", "EnableCheats"), "bool", "False", per_game=True),
    Key(CFG, ("video_driver",), "enum", "3", values=(("0", "gl"), ("3", "vulkan")), written_as="{value} ({label})", held_as="int"),
    Key(CFG, ("recent{n}",), "string", list_=ListRule(0, None)),
    Key(CFG, ("bios_dir",), "picker_uri", label="DS BIOS directory"),
)
SYSTEMS = {
    "n64": System(
        "n64",
        (
            Command("Mupen64Plus-Next", "RETROARCH", ("com.retroarch.aarch64", "com.retroarch"), "mupen64plus_next_gles3"),
            Command("M64Plus FZ (Standalone)", "M64PLUS-FZ", ("org.mupen64plusae.v3.fzurita",)),
        ),
    ),
    "ags": System("ags"),
}
FACTS = Facts(Build("com.retroarch.aarch64", "aarch64", 28), "1.22.2", PLACES, Input("by_name", "input_enable_hotkey"), KEYS, SYSTEMS)
COMMIT = "69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576"
SOURCE = Source("https://github.com/libretro/RetroArch.git", "v1.22.2", COMMIT)
STORED = StoredScan("retroarch", SOURCE, FACTS)
SETTINGS = load_settings()
QUOTE_IT = "; YAML reads an unquoted off/on/yes/no as true/false (and 0x1F, 808080 or 4:3 as a number), so quote it"


def test_a_stored_scan_that_isnt_what_accept_writes_is_refused(tmp_path):
    path = tmp_path / "retroarch.scan.json"
    path.write_text(json.dumps(json.loads(dump_stored(STORED)), indent=2), encoding="utf-8")
    with pytest.raises(ConfigError, match="not exactly what accept writes, so it was edited by hand; accept the app again"):
        load_stored(tmp_path, "retroarch")


def test_another_format_version_is_refused(tmp_path):
    path = tmp_path / "retroarch.scan.json"
    path.write_text(dump_stored(STORED).replace('"format": 5', '"format": 4'), encoding="utf-8")
    with pytest.raises(ConfigError, match="format 4.*accept"):
        load_stored(tmp_path, "retroarch")


def test_a_stored_scan_from_before_native_sizes_is_refused(tmp_path):  # never read as an app with no size
    (tmp_path / "retroarch.scan.json").write_text(dump_stored(STORED).replace('  "native": null,\n', ""), encoding="utf-8")
    with pytest.raises(ConfigError, match=r"retroarch\.scan\.json: not a readable stored scan \('native'\)"):
        load_stored(tmp_path, "retroarch")


def test_a_stored_scan_for_another_app_is_refused(tmp_path):
    save_stored(tmp_path, STORED)
    (tmp_path / "retroarch.scan.json").rename(tmp_path / "dolphin.scan.json")
    with pytest.raises(ConfigError, match="it is retroarch's"):
        load_stored(tmp_path, "dolphin")


def test_vocabularies_are_closed():
    with pytest.raises(ValueError, match="type must be one of"):
        Key(CFG, ("x",), "integer")
    with pytest.raises(ValueError, match="base sdcard isn't a place"):
        Facts(FACTS.build, "1", {"data": Place("folder", at=(Alternative("sdcard"),))}, None, ())
    with pytest.raises(ValueError, match="when must be one of"):
        Alternative("shared", when="sometimes")
    with pytest.raises(ValueError, match="by must be one of"):
        Mover("dialog")
    with pytest.raises(ValueError, match="kept must be one of"):
        Mover("picker", kept="somewhere")
    with pytest.raises(ValueError, match="purpose must be one of"):
        Place("folder", purpose="games")
    with pytest.raises(ValueError, match="autodetect must be one of"):
        Input("by_magic", None)
    with pytest.raises(ValueError, match="values_from must be one of"):
        Key(CFG, ("x",), "enum", values_from="moon")
    with pytest.raises(ValueError, match="scope must be one of"):
        Place("file", format="ini", keys_from="own", scope="folder", layering="first")
    Mover("picker", kept="grant")
    Input("by_guid", None)
    Place("file", format="es_settings_xml", keys_from="own")


def test_shapes_are_checked():
    with pytest.raises(ValueError, match="when: key"):
        Alternative("data", "x", "key")
    with pytest.raises(ValueError, match="when: key"):
        Alternative("data", "x", if_=(Condition(CFG, ("k",), "1"),))
    with pytest.raises(ValueError, match="needs file and key"):
        Mover("key")
    with pytest.raises(ValueError, match="needs name"):
        Mover("launcher")
    with pytest.raises(ValueError, match="a folder has no"):
        Place("folder", format="ini")
    with pytest.raises(ValueError, match="format and keys"):
        Place("file", format="ini")
    with pytest.raises(ValueError, match="layering"):
        Place("file", format="ini", keys_from="own", scope="game")
    with pytest.raises(ValueError, match="{library_name}"):
        Place("file", format="ini", keys_from="own", scope="core", layering="first", at=(Alternative("data", "x.ini"),))
    with pytest.raises(ValueError, match="an enum needs values"):
        Key(CFG, ("x",), "enum")
    with pytest.raises(ValueError, match="{n}"):
        Key(CFG, ("ISOPath",), "path", list_=ListRule(0, ("General", "ISOPaths")))


def test_an_enum_takes_values_or_values_from_and_only_one():
    with pytest.raises(ValueError, match="an enum needs values or values_from"):
        Key(CFG, ("x",), "enum")
    with pytest.raises(ValueError, match="an enum needs values or values_from"):
        Key(CFG, ("x",), "enum", values=(("a", None),), values_from="systems")
    with pytest.raises(ValueError, match="only an enum has values or values_from"):
        Key(CFG, ("x",), "string", values_from="systems")


def test_values_from_systems_needs_systems():
    gamelist = {"gamelist.xml": PLACES["gamelist.xml"], "data": PLACES["data"]}
    key = Key("gamelist.xml", ("alternativeEmulator", "label"), "enum", values_from="systems")
    with pytest.raises(ValueError, match="takes its values from systems"):
        Facts(FACTS.build, "1", gamelist, None, (key,))
    Facts(FACTS.build, "1", gamelist, None, (key,), {"gb": System("gb")})


def test_two_commands_with_one_label_are_refused():
    with pytest.raises(ValueError, match="share a label"):
        System("n64", (Command("Mupen64Plus-Next"), Command("Mupen64Plus-Next")))


def test_written_as_needs_values_and_names_the_value():
    with pytest.raises(ValueError, match="written_as"):
        Key(CFG, ("a",), "int", written_as="{value}")
    with pytest.raises(ValueError, match="written_as"):
        Key(CFG, ("a",), "enum", values=(("1", "x"),), written_as="({label})")
    key = Key(CFG, ("a",), "enum", values=(("1", "x"),), written_as="{value} ({label})")
    assert list(key_json(key)) == ["file", "key", "type", "values", "written_as"]


def test_held_as_is_the_type_an_enums_values_are_held_in():
    for wrong in ({"type": "int"}, {"type": "enum", "values": (("1", None),), "held_as": "string"}, {"type": "enum", "values": (("1", None), ("auto", None))}):
        with pytest.raises(ValueError, match="held_as"):
            Key(CFG, ("a",), **{"held_as": "int", **wrong})
    assert key_json(Key(CFG, ("a",), "enum", values=(("1", None),), held_as="int"))["held_as"] == "int"


def test_scale_is_for_a_number_the_app_shows_by_a_name():
    for wrong in ({"type": "string"}, {"label": None}, {"scale": 1}, {"scale": 1.5}):
        with pytest.raises(ValueError, match="scale"):
            Key(CFG, ("a",), **{"type": "int", "label": "Minutes", "scale": 60, **wrong})
    assert key_json(Key(CFG, ("a",), "int", label="Minutes", scale=60))["scale"] == 60


def test_a_menu_path_is_the_titles_above_a_key_with_a_label():
    for wrong in ("Settings", [], ["Settings", ""], ["Settings", 1]):
        with pytest.raises(ValueError, match="menu_path is a list of titles, not "):
            Key(CFG, ("a",), "int", label="A", menu_path=wrong)
    assert Key(CFG, ("a",), "int", label="A", menu_path=["Settings"]).menu_path == ("Settings",)  # as JSON gives it
    with pytest.raises(ValueError, match="a key with a menu_path has a label"):
        Key(CFG, ("a",), "int", menu_path=("Settings",))


def test_a_first_run_mover_may_name_where_it_leads():
    assert Mover("first_run", to="app_external").to == "app_external"
    with pytest.raises(ValueError, match="only a first_run mover has to"):
        Mover("picker", kept="grant", to="app_external")
    with pytest.raises(ValueError, match="isn't a base or a place"):
        Facts(FACTS.build, "1", {"d": Place("folder", at=(Alternative("none"),), moved_by=(Mover("first_run", to="elsewhere"),))}, None, ())
    place = Place("folder", at=(Alternative("none"),), moved_by=(Mover("first_run", to="app_external"),))
    assert place_json(place)["moved_by"] == [{"by": "first_run", "to": "app_external"}]


def test_a_stored_scan_holds_the_apps_1x_size(tmp_path):
    stored = StoredScan("retroarch", SOURCE, replace(FACTS, native=Native((480, 272), 480 / 272)))
    assert '  "native": {"size": [480, 272], "aspect": 1.765},\n' in dump_stored(stored)
    assert '  "native": null,\n' in dump_stored(STORED)
    save_stored(tmp_path, stored)
    assert load_stored(tmp_path, "retroarch") == stored


def test_a_place_taking_keys_listed_elsewhere_says_which_it_takes():
    game = (Alternative("data", "{game_id}.ini"),)
    for keys_from in ("a.ini", "cores"):
        with pytest.raises(ValueError, match="a place whose keys_from isn't own says which of its source's keys it takes"):
            Place("file", format="ini", keys_from=keys_from, scope="game", layering="stack", at=game)
    with pytest.raises(ValueError, match="a place whose keys_from isn't own says which of its source's keys it takes, and only such a place does"):
        Place("file", format="ini", keys_from="own", takes="all", at=(Alternative("data", "a.ini"),))
    with pytest.raises(ValueError, match="only such a place does"):
        Place("folder", takes="all")
    with pytest.raises(ValueError, match="takes must be one of all, per_game, not 'some'"):
        Place("file", format="ini", keys_from="a.ini", takes="some", scope="game", layering="stack", at=game)
    with pytest.raises(ValueError, match="only a game place takes per_game keys"):
        Place("file", format="ini", keys_from="a.ini", takes="per_game", scope="core", layering="stack", at=(Alternative("data", "{library_name}.ini"),))
    with pytest.raises(ValueError, match="only a game place takes per_game keys"):
        Place("file", format="ini", keys_from="a.ini", takes="per_game", at=(Alternative("data", "b.ini"),))
    unscoped = Place("file", format="retroarch_cfg", keys_from="cores", takes="all", at=(Alternative("app_external", "retroarch-core-options.cfg"),))
    assert place_json(unscoped)["takes"] == "all"
    written = place_json(Place("file", format="ini", keys_from="a.ini", takes="per_game", keeps_foreign=True, scope="game", layering="stack", at=game))
    assert list(written) == ["kind", "format", "keys_from", "takes", "keeps_foreign", "scope", "layering", "at", "moved_by"]
    assert "takes" not in place_json(PLACES[CFG])


def test_a_shader_preset_takes_the_shaders_parameters():
    preset = Place(
        "file", format="shader_preset", keys_from="shaders", takes="all", scope="core", layering="first",
        at=(Alternative("data", "{library_name}/{library_name}.slangp"),),
    )
    data = Place("folder", purpose="data", at=(Alternative("shared", "App"),))
    facts = Facts(Build("a.b", None, None), "1", {"data": data, "core_preset": preset}, None, ())
    assert place_json(facts.places["core_preset"])["keys_from"] == "shaders"
    with pytest.raises(ValueError, match="keys_from shader isn't another file place"):
        Facts(Build("a.b", None, None), "1", {"data": data, "core_preset": replace(preset, keys_from="shader")}, None, ())
    with pytest.raises(ValueError, match="the stored scan takes core_preset's keys from shaders"):
        Facts(Build("a.b", None, None), "1", {"data": data, "core_preset": preset}, None, (Key("core_preset", ("sat",), "float"),))


def test_a_per_game_key_needs_a_game_place_taking_per_game_from_its_file():
    game = (Alternative("app_external", "{game_id}.cfg"),)
    marked = (Key(CFG, ("a",), "int", per_game=True), Key(CFG, ("b",), "int"))
    places = {CFG: PLACES[CFG]}
    with pytest.raises(ValueError, match=r"key retroarch.cfg a: per_game, but no game place takes per_game keys from retroarch.cfg"):
        Facts(FACTS.build, "1", places, None, marked)
    places["game"] = Place("file", format="retroarch_cfg", keys_from=CFG, takes="all", scope="game", layering="stack", at=game)
    with pytest.raises(ValueError, match=r"key retroarch.cfg a: per_game, but no game place takes per_game keys from retroarch.cfg"):
        Facts(FACTS.build, "1", places, None, marked)
    Facts(FACTS.build, "1", places, None, (Key(CFG, ("a",), "int"),))
    places["game"] = Place("file", format="retroarch_cfg", keys_from=CFG, takes="per_game", scope="game", layering="stack", at=game)
    Facts(FACTS.build, "1", places, None, marked)
    with pytest.raises(ValueError, match=r"place game: takes per_game keys from retroarch.cfg, which has none"):
        Facts(FACTS.build, "1", places, None, (Key(CFG, ("a",), "int"),))
    own = {"game.cfg": Place("file", format="retroarch_cfg", keys_from="own", scope="game", layering="stack", at=game)}
    with pytest.raises(ValueError, match=r"key game.cfg a: per_game, but no game place takes per_game keys from game.cfg"):
        Facts(FACTS.build, "1", own, None, (Key("game.cfg", ("a",), "int", per_game=True),))


def test_two_file_places_sharing_a_path_take_keys_from_different_sources():
    same = Alternative("data", "PSP/SYSTEM/{game_id}_ppsspp.ini")
    places = dict(PLACES)
    places["game_config"] = Place("file", format="ini", keys_from="controls.ini", takes="all", scope="game", layering="stack", at=(same,))
    with pytest.raises(ValueError, match="shares data/PSP/SYSTEM/{game_id}_ppsspp.ini with game_controls"):
        Facts(FACTS.build, "1", places, None, ())
    places["game_config"] = Place("file", format="ini", keys_from=CFG, takes="all", scope="game", layering="stack", at=(same,))
    Facts(FACTS.build, "1", places, None, ())


def test_every_shipped_stored_scan_and_mapping_loads():
    apps_dir = data_dir() / "apps"
    stored = sorted(path.name.removesuffix(".scan.json") for path in apps_dir.glob("*.scan.json"))
    assert stored, f"no stored scans in {apps_dir}"
    for app in stored:
        assert json.loads((apps_dir / f"{app}.scan.json").read_text(encoding="utf-8"))["format"] == FORMAT, app
        assert load_stored(apps_dir, app).app == app
        assert load_mapping(apps_dir, app) is not None, app
    # every shipped mapping, the ones with no stored scan too (an app with no public source says by_hand)
    mapped = sorted(path.stem for path in apps_dir.glob("*.yaml"))
    assert set(stored) <= set(mapped)
    for app in mapped:
        check_mapping(load_mapping(apps_dir, app), load_stored(apps_dir, app), load_settings())
    assert {app for app in mapped if app not in stored} == {"duckstation", "nethersx2"}
    assert Apps().mapping("duckstation").by_hand.where == "in DuckStation's settings"
    assert Apps().mapping("ppsspp").refusals == (
        Refusal("PSP", "PPSSPP treats a folder named PSP as the PSP folder itself and moves every path beneath it up a level"),
    )


def test_two_picked_files_may_both_wait_for_a_choice():
    picked = Place("file", at=(Alternative("none"),), moved_by=(Mover("picker", kept="private"),))
    Facts(FACTS.build, "1", {"bios_image": picked, "hdd_image": picked}, None, ())


def test_each_file_place_on_a_path_is_checked_against_every_earlier_one():
    same = (Alternative("app_external", "a.ini"),)
    places = {
        CFG: PLACES[CFG],
        "x": Place("file", format="ini", keys_from="own", at=same),
        "y": Place("file", format="ini", keys_from=CFG, takes="all", at=same),
        "z": Place("file", format="ini", keys_from=CFG, takes="all", at=same),
    }
    with pytest.raises(ValueError, match="place z: shares app_external/a.ini with y and takes its keys from the same source"):
        Facts(FACTS.build, "1", places, None, ())


def test_a_first_run_movers_to_is_another_place_or_a_base_with_a_folder():
    for to in ("memstick", "none"):
        memstick = Place("folder", at=(Alternative("none"),), moved_by=(Mover("first_run", to=to),))
        with pytest.raises(ValueError, match=f"place memstick: the first_run mover's to {to} isn't another place or a base with a folder"):
            Facts(FACTS.build, "1", {"memstick": memstick}, None, ())


def test_keeps_foreign_is_true_or_false():
    with pytest.raises(ValueError, match="keeps_foreign must be true or false, not 'yes'"):
        Place("file", format="ini", keys_from="own", keeps_foreign="yes", at=(Alternative("data", "a.ini"),))


def test_keeps_foreign_is_written_only_when_stated():
    file = Place("file", format="ini", keys_from="own", at=(Alternative("data", "a.ini"),))
    assert "keeps_foreign" not in place_json(file)
    assert place_json(Place("file", format="ini", keys_from="own", keeps_foreign=False, at=(Alternative("data", "a.ini"),)))["keeps_foreign"] is False
    with pytest.raises(ValueError, match="keeps_foreign"):
        Place("folder", keeps_foreign=True)
    with pytest.raises(ValueError, match="keeps_foreign"):
        Place("file", keeps_foreign=True, at=(Alternative("data", "bios.bin"),))


def test_in_roms_is_for_a_beside_rom_alternative_of_an_app_with_a_roms_place():
    assert Alternative("beside_rom", when="in_roms").when == "in_roms"
    with pytest.raises(ValueError, match="in_roms"):
        Alternative("shared", "saves", when="in_roms")
    saves = Place("folder", purpose="saves", at=(Alternative("beside_rom", when="in_roms"),))
    with pytest.raises(ValueError, match="no roms place"):
        Facts(FACTS.build, "1", {"saves": saves}, None, ())
    Facts(FACTS.build, "1", {"saves": saves, "roms": PLACES["roms"]}, None, ())


def test_a_picker_or_first_run_mover_may_need_a_key_first():
    needs = (Condition(CFG, ("use_rom_dir",), "false"),)
    mover = Mover("picker", kept="grant", needs=needs)
    assert place_json(Place("folder", at=(Alternative("none"),), moved_by=(mover,)))["moved_by"] == [
        {"by": "picker", "kept": "grant", "needs": [{"file": CFG, "key": ["use_rom_dir"], "is": "false"}]}
    ]
    assert "needs" not in place_json(Place("folder", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)))["moved_by"][0]
    Mover("first_run", to="app_external", needs=needs)
    with pytest.raises(ValueError, match="only a picker or first_run mover needs"):
        Mover("preference", name="x", needs=needs)
    with pytest.raises(ValueError, match="isn't a file place"):
        Facts(FACTS.build, "1", {"d": Place("folder", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant", needs=(Condition("gone.cfg", ("k",), "1"),)),))}, None, ())


def test_a_bios_folder_may_say_what_it_holds():
    holds = (BiosFile("bios7.bin", (16384,)), BiosFile("firmware.bin", (131072, 262144, 524288)), BiosFile("nand.bin"))
    place = Place("folder", purpose="bios", at=(Alternative("none"),), holds=holds)
    assert place_json(place)["holds"] == [
        {"name": "bios7.bin", "sizes": [16384]},
        {"name": "firmware.bin", "sizes": [131072, 262144, 524288]},
        {"name": "nand.bin"},
    ]
    assert list(place_json(place)) == ["kind", "purpose", "at", "moved_by", "holds"]
    assert "holds" not in place_json(PLACES["roms"])
    with pytest.raises(ValueError, match="only a bios folder says what it holds"):
        Place("folder", purpose="saves", at=(Alternative("none"),), holds=holds)
    with pytest.raises(ValueError, match="only a bios folder says what it holds"):
        Place("file", at=(Alternative("none"),), holds=holds)
    with pytest.raises(ValueError, match="at least one file"):
        Place("folder", purpose="bios", at=(Alternative("none"),), holds=())
    with pytest.raises(ValueError, match="listed twice"):
        Place("folder", purpose="bios", at=(Alternative("none"),), holds=(BiosFile("bios7.bin"), BiosFile("bios7.bin", (1,))))
    with pytest.raises(ValueError, match="sizes"):
        BiosFile("bios7.bin", (0,))
    with pytest.raises(ValueError, match="name"):
        BiosFile("")
    text = dump_stored(StoredScan("retroarch", SOURCE, Facts(FACTS.build, "1", {"bios_ds": place}, None, ())))
    assert '"holds": [{"name": "bios7.bin", "sizes": [16384]}, {"name": "firmware.bin", "sizes": [131072, 262144, 524288]}, {"name": "nand.bin"}]' in text


SETTINGS_XML = "app.xml"
CARRIED = Carried(SETTINGS_XML, ("global",), ("config.global",))


def settings_copy(carries=(CARRIED,), written=Written("always"), **fields):
    fields = {"format": "json", "keys_from": "carried", "at": (Alternative("app_external", "copy.json"),), **fields}
    return Place("file", carries=carries, written=written, **fields)


def with_copies(**copies):
    """The facts of an app that keeps its keys in private storage, with the settings copies given."""
    places = {SETTINGS_XML: Place("file", format="preferences", keys_from="own", at=(Alternative("private", SETTINGS_XML),)), **copies}
    keys = (Key(SETTINGS_XML, ("config.global", "aspect"), "int", "1"), Key(SETTINGS_XML, ("pad",), "int"))
    return Facts(FACTS.build, "1", places, None, keys)


def test_a_settings_copy_says_what_it_carries_and_when_it_is_written(tmp_path):
    switched = Written("key", (Condition(SETTINGS_XML, ("pad",), "1"),))
    whole = settings_copy((Carried(SETTINGS_XML, ("all",)),), switched, at=(Alternative("app_external", "whole.json"),))
    unwritten = settings_copy(written=None, at=(Alternative("app_external", "read.json"),))
    stored = StoredScan("app", SOURCE, with_copies(copy=settings_copy(), read=unwritten, whole=whole))
    text = dump_stored(stored)
    assert '"moved_by": [], "carries": [{"file": "app.xml", "from": ["config.global"], "under": ["global"]}], "written": {"when": "always"}}' in text
    assert '"carries": [{"file": "app.xml", "under": ["all"]}], "written": {"when": "key", "if": [{"file": "app.xml", "key": ["pad"], "is": "1"}]}}' in text
    assert "written" not in place_json(unwritten) and not {"carries", "written"} & set(place_json(PLACES[CFG]))
    (tmp_path / "app.scan.json").write_text(text, encoding="utf-8")
    assert load_stored(tmp_path, "app") == stored


def test_a_settings_copy_says_when_the_app_reads_it(tmp_path):
    asked = Read("asked", ("Settings", "Import"), {"one": "Took {n} app", "other": "Took {n} apps"}, "Continue")
    by_itself = settings_copy(written=None, read=Read("unset"), at=(Alternative("app_external", "once.json"),))
    stored = StoredScan("app", SOURCE, with_copies(asked=settings_copy(written=None, read=asked), once=by_itself))
    text = dump_stored(stored)
    assert '"read": {"when": "asked", "steps": ["Settings", "Import"], "says": {"one": "Took {n} app", "other": "Took {n} apps"}, "confirm": "Continue"}}' in text
    assert '"read": {"when": "unset"}}' in text and "read" not in place_json(settings_copy())
    (tmp_path / "app.scan.json").write_text(text, encoding="utf-8")
    assert load_stored(tmp_path, "app") == stored


def test_a_folder_says_what_the_app_turns_off_in_its_entries(tmp_path):
    entries = Place("folder", at=(Alternative("app_external", "list"),), turns_off=TurnsOff("detect", {"match": "off", "by_code": False}))
    stored = StoredScan("app", SOURCE, with_copies(list=entries))
    (tmp_path / "app.scan.json").write_text(dump_stored(stored), encoding="utf-8")
    assert load_stored(tmp_path, "app") == stored
    for fields in ({"kind": "file"}, {"kind": "folder", "purpose": "saves"}):
        with pytest.raises(ValueError, match="only a folder of the app's own entries"):
            Place(**fields, turns_off=TurnsOff("detect"))
    for fields, problem in ((("",), "names a setting"), (("detect", {"detect": False}), "names a setting"), (("detect", {"tries": 3}), "a switch or a text")):
        with pytest.raises(ValueError, match=problem):
            TurnsOff(*fields)


def test_when_a_settings_copy_is_read_is_checked():
    with pytest.raises(ValueError, match="only a copy says when it is read"):
        Place("file", at=(Alternative("none"),), read=Read("unset"))
    with pytest.raises(ValueError, match="when must be one of unset, asked"):
        Read("always")
    for fields in ({"when": "asked"}, {"when": "unset", "steps": ("Import",)}, {"when": "unset", "confirm": "Continue"}):
        with pytest.raises(ValueError, match="asked has the steps that ask, and unset has nothing more"):
            Read(**fields)
    for fields, problem in (({"steps": ("",)}, "steps are labels"), ({"says": {"other": "{n}"}}, "says is a text"),
                            ({"says": {"one": "one", "other": "{n}"}}, "says is a text"), ({"confirm": ""}, "confirm is a button's label")):
        with pytest.raises(ValueError, match=problem):
            Read("asked", **{"steps": ("Import",), **fields})


def test_a_mapping_with_only_its_review_sets_nothing(tmp_path):
    save_reviewed(tmp_path, "app", Reviewed("v1", "c", "1"))
    assert load_mapping(tmp_path, "app").sets_nothing
    for line in ("first_run: {asks: nothing, checked_on: '1'}", "by_hand: {where: in its settings}", "unbound: '0'"):
        (tmp_path / "other.yaml").write_text(line, encoding="utf-8")
        assert not load_mapping(tmp_path, "other").sets_nothing, line


def test_a_place_says_that_the_app_makes_its_file_only_as_it_saves(tmp_path):
    late = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "late.ini"),), made="on_save")
    stored = StoredScan("app", SOURCE, Facts(FACTS.build, "1", {"late.ini": late}, None, (Key("late.ini", ("k",), "int"),)))
    (tmp_path / "app.scan.json").write_text(dump_stored(stored), encoding="utf-8")
    assert '"keys_from": "own", "made": "on_save", "at"' in dump_stored(stored) and load_stored(tmp_path, "app") == stored
    assert "made" not in place_json(PLACES[CFG])  # one its first run makes
    with pytest.raises(ValueError, match="made must be one of on_save"):
        replace(late, made="never")
    for other in (Place("folder", purpose="data"), Place("file", at=(Alternative("none"),))):
        with pytest.raises(ValueError, match="only an app's own config file says when the app makes it"):
            replace(other, made="on_save")


def test_a_settings_copys_shape_is_checked():
    carries = "a copy's keys_from is carried, and only a copy says what it carries"
    with pytest.raises(ValueError, match=carries):
        settings_copy(carries=(), written=None)
    with pytest.raises(ValueError, match=carries):
        settings_copy(keys_from="own")
    for fields in ({"takes": "all"}, {"scope": "game", "layering": "first", "at": (Alternative("data", "{game_id}.json"),)}):
        with pytest.raises(ValueError, match="a copy is a file with a format, and takes no scope or takes"):
            settings_copy(**fields)
    with pytest.raises(ValueError, match="only a copy says when it is written"):
        settings_copy(carries=(), keys_from="own")
    for when, conditions in (("key", ()), ("always", (Condition(SETTINGS_XML, ("pad",), "1"),))):
        with pytest.raises(ValueError, match="written when: key needs its if conditions, and always takes none"):
            Written(when, conditions)
    with pytest.raises(ValueError, match="when must be one of always, key"):
        Written("sometimes")
    for under, from_, name in ((("",), (), "under"), (("global",), (1,), "from")):
        with pytest.raises(ValueError, match=f"{name} is a key path"):
            Carried(SETTINGS_XML, under, from_)


def test_a_settings_copy_carries_keys_the_app_has():
    for file in ("nowhere.xml", "copy"):  # no place, and a file that lists no keys of its own
        with pytest.raises(ValueError, match=f"place copy: carries {file}, which isn't a file place with its own keys"):
            with_copies(copy=settings_copy((Carried(file, ("global",)),)))
    with pytest.raises(ValueError, match="place copy: carries app.xml's keys under config.game, which has none"):
        with_copies(copy=settings_copy((Carried(SETTINGS_XML, ("game",), ("config.game",)),)))
    with pytest.raises(ValueError, match="place copy: written names nowhere.xml, which isn't a file place"):
        with_copies(copy=settings_copy(written=Written("key", (Condition("nowhere.xml", ("pad",), "1"),))))
    facts = with_copies(copy=settings_copy())
    with pytest.raises(ValueError, match="takes copy's keys from carried"):
        Facts(facts.build, "1", facts.places, None, (*facts.keys, Key("copy", ("global", "aspect"), "int")))


def test_written_copies_finds_a_key_in_each_copy_the_app_writes():
    aspect = (SETTINGS_XML, ("config.global", "aspect"))
    whole = settings_copy((Carried(SETTINGS_XML, ("all",)),), at=(Alternative("app_external", "whole.json"),))
    facts = with_copies(copy=settings_copy(), whole=whole)
    assert written_copies(facts, *aspect) == [("copy", ("global", "aspect")), ("whole", ("all", "config.global", "aspect"))]
    assert written_copies(facts, SETTINGS_XML, ("pad",)) == [("whole", ("all", "pad"))]  # outside the first one's from
    assert written_copies(facts, "other.xml", ("config.global", "aspect")) == []
    assert written_copies(with_copies(copy=settings_copy(written=None)), *aspect) == []  # one the app only reads


def test_cross_references_are_checked():
    file = {CFG: PLACES[CFG]}
    with pytest.raises(ValueError, match="key nowhere.cfg video_smooth: nowhere.cfg isn't a file place"):
        Facts(FACTS.build, "1", file, None, (Key("nowhere.cfg", ("video_smooth",), "bool"),))
    with pytest.raises(ValueError, match="place saves: base nowhere"):
        Facts(FACTS.build, "1", {**file, "saves": Place("folder", at=(Alternative("nowhere", "saves"),))}, None, ())
    with pytest.raises(ValueError, match="place x: keys_from core_remap"):
        Facts(FACTS.build, "1", {**file, "x": Place("file", format="ini", keys_from="core_remap", takes="all")}, None, ())
    with pytest.raises(ValueError, match="listed twice"):
        Facts(FACTS.build, "1", file, None, (Key(CFG, ("a",), "int"), Key(CFG, ("a",), "bool")))
    with pytest.raises(ValueError, match="takes core_options's keys from cores"):
        Facts(FACTS.build, "1", PLACES, None, (Key("core_options", ("x",), "int"),))


def test_a_file_route_without_a_key_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg}\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="settings.hotkeys.menu: a file route needs file and key"):
        load_mapping(tmp_path, "retroarch")


def test_reviewed_holds_release_commit_and_version_and_nothing_else(tmp_path):
    (tmp_path / "retroarch.yaml").write_text("reviewed: {release: v1, commit: c, version: '1', by: me}\nsettings: {}\n", encoding="utf-8")
    with pytest.raises(ConfigError, match=re.escape("retroarch.yaml: reviewed needs release, commit and version, as text, and nothing else")):
        load_mapping(tmp_path, "retroarch")


def test_save_reviewed_creates_a_mapping(tmp_path):
    save_reviewed(tmp_path, "retroarch", Reviewed("v1.22.2", "abc", "1.22.2"))
    mapping = load_mapping(tmp_path, "retroarch")
    assert mapping.reviewed == Reviewed("v1.22.2", "abc", "1.22.2")
    assert mapping.settings == {}


def test_save_reviewed_keeps_comments_and_other_lines(tmp_path):
    path = tmp_path / "retroarch.yaml"
    path.write_text(
        "# RetroArch's mapping\n"
        'reviewed: {"release": "v1.22.1", "commit": "old", "version": "1.22.1"}\n'
        "settings:\n"
        "  # the hotkey-enable button\n"
        "  hotkeys.modifier: {route: file, file: retroarch.cfg, key: [input_enable_hotkey_btn], encoder: keycode}\n",
        encoding="utf-8",
    )
    save_reviewed(tmp_path, "retroarch", Reviewed("v1.22.2", "new", "1.22.2"))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# RetroArch's mapping"
    assert lines[1] == 'reviewed: {"release": "v1.22.2", "commit": "new", "version": "1.22.2"}'
    assert lines[3] == "  # the hotkey-enable button"
    assert load_mapping(tmp_path, "retroarch").uses() == {("retroarch.cfg", ("input_enable_hotkey_btn",))}


def test_a_block_style_reviewed_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed:\n  release: v1\n  commit: c\n  version: '1'\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="on one line"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))


def test_a_reviewed_followed_by_a_comment_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed: # later\n  release: v1\n  commit: c\n  version: '1'\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="on one line"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))


def test_a_reviewed_wrapped_over_two_lines_is_refused_and_the_file_kept(tmp_path):
    path = tmp_path / "retroarch.yaml"
    path.write_text("reviewed: {release: v1,\n  commit: c, version: '1'}\nsettings: {}\n", encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ConfigError, match="retroarch.yaml: can't rewrite reviewed in place"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))
    assert path.read_bytes() == before


@pytest.mark.parametrize("spelling", ['"reviewed":', "reviewed :"])
def test_a_reviewed_key_the_line_finder_misses_is_refused_and_the_file_kept(tmp_path, spelling):
    path = tmp_path / "retroarch.yaml"
    path.write_text(f'{spelling} {{"release": "v1", "commit": "c", "version": "1"}}\nsettings: {{}}\n', encoding="utf-8")
    before = path.read_bytes()
    with pytest.raises(ConfigError, match="retroarch.yaml: can't rewrite reviewed in place"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))
    assert path.read_bytes() == before


def test_a_mover_has_both_file_and_key_or_neither():
    with pytest.raises(ValueError, match="a preference mover takes no file and key"):
        Mover("preference", file=CFG, name="global_config_enable")
    with pytest.raises(ValueError, match="a launcher mover takes no file and key"):
        Mover("launcher", key=("x",), name="SDCARD")
    with pytest.raises(ValueError, match="a key mover needs file and key"):
        Mover("key", file=CFG)
    with pytest.raises(ValueError, match="a picker mover needs file and key"):
        Mover("picker", key=("x",), kept="key")


def test_a_file_that_isnt_utf8_is_a_config_error(tmp_path):
    (tmp_path / "retroarch.yaml").write_bytes(b"reviewed: {release: \xff}\n")
    with pytest.raises(ConfigError, match="retroarch.yaml: not readable"):
        load_mapping(tmp_path, "retroarch")
    with pytest.raises(ConfigError, match="retroarch.yaml: not readable"):
        save_reviewed(tmp_path, "retroarch", Reviewed("v2", "d", "2"))
    (tmp_path / "retroarch.scan.json").write_bytes(b'{"format": 1, "app": "\xff"}\n')
    with pytest.raises(ConfigError, match="retroarch.scan.json: not a readable stored scan"):
        load_stored(tmp_path, "retroarch")


def test_a_setting_checks_its_value():
    assert Setting("hotkeys.menu", "button").check("west") is None
    assert Setting("hotkeys.menu", "button").check("none") is None
    assert "expected a button (north, south, " in Setting("hotkeys.menu", "button").check("x")
    assert "or none, not 1" in Setting("hotkeys.menu", "button").check(1)
    assert Setting("controls.layout", "enum", ("xbox", "nintendo")).check("nintendo") is None
    assert Setting("controls.layout", "enum", ("xbox", "nintendo")).check("snes") == "expected one of xbox, nintendo, not 'snes'"
    assert Setting("display.scale", "enum", ("1", "2")).check(2) is None   # an enum compares text(value)
    assert Setting("controls.layout", "enum", ("xbox", "nintendo")).check(True) == "expected one of xbox, nintendo, not True" + QUOTE_IT
    assert Setting("folders.roms", "path").check("ROMs") is None
    assert Setting("folders.roms", "path").check("") == "expected a path on the device, as text"
    assert Setting("folders.roms", "path").check(["a"]) == "expected a path on the device, as text"
    assert Setting("device.storage", "absolute_path").check("/storage/1234-ABCD") is None
    assert Setting("device.storage", "absolute_path").check("sdcard") == "expected an absolute path, starting with /"


def test_only_a_folder_that_can_stay_put_takes_none():
    settings = load_settings()
    for none in ("none", "None"):  # as people write YAML's nothing
        assert settings["folders.saves"].check(none) is None and your_folder("/storage/emulated/0", none) is None
        assert settings["folders.system_files"].check(none) == "expected a path on the device, not none"
    assert settings["folders.saves"].check(None) == "expected a path on the device, as text, or none"  # an empty `saves:`


SCALE = Setting("x.scale", "number", min=1, max=8, whole=True, derived={"auto": "resolution_fit"})


def test_a_bool_and_a_number_check_their_values():
    assert Setting("x.y", "bool").check(True) is None
    assert Setting("x.y", "bool").check("true") == "expected true or false, not 'true'"
    assert Setting("x.y", "bool").check(1) == "expected true or false, not 1"
    share = Setting("x.share", "number", min=0, max=1)
    assert [share.check(value) for value in (0, 0.93, 1)] == [None, None, None]
    for wrong in (1.01, -1, True, "0.5", float("nan"), None):
        assert share.check(wrong) == f"expected a number from 0 to 1, not {wrong!r}"
    assert SCALE.check(8) is None and SCALE.check("auto") is None
    for wrong in (9, 2.0, "2", "off"):
        assert SCALE.check(wrong) == f"expected a whole number from 1 to 8, or auto, not {wrong!r}"


def test_a_derived_value_names_its_rule_and_a_plain_one_none():
    switch = Setting("x.y", "bool", derived={"true": "integer_fit"})
    assert switch.rule_for(True) == "integer_fit" and switch.rule_for(False) is None
    assert SCALE.rule_for("auto") == "resolution_fit" and SCALE.rule_for(2) is None


@pytest.mark.parametrize("fields, message", [
    ({"type": "number", "min": 1}, "a number needs min and max"),
    ({"type": "number", "min": 2, "max": 1}, "the smaller first"),
    ({"type": "number", "min": 0.5, "max": 2, "whole": True}, "a whole number's min and max are whole numbers"),
    ({"type": "bool", "min": 0, "max": 1}, "only a number has min, max or whole"),
    ({"type": "number", "min": 0, "max": 1, "whole": "yes"}, "whole is true or false"),
    ({"type": "bool", "derived": {"true": "best_fit"}}, "derived.true: a rule must be one of integer_fit, resolution_fit"),
    ({"type": "bool", "derived": {"auto": "integer_fit"}}, "a bool's derived value must be one of true, false"),
    ({"type": "number", "min": 0, "max": 1, "derived": {"1": "integer_fit"}}, "a number's derived value is a word"),
    ({"type": "button", "derived": {"none": "integer_fit"}}, "only a bool or a number has a derived value"),
    ({"type": "bool", "derived": ["true"]}, "derived maps a value to the rule"),
    ({"type": "number", "min": 0, "max": 1, "input": "share"}, "input must be one of integer_fit, resolution_fit"),
    ({"type": "bool", "input": "integer_fit"}, "a rule's input is a number with no derived value"),
    ({"type": "button", "card": True}, "card is true, and only for a path or a folder"),
    ({"type": "folder", "card": "yes"}, "card is true, and only for a path or a folder"),
    ({"type": "button", "default": "north"}, "a setting holds only type, values, min, max, whole, derived, input, card, not default"),
])
def test_a_setting_that_mixes_what_its_type_takes_is_refused(tmp_path, fields, message):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"x.y": fields}), encoding="utf-8")
    with pytest.raises(ConfigError, match=re.escape(message)):
        load_settings(path)


def test_a_setting_outside_the_vocabulary_is_refused():
    with pytest.raises(ValueError, match="type must be one of button, enum, path, folder, absolute_path"):
        Setting("x.y", "text")
    with pytest.raises(ValueError, match="an enum needs values, and only an enum does"):
        Setting("x.y", "enum")
    with pytest.raises(ValueError, match="an enum needs values, and only an enum does"):
        Setting("x.y", "button", ("a",))
    with pytest.raises(ValueError, match="a setting's name is group.name"):
        Setting("menu", "button")


def test_a_bad_settings_file_is_a_config_error(tmp_path):
    bad = tmp_path / "settings.json"
    bad.write_text('{"hotkeys.menu": {"type": "button"}, "hotkeys.menu": {"type": "button"}}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: `hotkeys.menu` is listed twice"):
        load_settings(bad)
    bad.write_text('{"hotkeys.menu": {"type": "colour"}}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: hotkeys.menu: type must be one of"):
        load_settings(bad)
    bad.write_text('["hotkeys.menu"]', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: not a map of settings"):
        load_settings(bad)
    bad.write_text('{"hotkeys.menu": {"type": "button"}', encoding="utf-8")
    with pytest.raises(ConfigError, match=r"settings.json: not readable JSON"):
        load_settings(bad)


def test_the_vocabularies():
    assert len(BUTTONS) == 16 and len(SLOTS) == 24 and SLOTS[:16] == BUTTONS
    assert text(True) == "true" and text(False) == "false" and text(3) == "3" and text("a") == "a"


def write(tmp_path, body):
    (tmp_path / "retroarch.yaml").write_text("reviewed: {release: v1.22.2, commit: abc, version: '1.22.2'}\n" + body, encoding="utf-8")
    return load_mapping(tmp_path, "retroarch")


def test_a_mapping_carries_first_run_chords_binds_and_refusals(tmp_path):
    mapping = write(tmp_path,
        "first_run: {asks: pick, checked_on: '1.22.2'}\n"
        "chords: {takes: true, checked_on: '1.22.2'}\n"
        "unbound: nul\n"
        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: [input_player1_b_btn], left_stick_up: [input_player1_l_y_minus_axis]}}\n"
        "pad: {keys: {retroarch.cfg: [input_device_p1]}}\n"
        "data_folder: {refuse: [{named: PSP, why: because}]}\n"
        "settings:\n"
        "  hotkeys.menu: {route: file, file: retroarch.cfg, key: input_menu_toggle_btn, encoder: keycode}\n"
        "  controls.layout: {route: file, file: retroarch.cfg, key: [menu_swap_ok_cancel_buttons], encoder: text, values: {xbox: 'false', nintendo: 'true'}}\n"
        "  hotkeys.exit: {route: by_hand, where: 'Settings > Input > Hotkeys', values: {none: unbound}}\n"
        "  hotkeys.show_fps: {route: import, file: backup.json, start: tap}\n"
        "  hotkeys.save_state: {route: automation, actions: ['input keyevent 82'], check: Saved}\n")
    assert mapping.first_run == FirstRun("pick", "1.22.2") and mapping.chords == Chords(True, "1.22.2")
    assert mapping.unbound == "nul"
    assert mapping.binds.slots == {"south": (("input_player1_b_btn",),), "left_stick_up": (("input_player1_l_y_minus_axis",),)}
    assert mapping.pad == PadName({"retroarch.cfg": ("input_device_p1",)}) and mapping.pad.written_as == "{name}"
    assert mapping.refusals == (Refusal("PSP", "because"),)
    assert mapping.settings["controls.layout"].values == (("xbox", "false"), ("nintendo", "true"))
    assert mapping.settings["hotkeys.show_fps"].start == "tap" and mapping.settings["hotkeys.save_state"].actions == ("input keyevent 82",)
    assert mapping.uses() == {("retroarch.cfg", ("input_menu_toggle_btn",)), ("retroarch.cfg", ("menu_swap_ok_cancel_buttons",)),
                              ("retroarch.cfg", ("input_player1_b_btn",)), ("retroarch.cfg", ("input_player1_l_y_minus_axis",)),
                              ("retroarch.cfg", ("input_device_p1",))}


@pytest.mark.parametrize("body, message", [
    ("settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: a}\n", "settings.hotkeys.menu: a file route needs file, key and encoder"),
    ("settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: a, encoder: magic}\n", "encoder must be one of text, keycode, ppsspp_binding"),
    ("settings:\n  hotkeys.menu: {route: by_hand}\n", "settings.hotkeys.menu: a by_hand route needs where"),
    ("settings:\n  hotkeys.menu: {route: by_hand, where: ''}\n", "settings.hotkeys.menu: where is non-empty text, not ''"),
    ("settings:\n  hotkeys.menu: {route: import, file: f, intent: ''}\n", "settings.hotkeys.menu: intent is non-empty text, not ''"),
    ("settings:\n  hotkeys.menu: {route: automation, actions: ['']}\n", "actions is a list of adb steps, as non-empty text, not ['']"),
    ("settings:\n  hotkeys.menu: {route: import, file: f, start: tap, intent: x}\n", "an import route starts with tap or with one intent"),
    ("settings:\n  hotkeys.menu: {route: automation, actions: []}\n", "an automation route needs actions"),
    ("settings:\n  hotkeys.menu: {route: import, file: b.json, start: tap, key: [k], encoder: keycode}\n",
     "settings.hotkeys.menu: an import route takes only file, start, intent and values"),
    ("settings:\n  hotkeys.menu: {route: automation, actions: [x], file: f, key: [k]}\n",
     "settings.hotkeys.menu: an automation route takes only actions, check and values"),
    ("settings:\n  hotkeys.menu: {route: wire}\n", "route must be one of file, import, automation, by_hand"),
    ("first_run: {asks: maybe, checked_on: '1'}\n", "first_run: asks must be one of nothing, tap, pick"),
    ("chords: {takes: yes please, checked_on: '1'}\n", "chords: takes is true or false"),
    ("unbound: [nul]\n", "unbound: what the app writes for a button bound to nothing is text, not ['nul']"),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {c_stick_up: [a]}}\n", "binds: slot must be one of north, south, "),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {}}\n", "binds: slots lists at least one slot"),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: []}}\n", "binds: l2: a key is a list of names, not []"),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [[a], b]}}\n", "binds: l2: a slot takes one key path or a list of key paths, each a list of names, not [['a'], 'b']"),
    ("binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [[a, b], [a, b]]}}\n", "binds: l2: names one key twice, a/b"),
    ("pad: {keys: {}}\n", "pad: keys maps each file to the key that holds the pad's name, not {}"),
    ("pad: {keys: [a]}\n", "pad: keys maps each file to the key that holds the pad's name, not ['a']"),
    ("pad: {keys: {a.ini: []}}\n", "pad: a.ini: a key is a list of names, not []"),
    ("pad: {keys: {a.ini: [d]}, written_as: Android/1}\n",
     "pad: written_as is text holding {name} once and no other placeholder, not 'Android/1'"),
    ("pad: {keys: {a.ini: [d]}, written_as: 'Android/{n}/{name}'}\n",
     "pad: written_as is text holding {name} once and no other placeholder, not 'Android/{n}/{name}'"),
    ("binds: {route: by_hand, file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}}\n", "binds: by-hand binds need where: where in the app they are set"),
    ("binds: {route: by_hand, where: '', file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}}\n", "binds: where is non-empty text, not ''"),
    ("binds: {where: w, file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}}\n", "binds: only by-hand binds take where"),
    ("binds: {route: import, file: retroarch.cfg, encoder: keycode, slots: {l2: [a]}}\n", "binds: route must be one of file, by_hand, not 'import'"),
    ("data_folder: {refuse: [{named: PSP}]}\n", "data_folder: each refusal has named and why"),
    ("system_files: {bios: {ask: in setup}}\n", "system_files: bios: takes systems or cores, and one of them"),
    ("system_files: {bios: {systems: {s: {needs: [[{name: a}]]}}}}\n", "system_files: bios.systems.s: needs and source go together"),
    ("system_files: {bios: {systems: {s: {source: x}}}}\n", "system_files: bios.systems.s: needs and source go together"),
    ("system_files: {bios: {systems: {s: {needs: [{name: a}], source: x}}}}\n", "system_files: bios.systems.s: needs is a list of groups, each a list of files"),
    ("system_files: {bios: {systems: {s: {needs: [[]], source: x}}}}\n", "system_files: bios.systems.s: needs: each group lists at least one file"),
    ("system_files: {bios: {systems: {s: {needs: [[{sizes: [1], range: [1, 2]}]], source: x}}}}\n", "system_files: bios.systems.s: a file has sizes or a range, not both"),
    ("system_files: {bios: {systems: {s: {needs: [[{range: [2, 1]}]], source: x}}}}\n", "system_files: bios.systems.s: range is the smallest size and the largest, not [2, 1]"),
    ("system_files: {bios: {systems: {s: {needs: [[{sizes: 1}]], source: x}}}}\n", "system_files: bios.systems.s: sizes is a list of byte counts, not 1"),
    ("system_files: {bios: {systems: {s: {needs: [[{range: [1, 2]}]], source: x, beside_rom: true}}}}\n", "system_files: bios.systems.s: beside_rom goes with needs that name their files"),
    *((f"system_files: {{bios: {{systems: {{s: {{needs: [[{{name: '{name}'}}]], source: x, beside_rom: true}}}}}}}}\n",
       "system_files: bios.systems.s: beside_rom goes with needs that name their files, with no pattern and no /")
      for name in ("*.bin", "a?.bin", "[ab].bin", "sub/a.bin")),
    *((f"system_files: {{bios: {{systems: {{s: {{needs: [[{{name: '{name}'}}]], source: x}}}}}}}}\n",
       f"system_files: bios.systems.s: name is a file's path under a folder, not '{name}'")
      for name in ("", "/a.bin", "a/", "a//b", "./a.bin", "sub/../a.bin")),
    ("system_files: {bios: {systems: {s: {from: ../x}}}}\n", "system_files: bios.systems.s: from is a folder's path under another, not '../x'"),
    ("system_files: {bios: {systems: {s: {into: /x}}}}\n", "system_files: bios.systems.s: into is a folder's path under another, not '/x'"),
    ("system_files: {bios: {systems: {s: {hint: x}}}}\n", "system_files: bios.systems.s: hint says where to get what a system needs, so it goes with needs"),
    ("system_files: {bios: {systems: {s: {}}, ask: x, also: y}}\n", "system_files: bios: ask leaves the copying to the app"),
    ("system_files: {bios: {systems: {s: {needs: [[{name: a}]], source: x, beside_rom: true}}, ask: x}}\n",
     "system_files: bios: ask leaves the copying to the app, so it takes no also, cores, into, beside_rom or only_beside_rom"),
    ("system_files: {bios: {systems: {s: {only_beside_rom: ['*.zip']}}, ask: x}}\n",
     "system_files: bios: ask leaves the copying to the app, so it takes no also, cores, into, beside_rom or only_beside_rom"),
    *((f"system_files: {{bios: {{systems: {{s: {{only_beside_rom: {names}}}}}}}}}\n",
       "system_files: bios.systems.s: only_beside_rom is a list of file names, each with no /")
      for names in ("[]", "'*.zip'", "true", "[1]", "['']", "['.']", "[sub/a.zip]", "['*.zip', /a.zip]")),
    ("system_files: {bios: {systems: {s: {needs: [[{name: a}], [{name: sub/a}]], source: x}}, ask: x}}\n",
     "system_files: bios: ask is for an app that takes the top of the folder you pick, so no name in needs has a /, as 'sub/a' does"),
    ("system_files: {bios: {cores: {c: {s: {from: 1}}}}}\n", "system_files: bios.cores.c.s: from is a folder's path under another, not 1"),
    ("emulator: {file: gamelist.xml}\n", "emulator: Emulator.__init__() missing 1 required positional argument: 'key'"),
    ("emulator: {file: gamelist.xml, key: [a], prefer: {aps3e: [x]}}\n", "emulator: prefer maps an app to a command's label, as text"),
])
def test_a_malformed_mapping_block_is_refused_with_its_reason(tmp_path, body, message):
    with pytest.raises(ConfigError, match=re.escape(message)):
        write(tmp_path, body)


def test_a_bind_slot_takes_one_key_path_or_a_list_of_them(tmp_path):
    mapping = write(tmp_path,
        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: input_a, east: [Pad, B], l2: [[Pad, L], [Pad, L-Analog]]}}\n"
        "pad: {written_as: 'Android/1/{name}', keys: {retroarch.cfg: [Pad, Device]}}\n")
    assert mapping.binds.slots == {"south": (("input_a",),), "east": (("Pad", "B"),), "l2": (("Pad", "L"), ("Pad", "L-Analog"))}
    assert mapping.pad == PadName({"retroarch.cfg": ("Pad", "Device")}, "Android/1/{name}")
    assert replace(mapping.binds) == mapping.binds  # the slots it holds are slots it takes
    assert mapping.uses() == {("retroarch.cfg", key) for key in (("input_a",), ("Pad", "B"), ("Pad", "L"), ("Pad", "L-Analog"), ("Pad", "Device"))}
    stored = StoredScan("retroarch", Source("r", "v1", "abc"), FACTS)
    bad = write(tmp_path, "binds: {file: retroarch.cfg, encoder: keycode, slots: {l2: [[input_save_state_btn], [input_save_state_bt]]}}\n")
    with pytest.raises(ConfigError) as info:  # each of a slot's keys is checked, the second as well as the first
        check_mapping(bad, stored, SETTINGS)
    assert str(info.value) == "retroarch.yaml:\n  binds.l2: retroarch.cfg has no key input_save_state_bt (did you mean `input_save_state_btn`?)"


def test_a_mapping_says_whose_system_files_each_place_takes(tmp_path):
    mapping = write(tmp_path,
        "system_files:\n  bios:\n    cores:\n"
        "      mesen: {fds: {needs: [[{name: disksys.rom, sizes: [8192]}, {name: FdsBios.bin}]], source: here, hint: there}}\n"
        "      neocd: {ngcd: {from: cd, into: neocd}}\n"
        "      mame: {arcade: {only_beside_rom: ['*.zip', neogeo.7z]}}\n")
    files = mapping.system_files["bios"]
    fds = SystemFeed(needs=((NeededFile("disksys.rom", (8192,)), NeededFile("FdsBios.bin")),), source="here", hint="there")
    assert files.cores == {
        "mesen": {"fds": fds}, "neocd": {"ngcd": SystemFeed(from_="cd", into="neocd")},
        "mame": {"arcade": SystemFeed(only_beside_rom=("*.zip", "neogeo.7z"))}} and files.systems == {}
    systems = [("fds", {"core": "mesen"}), ("nes", {"core": "mesen"}), ("ngcd", {"core": "neocd"}), ("snes", {"core": "snes9x"})]
    assert files.feeds(systems) == [("fds", fds), ("nes", SystemFeed()), ("ngcd", SystemFeed(from_="cd", into="neocd")), ("snes", SystemFeed())]
    one = SystemFiles(systems={"ps2": SystemFeed()})  # an app that loads no cores takes only the systems it names
    assert one.feeds([("ps2", {}), ("ps1", {})]) == [("ps2", SystemFeed())]


def test_a_needed_file_is_found_by_its_name_and_its_size():
    assert NeededFile("a.bin").named("a.bin") and not NeededFile("a.bin").named("sub/a.bin")
    assert NeededFile("bios_CD_U.bin").named("BIOS_CD_U.BIN")  # as Android's shared storage finds it
    assert NeededFile().named("anything") and not NeededFile().named("sub/anything")  # the top of the folder
    assert NeededFile("COL/coleco.rom").named("COL/coleco.rom")
    assert [NeededFile(range=(4, 8)).fits(size) for size in (3, 4, 8, 9)] == [False, True, True, False]
    assert [NeededFile(sizes=(4, 8)).fits(size) for size in (4, 5, 8)] == [True, False, True] and NeededFile().fits(1)
    assert not NeededFile().fits(0) and not NeededFile(range=(1, 8)).fits(0)  # an empty file is no BIOS


def test_check_mapping_wants_a_bios_place_for_each_system_files_block(tmp_path):
    stored = StoredScan("retroarch", Source("r", "v1", "abc"), FACTS)
    check_mapping(write(tmp_path, "system_files: {bios_dsi: {systems: {s: {}}}}\n"), stored, SETTINGS)
    with pytest.raises(ConfigError) as info:
        check_mapping(write(tmp_path, "system_files: {bios_ds: {systems: {s: {}}}, data: {systems: {s: {}}}}\n"), stored, SETTINGS)
    assert str(info.value) == ("retroarch.yaml:\n  system_files.bios_ds: not a bios place (did you mean `bios_dsi`?)\n"
                               "  system_files.data: not a bios place")
    by_hand = "by_hand: {where: in its settings}\nsystem_files: {bios: {%s}}\n"
    needs = "needs: [[{name: a}]], source: x"
    check_mapping(write(tmp_path, by_hand % f"systems: {{s: {{from: x, {needs}}}}}"), None, SETTINGS)
    for body in (f"cores: {{c: {{s: {{{needs}}}}}}}", f"systems: {{s: {{{needs}}}}}, ask: x", f"systems: {{s: {{{needs}}}}}, also: x",
                 f"systems: {{s: {{{needs}, into: x}}}}", f"systems: {{r: {{{needs}}}, s: {{}}}}",
                 f"systems: {{s: {{{needs}, only_beside_rom: ['*.zip']}}}}", "systems: {s: {from: x}}"):  # reap would do nothing with it
        with pytest.raises(ConfigError) as info:
            check_mapping(write(tmp_path, by_hand % body), None, SETTINGS)
        assert str(info.value) == "retroarch.yaml:\n  system_files.bios: by_hand says where, so it takes systems, each with needs"


NEEDS = "needs: [[{name: a}]], source: x"
ON_A_PICK = ("system_files.bios_dsi: a folder you pick is asked for by its place's holds, so without ask it takes no needs, into,"
             " beside_rom or only_beside_rom")


@pytest.mark.parametrize("block, problem", [
    ("bios_dsi: {systems: {s: {from: x}}, also: y}", None),
    (f"bios_dsi: {{systems: {{s: {{{NEEDS}}}}}, ask: in it}}", None),  # the app asks for them itself
    (f"bios_dsi: {{systems: {{r: {{}}, s: {{{NEEDS}}}}}}}", ON_A_PICK),
    ("bios_dsi: {systems: {s: {into: x}}}", ON_A_PICK),
    ("bios_dsi: {cores: {c: {s: {into: x}}}}", ON_A_PICK),
    (f"bios_dsi: {{systems: {{s: {{{NEEDS}, beside_rom: true}}}}}}", ON_A_PICK),
    ("bios_dsi: {systems: {s: {only_beside_rom: ['*.zip']}}}", ON_A_PICK),
    (f"bios: {{systems: {{s: {{{NEEDS}, into: x, beside_rom: true}}}}}}", None),
    ("bios: {systems: {s: {}}, also: y}", "system_files.bios: also is added to a pick, and this isn't a folder you pick"),
])
def test_what_would_do_nothing_with_a_place_is_refused(tmp_path, block, problem):
    places = {**FACTS.places, "bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),))}
    stored = StoredScan("retroarch", Source("r", "v1", "abc"), replace(FACTS, places=places))
    mapping = write(tmp_path, f"system_files: {{{block}}}\n")
    if problem is None:
        check_mapping(mapping, stored, SETTINGS)
    else:
        with pytest.raises(ConfigError) as info:
            check_mapping(mapping, stored, SETTINGS)
        assert str(info.value) == f"retroarch.yaml:\n  {problem}"


def test_every_shipped_system_files_block_names_systems_and_cores_reap_has():
    defaults = load_builtin().defaults
    for path in sorted((data_dir() / "apps").glob("*.yaml")):
        for files in load_mapping(data_dir() / "apps", path.stem).system_files.values():
            assert set(files.cores) <= set(defaults["cores"]), path.stem
            for systems in (files.systems, *files.cores.values()):
                assert set(systems) <= set(defaults["systems"]), path.stem


def test_by_hand_binds_send_you_to_their_keys_so_each_has_a_label(tmp_path):
    slots = "file: retroarch.cfg, encoder: keycode, slots: {south: [input_a], l2: [[pad, l], [pad, l2]]}"
    by_hand = write(tmp_path, f"binds: {{route: by_hand, where: Settings > Pad, {slots}}}\n")
    names = (("input_a",), ("pad", "l"), ("pad", "l2"))
    assert (by_hand.binds.route, by_hand.binds.where) == ("by_hand", "Settings > Pad")
    assert by_hand.shows() == by_hand.uses() == {("retroarch.cfg", key) for key in names}

    def stored(*unnamed, base="private"):
        places = {CFG: Place("file", format="preferences", keys_from="own", at=(Alternative(base, CFG),))}
        keys = tuple(Key(CFG, key, "button", label=None if key in unnamed else "/".join(key).upper()) for key in names)
        return StoredScan("retroarch", Source("r", "v1", "abc"), Facts(FACTS.build, "1", places, None, keys))

    check_mapping(by_hand, stored(), SETTINGS)
    with pytest.raises(ConfigError) as info:
        check_mapping(by_hand, stored(("pad", "l2")), SETTINGS)
    assert str(info.value) == "retroarch.yaml:\n  binds.l2: pad/l2 has no label in the stored scan to send you to"
    written = write(tmp_path, f"binds: {{{slots}}}\n")
    assert written.binds.route == "file" and written.shows() == set() and written.uses() == by_hand.uses()
    check_mapping(written, stored(*names, base="app_external"), SETTINGS)  # reap writes these, so they need no name


def test_binds_go_by_hand_exactly_where_the_file_is_the_apps_own_and_its_layout_has_one_line(tmp_path):
    slots = "file: retroarch.cfg, encoder: keycode, slots: {south: [a]}"
    by_hand, written = write(tmp_path, f"binds: {{route: by_hand, where: Pad, {slots}}}\n"), write(tmp_path, f"binds: {{{slots}}}\n")

    def problem(mapping, *bases):
        """What check_mapping says of it, with the file at each of these bases."""
        place = Place("file", format="ini", keys_from="own", at=tuple(Alternative(base, CFG, when) for base, when in zip(bases, ("always", "fallback"))))
        facts = Facts(FACTS.build, "1", {CFG: place, "data": Place("folder", purpose="data", at=(Alternative("app_external"),))}, None,
                      (Key(CFG, ("a",), "button", label="A"),))
        try:
            check_mapping(mapping, StoredScan("retroarch", Source("r", "v1", "abc"), facts), SETTINGS)
        except ConfigError as exc:
            return str(exc).removeprefix("retroarch.yaml:\n  ")

    assert problem(by_hand, "private") is None and problem(written, "data") is None
    assert problem(by_hand, "data") == "binds: retroarch.cfg isn't in the app's own storage alone, so reap writes it: leave route and where out"
    assert problem(written, "private") == "binds: retroarch.cfg is in the app's own storage, where reap can't write, so they need route: by_hand"
    assert problem(by_hand, "private", "data") is not None and problem(written, "private", "data") is None  # it can be reached
    layout = "settings:\n  controls.layout: {route: by_hand, where: Pad}\n"
    twice = write(tmp_path, f"binds: {{route: by_hand, where: Pad, {slots}}}\n{layout}")
    assert problem(twice, "private") == "binds: settings.controls.layout is by hand too, and an app's layout is one line"


def test_a_mapping_shows_the_keys_of_its_by_hand_routes_and_of_its_by_hand_binds(tmp_path):
    both = write(tmp_path, "binds: {route: by_hand, where: Pad, file: retroarch.cfg, encoder: keycode, slots: {south: [a]}}\n"
                           "settings:\n  display.filter: {route: by_hand, where: Video, file: retroarch.cfg, key: smooth, values: {nearest: n}}\n")
    assert both.shows() == both.uses() == {("retroarch.cfg", ("a",)), ("retroarch.cfg", ("smooth",))}


def test_a_mapping_holds_only_its_blocks(tmp_path):
    # a misspelt block would otherwise read as absent: here, as an app that takes no chords
    with pytest.raises(ConfigError, match=re.escape("retroarch.yaml: unknown key `chord` (did you mean `chords`?)")):
        write(tmp_path, "chord: {takes: true, checked_on: '1.22.2'}\n")


def test_check_mapping_against_the_stored_scan(tmp_path):
    stored = StoredScan("retroarch", Source("r", "v1", "abc"), FACTS)   # KEYS gains input_save_state_btn (Files above)
    good = write(tmp_path, "unbound: nul\nsettings:\n  hotkeys.save_state: {route: file, file: retroarch.cfg, key: [input_save_state_btn], encoder: keycode}\n")
    check_mapping(good, stored, SETTINGS)
    bad = write(tmp_path,
        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: [input_player1_z_btn]}}\n"
        "data_folder: {refuse: [{named: PSP, why: w}]}\n"
        "settings:\n"
        "  hotkeys.menux: {route: by_hand, where: w}\n"
        "  device.storage: {route: by_hand, where: w}\n"
        "  hotkeys.menu: {route: file, file: nope.cfg, key: [a], encoder: keycode}\n"
        "  hotkeys.exit: {route: file, file: retroarch.cfg, key: [video_smoothe], encoder: keycode}\n"
        "  hotkeys.save_state: {route: file, file: retroarch.cfg, key: [input_save_state_btn], encoder: keycode, values: {none: nul}}\n"
        "  controls.layout: {route: file, file: retroarch.cfg, key: [video_smooth], encoder: text, values: {xbox: '0', snes: '1'}}\n"
        "  folders.roms: {route: by_hand, where: w, values: {ROMs: x}}\n")
    with pytest.raises(ConfigError) as info:
        check_mapping(bad, stored, SETTINGS)
    message = str(info.value)
    assert message.startswith("retroarch.yaml:\n  ")
    assert "settings.hotkeys.menux: not a setting (did you mean `hotkeys.menu`?)" in message
    assert "settings.device.storage: a device setting takes no route" in message
    assert "settings.hotkeys.menu: nope.cfg isn't a file place with its own keys" in message
    assert "settings.hotkeys.exit: retroarch.cfg has no key video_smoothe (did you mean `video_smooth`?)" in message
    assert "settings.controls.layout: values: missing nintendo" in message and "values: unknown snes" in message
    assert "settings.folders.roms: only an enum, a button, a whole number or a bool setting takes values" in message
    assert "binds.south: retroarch.cfg has no key input_player1_z_btn" in message
    assert "data_folder: this app's data folder can't move" in message
    assert "unbound: a file route for a button setting needs what the app writes for a button bound to nothing" in message
    assert "settings.hotkeys.save_state: values: unbound says how none is written" in message
    # a by_hand mapping is the one shape that needs no stored scan, and it names nothing else
    check_mapping(write(tmp_path, "by_hand: {where: in the app, checked_on: '1.0'}\n"), None, SETTINGS)
    check_mapping(write(tmp_path, "by_hand: {where: in the app}\n"), stored, SETTINGS)
    with pytest.raises(ConfigError, match=re.escape("without one a mapping says by_hand and nothing that names a file or key")):
        check_mapping(write(tmp_path, "by_hand: {where: in the app}\nunbound: nul\n"), None, SETTINGS)
    with pytest.raises(ConfigError, match=re.escape("by_hand: every setting is set in the app, so the mapping takes no settings, binds, pad or unbound")):
        check_mapping(write(tmp_path, "by_hand: {where: in the app}\nsettings:\n  hotkeys.menu: {route: by_hand, where: w}\n"), stored, SETTINGS)
    with pytest.raises(ConfigError, match=re.escape("by_hand: where is non-empty text, not ''")):
        write(tmp_path, "by_hand: {where: ''}\n")
    with pytest.raises(ConfigError, match="no stored scan to check the mapping against"):
        check_mapping(good, None, SETTINGS)
    # unbound is the app's word for a file route to write; with no such route it's a claim nothing uses
    with pytest.raises(ConfigError, match="unbound: no file route writes a button setting"):
        check_mapping(write(tmp_path, "unbound: nul\nsettings:\n  hotkeys.menu: {route: by_hand, where: w}\n"), stored, SETTINGS)


def one_line(tmp_path, setting, key, values="", route="route: file, encoder: text"):
    """What check_mapping says of one route, from `setting` to the made-up app's one key."""
    facts = Facts(Build("org.example.app", None, 34), "1.0", {CFG: PLACES[CFG]}, None, (key,))
    body = f"settings:\n  {setting.name}: {{{route}, file: {CFG}, key: {key.key[0]}{values}}}\n"
    try:
        check_mapping(write(tmp_path, body), StoredScan("retroarch", SOURCE, facts), {setting.name: setting})
    except ConfigError as exc:
        return str(exc).split(f"settings.{setting.name}: ", 1)[1]
    return None


def test_a_value_may_be_missing_only_where_the_apps_key_has_none_left(tmp_path):
    shape = Setting("display.aspect", "enum", ("original", "4:3", "stretch"))
    stretch = Key(CFG, ("DisplayStretch",), "bool", default="False")
    assert one_line(tmp_path, shape, stretch, ", values: {original: 'False', stretch: 'True'}") is None
    assert one_line(tmp_path, shape, stretch, ", values: {original: 'False'}") == "values: missing 4:3, stretch"
    assert one_line(tmp_path, shape, stretch, ", values: {original: 'false', stretch: 'true'}").startswith(
        "values: DisplayStretch is one of False, True, not false, true")
    choice = Key(CFG, ("aspect",), "enum", values=(("0", "Auto"), ("1", "Wide"), ("2", "Fill")))
    assert one_line(tmp_path, shape, choice, ", values: {original: '0', stretch: '2'}") == "values: missing 4:3"  # 1 is free
    anything = Key(CFG, ("aspect",), "int")  # the scan doesn't say what it holds
    assert one_line(tmp_path, shape, anything, ", values: {original: '0', stretch: '2'}") == "values: missing 4:3"


def test_a_bool_setting_needs_a_key_whose_default_says_how_the_app_spells_it(tmp_path):
    switch = Setting("display.integer_scale", "bool")
    assert one_line(tmp_path, switch, Key(CFG, ("integer",), "bool", default="no")) is None
    unread = "integer isn't a bool key with a stored default, which says how the app spells true and false"
    assert one_line(tmp_path, switch, Key(CFG, ("integer",), "bool")) == unread
    assert one_line(tmp_path, switch, Key(CFG, ("integer",), "int", default="0")) == unread
    typed = one_line(tmp_path, switch, Key(CFG, ("integer",), "bool", default="no"), ", values: {true: 'yes', false: 'no'}")
    assert typed.startswith("true and false are spelled as the key's stored default is")


def test_a_number_is_written_as_itself_or_by_a_value_for_each(tmp_path):
    key = Key(CFG, ("height",), "int", default="480")
    scale = Setting("display.scale", "number", min=1, max=3, whole=True)
    assert one_line(tmp_path, scale, key) is None
    assert one_line(tmp_path, scale, key, ", values: {1: '480', 2: '960', 3: '1440'}") is None
    assert one_line(tmp_path, scale, key, ", values: {1: '480', 4: '1920'}") == (
        "values: unknown 4\n  settings.display.scale: values: missing 2, 3")
    assert one_line(tmp_path, Setting("display.gain", "number", min=0, max=1), key, ", values: {0: '0'}") == "only a whole number takes values"


def test_a_by_hand_route_to_a_key_goes_by_the_keys_label_and_values(tmp_path):
    def by_hand(key, values):
        return one_line(tmp_path, Setting("display.backend", "enum", ("opengl", "vulkan")), key, values, "route: by_hand, where: Video")

    key = Key(CFG, ("renderer",), "enum", values=(("software", "Software"), ("gl", "OpenGL")), label="Renderer")
    assert by_hand(key, ", values: {opengl: gl}") is None  # nothing it calls a value is `vulkan`
    newer = replace(key, values=(*key.values, ("vk", "Vulkan")))
    assert by_hand(newer, ", values: {opengl: gl}") == "values: missing vulkan"  # a release that has it now
    assert by_hand(key, ", values: {opengl: opengl}").startswith("values: renderer is one of gl, software, not opengl")
    assert by_hand(key, "") == "an enum setting's by_hand route to a key needs values"
    assert by_hand(replace(key, label=None), ", values: {opengl: gl}") == "renderer has no label in the stored scan to send you to"
    placed = replace(key, menu_path=("Settings", "Video"))
    assert one_line(tmp_path, SCALE, replace(placed, type="enum"), "", "route: by_hand") is None
    assert by_hand(placed, ", values: {opengl: gl}") == "the stored scan says where renderer is, so leave where out"
    assert one_line(tmp_path, SCALE, key, "", "route: by_hand") == "the stored scan doesn't say where renderer is, so where has to"
    with pytest.raises(ConfigError, match="a by_hand route takes only where, values, and file and key together"):
        write(tmp_path, "settings:\n  display.backend: {route: by_hand, where: Video, file: retroarch.cfg}\n")


@pytest.mark.parametrize("default, words", [
    ("false", ("true", "false")), ("True", ("True", "False")), ("no", ("yes", "no")), ("on", ("on", "off")), ("0", ("1", "0")),
])
def test_true_and_false_are_spelled_as_the_keys_default_is(default, words):
    key = Key(CFG, ("k",), "bool", default=default)
    assert (spelled(key, True), spelled(key, False)) == words
    with pytest.raises(ValueError, match="no stored default to spell true and false by"):
        spelled(Key(CFG, ("k",), "bool"), True)


def test_an_enums_value_is_written_in_the_apps_form():
    key = Key("ppsspp.ini", ("Graphics", "GraphicsBackend"), "enum", values=(("0", "OPENGL"), ("3", "VULKAN")), written_as="{value} ({label})")
    assert spelled(key, "3") == "3 (VULKAN)" and spelled(key, 0) == "0 (OPENGL)"
    assert spelled(replace(key, written_as=None), "3") == "3"


def test_a_mapping_names_a_list_key_as_stored(tmp_path):
    # find_key also finds Recent/FileName{n} by Recent/FileName3, as a raw key names it; a mapping line naming
    # FileName3 would give uses() a key path the scan's Broken check never matches
    facts = Facts(FACTS.build, "1", {CFG: Place("file", format="ini", keys_from="own", at=(Alternative("app_external", CFG),))}, None,
                  (Key(CFG, ("Recent", "FileName{n}"), "string", list_=ListRule(0, None)),))
    stored = StoredScan("retroarch", Source("r", "v1", "abc"), facts)
    check_mapping(write(tmp_path, "settings:\n  folders.roms: {route: file, file: retroarch.cfg, key: [Recent, 'FileName{n}'], encoder: text}\n"),
                  stored, SETTINGS)
    bad = write(tmp_path,
        "binds: {file: retroarch.cfg, encoder: keycode, slots: {south: [Recent, FileName2]}}\n"
        "pad: {keys: {retroarch.cfg: [Recent, FileName0]}}\n"
        "settings:\n  folders.roms: {route: file, file: retroarch.cfg, key: [Recent, FileName3], encoder: text}\n")
    with pytest.raises(ConfigError) as info:
        check_mapping(bad, stored, SETTINGS)
    assert str(info.value) == (
        "retroarch.yaml:\n"
        "  binds.south: name a list key as stored, Recent/FileName{n}\n"
        "  pad.retroarch.cfg: name a list key as stored, Recent/FileName{n}\n"
        "  settings.folders.roms: name a list key as stored, Recent/FileName{n}"
    )


def test_a_file_that_needs_the_pads_name_is_one_reap_writes_buttons_in(tmp_path):
    def problem(pad, *bases):
        place = Place("file", format="ini", keys_from="own", at=tuple(Alternative(base, CFG) for base in bases or ("data",)))
        keys = (Key(CFG, ("a",), "button"), Key(CFG, ("device",), "string"), Key("b.ini", ("device",), "string"))
        facts = Facts(FACTS.build, "1", {"data": Place("folder", purpose="data", at=(Alternative("app_external"),)), CFG: place, "b.ini": replace(place, at=(Alternative("data", "b.ini"),))}, None, keys)
        body = "unbound: ''\nsettings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: a, encoder: keycode}\n"
        try:
            check_mapping(write(tmp_path, pad + body), StoredScan("retroarch", Source("r", "v1", "abc"), facts), SETTINGS)
        except ConfigError as exc:
            return str(exc).removeprefix("retroarch.yaml:\n  ")

    assert problem("pad: {keys: {retroarch.cfg: device}}\n") is None
    assert problem("pad: {keys: {retroarch.cfg: devise}}\n") == "pad.retroarch.cfg: retroarch.cfg has no key devise (did you mean `device`?)"
    assert problem("pad: {keys: {nope.ini: device}}\n") == "pad.nope.ini: not a file place with its own keys"
    assert problem("pad: {keys: {b.ini: device}}\n").startswith("pad.b.ini: reap writes no button in it")


EMULATOR = "emulator: {file: gamelist.xml, key: [alternativeEmulator, label]}\n"


def esde_mapping(tmp_path, body):
    """ES-DE's shipped mapping with its emulator block replaced by `body`, loaded from `tmp_path`."""
    shipped = (data_dir() / "apps" / "esde.yaml").read_text(encoding="utf-8").splitlines(keepends=True)
    (tmp_path / "esde.yaml").write_text("".join(l for l in shipped if not l.startswith("emulator:")) + body, encoding="utf-8")
    return load_mapping(tmp_path, "esde")


def test_emulator_block_loads_and_uses_names_its_key(tmp_path):
    mapping = esde_mapping(tmp_path, EMULATOR)
    assert mapping.emulator == Emulator("gamelist.xml", ("alternativeEmulator", "label"))
    assert ("gamelist.xml", ("alternativeEmulator", "label")) in mapping.uses()
    preferring = esde_mapping(tmp_path, "emulator: {file: gamelist.xml, key: [alternativeEmulator, label], prefer: {aps3e: 'aPS3e ISO (Standalone)'}}\n")
    assert preferring.emulator.prefer == {"aps3e": "aPS3e ISO (Standalone)"}


def test_check_mapping_refuses_an_emulator_block_on_an_unscoped_file_a_wrong_key_and_an_unknown_prefer_label(tmp_path):
    stored = Apps().stored("esde")
    check_mapping(esde_mapping(tmp_path, EMULATOR), stored, SETTINGS)
    with pytest.raises(ConfigError, match=re.escape("emulator: es_settings.xml isn't a file place with its own keys and scope system")):
        check_mapping(esde_mapping(tmp_path, "emulator: {file: es_settings.xml, key: [InputSwapButtons]}\n"), stored, SETTINGS)
    with pytest.raises(ConfigError, match=re.escape("emulator: gamelist.xml has no key alternativeEmulator/labels (did you mean `alternativeEmulator/label`?)")):
        check_mapping(esde_mapping(tmp_path, "emulator: {file: gamelist.xml, key: [alternativeEmulator, labels]}\n"), stored, SETTINGS)
    with pytest.raises(ConfigError, match=re.escape("emulator.prefer.aps3e: no command of any system is labelled aPS3e (Standalone)")):
        check_mapping(esde_mapping(tmp_path, "emulator: {file: gamelist.xml, key: [alternativeEmulator, label], prefer: {aps3e: 'aPS3e (Standalone)'}}\n"), stored, SETTINGS)


def test_check_mapping_refuses_an_emulator_block_whose_key_takes_no_systems_and_one_in_a_by_hand_mapping(tmp_path):
    places = {
        "data": Place("folder", purpose="data", at=(Alternative("shared", "ES-DE"),)),
        "gamelist.xml": PLACES["gamelist.xml"],
    }
    facts = Facts(FACTS.build, "1", places, None, (Key("gamelist.xml", ("alternativeEmulator", "label"), "string"),))
    with pytest.raises(ConfigError) as info:
        check_mapping(esde_mapping(tmp_path, EMULATOR), StoredScan("esde", Source("r", "v1", "abc"), facts), SETTINGS)
    assert "emulator: this app lists no systems" in str(info.value)
    assert "emulator: alternativeEmulator/label doesn't take its values from systems" in str(info.value)
    (tmp_path / "esde.yaml").write_text("by_hand: {where: in the app}\n" + EMULATOR, encoding="utf-8")
    with pytest.raises(ConfigError, match=re.escape("emulator: a by_hand mapping takes no emulator block")):
        check_mapping(load_mapping(tmp_path, "esde"), None, SETTINGS)


def test_a_route_or_the_binds_naming_a_per_system_file_is_refused(tmp_path):  # locate needs a scoped place's scope value
    (tmp_path / "esde.yaml").write_text(
        "settings:\n"
        "  controls.layout: {route: file, file: gamelist.xml, key: [alternativeEmulator, label], encoder: text, values: {xbox: a, nintendo: b}}\n"
        "binds: {file: gamelist.xml, encoder: text, slots: {south: [alternativeEmulator, label]}}\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError) as info:
        check_mapping(load_mapping(tmp_path, "esde"), Apps().stored("esde"), SETTINGS)
    assert str(info.value) == (
        "esde.yaml:\n"
        "  binds: gamelist.xml is a per-system file; a route names an unscoped file\n"
        "  settings.controls.layout: gamelist.xml is a per-system file; a route names an unscoped file"
    )


def test_find_key_matches_a_list_key_by_number():
    facts = Facts(FACTS.build, "1", {"config.ini": Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "config.ini"),))}, None,
                  (Key("config.ini", ("General", "ISOPath{n}"), "path", list_=ListRule(0, ("General", "ISOPaths"))),))
    assert find_key(facts, "config.ini", ("General", "ISOPath3")).key == ("General", "ISOPath{n}")
    assert find_key(facts, "config.ini", ("General", "ISOPathX")) is None
    assert find_key(facts, "config.ini", ("General",)) is None


def test_check_raw_value_by_type():
    k = lambda t, **kw: Key(CFG, ("x",), t, **kw)
    assert check_raw_value(k("bool"), True) is None and check_raw_value(k("bool"), "true") == "expected true or false"
    assert check_raw_value(k("int"), 3) is None and check_raw_value(k("int"), True) == "expected a whole number"
    assert check_raw_value(k("float"), 1) is None and check_raw_value(k("float"), "1.5") == "expected a number"
    assert check_raw_value(k("enum", values=(("true", None), ("false", None))), True) is None
    assert check_raw_value(k("enum", values=(("0", "A"), ("3", "B"))), 3) is None
    assert check_raw_value(k("enum", values=(("0", "A"), ("3", "B"))), 2) == "expected one of 0, 3, not 2"
    assert check_raw_value(k("hex"), "0x1F") is None and check_raw_value(k("hex"), "zz") == "expected hexadecimal digits"
    # an unquoted off arrives as False, and 0x00000000 as the int 0: the message says to quote it
    frameskip = k("enum", values=(("off", None), ("manual", None), ("auto", None)))
    assert check_raw_value(frameskip, False) == "expected one of off, manual, auto, not False" + QUOTE_IT
    assert check_raw_value(k("hex"), 0) == "expected hexadecimal digits" + QUOTE_IT
    assert check_raw_value(k("string"), 7) is None and check_raw_value(k("path"), ["a"]) == "expected text"
    assert check_raw_value(k("binding"), "10-96") is None
    # a string_set is a list of text, empty allowed; a bare string or a non-text item is not a set
    assert check_raw_value(k("string_set"), ["content://a", "content://b"]) is None
    assert check_raw_value(k("string_set"), []) is None
    assert check_raw_value(k("enum", values=(("0", "A"),), secret=True), "hunter2") == "expected one of 0"  # never the value
    assert check_raw_value(k("string_set"), "content://a") == "expected a list of text"
    assert check_raw_value(k("string_set"), ["a", 1]) == "expected a list of text"


def test_apps_loads_each_app_once_and_checks_its_mapping(tmp_path):
    save_stored(tmp_path, StoredScan("retroarch", Source("r", "v1", "abc"), FACTS))
    write(tmp_path, "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: [nope], encoder: keycode}\n")
    apps = Apps(tmp_path, SETTINGS)
    assert apps.stored("retroarch") is apps.stored("retroarch")
    assert apps.stored("ghost") is None and apps.mapping("ghost") is None
    with pytest.raises(ConfigError, match="retroarch.cfg has no key nope"):
        apps.mapping("retroarch")


NOVA_CONTROLLER = {  # a controller block, abridged: most slots send nothing
    "probed": {"model": "Retroid Pocket Nova", "fingerprint": "f", "android": 13, "date": "2026-09-19"},
    "labels": "nintendo",
    "switch": {"table": "system", "key": "flip_button_layout", "values": {"xbox": "1", "retro": "0"}},
    "arrangements": {"xbox": {"pad": {"name": "Xbox Wireless Controller", "vendor": "2022", "product": "3002", "descriptor": "d"},
                              "slots": {**{s: None for s in SLOTS}, "south": {"key": 96}, "r2": {"axis": 22, "sign": "+"}, "l2": {"key": 104, "axis": 23, "sign": "+"}}},
                     "retro": {"pad": {"name": "Retroid Pocket Controller", "vendor": "2022", "product": "3001", "descriptor": "e"},
                              "slots": {s: None for s in SLOTS}}}}
NOVA_SCREEN = {  # the size as held is made up: the Nova's capture doesn't hold it
    "probed": {"model": "Retroid Pocket Nova", "fingerprint": "g", "android": 13, "date": "2026-12-23"},
    "screens": [{"name": "Built-in Screen", "held": [1280, 960], "panel": [960, 1280], "rates": [60, 120]},
                {"name": "Screen-2", "held": [1240, 1080], "panel": [1080, 1240], "rates": [59.94, 60], "presentation": True}]}
NOVA = {"format": 1, "profile": "rp-nova", "controller": NOVA_CONTROLLER, "screen": NOVA_SCREEN}


def test_a_model_round_trips_through_its_json(tmp_path):
    model = model_from(NOVA)
    assert model.controller.arrangements["xbox"].slots["l2"] == Signal(key=104, axis=23, sign="+")
    assert model.screen.screens[1] == Screen("Screen-2", (1240, 1080), (1080, 1240), (59.94, 60), presentation=True)
    save_model(tmp_path, model)
    text = (tmp_path / "rp-nova.json").read_text(encoding="utf-8")
    assert json.loads(text) == NOVA
    assert text.startswith('{\n  "format": 1,\n  "profile": "rp-nova",\n  "controller": {\n    "probed": {')
    assert '          "south": {"key": 96},\n' in text  # one slot per line, and one screen
    assert '      {"name": "Built-in Screen", "held": [1280, 960], "panel": [960, 1280], "rates": [60, 120]},\n' in text
    assert load_model(tmp_path, "rp-nova") == model and load_model(tmp_path, "thor") is None


@pytest.mark.parametrize("block", ["controller", "screen"])
def test_a_models_block_may_be_null_but_not_both(tmp_path, block):
    model = model_from({**NOVA, block: None})
    assert getattr(model, block) is None
    save_model(tmp_path, model)
    assert f'  "{block}": null' in (tmp_path / "rp-nova.json").read_text(encoding="utf-8").replace(",", "").splitlines()
    assert load_model(tmp_path, "rp-nova") == model
    with pytest.raises(ValueError, match="holds neither controller nor screen facts"):
        model_from({**NOVA, "controller": None, "screen": None})


@pytest.mark.parametrize("edit", [
    lambda text: text.replace('\n  "format": 1,', '\n    "format": 1,'),
    lambda text: text.replace('"labels": "nintendo",\n    "switch"', '"switch"', 1).replace('\n    "arrangements"', '\n    "labels": "nintendo",\n    "arrangements"'),
    lambda text: text.replace('"held": [1280, 960], "panel": [960, 1280]', '"panel": [960, 1280], "held": [1280, 960]'),
], ids=["format-line-re-indented", "labels-moved-after-switch", "held-moved-after-panel"])
def test_a_hand_edited_models_file_is_refused(tmp_path, edit):
    save_model(tmp_path, model_from(NOVA))
    path = tmp_path / "rp-nova.json"
    text = path.read_text(encoding="utf-8")
    edited = edit(text)
    assert edited != text and json.loads(edited) == NOVA  # the same facts, laid out differently
    path.write_text(edited, encoding="utf-8")
    with pytest.raises(ConfigError, match=r"rp-nova.json: not exactly what accept writes, so it was edited by hand; accept it again"):
        load_model(tmp_path, "rp-nova")


@pytest.mark.parametrize("change, message", [
    ({"labels": "sega"}, "labels must be one of nintendo, xbox"),
    ({"switch": None}, "arrangements: one arrangement without a switch, not xbox, retro"),
    ({"switch": {"table": "system", "key": "k", "values": {"xbox": "1"}}}, "switch: values names both arrangements"),
    ({"arrangements": {"xbox": {"pad": NOVA_CONTROLLER["arrangements"]["xbox"]["pad"], "slots": {"south": {"key": 96}}}, "retro": NOVA_CONTROLLER["arrangements"]["retro"]}}, "arrangements.xbox.slots: missing north, east, west, "),
    ({"arrangements": {**NOVA_CONTROLLER["arrangements"], "xbox": {**NOVA_CONTROLLER["arrangements"]["xbox"], "slots": {**NOVA_CONTROLLER["arrangements"]["xbox"]["slots"], "south": {"axis": 22}}}}}, "arrangements.xbox.slots.south: an axis needs a sign"),
    ({"arrangements": {**NOVA_CONTROLLER["arrangements"], "xbox": {**NOVA_CONTROLLER["arrangements"]["xbox"], "slots": {**NOVA_CONTROLLER["arrangements"]["xbox"]["slots"], "south": {}}}}}, "arrangements.xbox.slots.south: a signal has a key, an axis or both"),
])
def test_a_malformed_controller_is_refused_with_its_reason(change, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        controller_from({**NOVA_CONTROLLER, **change}, profile="rp-nova")


@pytest.mark.parametrize("change, message", [
    ({"name": ""}, "screens[0]: name is non-empty text"),
    ({"held": [1280]}, "screens[0]: held is a width and a height, two whole numbers, not [1280]"),
    ({"panel": [960.0, 1280]}, "screens[0]: panel is a width and a height, two whole numbers, not [960.0, 1280]"),
    ({"held": [1280, 720]}, "screens[0]: held and panel are the same two numbers in either order, not (1280, 720) and (960, 1280)"),
    ({"rates": []}, "screens[0]: rates lists at least one refresh rate, not []"),
    ({"rates": [120, 60]}, "screens[0]: rates are ascending, each once, not [120, 60]"),
    ({"rates": [60.000004]}, "screens[0]: a rate is a number above 0 with at most two decimal places, not 60.000004"),
    ({"rates": [float("inf")]}, "screens[0]: a rate is a number above 0 with at most two decimal places, not inf"),
    ({"presentation": "yes"}, "screens[0]: presentation is true or false, not 'yes'"),
    ({"dpi": 320}, "screens[0]: unknown field dpi; it holds name, held, panel, rates, presentation"),
])
def test_a_malformed_screen_is_refused_with_its_reason(change, message):
    first = {**NOVA_SCREEN["screens"][0], **change}
    with pytest.raises(ValueError, match=re.escape(message)):
        screen_from({**NOVA_SCREEN, "screens": [first]})


def test_screens_are_at_least_one_each_with_its_own_name():
    with pytest.raises(ValueError, match="screens lists at least one screen"):
        screen_from({**NOVA_SCREEN, "screens": []})
    with pytest.raises(ValueError, match="screens: two are named Built-in Screen"):
        screen_from({**NOVA_SCREEN, "screens": NOVA_SCREEN["screens"][:1] * 2})


@pytest.mark.parametrize("given, stored", [(60.000004, "60"), (120.00001, "120"), (59.94, "59.94"), (90, "90")])
def test_a_rate_is_stored_to_two_places_and_whole_where_it_is_one(given, stored):
    assert str(stored_rate(given)) == stored


def test_an_unreadable_models_file_is_a_config_error_naming_it(tmp_path):
    def refused(text):
        (tmp_path / "rp-nova.json").write_text(text, encoding="utf-8")
        with pytest.raises(ConfigError) as caught:
            load_model(tmp_path, "rp-nova")
        return str(caught.value)

    assert "rp-nova.json: not readable JSON" in refused('{"format": 1,')
    assert "rp-nova.json: controller: labels must be one of nintendo, xbox" in refused(json.dumps({**NOVA, "controller": {**NOVA_CONTROLLER, "labels": "sega"}}))
    assert "rp-nova.json: screen: needs screens" in refused(json.dumps({**NOVA, "screen": {"probed": NOVA_SCREEN["probed"]}}))
    assert "rp-nova.json: format 2 isn't 1; accept it again" in refused(json.dumps({**NOVA, "format": 2}))


def test_folders_round_trip_and_refuse_a_hand_edit(tmp_path):
    f = Folders("esde", {"release": "v3.5.0"}, {"nintendo_snes": "snes", "sony_playstation": "psx"})
    save_folders(tmp_path, f)
    assert load_folders(tmp_path) == f
    text = (tmp_path / "folders.json").read_text()
    assert text.index('"nintendo_snes"') < text.index('"sony_playstation"') and text.endswith("\n")
    (tmp_path / "folders.json").write_text(text.replace('"snes"', '"sfc"'))
    assert load_folders(tmp_path) == Folders("esde", {"release": "v3.5.0"}, {"nintendo_snes": "sfc", "sony_playstation": "psx"})  # same form, loads
    (tmp_path / "folders.json").write_text(text + "\n")
    with pytest.raises(ConfigError, match="edited by hand"):
        load_folders(tmp_path)


@pytest.mark.parametrize("args, message", [
    (("", {}, {"nintendo_snes": "snes"}), "layout is non-empty text"),
    (("esde", None, {"nintendo_snes": "snes"}), "reviewed: expected a map"),
    (("esde", {}, ["nintendo_snes"]), "folders: expected a map"),
    (("esde", {}, {"": "snes"}), "folders: a system id is non-empty text"),
    (("esde", {}, {"nintendo_snes": ""}), "folders: nintendo_snes: the folder is non-empty text"),
    (("esde", {}, {"nintendo_snes": 1}), "folders: nintendo_snes: the folder is non-empty text"),
    (("esde", {}, {"nintendo_snes": "roms/snes"}), "folders: nintendo_snes: roms/snes is one folder, with no /"),
])
def test_folders_name_what_is_wrong(args, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        Folders(*args)


@pytest.mark.parametrize("body, message", [
    ('{"format": 1,', "folders.json: not readable JSON"),
    ("[]", "folders.json: expected a map"),
    ('{"format": 2, "source": {"layout": "esde", "reviewed": {}}, "folders": {}}', "folders.json: format 2 isn't 1; import the layout again"),
    ('{"format": 1, "source": {"layout": "esde"}, "folders": {}}', "folders.json: source: needs reviewed"),
    ('{"format": 1, "source": {"layout": "esde", "reviewed": {}}, "folders": {"nintendo_snes": "a/b"}}', "folders.json: folders: nintendo_snes: a/b is one folder"),
], ids=["not-json", "not-a-map", "another-format", "no-reviewed", "a-slash"])
def test_an_unreadable_folders_file_is_a_config_error_naming_it(tmp_path, body, message):
    (tmp_path / "folders.json").write_text(body, encoding="utf-8")
    with pytest.raises(ConfigError, match=re.escape(message)):
        load_folders(tmp_path)


SNES9X = StoredCore("snes9x", CoreSource("https://github.com/libretro/snes9x.git", "master", "0123456789abcdef"), "Snes9x", {"nintendo_snes": CoreFrame(Native((256, 224), 4 / 3)), "arcade": CoreFrame()})


def test_stored_core_round_trips_and_refuses_a_hand_edit(tmp_path):
    save_core(tmp_path, SNES9X)
    assert load_core(tmp_path, "snes9x") == SNES9X
    text = (tmp_path / "snes9x.scan.json").read_text()
    assert CORE_FORMAT == 1 and text == dump_core(SNES9X) == (
        "{\n"
        '  "format": 1,\n'
        '  "core": "snes9x",\n'
        '  "source": {"repository": "https://github.com/libretro/snes9x.git", "branch": "master", "commit": "0123456789abcdef"},\n'
        '  "library_name": "Snes9x",\n'
        '  "native": {\n'
        '    "arcade": null,\n'
        '    "nintendo_snes": {"size": [256, 224], "aspect": 1.333}\n'
        "  },\n"
        '  "options": null\n'
        "}\n"
    )
    (tmp_path / "snes9x.scan.json").write_text(text.replace('"Snes9x"', '"Snes9x Next"'))
    assert load_core(tmp_path, "snes9x").library_name == "Snes9x Next"  # same form, loads
    (tmp_path / "snes9x.scan.json").write_text(text.replace(", ", ","))
    with pytest.raises(ConfigError, match="edited by hand; accept the core again"):
        load_core(tmp_path, "snes9x")
    for options in ([], {}):  # null is what says they aren't read
        with pytest.raises(ValueError, match="options is a map of the core's options, or null when they aren't read"):
            StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", options=options)
    with pytest.raises(ValueError, match="library_name is non-empty text"):
        StoredCore("snes9x", CoreSource("u", "master", "c"), "")
    with pytest.raises(ValueError, match="native.nintendo_snes is a frame, not 224"):
        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"nintendo_snes": 224})
    with pytest.raises(ValueError, match="native: a system id is non-empty text, not ''"):
        StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {"": CoreFrame()})
    assert '  "native": {},\n' in dump_core(StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x"))


def test_a_frame_holds_the_options_it_was_read_at_each_at_its_default(tmp_path):
    source, off_on = CoreSource("u", "master", "c"), (("off", None), ("on", None))
    options = {"gx_overscan": CoreOption("Borders", "off", off_on), "gx_aspect": CoreOption("Aspect", "off", off_on)}
    at = {"gx_overscan": "off", "gx_aspect": "off"}
    core = StoredCore("gx", source, "GX", {"md": CoreFrame(Native((320, 224), 1.306), at), "saturn": CoreFrame(None, {"gx_aspect": "off"})}, options)
    save_core(tmp_path, core)
    assert load_core(tmp_path, "gx") == core
    assert (
        '    "md": {"size": [320, 224], "aspect": 1.306, "at": {"gx_aspect": "off", "gx_overscan": "off"}},\n'
        '    "saturn": {"size": null, "aspect": null, "at": {"gx_aspect": "off"}}\n'
    ) in dump_core(core)
    for wrong in ({"gx_overscan": "on"}, {"gx_border": "off"}):  # another value than the default, and no option of the core's
        with pytest.raises(ValueError, match=r"native\.md\.at: 'o\w+' isn't the default of an option gx_"):
            StoredCore("gx", source, "GX", {"md": CoreFrame(None, wrong)}, options)
    with pytest.raises(ValueError, match="a frame's at is for a core whose options are read"):
        StoredCore("gx", source, "GX", {"md": CoreFrame(None, at)})
    with pytest.raises(ValueError, match="at is a map of options, each with its value"):
        CoreFrame(None, {"gx_overscan": True})
    text = (tmp_path / "gx.scan.json").read_text()
    (tmp_path / "gx.scan.json").write_text(text.replace('{"size": null, "aspect": null,', '{"size": null, "aspect": 1.3,'))
    with pytest.raises(ConfigError, match=r"native\.saturn: size is a width and a height"):
        load_core(tmp_path, "gx")


def test_a_cores_options_round_trip_one_per_line(tmp_path):
    options = {
        "snes9x_region": CoreOption("Console Region", "auto", (("auto", "Auto"), ("ntsc", None))),
        "snes9x_cart": CoreOption("Cartridge", "none", (), open=True),
    }
    core = StoredCore("snes9x", CoreSource("u", "master", "c"), "Snes9x", {}, options)
    save_core(tmp_path, core)
    assert load_core(tmp_path, "snes9x") == core
    assert dump_core(core).endswith(
        '  "options": {\n'
        '    "snes9x_cart": {"label": "Cartridge", "default": "none", "values": [], "open": true},\n'
        '    "snes9x_region": {"label": "Console Region", "default": "auto", "values": [["auto", "Auto"], ["ntsc", null]]}\n'
        "  }\n}\n"
    )


def test_the_keys_a_core_makes_as_it_runs_are_held_by_their_patterns(tmp_path):
    source, option = CoreSource("u", "master", "c"), {"arcade_bios": CoreOption("BIOS", None, (), open=True)}
    core = StoredCore("arcade", source, "Arcade", {}, option, {"arcade_*clock*": "each CPU", "arcade_cheat-*": "each cheat"})
    save_core(tmp_path, core)
    assert load_core(tmp_path, "arcade") == core
    assert dump_core(core).endswith(
        '  "options": {\n'
        '    "arcade_bios": {"label": "BIOS", "default": null, "values": [], "open": true}\n'
        "  },\n"
        '  "made_keys": {\n'
        '    "arcade_*clock*": "each CPU",\n'
        '    "arcade_cheat-*": "each cheat"\n'
        "  }\n}\n"
    )
    assert core.made_key("arcade_cheat-1-game") == "each cheat" and core.made_key("arcade_game_clock_2") == "each CPU"
    assert core.made_key("arcade_bios") is None and core.made_key("Arcade_cheat-1") is None and SNES9X.made_key("a") is None
    for made, message in {
        "*": "a pattern is the start of a key and a *, not '*'", "arcade_cheat": "a pattern is the start of a key and a *", "arcade_[ab]*": "a pattern is the start",
        "arcade_b*": "options.arcade_bios is one of made_keys too",
    }.items():
        with pytest.raises(ValueError, match=re.escape(message)):
            StoredCore("arcade", source, "Arcade", {}, option, {made: "each"})
    with pytest.raises(ValueError, match=re.escape("made_keys.arcade_x* is non-empty text")):
        StoredCore("arcade", source, "Arcade", {}, option, {"arcade_x*": ""})
    with pytest.raises(ValueError, match="made_keys is a map of patterns"):
        StoredCore("arcade", source, "Arcade", {}, option, ["arcade_x*"])
    with pytest.raises(ValueError, match="made_keys is for a core whose options are read"):
        StoredCore("arcade", source, "Arcade", {}, None, {"arcade_x*": "each"})


@pytest.mark.parametrize("option, message", [
    (("", "a", (("a", None), ("b", None))), "label is non-empty text"),
    (("A", None, (("a", None), ("b", None))), "default is non-empty text"),
    (("A", "a", (("a", None),)), "two choices or more, its default among them"),
    (("A", "c", (("a", None), ("b", None))), "two choices or more, its default among them"),
    (("A", "a", (("a", None), ("a", "Again"))), "a choice is listed twice"),
    (("A", "a", (("a", 1), ("b", None))), "a choice is its value and its label, or null"),
    (("A", "a", (), "yes"), "open is true or left out"),
    (("A", "", (), True), "default is non-empty text"),
])
def test_an_option_reap_could_not_go_by_is_refused(option, message):
    with pytest.raises(ValueError, match=message):
        CoreOption(*option)


def test_a_native_size_is_two_whole_numbers_and_an_aspect_kept_to_three_places():
    assert Native([320, 224], 1.3061224) == Native((320, 224), 1.306)
    assert native_json(Native((240, 160), 1.5)) == {"size": [240, 160], "aspect": 1.5} and native_json(None) is None
    assert native_from({"size": [240, 160], "aspect": 1.5}, "native") == Native((240, 160), 1.5) and native_from(None, "native") is None
    for size in ((320,), (320, 0), (320.0, 224), (True, 224), "320x224", None):
        with pytest.raises(ValueError, match="size is a width and a height, two whole numbers above 0"):
            Native(size, 1.5)
    for aspect in (0, 0.0004, -1, "4:3", True, float("nan"), float("inf"), None):
        with pytest.raises(ValueError, match="aspect is a finite number above 0, to three places, not "):
            Native((320, 224), aspect)
    with pytest.raises(ValueError, match="native.x: needs aspect"):
        native_from({"size": [240, 160]}, "native.x")
    with pytest.raises(ValueError, match="native.x: size is a width and a height"):
        native_from({"size": 240, "aspect": 1.5}, "native.x")


@pytest.mark.parametrize("body, message", [
    ('{"format": 1,', "snes9x.scan.json: not readable JSON"),
    ('{"format": 2, "core": "snes9x"}', "snes9x.scan.json: format 2 isn't 1; accept the core again"),
    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master"}, "library_name": "Snes9x", "native": {}, "options": null}', "snes9x.scan.json: source: needs commit"),
    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {}, "options": {"a": {"label": "A", "values": []}}}', "snes9x.scan.json: options.a: needs default"),
    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "options": null}', "snes9x.scan.json: needs native"),
    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": {"nintendo_snes": {"size": [256, 224]}}, "options": null}', "snes9x.scan.json: native.nintendo_snes: needs aspect"),
    ('{"format": 1, "core": "snes9x", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "Snes9x", "native": [], "options": null}', "snes9x.scan.json: native: expected a map, not []"),
    ('{"format": 1, "core": "mgba", "source": {"repository": "u", "branch": "master", "commit": "c"}, "library_name": "mGBA", "native": {}, "options": null}', "snes9x.scan.json: it holds mgba's facts, not snes9x's"),
], ids=["not-json", "another-format", "no-commit", "options", "no-native", "half-a-native", "native-a-list", "another-core"])
def test_an_unreadable_core_file_is_a_config_error_naming_it(tmp_path, body, message):
    (tmp_path / "snes9x.scan.json").write_text(body, encoding="utf-8")
    with pytest.raises(ConfigError, match=re.escape(message)):
        load_core(tmp_path, "snes9x")


def test_apps_core_reads_data_cores(tmp_path):
    save_core(tmp_path / "cores", SNES9X)
    apps = Apps(tmp_path / "apps")
    assert apps.core("snes9x").library_name == "Snes9x"
    assert apps.core("mgba") is None
    (tmp_path / "cores" / "snes9x.scan.json").unlink()
    assert apps.core("snes9x") == SNES9X  # loaded once
