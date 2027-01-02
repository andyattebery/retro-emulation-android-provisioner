from dataclasses import replace

from reap.appdata import (
    Alternative, BiosFile, Build, Carried, Command, Facts, Input, Native, Place, Read, Scan, Key, Source, StoredScan, System, Theme, ThemeChoice, Themes,
    ThemeWords, TurnsOff, Written, place_item, key_item, system_item, theme_item,
)
from reap.scan.compare import compare, reproduce

FILE = Place("file", format="ini", keys_from="own", at=(Alternative("app_external", "a.cfg"),))
BUILD = Build("com.example.app", None, 30)


def make_scan(keys, version="1.0", places=None, build=BUILD, where=None, systems=None):
    places = {"a.cfg": FILE} if places is None else places
    facts = Facts(build, version, places, None, tuple(Key("a.cfg", (key,), kind, default) for key, (kind, default) in keys.items()), systems)
    where = where or {}
    for key in keys:
        where.setdefault(key_item("a.cfg", (key,)), f"Config.cpp:{10 + len(key)}")
    for name in places:
        where.setdefault(place_item(name), "Paths.java:3")
    for name in systems or {}:
        where.setdefault(system_item(name), "es_systems.xml:7")
    where.setdefault("build", "build.gradle:9")
    where.setdefault("version", "Manifest.xml:2")
    return Scan(facts, where)


OLD = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")})
STORED = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), OLD.facts)


def test_with_no_stored_scan_a_used_key_the_scan_lacks_is_broken():
    report = compare("app", "v1", "c1c1c1c1", None, OLD, {("a.cfg", ("turbo",)), ("a.cfg", ("vsync",))})
    assert report.broken == ["key a.cfg vsync (not in v1): a mapping uses it"]
    assert report.failed
    assert report.render() == (
        "app v1 (c1c1c1c) against no stored scan\n"
        "  Broken (1):\n"
        "    key a.cfg vsync (not in v1): a mapping uses it"
    )


def test_a_key_a_mapping_sends_you_to_is_broken_when_it_loses_its_label():
    labelled = replace(OLD.facts, keys=tuple(replace(key, label="Speed") if key.key == ("speed",) else key for key in OLD.facts.keys))
    stored, speed = StoredScan("app", STORED.source, labelled), {("a.cfg", ("speed",))}
    report = compare("app", "v2", "c2c2c2c2", stored, OLD, speed, speed)
    assert report.broken == ["key a.cfg speed lost its label (was in v1): a mapping sends you to it"] and report.failed
    assert compare("app", "v2", "c2c2c2c2", stored, OLD, speed).broken == []  # one it writes needs none
    placed = replace(labelled, keys=tuple(replace(key, menu_path=("Settings",)) if key.label else key for key in labelled.keys))
    moved = make_scan({})
    moved = replace(moved, facts=labelled)
    assert compare("app", "v2", "c2c2c2c2", replace(stored, facts=placed), moved, speed, speed).broken == [
        "key a.cfg speed lost its menu_path (was in v1): a mapping sends you to it"]


def test_the_same_facts_from_other_lines_are_no_change():
    moved = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, where={key_item("a.cfg", ("speed",)): "Config.cpp:99"})
    report = compare("app", "v2", "c2c2c2c2", STORED, moved, set())
    assert report.render() == "app v2 (c2c2c2c) against the stored scan (v1)\n  No change."


def test_new_gone_and_changed():
    newer = make_scan({"speed": ("int", "2"), "vsync": ("bool", "true")})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.new == ["key a.cfg vsync (Config.cpp:15)"]
    assert report.gone == ["key a.cfg turbo (was in v1)"]
    assert report.changed == ['key a.cfg speed: default "1" -> "2" (Config.cpp:15)']
    assert not report.failed
    assert "  New (1):\n    key a.cfg vsync (Config.cpp:15)" in report.render()


def test_a_gone_key_that_a_mapping_uses_is_broken():
    newer = make_scan({"speed": ("int", "1")})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, {("a.cfg", ("turbo",))})
    assert report.broken == ["key a.cfg turbo (was in v1): a mapping uses it"]
    assert report.gone == []
    assert report.failed


def test_a_changed_version_or_build_is_reported():
    newer = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, version="1.1", build=Build("com.example.app", None, 33))
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == [
        "build: target_sdk 30 -> 33 (build.gradle:9)",
        'version: "1.0" -> "1.1" (Manifest.xml:2)',
    ]


def test_changed_values_are_json_so_none_and_empty_differ():
    unset = StoredScan(STORED.app, STORED.source, make_scan({"speed": ("int", None), "turbo": ("bool", "false")}).facts)
    empty = make_scan({"speed": ("int", ""), "turbo": ("bool", "false")})
    assert compare("app", "v2", "c2c2c2c2", unset, empty, set()).changed == ['key a.cfg speed: default null -> "" (Config.cpp:15)']
    hotkey = Scan(replace(OLD.facts, input=Input("by_name", "hk")), {**OLD.where, "input": "retroarch.cfg:5"})
    assert compare("app", "v2", "c2c2c2c2", STORED, hotkey, set()).changed == [
        'input: null -> {"autodetect": "by_name", "modifier": "hk"} (retroarch.cfg:5)'
    ]


def test_a_key_whose_place_in_the_apps_menus_moved_is_changed():
    def facts(*menu_path):
        return replace(OLD.facts, keys=(Key("a.cfg", ("speed",), "int", "1", label="Speed", menu_path=menu_path),))

    report = compare("app", "v2", "c2c2c2c2", replace(STORED, facts=facts("Settings", "Video")), Scan(facts("Settings", "System"), OLD.where), set())
    assert report.changed == ['key a.cfg speed: menu_path ["Settings", "Video"] -> ["Settings", "System"] (Config.cpp:15)']


def test_a_changed_place_names_the_fields():
    moved = Place("file", format="ini", keys_from="own", at=(Alternative("shared", "App/a.cfg", "path_access"), Alternative("app_external", "a.cfg")))
    newer = make_scan({"speed": ("int", "1"), "turbo": ("bool", "false")}, places={"a.cfg": moved})
    report = compare("app", "v2", "c2c2c2c2", STORED, newer, set())
    assert report.changed == [
        'place a.cfg: at [{"base": "app_external", "path": "a.cfg", "when": "always"}] -> '
        '[{"base": "shared", "path": "App/a.cfg", "when": "path_access"}, {"base": "app_external", "path": "a.cfg", "when": "always"}] (Paths.java:3)'
    ]


def test_a_new_place_and_a_gone_place():
    newer = make_scan(
        {"speed": ("int", "1"), "turbo": ("bool", "false")},
        places={"a.cfg": FILE, "saves": Place("folder", purpose="saves", at=(Alternative("app_external", "saves"),))},
    )
    assert compare("app", "v2", "c2c2c2c2", STORED, newer, set()).new == ["place saves (Paths.java:3)"]
    older = StoredScan(STORED.app, STORED.source, newer.facts)
    assert compare("app", "v2", "c2c2c2c2", older, OLD, set()).gone == ["place saves (was in v1)"]


def test_systems_new_gone_and_changed():
    before = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64", (Command("A"),)), "gb": System("gb")})
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    after = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64", (Command("B"),)), "gba": System("gba")})
    report = compare("app", "v2", "c2c2c2c2", stored, after, set())
    assert report.new == ["system gba (es_systems.xml:7)"]
    assert report.gone == ["system gb (was in v1)"]
    assert report.changed == [
        'system n64: {"folder": "n64", "commands": [{"label": "A"}]} -> {"folder": "n64", "commands": [{"label": "B"}]} (es_systems.xml:7)'
    ]
    assert not report.failed


def test_themes_new_gone_and_changed():
    def scan(own, **bundled):
        made = make_scan({"speed": ("int", "1")})
        themes = Themes("linear", ("themes-list",), ThemeWords(own, ("systemToSystem",), ("medium",), ("16:9",)), "https://example.invalid/list.git", bundled)
        return replace(made, facts=replace(made.facts, themes=themes), where={theme_item(name): f"{name}/capabilities.xml" for name in bundled})

    old = scan(("slide",), linear=Theme((ThemeChoice("grid"),), ("dark",)), slate=Theme())
    stored = StoredScan("app", STORED.source, old.facts)
    assert compare("app", "v2", "c2c2c2c2", stored, old, set()).render().endswith("No change.")
    report = compare("app", "v2", "c2c2c2c2", stored, scan(("slide", "fade"), linear=Theme((ThemeChoice("grid"),), ("dark", "light")), modern=Theme()), set())
    assert report.new == ["theme modern (modern/capabilities.xml)"] and report.gone == ["theme slate (was in v1)"] and not report.failed
    assert report.changed == [
        'themes: own_transitions ["slide"] -> ["slide", "fade"]',
        'theme linear: color_schemes ["dark"] -> ["dark", "light"] (linear/capabilities.xml)',
    ]


def test_the_counts_line_mentions_systems():
    scan = make_scan({"speed": ("int", "1")}, systems={"n64": System("n64"), "gb": System("gb")})
    report = compare("app", "v1", "c1c1c1c1", None, scan, set())
    assert report.render() == (
        "app v1 (c1c1c1c) against no stored scan\n"
        "  No stored scan yet: 1 key in 1 place, with 2 systems. Accept to store them."
    )


def test_changed_written_as_per_game_and_keeps_foreign_are_reported():
    before = make_scan({"speed": ("int", "1")})
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    flagged = Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("app_external", "a.cfg"),))
    game = Place("file", format="ini", keys_from="a.cfg", takes="per_game", scope="game", layering="stack", at=(Alternative("app_external", "{game_id}.cfg"),))
    after = Scan(
        Facts(BUILD, "1.0", {"a.cfg": flagged, "game": game}, None, (Key("a.cfg", ("speed",), "int", "1", per_game=True),)),
        {key_item("a.cfg", ("speed",)): "Config.cpp:15", place_item("a.cfg"): "Paths.java:3", place_item("game"): "Paths.java:4", "build": "b:1", "version": "v:1"},
    )
    report = compare("app", "v2", "c2c2c2c2", stored, after, set())
    assert report.new == ["place game (Paths.java:4)"]
    assert report.changed == [
        "key a.cfg speed: per_game null -> true (Config.cpp:15)",
        "place a.cfg: keeps_foreign null -> true (Paths.java:3)",
    ]
    styled = Scan(
        Facts(BUILD, "1.0", {"a.cfg": FILE}, None, (Key("a.cfg", ("speed",), "enum", "1", values=(("1", "one"),), written_as="{value} ({label})"),)),
        {key_item("a.cfg", ("speed",)): "Config.cpp:16", place_item("a.cfg"): "Paths.java:3", "build": "b:1", "version": "v:1"},
    )
    report = compare("app", "v2", "c2c2c2c2", stored, styled, set())
    assert report.changed == ['key a.cfg speed: type "int" -> "enum", values null -> [{"value": "1", "label": "one"}], written_as null -> "{value} ({label})" (Config.cpp:16)']


def test_a_choice_held_otherwise_and_a_number_shown_in_another_unit_are_reported():
    def scan(**more):
        keys = (Key("a.cfg", ("speed",), "enum", "1", values=(("1", None),), held_as=more.get("held_as")), Key("a.cfg", ("timer",), "int", label="After", scale=more.get("scale")))
        return Scan(Facts(BUILD, "1.0", {"a.cfg": FILE}, None, keys))

    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), scan().facts)
    assert compare("app", "v2", "c2c2c2c2", stored, scan(held_as="int", scale=1000), set()).changed == [
        'key a.cfg speed: held_as null -> "int"', "key a.cfg timer: scale null -> 1000"]


def test_a_changed_takes_is_reported():
    game = Place("file", format="ini", keys_from="a.cfg", takes="all", scope="game", layering="stack", at=(Alternative("app_external", "{game_id}.cfg"),))
    where = {key_item("a.cfg", ("speed",)): "Config.cpp:15", place_item("a.cfg"): "Paths.java:3", place_item("game"): "Paths.java:4", "build": "b:1", "version": "v:1"}
    before = Scan(Facts(BUILD, "1.0", {"a.cfg": FILE, "game": game}, None, (Key("a.cfg", ("speed",), "int", "1"),)), where)
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    subset = replace(game, takes="per_game")
    after = Scan(Facts(BUILD, "1.0", {"a.cfg": FILE, "game": subset}, None, (Key("a.cfg", ("speed",), "int", "1", per_game=True),)), where)
    assert compare("app", "v2", "c2c2c2c2", stored, after, set()).changed == [
        "key a.cfg speed: per_game null -> true (Config.cpp:15)",
        'place game: takes "all" -> "per_game" (Paths.java:4)',
    ]


def test_a_changed_holds_is_reported():
    ds = Place("folder", purpose="bios", at=(Alternative("none"),), holds=(BiosFile("bios7.bin", (16384,)),))
    where = {key_item("a.cfg", ("speed",)): "Config.cpp:15", place_item("a.cfg"): "Paths.java:3", place_item("bios_ds"): "Verifier.kt:9", "build": "b:1", "version": "v:1"}
    before = Scan(Facts(BUILD, "1.0", {"a.cfg": FILE, "bios_ds": ds}, None, (Key("a.cfg", ("speed",), "int", "1"),)), where)
    stored = StoredScan("app", Source("https://example.invalid/app.git", "v1", "c1c1c1c1"), before.facts)
    grown = replace(ds, holds=(BiosFile("bios7.bin", (16384,)), BiosFile("bios9.bin", (4096,))))
    after = Scan(Facts(BUILD, "1.0", {"a.cfg": FILE, "bios_ds": grown}, None, (Key("a.cfg", ("speed",), "int", "1"),)), where)
    assert compare("app", "v2", "c2c2c2c2", stored, after, set()).changed == [
        'place bios_ds: holds [{"name": "bios7.bin", "sizes": [16384]}] -> [{"name": "bios7.bin", "sizes": [16384]}, {"name": "bios9.bin", "sizes": [4096]}] (Verifier.kt:9)',
    ]


def test_how_a_settings_copy_is_asked_for_is_compared():
    def places(*steps):
        return {"a.cfg": FILE, "copy": Place("file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried("a.cfg", ()),), read=Read("asked", steps))}

    stored = StoredScan("app", STORED.source, make_scan({"speed": ("int", "1")}, places=places("Settings", "Import")).facts)
    report = compare("app", "v2", "c2c2c2c2", stored, make_scan({"speed": ("int", "1")}, places=places("Settings", "Restore")), set())
    assert report.changed == ['place copy: read {"when": "asked", "steps": ["Settings", "Import"]} -> {"when": "asked", "steps": ["Settings", "Restore"]} (Paths.java:3)']


def test_what_a_settings_copy_carries_and_when_it_is_written_are_compared():
    copy = Place("file", format="json", keys_from="carried", at=(Alternative("app_external", "copy.json"),), carries=(Carried("a.cfg", ("global",)),), written=Written("always"))
    old = make_scan({"speed": ("int", "1")}, places={"a.cfg": FILE, "copy.json": copy})
    stored = StoredScan("app", STORED.source, old.facts)
    moved = replace(copy, carries=(Carried("a.cfg", ("all",)),), written=None)
    new = make_scan({"speed": ("int", "1")}, places={"a.cfg": FILE, "copy.json": moved})
    assert compare("app", "v2", "c2c2c2c2", stored, new, set()).changed == [
        'place copy.json: carries [{"file": "a.cfg", "under": ["global"]}] -> [{"file": "a.cfg", "under": ["all"]}], written {"when": "always"} -> null (Paths.java:3)',
    ]


def test_when_the_app_makes_a_file_is_compared():
    old = make_scan({"speed": ("int", "1")}, places={"a.cfg": FILE})
    new = make_scan({"speed": ("int", "1")}, places={"a.cfg": replace(FILE, made="on_save")})
    assert compare("app", "v2", "c2c2c2c2", StoredScan("app", STORED.source, old.facts), new, set()).changed == [
        'place a.cfg: made null -> "on_save" (Paths.java:3)',
    ]


def test_what_the_app_turns_off_in_an_entry_is_compared():
    def places(**with_):
        return {"a.cfg": FILE, "list": Place("folder", at=(Alternative("app_external", "list"),), turns_off=TurnsOff("detect", with_))}

    stored = StoredScan("app", STORED.source, make_scan({"speed": ("int", "1")}, places=places()).facts)
    (line,) = compare("app", "v2", "c2c2c2c2", stored, make_scan({"speed": ("int", "1")}, places=places(by_code=False)), set()).changed
    assert line.startswith("place list: turns_off") and "by_code" in line


def test_a_changed_1x_size_is_changed():
    before = replace(OLD.facts, native=Native((480, 272), 1.765))
    after = replace(OLD, facts=replace(OLD.facts, native=Native((480, 272), 1.778)), where={**OLD.where, "native": "Screen.cpp:416"})
    stored = replace(STORED, facts=before)
    assert compare("app", "v2", "c2c2c2c2", stored, after, set()).changed == ["native: aspect 1.765 -> 1.778 (Screen.cpp:416)"]
    assert compare("app", "v2", "c2c2c2c2", STORED, after, set()).changed == ["native: null -> size [480, 272], aspect 1.778 (Screen.cpp:416)"]
    assert reproduce(stored, after) != [] and reproduce(stored, replace(OLD, facts=before)) == []


def test_a_choice_a_mapping_sends_you_to_is_broken_when_its_values_are_gone():
    choice = Key("a.cfg", ("speed",), "enum", "1", values=(("1", "Slow"), ("2", "Fast")), label="Speed")
    stored = StoredScan("app", STORED.source, replace(OLD.facts, keys=(choice,)))
    bare = replace(OLD, facts=replace(OLD.facts, keys=(replace(choice, type="int", values=None),)))
    speed = {("a.cfg", ("speed",))}
    assert compare("app", "v2", "c2c2c2c2", stored, bare, speed, speed).broken == [
        "key a.cfg speed lost its values (was in v1): a mapping sends you to it"]
