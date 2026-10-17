"""RetroArch's scanner: its places and their keys, read from RetroArch's source.

At the release's commit it reads:
- configuration.c: every retroarch.cfg key (SETTING_* lines), every bind (input_config_bind_map) in each
  form, its labels included, the per-player keys, the keys read or written by name; the override and remap
  places; the remap files' keys;
- config.def.h: defaults, where a DEFAULT_* macro has exactly one plain definition;
- UserPreferences.java: where retroarch.cfg lives;
- platform_unix.c: the data folder and the folders under it, and the launcher's extras;
- runloop.c: the core option places;
- AndroidManifest.xml and build.gradle: the build and the version.

Places are facts the code states in one spot each. The scanner finds that spot, checks the tokens it relies
on, and raises ScanError when they've moved, so a reshaped release is a scanner problem and never a silent
change (docs/topics/scanning.md#building-or-fixing-a-scanner). The key families are checked the same way: no
binds, a bind label its reader no longer builds, no defaults, a SETTING_ line it can't read, or key strings of
another count is a ScanError, not a set of keys gone.
"""

from __future__ import annotations

import re

from reap.appdata import Alternative, Build, Mover, Condition, Input, Facts, Place, Scan, Key, place_item, key_item
from reap.errors import ScanError
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, highest_tag
from reap.scan.tree import Tree

SOURCE = "https://github.com/libretro/RetroArch.git"
BEYOND = (
    "the keys inside core option files: each core's, from the cores' stored scans",
    "files RetroArch writes under its data folder that hold no retroarch.cfg key: playlists, input autoconfig profiles, shader presets, cheats",
    "the Android frontend's private SharedPreferences: the scanner names only global_config_enable there, as what moves retroarch.cfg",
)
CONFIG = "configuration.c"
DEFAULTS = "config.def.h"
PREFERENCES = "pkg/android/phoenix-common/src/com/retroarch/browser/preferences/util/UserPreferences.java"
PLATFORM = "frontend/drivers/platform_unix.c"
RUNLOOP = "runloop.c"
MANIFEST = "pkg/android/phoenix/AndroidManifest.xml"
GRADLE = "pkg/android/phoenix/build.gradle"
FLAVOR = "aarch64"  # the build reap installs (docs/topics/retroarch.md#which-retroarch)
CFG = "retroarch.cfg"
REMAP = "core_remap"
PLAYERS = 16  # MAX_USERS
FIRST_CUSTOM_BIND = 16  # RARCH_FIRST_CUSTOM_BIND: the digital binds before the analog ones
FMT = "retroarch_cfg"

_TYPES = {"BOOL": "bool", "FLOAT": "float", "INT": "int", "UINT": "int", "SIZE": "int", "PATH": "path", "ARRAY": "string"}
_SETTING = re.compile(r'^\s*SETTING_(BOOL|FLOAT|INT|UINT|SIZE|PATH|ARRAY)\(\s*"([^"]+)"\s*,([^;]*)\)\s*;')
_ANY_SETTING = re.compile(r'^\s*SETTING_\w+\(\s*"')  # a SETTING_ line naming a key, which _SETTING must read
_BIND = re.compile(r"^\s*DECLARE_BIND\(\s*(\w+)\s*,")
_META_BIND = re.compile(r"^\s*DECLARE_META_BIND\(\s*\d+\s*,\s*(\w+)\s*,")
_BIND_FORMS = {"": "keyboard_key", "_btn": "button", "_axis": "axis", "_mbtn": "mouse_button"}
# The label forms, and the function that reads each. Loading retroarch.cfg reads every bind through them
# (config_read_keybinds_conf, in input/input_driver.c), and nothing writes them.
_LABEL_FORMS = {"input_config_parse_joy_button": "btn_label", "input_config_parse_joy_axis": "axis_label"}
_SUFFIX = re.compile(r'strlcpy\(\w+\s*\+\s*_len\s*,\s*"_([a-z0-9_]+)"')
_FAMILY = re.compile(r'strlcpy\(\w+\s*,\s*"([a-z0-9_]+_p)"')
_NOT_PLAYER_KEYS = {"btn", "axis", "mbtn", "key", "stk"}  # binds, and the remap files' keys
_DIRECT = re.compile(r'config_(get|set)_([a-z0-9_]+)\(\s*\w+\s*,\s*"([a-z0-9_]+)"')
_CALL_TYPES = {"bool": "bool", "int": "int", "uint": "int", "uint64": "int", "float": "float", "hex": "hex", "path": "path"}
_OTHER_FILES = ("remap", "autoconf", "salamander")  # code that reads or writes a file other than retroarch.cfg
_KIND = re.compile(r"(?:config_(?:set|get)_|CONFIG_GET_|SETTING_)(int|uint|uint64|bool|float|string|path|array)", re.IGNORECASE)
_FUNCTION = re.compile(r"^[A-Za-z_][\w \t\*]*?\b(\w+)\s*\([^;]*$")
_DEFINE = re.compile(r"^\s*#\s*define\s+(DEFAULT_\w+)\s+(.+?)\s*$")
_LITERAL = re.compile(r'^(true|false|-?\d+(?:\.\d+)?f?|"[^"]*")$')
_SECRET = re.compile(r"_(password|token|stream_key|username)$")
_TARGET = re.compile(r"^\s*targetSdkVersion\s+(\d+)")
_SUFFIX_ID = re.compile(r"^\s*applicationIdSuffix\s+'([^']+)'")
_VERSION = re.compile(r'android:versionName="([^"]+)"')
_PACKAGE = re.compile(r'\bpackage="([^"]+)"')
_KEY_STRINGS = re.compile(r"key_strings\[RARCH_FIRST_CUSTOM_BIND\s*\+\s*(\d+)\]")
_REMAP_SUFFIX = re.compile(r'strlcpy\((s\d)\s*\+\s*_len\s*,\s*"_([a-z]+)"')
_FOLDER = re.compile(
    r'fill_pathname_join\(g_defaults\.dirs\[(DEFAULT_DIR_\w+)\],\s*(parent_path|g_defaults\.dirs\[DEFAULT_DIR_MENU_CONFIG\]),\s*"([^"]+)"'
)
# the folders under the data folder: their macro, reap's name, their purpose, and the key that moves them
_FOLDERS = {
    "DEFAULT_DIR_SRAM": ("saves", "saves", "savefile_directory"),
    "DEFAULT_DIR_SAVESTATE": ("states", "states", "savestate_directory"),
    "DEFAULT_DIR_SYSTEM": ("bios", "bios", "system_directory"),
    "DEFAULT_DIR_MENU_CONFIG": ("config", None, "rgui_config_directory"),
    "DEFAULT_DIR_REMAP": ("remaps", None, "input_remapping_directory"),
}
_BASES = {"parent_path": "data", "g_defaults.dirs[DEFAULT_DIR_MENU_CONFIG]": "config"}

Found = dict[str, tuple[str, str | None, str]]  # key -> (type, default, where)


def newest(cache: GitCache) -> Release:
    """The highest vN.N.N tag: the buildbot's stable folder builds each tagged release."""
    return highest_tag(cache, SOURCE, r"v(\d+)\.(\d+)\.(\d+)")


def is_secret(key: str) -> bool:
    """A password, token, stream key or user name, matched by whole suffix: netplay_show_passworded isn't one."""
    return _SECRET.search(key) is not None


def scan(tree: Tree) -> Scan:
    read = tree.read
    config = read(CONFIG).splitlines()
    cfg: Found = {}
    _key_lines(config, _defaults(read(DEFAULTS).splitlines()), cfg)
    binds, meta = _binds(config, cfg)
    _other_keys(config, cfg)
    if not cfg:
        raise ScanError(f"{CONFIG}: no keys found")
    if not binds:
        raise ScanError(f"{CONFIG}: no DECLARE_BIND lines, which the player binds are read from")
    remap: Found = {}
    _remap_keys(config, remap)
    where: dict[str, str] = {}
    keys = []
    for file, found in ((CFG, cfg), (REMAP, remap)):
        for key, (kind, default, line) in found.items():
            keys.append(Key(file, (key,), kind, default, secret=is_secret(key)))
            where[key_item(file, (key,))] = line
    platform = read(PLATFORM).splitlines()
    manifest = read(MANIFEST).splitlines()
    places: dict[str, Place] = {}
    _data_folder(platform, places, where)
    _config_file(read(PREFERENCES).splitlines(), platform, places, where)
    _folders(platform, cfg, places, where)
    _overrides(config, cfg, places, where)
    _remaps(config, cfg, places, where)
    _core_options(read(RUNLOOP).splitlines(), cfg, places, where)
    build, build_where = _build(manifest, read(GRADLE).splitlines())
    where["build"] = build_where
    version, where["version"] = _version(manifest)
    input, where["input"] = _input(cfg, meta)
    return Scan(Facts(build, version, places, input, tuple(keys)), where)


# --- keys --------------------------------------------------------------------------------------------


def _first(lines: list[str], text: str) -> int | None:
    return next((number for number, line in enumerate(lines, 1) if text in line), None)


def _plain(literal: str) -> str:
    """A C literal as a stored default: "abc" -> abc, 1.5f -> 1.5."""
    if literal.startswith('"'):
        return literal[1:-1]
    if literal.endswith("f") and literal not in ("true", "false"):
        return literal[:-1]
    return literal


def _defaults(lines: list[str]) -> dict[str, str]:
    """DEFAULT_* macros defined exactly once, as a plain literal. Ones defined once per platform are left out."""
    seen: dict[str, list[str]] = {}
    for line in lines:
        match = _DEFINE.match(line)
        if match:
            seen.setdefault(match.group(1), []).append(match.group(2))
    defaults = {name: _plain(values[0]) for name, values in seen.items() if len(values) == 1 and _LITERAL.match(values[0])}
    if not defaults:
        raise ScanError(f"{DEFAULTS}: no DEFAULT_* macro defined once as a plain value")
    return defaults


def _key_lines(lines: list[str], defaults: dict[str, str], found: Found) -> None:
    for number, line in enumerate(lines, 1):
        match = _SETTING.match(line)
        if not match:
            if _ANY_SETTING.match(line):
                raise ScanError(f"{CONFIG}:{number}: can't read this SETTING_ line (a type it doesn't know, or wrapped over lines)")
            continue
        if match.group(2) in found:
            continue  # a key defined twice, under different #ifs: the first one counts
        kind, key, rest = match.groups()
        args = [arg.strip() for arg in rest.split(",")]
        default = None
        if len(args) >= 3:
            if _LITERAL.match(args[2]):
                default = _plain(args[2])
            elif args[2] in defaults:
                default = defaults[args[2]]
        found[key] = (_TYPES[kind], default, f"{CONFIG}:{number}")


def _binds(lines: list[str], found: Found) -> tuple[dict[str, int], dict[str, int]]:
    """Every player bind, for players 1-16, and every hotkey (player 1 only, prefix "input"), in each form. Returns
    each one's base and line: the player binds, then the hotkeys."""
    binds: dict[str, int] = {}
    meta: dict[str, int] = {}
    for number, line in enumerate(lines, 1):
        if match := _BIND.match(line):
            binds.setdefault(match.group(1), number)
        elif match := _META_BIND.match(line):
            meta.setdefault(match.group(1), number)
    if not binds:
        return binds, meta  # scan() reports it, once it has checked for any keys at all
    forms = {**_BIND_FORMS, **_label_forms(lines)}
    for base, number in binds.items():
        for player in range(1, PLAYERS + 1):
            for form, kind in forms.items():
                found.setdefault(f"input_player{player}_{base}{form}", (kind, None, f"{CONFIG}:{number}"))
    for base, number in meta.items():
        for form, kind in forms.items():
            found.setdefault(f"input_{base}{form}", (kind, None, f"{CONFIG}:{number}"))
    return binds, meta


def _label_forms(lines: list[str]) -> dict[str, str]:
    """A bind's label forms, which hold text: each is read by its own function, checked here."""
    forms = {}
    for function, form in _LABEL_FORMS.items():
        _line, body = _body(lines, function, CONFIG)
        if f'"{form}"' not in "\n".join(body):
            raise ScanError(f"{CONFIG}: {function} no longer reads the {form} form")
        forms[f"_{form}"] = "string"
    return forms


def _kind(lines: list[str], index: int) -> str:
    """The type of the config read or write within the next six lines."""
    for line in lines[index + 1 : index + 7]:
        match = _KIND.search(line)
        if match:
            kind = match.group(1).lower()
            if kind in ("int", "uint", "uint64"):
                return "int"
            return kind if kind in ("bool", "float") else "string"
    return "string"


def _functions(lines: list[str]) -> list[tuple[str, int]]:
    """(name, index) of every top-level function definition, in order."""
    out = []
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                out.append((match.group(1), index))
    return out


def _body(lines: list[str], name: str, file: str) -> tuple[int, list[str]]:
    """The 1-based line of a top-level function's definition, and its lines up to the next function."""
    functions = _functions(lines)
    for position, (found, index) in enumerate(functions):
        if found == name:
            end = functions[position + 1][1] if position + 1 < len(functions) else len(lines)
            return index + 1, lines[index:end]
    raise ScanError(f"{file}: no function {name}, which the scanner reads")


def _other_keys(lines: list[str], found: Found) -> None:
    """Keys that aren't SETTING_* lines:
    - ones a loop builds for each player (input_player<N>_<suffix>) or port (<name>_p<N>);
    - ones read or written by name in direct config_get_*/config_set_* calls.
    A read call's type wins, because a write stores a boolean as a string. Code for other files (remaps,
    autoconfig profiles, the salamander config) is left out."""
    function = ""
    direct: dict[str, list[tuple[str, str, int]]] = {}
    for index, line in enumerate(lines):
        if line[:1].isalpha() or line[:1] == "_":
            match = _FUNCTION.match(line)
            if match:
                function = match.group(1)
        if any(word in function for word in _OTHER_FILES):
            continue
        where = f"{CONFIG}:{index + 1}"
        for suffix in _SUFFIX.findall(line):
            if suffix not in _NOT_PLAYER_KEYS:
                kind = _kind(lines, index)
                for player in range(1, PLAYERS + 1):
                    found.setdefault(f"input_player{player}_{suffix}", (kind, None, where))
        for family in _FAMILY.findall(line):
            kind = _kind(lines, index)
            for port in range(1, PLAYERS + 1):
                found.setdefault(f"{family}{port}", (kind, None, where))
        for verb, kind, key in _DIRECT.findall(line):
            direct.setdefault(key, []).append((verb, kind, index + 1))
    for key, calls in direct.items():
        _verb, kind, number = next((call for call in calls if call[0] == "get"), calls[0])
        found.setdefault(key, (_CALL_TYPES.get(kind, "string"), None, f"{CONFIG}:{number}"))


def _remap_keys(lines: list[str], found: Found) -> None:
    """The keys of a remap file, from input_remapping_save_file: per player, the digital key strings with _btn
    and _key, the analog ones with _stk and _key, the device, the analog d-pad mode and the port; then the
    turbo keys, written once."""
    start, body = _body(lines, "input_remapping_save_file", CONFIG)
    strings_at = next((i for i, line in enumerate(body) if "key_strings[" in line), None)
    if strings_at is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file has no key_strings")
    declared = _KEY_STRINGS.search(body[strings_at])
    if declared is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file's key_strings isn't declared as [RARCH_FIRST_CUSTOM_BIND + N]")
    end = next((i for i in range(strings_at, len(body)) if "};" in body[i]), None)
    if end is None:
        raise ScanError(f"{CONFIG}: input_remapping_save_file's key_strings never closes")
    strings = re.findall(r'"([^"]+)"', "\n".join(body[strings_at : end + 1]))
    suffixes = {var: suffix for var, suffix in _REMAP_SUFFIX.findall("\n".join(body))}
    if sorted(suffixes.values()) != ["btn", "key", "stk"]:
        raise ScanError(f"{CONFIG}: the remap key suffixes changed shape in input_remapping_save_file")
    analog = int(declared.group(1))
    if len(strings) != FIRST_CUSTOM_BIND + analog:
        raise ScanError(
            f"{CONFIG}: input_remapping_save_file's key_strings has {len(strings)} strings, "
            f"not RARCH_FIRST_CUSTOM_BIND ({FIRST_CUSTOM_BIND}) + {analog}"
        )
    where = f"{CONFIG}:{start + strings_at}"
    singles = {}
    for literal, template in (
        ('"input_libretro_device_p"', "input_libretro_device_p{n}"),
        ('"_analog_dpad_mode"', "input_player{n}_analog_dpad_mode"),
        ('"input_remap_port_p"', "input_remap_port_p{n}"),
    ):
        at = next((i for i, line in enumerate(body) if literal in line), None)
        if at is None:
            raise ScanError(f"{CONFIG}: input_remapping_save_file no longer writes {literal}")
        singles[template] = f"{CONFIG}:{start + at}"
    for player in range(1, PLAYERS + 1):
        for string in strings[:FIRST_CUSTOM_BIND]:
            for suffix in ("btn", "key"):
                found[f"input_player{player}_{suffix}_{string}"] = ("int", None, where)
        for string in strings[FIRST_CUSTOM_BIND:]:
            for suffix in ("stk", "key"):
                found[f"input_player{player}_{suffix}_{string}"] = ("int", None, where)
        for template, line in singles.items():
            found[template.format(n=player)] = ("int", None, line)
    for offset, line in enumerate(body):
        for verb, kind, key in _DIRECT.findall(line):
            if verb == "set":
                literal_bool = '? "true" : "false"' in line
                found.setdefault(key, ("bool" if literal_bool else _CALL_TYPES.get(kind, "string"), None, f"{CONFIG}:{start + offset}"))


# --- places ------------------------------------------------------------------------------------------


def _require(cfg: Found, key: str) -> tuple[str, ...]:
    if key not in cfg:
        raise ScanError(f"{CONFIG}: {key} isn't a key, and a place's mover or condition needs it")
    return (key,)


def _on(cfg: Found, key: str, value: str) -> Condition:
    return Condition(CFG, _require(cfg, key), value)


def _data_folder(platform: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """<storage>/RetroArch when shared storage is writable by path, the app's own external folder when only
    that is, and the private app folder as a fallback. Its launcher passes the first two as extras."""
    switch = _first(platform, "switch (storage_permissions)")
    if switch is None:
        raise ScanError(f"{PLATFORM}: can't find RetroArch's data folder (no switch (storage_permissions))")
    block = "\n".join(platform[switch : switch + 24])
    for token in ("INTERNAL_STORAGE_APPDIR_WRITABLE", "INTERNAL_STORAGE_NOT_WRITABLE", "INTERNAL_STORAGE_WRITABLE", '"RetroArch"'):
        if token not in block:
            raise ScanError(f"{PLATFORM}: the storage switch no longer has {token}")
    moved_by = []
    for extra in ("SDCARD", "EXTERNAL"):
        if _first(platform, f'"{extra}"') is None:
            raise ScanError(f"{PLATFORM}: the launcher extra {extra} is gone")
        moved_by.append(Mover("launcher", name=extra))
    places["data"] = Place(
        "folder",
        purpose="data",
        at=(Alternative("shared", "RetroArch", "path_access"), Alternative("app_external"), Alternative("private", when="fallback")),
        moved_by=tuple(moved_by),
    )
    where[place_item("data")] = f"{PLATFORM}:{switch}"


def _config_file(preferences: list[str], platform: list[str], places: dict[str, Place], where: dict[str, str]) -> None:
    """RetroArch uses the config file its launcher passes as CONFIGFILE. Its own launcher passes
    getExternalFilesDir(null)/retroarch.cfg (getFilesDir() when that's missing), or a per-core file when the
    private preference global_config_enable is off."""
    external = _first(preferences, "getExternalFilesDir(null)")
    name = _first(preferences, f'"{CFG}"')
    if external is None or name is None or _first(preferences, "getFilesDir()") is None:
        raise ScanError(f"{PREFERENCES}: can't find where {CFG} lives")
    if _first(platform, '"CONFIGFILE"') is None:
        raise ScanError(f"{PLATFORM}: the launcher extra CONFIGFILE is gone")
    if _first(preferences, '"global_config_enable"') is None:
        raise ScanError(f"{PREFERENCES}: the preference global_config_enable is gone")
    places[CFG] = Place(
        "file",
        format=FMT,
        keys_from="own",
        at=(Alternative("app_external", CFG), Alternative("private", CFG, "fallback")),
        moved_by=(Mover("launcher", name="CONFIGFILE"), Mover("preference", name="global_config_enable")),
    )
    where[place_item(CFG)] = f"{PREFERENCES}:{name}"


def _folders(platform: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """saves, states, system and config under the data folder, and remaps under config, each moved by its own
    key in retroarch.cfg."""
    text = "\n".join(platform)
    seen = set()
    for match in _FOLDER.finditer(text):
        macro, base, path = match.groups()
        if macro not in _FOLDERS:
            continue
        name, purpose, key = _FOLDERS[macro]
        places[name] = Place("folder", purpose=purpose, at=(Alternative(_BASES[base], path),), moved_by=(Mover("key", CFG, _require(cfg, key)),))
        where[place_item(name)] = f"{PLATFORM}:{text.count(chr(10), 0, match.start()) + 1}"
        seen.add(macro)
    for macro, (name, _purpose, _key) in _FOLDERS.items():
        if macro not in seen:
            raise ScanError(f"{PLATFORM}: can't find the {name} folder ({macro})")


def _scoped(name: str, scope: str, keys_from: str, layering: str, alternatives: tuple[Alternative, ...]) -> Place:
    """A file per core, content folder or game. One that takes its keys from elsewhere takes all of them: an
    override any retroarch.cfg key, a remap any of the core's remap keys, an options file any core option."""
    return Place("file", format=FMT, keys_from=keys_from, takes=None if keys_from == "own" else "all", scope=scope, layering=layering, at=alternatives)


def _overrides(config: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """config_load_override: the core's, the content folder's and the game's .cfg under the config folder, each
    appended over the last, while auto_overrides_enable is on."""
    line, body = _body(config, "config_load_override", CONFIG)
    text = "\n".join(body)
    for token in ("APPLICATION_SPECIAL_DIRECTORY_CONFIG", '".cfg"', "content_dir_name", "game_name"):
        if token not in text:
            raise ScanError(f"{CONFIG}: config_load_override no longer uses {token}")
    on = (_on(cfg, "auto_overrides_enable", "true"),)
    for scope, stem in (("core", "{library_name}"), ("content_folder", "{content_folder}"), ("game", "{game}")):
        name = f"{scope}_override"
        places[name] = _scoped(name, scope, CFG, "stack", (Alternative("config", f"{{library_name}}/{stem}.cfg", "key", if_=on),))
        where[place_item(name)] = f"{CONFIG}:{line}"


def _remaps(config: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """config_load_remap: the same three names with .rmp under the remap folder, only the most specific one
    read, while auto_remaps_enable is on; in a per-controller folder when sorting by controller is on."""
    line, body = _body(config, "config_load_remap", CONFIG)
    text = "\n".join(body)
    for token in ("FILE_PATH_REMAP_EXTENSION", "goto success", "sort_remaps_by_controller"):
        if token not in text:
            raise ScanError(f"{CONFIG}: config_load_remap no longer uses {token}")
    on = _on(cfg, "auto_remaps_enable", "true")
    by_controller = _on(cfg, "input_remap_sort_by_controller_enable", "true")
    for scope, stem in (("core", "{library_name}"), ("content_folder", "{content_folder}"), ("game", "{game}")):
        name = REMAP if scope == "core" else f"{scope}_remap"
        places[name] = _scoped(
            name,
            scope,
            "own" if name == REMAP else REMAP,
            "first",
            (
                Alternative("remaps", f"{{library_name}}/{{controller}}/{stem}.rmp", "key", if_=(on, by_controller)),
                Alternative("remaps", f"{{library_name}}/{stem}.rmp", "key", if_=(on,)),
            ),
        )
        where[place_item(name)] = f"{CONFIG}:{line}"


def _core_options(runloop: list[str], cfg: Found, places: dict[str, Place], where: dict[str, str]) -> None:
    """runloop_init_core_options_path: the game's .opt, else the folder's, both while game_specific_options is on;
    else the core's .opt while global_core_options is off, or the global file beside retroarch.cfg."""
    line, body = _body(runloop, "runloop_init_core_options_path", RUNLOOP)
    text = "\n".join(body)
    for token in ("game_specific_options", "validate_folder_options", "FILE_PATH_CORE_OPTIONS_CONFIG"):
        if token not in text:
            raise ScanError(f"{RUNLOOP}: runloop_init_core_options_path no longer uses {token}")
    if '".opt"' not in "\n".join(_body(runloop, "validate_per_core_options", RUNLOOP)[1]):
        raise ScanError(f"{RUNLOOP}: validate_per_core_options no longer builds .opt files")
    per_game = (_on(cfg, "game_specific_options", "true"),)
    for scope, stem in (("content_folder", "{content_folder}"), ("game", "{game}")):
        name = f"{scope}_options"
        places[name] = _scoped(name, scope, "cores", "first", (Alternative("config", f"{{library_name}}/{stem}.opt", "key", if_=per_game),))
        where[place_item(name)] = f"{RUNLOOP}:{line}"
    places["core_options"] = _scoped(
        "core_options", "core", "cores", "first",
        (Alternative("config", "{library_name}/{library_name}.opt", "key", if_=(_on(cfg, "global_core_options", "false"),)),),
    )
    where[place_item("core_options")] = f"{RUNLOOP}:{line}"
    places["global_options"] = Place(
        "file",
        format=FMT,
        keys_from="cores",
        takes="all",
        at=(
            Alternative("app_external", "retroarch-core-options.cfg", "key", if_=(_on(cfg, "global_core_options", "true"),)),
            Alternative("private", "retroarch-core-options.cfg", "fallback"),
        ),
        moved_by=(Mover("key", CFG, _require(cfg, "core_options_path")),),
    )
    where[place_item("global_options")] = f"{RUNLOOP}:{line}"


# --- build, version, input ---------------------------------------------------------------------


Lines = list[tuple[int, str]]  # (1-based line, text)


def _gradle_block(lines: Lines, name: str, within: str) -> Lines:
    """The block `name { ... }` that sits directly in `lines`, from its opening line to its closing brace, found by
    counting braces. A block of that name nested deeper, such as sourceSets' aarch64, isn't it."""
    depth = 0
    for position, (_number, line) in enumerate(lines):
        if depth == 0 and re.match(rf"{name}\s*\{{", line.strip()):
            inner = 0
            for end in range(position, len(lines)):
                inner += lines[end][1].count("{") - lines[end][1].count("}")
                if inner <= 0:
                    return lines[position : end + 1]
            raise ScanError(f"{GRADLE}: the {name} block {within} never closes")
        depth += line.count("{") - line.count("}")
    raise ScanError(f"{GRADLE}: no {name} block {within}")


def _target(block: Lines) -> tuple[int, int] | None:
    return next(((int(m.group(1)), n) for n, line in block if (m := _TARGET.match(line))), None)


def _build(manifest: list[str], gradle: list[str]) -> tuple[Build, str]:
    """The manifest's package plus the suffix of android { productFlavors { FLAVOR } }, and that flavor's target
    SDK, or else android { defaultConfig }'s."""
    package = next(((m.group(1), n) for n, line in enumerate(manifest, 1) if (m := _PACKAGE.search(line))), None)
    if package is None:
        raise ScanError(f"{MANIFEST}: no package")
    android = _gradle_block(list(enumerate(gradle, 1)), "android", "at the top level")[1:-1]
    flavor = _gradle_block(_gradle_block(android, "productFlavors", "in android")[1:-1], FLAVOR, "in productFlavors")
    suffix = next((m.group(1) for _n, line in flavor if (m := _SUFFIX_ID.match(line))), "")
    target = _target(flavor) or _target(_gradle_block(android, "defaultConfig", "in android"))
    if target is None:
        raise ScanError(f"{GRADLE}: no targetSdkVersion in the {FLAVOR} flavor or defaultConfig")
    return Build(package[0] + suffix, FLAVOR, target[0]), f"{MANIFEST}:{package[1]}, {GRADLE}:{target[1]}"


def _version(manifest: list[str]) -> tuple[str, str]:
    for number, line in enumerate(manifest, 1):
        match = _VERSION.search(line)
        if match:
            return match.group(1), f"{MANIFEST}:{number}"
    raise ScanError(f"{MANIFEST}: no versionName")


def _input(cfg: Found, meta: dict[str, int]) -> tuple[Input, str]:
    """RetroArch maps a pad by its name, from its autoconfig profiles, and has a hotkey-enable button."""
    if "enable_hotkey" not in meta:
        raise ScanError(f"{CONFIG}: no enable_hotkey bind")
    if "input_autodetect_enable" not in cfg:
        raise ScanError(f"{CONFIG}: no input_autodetect_enable key, the switch for detecting a pad by name")
    return Input("by_name", "input_enable_hotkey"), f"{CONFIG}:{meta['enable_hotkey']}"
