import json

import pytest

from reap.appdata import (
    Alternative,
    Build,
    Mover,
    Condition,
    Input,
    Facts,
    ListRule,
    Mapping,
    Place,
    Reviewed,
    Scan,
    Key,
    Source,
    StoredScan,
    dump_stored,
    load_mapping,
    load_stored,
    place_item,
    save_reviewed,
    save_stored,
    key_item,
)
from reap.errors import ConfigError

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
        scope="core",
        layering="first",
        at=(
            Alternative(
                "config", "{library_name}/{library_name}.opt", "key", if_=(Condition(CFG, ("global_core_options",), "false"),)
            ),
        ),
    ),
}
KEYS = (
    Key(CFG, ("video_smooth",), "bool", "false"),
    Key(CFG, ("aspect_ratio_index",), "enum", "22", values=(("0", "4:3"), ("22", "Core provided"))),
    Key(CFG, ("input_player1_a_btn",), "button"),
    Key(CFG, ("cheevos_password",), "string", secret=True),
    Key(CFG, ("savefile_directory",), "path"),
    Key(CFG, ("rgui_config_directory",), "path"),
    Key(CFG, ("global_core_options",), "bool", "false"),
)
FACTS = Facts(Build("com.retroarch.aarch64", "aarch64", 28), "1.22.2", PLACES, Input("by_name", "input_enable_hotkey"), KEYS)
COMMIT = "69a4f0ea1e8aaf442ae4858f2e7f2b31a1776576"
SOURCE = Source("https://github.com/libretro/RetroArch.git", "v1.22.2", COMMIT)
STORED = StoredScan("retroarch", SOURCE, FACTS)


def test_a_stored_scan_round_trips(tmp_path):
    save_stored(tmp_path, STORED)
    assert load_stored(tmp_path, "retroarch") == STORED


def test_the_stored_scan_is_laid_out_for_diffs():
    text = dump_stored(STORED)
    lines = text.splitlines()
    assert lines[:3] == ["{", '  "format": 1,', '  "app": "retroarch",']
    assert '    {"file": "retroarch.cfg", "key": ["cheevos_password"], "type": "string", "secret": true},' in lines
    assert '    {"file": "retroarch.cfg", "key": ["video_smooth"], "type": "bool", "default": "false"}' in lines
    assert (
        '    "core_options": {"kind": "file", "format": "retroarch_cfg", "keys_from": "cores", "scope": "core", "layering": "first", '
        '"at": [{"base": "config", "path": "{library_name}/{library_name}.opt", "when": "key", '
        '"if": [{"file": "retroarch.cfg", "key": ["global_core_options"], "is": "false"}]}], "moved_by": []},'
    ) in lines
    places = [line.split('"')[1] for line in lines if line.startswith('    "')]
    assert places == sorted(places)
    keys = [json.loads(line.rstrip(",")) for line in lines if line.startswith("    {")]
    assert [k["key"] for k in keys] == sorted(k["key"] for k in keys)
    data = json.loads(text)
    assert list(data) == ["format", "app", "build", "source", "version", "places", "input", "keys"]
    assert data["source"]["commit"] == COMMIT
    assert "where" not in text
    assert dump_stored(STORED) == text


def test_a_missing_stored_scan_is_none(tmp_path):
    assert load_stored(tmp_path, "retroarch") is None


def test_an_unreadable_stored_scan_is_a_config_error(tmp_path):
    (tmp_path / "retroarch.scan.json").write_text("{", encoding="utf-8")
    with pytest.raises(ConfigError, match="retroarch.scan.json: not a readable stored scan"):
        load_stored(tmp_path, "retroarch")


def test_a_stored_scan_that_isnt_what_accept_writes_is_refused(tmp_path):
    path = tmp_path / "retroarch.scan.json"
    path.write_text(json.dumps(json.loads(dump_stored(STORED)), indent=2), encoding="utf-8")
    with pytest.raises(ConfigError, match="not exactly what accept writes, so it was edited by hand; accept the app again"):
        load_stored(tmp_path, "retroarch")


def test_another_format_version_is_refused(tmp_path):
    path = tmp_path / "retroarch.scan.json"
    path.write_text(dump_stored(STORED).replace('"format": 1', '"format": 2'), encoding="utf-8")
    with pytest.raises(ConfigError, match="format 2.*accept"):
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


def test_cross_references_are_checked():
    file = {CFG: PLACES[CFG]}
    with pytest.raises(ValueError, match="key nowhere.cfg video_smooth: nowhere.cfg isn't a file place"):
        Facts(FACTS.build, "1", file, None, (Key("nowhere.cfg", ("video_smooth",), "bool"),))
    with pytest.raises(ValueError, match="place saves: base nowhere"):
        Facts(FACTS.build, "1", {**file, "saves": Place("folder", at=(Alternative("nowhere", "saves"),))}, None, ())
    with pytest.raises(ValueError, match="place x: keys_from core_remap"):
        Facts(FACTS.build, "1", {**file, "x": Place("file", format="ini", keys_from="core_remap")}, None, ())
    with pytest.raises(ValueError, match="listed twice"):
        Facts(FACTS.build, "1", file, None, (Key(CFG, ("a",), "int"), Key(CFG, ("a",), "bool")))
    with pytest.raises(ValueError, match="takes core_options's keys from cores"):
        Facts(FACTS.build, "1", PLACES, None, (Key("core_options", ("x",), "int"),))


def test_items_name_where_entries():
    assert key_item(CFG, ("General", "ISOPath{n}")) == "key retroarch.cfg General/ISOPath{n}"
    assert place_item("data") == "place data"
    scan = Scan(FACTS, {key_item(CFG, ("video_smooth",)): "configuration.c:1896"})
    assert scan.where[key_item(CFG, ("video_smooth",))] == "configuration.c:1896"


def test_uses_lists_file_routes_only(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "reviewed: {release: v1.22.2, commit: abc, version: '1.22.2'}\n"
        "settings:\n"
        "  hotkeys.save_state: {route: file, file: retroarch.cfg, key: [input_save_state_btn], encoder: keycode}\n"
        "  folders.roms: {route: file, file: config.ini, key: [General, 'ISOPath{n}']}\n"
        "  controls.layout: {route: by_hand, where: Settings > Controls}\n",
        encoding="utf-8",
    )
    mapping = load_mapping(tmp_path, "retroarch")
    assert mapping.reviewed == Reviewed("v1.22.2", "abc", "1.22.2")
    assert mapping.uses() == {("retroarch.cfg", ("input_save_state_btn",)), ("config.ini", ("General", "ISOPath{n}"))}


def test_a_one_key_path_may_be_a_string(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg, key: input_menu_toggle_btn}\n", encoding="utf-8"
    )
    assert load_mapping(tmp_path, "retroarch").uses() == {("retroarch.cfg", ("input_menu_toggle_btn",))}


def test_a_file_route_without_a_key_is_refused(tmp_path):
    (tmp_path / "retroarch.yaml").write_text(
        "settings:\n  hotkeys.menu: {route: file, file: retroarch.cfg}\n", encoding="utf-8"
    )
    with pytest.raises(ConfigError, match="settings.hotkeys.menu: a file route needs file and key"):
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
        "  hotkeys.modifier: {route: file, file: retroarch.cfg, key: [input_enable_hotkey_btn]}\n",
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
