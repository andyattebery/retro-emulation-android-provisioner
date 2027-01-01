"""Checks on config layers and resolved configs (docs/topics/configuration.md#validation)."""

from __future__ import annotations

import difflib
import math
import re
from typing import Any, Callable, Collection, Iterable

from reap.appdata import (
    NO_SHADER,
    CARD_REFUSED,
    THEME_CHOICES,
    Apps,
    CoreOption,
    Setting,
    ShaderFacts,
    UnusablePreset,
    chain_problems,
    check_raw_value,
    controller_from,
    data_folder_moves,
    find_key,
    load_settings,
    no_folder,
    on_the_card,
    raw_files,
    raw_refusal,
    resolve_preset,
    screen_from,
    shader_name,
    theme_line,
)
from reap.config.library import KINDS, STORAGES, command_words, library_of
from reap.config.match import match_tier
from reap.config.options import options_of, owner, running_core
from reap.config.secrets import NONE, SECRET_KEYS, secret_problem, without_tokens
from reap.errors import ConfigError

TOP_KEYS = (
    "pack", "chipsets", "system_set", "systems", "apps", "cores", "extra_apks", "obtainium", "updates", "device", "settings",
    "shaders", "library", "accounts", "profiles",
)
PROFILE_TOP_KEYS = tuple(k for k in TOP_KEYS if k not in ("chipsets", "profiles"))
SECTION_KEYS = {
    "pack": ("version",),
    "extra_apks": ("dir",),
    "obtainium": ("import", "github_token"),
    "updates": ("apps", "cores"),
}
MOVED_KEYS = {("obtainium", "install"): "apps.obtainium.install"}  # still unknown; the error names the new key
# Keys reap no longer has, each with why (docs/topics/configuration.md#validation).
GONE_KEYS = {("pack", "variant"): "the pack has shipped one file since v8.0.0; remove this key"}
ENTRY_KEYS = {
    "chipsets": ("description", "soc_models"),
    "systems": ("enabled", "emulator", "core", "settings", "options", "library"),
    "apps": ("pack_id", "package", "source", "install", "hold", "settings", "raw", "data_folder", "theme"),
    "cores": ("builds", "settings", "options"),
}
LIBRARY_KEYS = ("command", "copy", "artwork", "keep_free")
SYSTEM_LIBRARY_KEYS = ("set",)
THEME_LINES = ("name", *THEME_CHOICES)  # what `apps.<app>.theme` holds
SHADER_KEYS = ("presets", "parameters")  # what a look in the table of shader names holds
NO_SET = "none"  # the `system_set` that turns nothing on
BUILD_KEYS = ("id", "min_gles")
_RENAMED = {"folders.bios": "system_files"}  # a setting's old name, and the leaf it has now
# A model's facts in a profile (docs/topics/configuration.md#validation), each with what reads its block.
MODEL_FACTS = {"controller": lambda block, name: controller_from(block, profile=name), "screen": lambda block, name: screen_from(block)}
MATCH_KEYS = ("chipset", "model", "manufacturer", "codename", "serial")
BOOL_KEYS = {"install", "import", "apps", "cores", "enabled", "hold"}
TEXT_KEYS = {"emulator", "core", "package"}
_PACKAGE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\.[A-Za-z][A-Za-z0-9_]*)+$")


_SLIPPED = re.compile(r"[:=]")  # no key reap knows has either in its name


def is_package_name(value: str) -> bool:
    return bool(_PACKAGE_NAME.match(value))


def _hint(word: str, choices: Iterable[str]) -> str:
    close = difflib.get_close_matches(str(word), list(choices), n=1, cutoff=0.6)
    return f" (did you mean `{close[0]}`?)" if close else ""


class _Problems:
    def __init__(self, where: str):
        self.where = where
        self.items: list[str] = []

    def unknown(
        self, path: str, key: Any, allowed: Collection[str], moved_to: str | None = None, *, value: Any = "", quote: bool = True, also: str = "",
    ) -> None:
        """A name reap doesn't know. YAML can take a password for one, or for the end of one, after a slip with a colon, so it's shown only where
        it has a `value`, holds no `:` or `=`, and the caller lets it be `quote`d (docs/topics/configuration.md#secrets). `also` ends the message."""
        if _SLIPPED.search(str(key)):
            name = _SLIPPED.split(str(key), maxsplit=1)[0].strip()
            shown = f"`{name}`" if quote or name in allowed else "a name"
            self.items.append(f"{path}: {shown} needs a colon and a space after it, and then its value{_hint(name, allowed)}{also}")
            return
        hint = f" (did you mean `{moved_to}`?)" if moved_to else _hint(key, allowed)
        if quote and value is not None:
            self.items.append(f"{path}: unknown key `{key}`{hint}{also}")
        else:
            self.items.append(f"{path}: an unknown key{' with nothing after it' if value is None else ''}{hint}{also}")

    def add(self, message: str) -> None:
        self.items.append(message)

    def raise_if_any(self) -> None:
        if self.items:
            raise ConfigError(f"{self.where}:\n  " + without_tokens("\n  ".join(self.items)))


def validate_layer(
    data: Any,
    where: str,
    *,
    user: bool,
    system_ids: set[str] | None,
    system_sets: Iterable[str] | None = None,
    settings: dict[str, Setting] | None = None,
    apps: Apps | None = None,
) -> None:
    """Check one tier's data. `system_sets` is the names `system_set` may take, beside `none`; None means any. `settings` is
    the settings list to check against, and `apps` the stored scans and mappings that raw keys, core options and
    data_folder are checked against; None means the shipped ones."""
    settings = load_settings() if settings is None else settings
    apps = Apps(settings=settings) if apps is None else apps
    problems = _Problems(where)
    _check_layer(data, "", problems, user=user, system_ids=system_ids, system_sets=system_sets, top=True, settings=settings, apps=apps)
    problems.raise_if_any()


def _check_layer(data, prefix, problems, *, user, system_ids, system_sets, top, settings, apps) -> None:
    if not isinstance(data, dict):
        problems.add(f"{prefix or 'top level'}: expected a map")
        return
    allowed = TOP_KEYS if top else PROFILE_TOP_KEYS
    for key, value in data.items():
        path = f"{prefix}{key}"
        if key not in allowed:
            problems.unknown(prefix.rstrip(".") or "top level", key, allowed if top else ("name", "match", *MODEL_FACTS, *allowed), value=value)
        elif key == "system_set":
            _check_system_set(value, path, problems, system_sets)
        elif key in SECTION_KEYS:
            _check_section(key, value, path, problems)
        elif key in ENTRY_KEYS:
            _check_entries(key, value, path, problems, user=user, system_ids=system_ids, settings=settings, apps=apps)
        elif key in ("device", "settings"):
            _check_settings(value, path, problems, settings, device=key == "device", level=None)
        elif key == "shaders":
            _check_shaders(value, path, problems)
        elif key == "library":
            _check_library(value, path, problems)
        elif key == "accounts":
            _check_accounts(value, path, problems, apps)
        else:
            _check_profiles(value, path, problems, user=user, system_ids=system_ids, system_sets=system_sets, settings=settings, apps=apps)


def _check_system_set(value, path, problems, system_sets) -> None:
    if not isinstance(value, str):
        problems.add(f"{path}: expected the name of a system set, or {NO_SET}")
    elif system_sets is not None and value != NO_SET and value not in system_sets:
        names = [NO_SET, *system_sets]
        hint = _hint(value, names) or f" (they are: {', '.join(names)})"
        problems.add(f"{path}: `{value}` is not a system set{hint}")


def _check_library(value, path, problems) -> None:
    """A tier's `library:`, how your copy tool is started and what it copies (docs/topics/library.md#what-you-write)."""
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    for key, val in value.items():
        here = f"{path}.{key}"
        if key not in LIBRARY_KEYS:
            problems.unknown(path, key, LIBRARY_KEYS)
        elif key == "command":
            try:
                words = command_words(val) if isinstance(val, str) else ()
            except ValueError as exc:
                problems.add(f"{here}: not a command line ({str(exc).lower()})")
            else:
                if not words or not words[0]:
                    problems.add(f"{here}: expected a command line, such as copy-library")
        elif key == "copy":
            if not isinstance(val, list):
                problems.add(f"{here}: expected a list of kinds, such as [{', '.join(KINDS)}]")
                continue
            for kind in val:
                if kind not in KINDS:
                    hint = _hint(kind, KINDS) or f" (they are: {', '.join(KINDS)})"
                    problems.add(f"{here}: `{kind}` isn't a kind{hint}")
            for kind in sorted({kind for kind in KINDS if val.count(kind) > 1}):
                problems.add(f"{here}: `{kind}` is listed twice")
        elif key == "artwork":
            if val not in STORAGES:
                problems.add(f"{here}: expected {' or '.join(STORAGES)}, not {val!r}")
        elif not isinstance(val, dict):
            problems.add(f"{here}: expected a map of a storage to a number of GB")
        else:
            for storage, gb in val.items():
                if storage not in STORAGES:
                    problems.unknown(here, storage, STORAGES)
                elif isinstance(gb, bool) or not isinstance(gb, (int, float)) or not 0 <= gb < math.inf:
                    problems.add(f"{here}.{storage}: expected a number of GB, 0 or more, not {gb!r}")


def _check_accounts(value, path, problems, apps) -> None:
    """A tier's `accounts:` (docs/topics/settings.md#accounts): each one some app's mapping has a block for, with every part that names,
    each a secret's form. A tier gives an account whole, so no merge can put one account's user name with another's password. A name reap
    doesn't know is never quoted: after a slip with an indent or a colon it may be the password."""
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    known = apps.accounts()
    for name, parts in value.items():
        if name not in known:
            listed = f"; the accounts reap knows: {', '.join(known)}"
            problems.unknown(path, name, known, value=parts, quote=False, also=listed)
            continue
        here, needed = f"{path}.{name}", known[name]
        if not isinstance(parts, dict):
            problems.add(f"{here}: expected a map with {' and '.join(needed)}")
            continue
        for part, given in parts.items():
            if part not in needed:
                problems.unknown(here, part, needed, value=given, quote=False, also=f"; it takes {' and '.join(needed)}")
            elif (message := secret_problem(given)) is not None:
                problems.add(f"{here}.{part}: {message}")
        if lacking := [part for part in needed if part not in parts]:
            problems.add(f"{here}: needs {' and '.join(lacking)} too: an account has every part, in each tier that names it")
        elif len({parts[part] == NONE for part in needed}) > 1:
            problems.add(f"{here}: `none` goes for every part of an account, or for no part")


def _check_system_library(value, path, problems) -> None:
    """A tier's `systems.<system>.library`: the set of its games to copy (docs/topics/library.md#what-you-write). Which sets there
    are only your copy tool knows, and it refuses a name it doesn't have."""
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map, such as {{set: minimal}}")
        return
    for key, val in value.items():
        if key not in SYSTEM_LIBRARY_KEYS:
            problems.unknown(path, key, SYSTEM_LIBRARY_KEYS)
        elif not isinstance(val, str) or not val.strip():
            problems.add(f"{path}.set: expected the name of one of your library's sets, or none, not {val!r}")


def _check_section(section, value, path, problems) -> None:
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    bare_secret = any(val is None and (section, key) in SECRET_KEYS for key, val in value.items())  # its value may be on the next line
    for key, val in value.items():
        if (section, key) in GONE_KEYS:
            problems.add(f"{path}.{key}: {GONE_KEYS[(section, key)]}")
        elif key not in SECTION_KEYS[section]:
            problems.unknown(path, key, SECTION_KEYS[section], MOVED_KEYS.get((section, key)), value=val, quote=not bare_secret)
        elif (section, key) in SECRET_KEYS:
            if (message := secret_problem(val)) is not None:
                problems.add(f"{path}.{key}: {message}")
        elif key in BOOL_KEYS and not isinstance(val, bool):
            problems.add(f"{path}.{key}: expected true or false")
        elif section in ("pack", "extra_apks") and not isinstance(val, str):
            problems.add(f"{path}.{key}: expected text")


def _check_entries(kind, value, path, problems, *, user, system_ids, settings, apps) -> None:
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    for name, entry in value.items():
        here = f"{path}.{name}"
        if not isinstance(name, str):
            problems.add(f"{path}: names must be text; quote `{name}`")
            continue
        if kind == "systems" and system_ids is not None and name not in system_ids:
            problems.unknown(path, name, system_ids, value=entry)
            continue
        if not isinstance(entry, dict):
            if entry is None or _SLIPPED.search(name):  # the name may be a password, as in `{cheevos_password:hunter2}`
                problems.add(f"{path}: a name with no map after it")
            else:
                problems.add(f"{here}: expected a map")
            continue
        for key, val in entry.items():
            if key not in ENTRY_KEYS[kind]:
                problems.unknown(here, key, ENTRY_KEYS[kind], value=val)
            elif key in BOOL_KEYS and not isinstance(val, bool):
                problems.add(f"{here}.{key}: expected true or false")
            elif key in TEXT_KEYS and not isinstance(val, str):
                problems.add(f"{here}.{key}: expected text")
            elif kind == "apps" and key == "source" and user:
                problems.add(f"{here}.source: only built-in data may define a source; put APKs from elsewhere in extra-apks/")
            elif kind == "chipsets" and key == "soc_models" and not (
                isinstance(val, list) and all(isinstance(part, str) for part in val)
            ):
                problems.add(f"{here}.soc_models: expected a list of part numbers")
            elif kind == "cores" and key == "builds":
                _check_builds(val, f"{here}.builds", problems)
            elif key == "settings":
                _check_settings(val, f"{here}.settings", problems, settings, device=False, level=kind)
            elif key == "raw":
                _check_raw(val, here, name, problems, apps)
            elif key == "options":
                _check_options(val, f"{here}.options", problems, core=name if kind == "cores" else None, apps=apps)
            elif key == "data_folder":
                _check_data_folder(val, here, name, problems, apps)
            elif key == "theme":
                _check_theme(val, f"{here}.theme", name, problems, apps)
            elif key == "library":
                _check_system_library(val, f"{here}.library", problems)


def _check_builds(value, path, problems) -> None:
    if not isinstance(value, list) or not value:
        problems.add(f"{path}: expected a non-empty list")
        return
    for index, build in enumerate(value):
        here = f"{path}[{index}]"
        if not isinstance(build, dict) or not isinstance(build.get("id"), str):
            problems.add(f"{here}: needs an `id`")
            continue
        for key in build:
            if key not in BUILD_KEYS:
                problems.unknown(here, key, BUILD_KEYS)
        if "min_gles" in build and not isinstance(build["min_gles"], int):
            problems.add(f"{here}.min_gles: expected a whole number")


def _check_settings(value, path, problems, settings, *, device, level) -> None:
    """`device:` (device=True: leaf -> value) or a `settings:` map (group -> leaf -> value), against the settings
    list. Under an app's, a core's or a system's `settings` (`level` the entry kind, `apps`, `cores` or `systems`;
    None at the top level), a `device` group is refused; under a core's or a system's, a `folders` group too, since
    a folder is an app's (docs/topics/settings.md#overrides-for-one-app-core-or-system)."""
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    if device:
        maps = [(path, "device", value)]
    else:
        maps = []
        groups = sorted({s.group for s in settings.values() if not s.device_wide})
        for group, leaves in value.items():
            here = f"{path}.{group}"
            if level is not None and group == "device":
                problems.add(
                    f"{path}: device applies to the whole handheld, so it has no per-app, per-core or per-system value"
                )
            elif group == "device":
                problems.add(f"{path}: `device` goes at the top level, beside `settings`, not inside it")
            elif level in ("cores", "systems") and group == "folders":
                problems.add(
                    f"{here}: a folder setting applies to an app or to every app; set it under settings or"
                    " apps.<app>.settings"
                )
            elif group not in groups:
                problems.unknown(path, group, groups, value=leaves)
            elif not isinstance(leaves, dict):
                problems.add(f"{here}: expected a map")
            else:
                maps.append((here, group, leaves))
    for here, group, leaves in maps:
        known = {s.leaf: s for s in settings.values() if s.group == group}
        for leaf, val in leaves.items():
            if leaf not in known:
                problems.unknown(here, leaf, known, moved_to=_RENAMED.get(f"{group}.{leaf}"), value=val)
            elif (message := known[leaf].check(val)) is not None:
                problems.add(f"{here}.{leaf}: {message}")


def _check_shaders(value, path, problems) -> None:
    """A tier's `shaders:`, the table of shader names (docs/topics/settings.md#shaders): each name a look's, holding
    `presets`, one pack preset or several in the order their passes run, and `parameters`, a number for a parameter
    id. A tier may give either alone: they merge. What the names use of the pack is checked on the merged table
    (shader_problems)."""
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    for name, entry in value.items():
        here = f"{path}.{name}"
        if name == NO_SHADER:
            problems.add(f"{path}: `{name}` means no shader, so no look can have that name")
        elif not shader_name(name):
            problems.add(f"{path}: `{name}` isn't a shader name: lower-case words joined by -")
        elif not isinstance(entry, dict):
            problems.add(f"{here}: expected a map")
        else:
            for key, val in entry.items():
                if key not in SHADER_KEYS:
                    problems.unknown(here, key, SHADER_KEYS)
                elif key == "presets":
                    if not isinstance(val, list) or not val or not all(isinstance(preset, str) and preset for preset in val):
                        problems.add(f"{here}.presets: expected a list of pack presets, such as [crt/crt-royale]")
                elif not isinstance(val, dict):
                    problems.add(f"{here}.parameters: expected a map of a parameter's id to a number")
                else:
                    for parameter, number in val.items():
                        if isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number):
                            problems.add(f"{here}.parameters.{parameter}: expected a number, not {number!r}")


def shader_problems(name: str, entry: dict, facts: ShaderFacts) -> list[str]:
    """What is wrong with one look of the merged table against an app's shader facts: a preset the pack doesn't hold, or
    holds as one reap can't use; a parameter id no pass of its presets declares; and what RetroArch would refuse or
    drop of its presets loaded as one chain (chain_problems), which one preset is too. A value outside the id's own
    range is fine: RetroArch doesn't check it, and the pack's own presets set such values."""
    problems = []
    here = f"shaders.{name}"
    presets = entry.get("presets", [])
    declared: dict[str, object] = {}
    for preset in presets:
        if preset not in facts.presets:
            problems.append(f"{here}.presets: `{preset}` isn't a preset of {facts.app}'s shader pack{_hint(preset, facts.presets)}")
            continue
        try:
            declared.update(resolve_preset(facts, preset).parameters)
        except UnusablePreset as exc:
            problems.append(f"{here}.presets: `{preset}` can't be used: {exc}")
    if problems:
        return problems
    whose = presets[0] if len(presets) == 1 else "its presets"
    for parameter in entry.get("parameters", {}):
        if parameter not in declared:
            problems.append(f"{here}.parameters: `{parameter}` isn't a parameter of {whose}{_hint(parameter, declared)}")
    return problems + [f"{here}.presets: {problem}" for problem in chain_problems(facts, presets)]


def _check_raw(value, here, app, problems, apps) -> None:
    """`apps.<app>.raw`: each file a file place of the app's stored scan with its own keys and no scope, and the
    nesting under it a key path of that file (docs/topics/configuration.md#validation)."""
    path = f"{here}.raw"
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    stored = apps.stored(app)
    if stored is None:
        problems.add(f"{path}: `{app}` has no stored scan, so it takes no raw keys")
        return
    try:
        mapping = apps.mapping(app)
    except ConfigError:  # one that doesn't load is that app's problem in `plan`
        mapping = None
    if mapping is not None and mapping.sets_nothing:
        problems.add(f"{path}: reap sets none of `{app}`'s own keys, so it takes no raw keys")
        return
    files = raw_files(stored.facts)
    for file, keys in value.items():
        if file not in files:
            problems.unknown(path, file, files, value=keys)
        elif not isinstance(keys, dict):
            problems.add(f"{path}.{file}: expected a map")
        else:
            paths = [key.key for key in stored.facts.keys if key.file == file]
            _check_raw_level(keys, f"{path}.{file}", (), stored.facts, file, paths, problems, files[file].format,
                             lambda key: raw_refusal(app, mapping, stored.facts, key))


def _check_raw_level(level, path, prefix, facts, file, paths, problems, format, refusal) -> None:
    """The names at key path `prefix` of a raw file: each a key, whose value is checked by its type and the file's
    `format` (a secret's, which names where the value is, by its form), or a section that some key path goes on into, checked a level down. `paths` are the file's key paths;
    an unknown name is hinted among their next parts after `prefix`, a list key's as stored (`FileName{n}`). `refusal`
    says why reap won't set a key it knows."""
    # a secret key with nothing after it: its value may be on the next line, where YAML takes it for a name
    bare_secret = any(value is None and (key := find_key(facts, file, prefix + (part,))) is not None and key.secret for part, value in level.items())
    for part, value in level.items():
        full = prefix + (part,)
        key = find_key(facts, file, full)
        if key is not None and key.list_ is not None and any("{n}" in str(name) for name in full):
            # find_key also finds a list key by its stored path, as a mapping names it; a raw key names one entry
            problems.add(f"{path}: `{part}` is a list key; name an entry by its number in place of {{n}}")
        elif key is not None:
            if key.secret:
                if (message := refusal(key) or secret_problem(value)) is not None:
                    problems.add(f"{path}.{part}: {message}")
            elif isinstance(value, dict):
                problems.add(f"{path}: `{part}` is a key, not a section")
            elif (message := refusal(key) or check_raw_value(key, value, format)) is not None:
                problems.add(f"{path}.{part}: {message}")
            elif on_the_card(value) is not None:
                problems.add(f"{path}.{part}: `card:` is for folders.roms and folders.system_files; a key of the app's own is written as it"
                             " is here, so give the card's whole path, /storage/ and its id")
        elif any(len(other) > len(full) and other[: len(full)] == full for other in paths):
            if isinstance(value, dict):
                _check_raw_level(value, f"{path}.{part}", full, facts, file, paths, problems, format, refusal)
            else:
                problems.add(f"{path}: `{part}` is a section, not a key")
        else:
            nexts = {other[len(prefix)] for other in paths if len(other) > len(prefix) and other[: len(prefix)] == prefix}
            problems.unknown(path, part, sorted(nexts), value=value, quote=not bare_secret)


def _core_hint(word: str, apps: Apps) -> str:
    """The core `word` was likely meant for: one in another case or by the name RetroArch shows, else the closest spelling."""
    for core in apps.cores():
        if word.casefold() in (core.casefold(), apps.core(core).library_name.casefold()):
            return f" (did you mean `{core}`?)"
    return _hint(word, apps.cores())


def no_options(core: str, apps: Apps) -> str | None:
    """Why reap knows no options of a core, or None when it knows them."""
    stored = apps.core(core)
    if stored is None:
        hint = _core_hint(core, apps) or f" (the cores it has facts of: {', '.join(apps.cores())})"
        return f"reap has no facts of a core `{core}`, so it knows none of its options{hint}"
    if stored.options is None:
        return f"reap doesn't know `{core}`'s options: its stored facts hold none"
    return None


def _made_option(name: str, apps: Apps) -> str | None:
    """What is said of a name of the kind a core makes as it runs, which is no option reap can know; None for any other."""
    for core in apps.cores():
        if (one_for := apps.core(core).made_key(name)) is not None:
            return f"`{core}` makes `{name}` as it runs, one for {one_for}, and reap writes no options for one game"
    return None


def _no_such_option(name: str, core: str, options: dict[str, CoreOption], apps: Apps) -> str:
    """What is said of a name that is no option of a core whose options reap knows: that a core makes it as it runs, whose it is,
    or the option meant, by the menu's name for it or the closest spelling."""
    if (made := _made_option(name, apps)) is not None:
        return made
    if (whose := owner(name, apps)) is not None:
        return f"`{name}` isn't an option of `{core}`; it is one of `{whose}`'s"
    by_label = [key for key, option in options.items() if option.label.casefold() == name.casefold()]
    hint = f" (did you mean `{by_label[0]}`?)" if by_label else _hint(name, options)
    return f"`{name}` isn't an option of `{core}`{hint}; `reap config options {core}` lists them"


def _check_options(value, path, problems, *, core, apps) -> None:
    """One tier's `cores.<core>.options`, each option and its value checked against the core's stored options, or, with
    `core` None, its `systems.<system>.options`, of which only the form is: which core the system runs on is known
    once the tiers have merged (_system_options)."""
    if not isinstance(value, dict):
        problems.add(f"{path}: expected a map")
        return
    if core is not None and value and (why := no_options(core, apps)) is not None:
        problems.add(f"{path}: {why}")
        return
    options = options_of(core, apps)
    for name, val in value.items():
        if not isinstance(name, str):
            problems.add(f"{path}: names must be text; quote `{name}`")
        elif not isinstance(val, (str, bool, int, float)):
            problems.add(f"{path}.{name}: expected text, a number, or true or false")
        elif core is not None and name not in options:
            problems.add(f"{path}: {_no_such_option(name, core, options, apps)}")
        elif core is not None and (message := options[name].check(val, core)) is not None:
            problems.add(f"{path}.{name}: {message}")


def _system_options(path: str, spec: dict, problems: _Problems, apps: Apps) -> None:
    """A system's options in the merged config, against the core it runs on. One that another core has is unused, not an
    error (reap.config.options.unused_options), as is any on a system that isn't on RetroArch; a name no core has is refused."""
    core = running_core(spec)
    options = options_of(core, apps)
    for name, value in spec["options"].items():
        if name in options:
            if (message := options[name].check(value, core)) is not None:
                problems.add(f"{path}.{name}: {message}")
        elif owner(name, apps) is None:
            if core is None and (made := _made_option(name, apps)) is not None:
                problems.add(f"{path}: {made}")
            elif core is None:
                every = [each for one in apps.cores() for each in options_of(one, apps)]
                problems.add(f"{path}: `{name}` isn't an option of any core reap knows{_hint(name, every)}")
            else:
                problems.add(f"{path}: {no_options(core, apps) or _no_such_option(name, core, options, apps)}")


def _check_data_folder(value, here, app, problems, apps) -> None:
    """`apps.<app>.data_folder`: text other than `none`, for an app whose stored scan says its data folder can move, and not
    ending in a folder name the app's mapping refuses (docs/topics/settings.md#an-apps-data-folder)."""
    path = f"{here}.data_folder"
    if not isinstance(value, str) or not value:
        problems.add(f"{path}: expected text")
        return
    if no_folder(value):  # what leaves a `folders.*` place alone would be a folder's name here
        problems.add(f"{path}: expected a path on the device, not none; leave data_folder out to keep the app's data where it is")
        return
    stored = apps.stored(app)
    if stored is None:
        problems.add(f"{path}: `{app}` has no stored scan")
    elif not data_folder_moves(stored.facts):
        problems.add(f"{path}: `{app}` decides where its data goes, so it can't be set")
    elif on_the_card(value) is not None:
        problems.add(f"{path}: {CARD_REFUSED}")
    elif (mapping := apps.mapping(app)) is not None:
        last = value.rstrip("/").rsplit("/", 1)[-1]
        for refusal in mapping.refusals:
            if refusal.named == last:
                problems.add(f"{path}: {refusal.why}")


def _check_theme(value, path, app, problems, apps) -> None:
    """A tier's `apps.<app>.theme`, for an app whose mapping has a theme block (docs/topics/settings.md#es-des-theme): its name and its
    choices by their form. Whether there is such a theme and it has them is for the settings step to see."""
    try:
        mapping = apps.mapping(app)
    except ConfigError:  # one that doesn't load is that app's problem in `plan`
        return
    if mapping is None or mapping.theme is None:
        problems.add(f"{path}: `{app}` has no theme that reap can set")
    elif not isinstance(value, dict):
        problems.add(f"{path}: expected a map, such as {{name: {apps.stored(app).facts.themes.fallback}}}")
    else:
        for key, val in value.items():
            if key not in THEME_LINES:
                problems.unknown(path, key, THEME_LINES)
            elif (message := theme_line(apps.stored(app).facts.themes, key, val)) is not None:
                problems.add(f"{path}.{key}: {message}")


def _check_profiles(value, path, problems, *, user, system_ids, system_sets, settings, apps) -> None:
    if not isinstance(value, list):
        problems.add(f"{path}: expected a list of profiles")
        return
    names: set[str] = set()
    for index, profile in enumerate(value):
        here = f"{path}[{index}]"
        if not isinstance(profile, dict):
            problems.add(f"{here}: expected a map")
            continue
        name = profile.get("name")
        if name is None or name == "":
            problems.add(f"{here}: needs a `name`")
        elif not isinstance(name, str):
            problems.add(f"{here}.name: expected text")
        elif name in names:
            problems.add(f"{here}: duplicate name `{name}`")
        else:
            names.add(name)
        match = profile.get("match")
        _check_match(match, f"{here}.match", problems)
        for facts in [each for each in MODEL_FACTS if each in profile]:
            if isinstance(match, dict) and match and match_tier(match) == "chipset":
                # one model's pad or screens, or one unit's; a match that is empty or no map has its own message above
                problems.add(f"{here}.{facts}: only a profile that matches by model or serial carries {facts} facts")
                continue
            try:
                # a name that isn't text is reported above; the block is still checked, under a stand-in name
                MODEL_FACTS[facts](profile[facts], name if isinstance(name, str) and name else "unnamed")
            except ValueError as exc:
                problems.add(f"{here}.{facts}: {exc}")
        overrides = {k: v for k, v in profile.items() if k not in ("name", "match", *MODEL_FACTS)}
        _check_layer(
            overrides, f"{here}.", problems,
            user=user, system_ids=system_ids, system_sets=system_sets, top=False, settings=settings, apps=apps,
        )


def _check_match(match, path, problems) -> None:
    if not isinstance(match, dict) or not match:
        problems.add(f"{path}: needs at least one of {', '.join(MATCH_KEYS)}")
        return
    for key, value in match.items():
        if key not in MATCH_KEYS:
            problems.unknown(path, key, MATCH_KEYS)
        elif isinstance(value, bool) or not isinstance(value, (str, int)):
            problems.add(f"{path}.{key}: expected text")
    if ({"manufacturer", "codename"} & match.keys()) and "model" not in match:
        problems.add(f"{path}: `manufacturer` and `codename` only narrow a `model` match")


def check_system_sets(sets: Any, where: str, system_ids: set[str]) -> None:
    """The built-in system sets: each a `description` and a list of reap's systems, none twice."""
    problems = _Problems(where)
    for name, spec in sets.items():
        if name == NO_SET:
            problems.add(f"{name}: `system_set: {NO_SET}` picks no set, so none can have that name")
        systems = spec.get("systems") if isinstance(spec, dict) and isinstance(spec.get("description"), str) else None
        if not isinstance(systems, list) or not systems or len(spec) != 2:
            problems.add(f"{name}: expected a `description` and a list of `systems`")
            continue
        for system in systems:
            if system not in system_ids:
                problems.unknown(f"{name}.systems", system, system_ids)
        for system in sorted({s for s in systems if systems.count(s) > 1}):
            problems.add(f"{name}.systems: `{system}` is listed twice")
    problems.raise_if_any()


def check_chipsets(chipsets: dict) -> None:
    problems = _Problems("chipsets")
    owners: dict[str, str] = {}
    for family, spec in chipsets.items():
        for part in spec.get("soc_models", []):
            key = part.upper()
            if key in owners and owners[key] != family:
                problems.add(f"{key} is listed in both `{owners[key]}` and `{family}`")
            owners.setdefault(key, family)
    problems.raise_if_any()


def _has(values: Any, path: tuple[str, ...]) -> bool:
    """Whether `values` holds something at `path`; a missing key or a non-map anywhere on it means no."""
    for key in path:
        if not isinstance(values, dict) or key not in values:
            return False
        values = values[key]
    return True


def _shader_values(values: dict, settings: dict[str, Setting], problems: _Problems) -> None:
    """Every value of a shader setting, wherever it is set, is `none` or a name in the device's table."""
    table = values.get("shaders") or {}
    levels = [("settings",)]
    levels += [(kind, name, "settings") for kind in ("apps", "cores", "systems") for name in values.get(kind) or {}]
    for setting in (each for each in settings.values() if each.type == "shader"):
        for level in levels:
            path = level + (setting.group, setting.leaf)
            if not _has(values, path):
                continue
            value = values
            for key in path:
                value = value[key]
            if value != NO_SHADER and value not in table:
                problems.add(f"{'.'.join(path)}: `{value}` isn't a shader name{_hint(value, table)}")


def validate_resolved(
    values: dict,
    where: str,
    settings: dict[str, Setting] | None = None,
    *,
    pack: Callable[[], ShaderFacts | None] | None = None,
    names: Collection[str] = (),
    stored: Apps | None = None,
) -> None:
    """Check one device's merged config. `settings` is the settings list, and `stored` holds the cores' facts that a system's
    options are checked against; None means the shipped ones. `names` are the
    looks of the table of shader names to check against the shader facts, which `pack` loads: those one of your tiers
    touches. The built-in table is the same on every run, so a test checks it, not each run."""
    settings = load_settings() if settings is None else settings
    stored = Apps(settings=settings) if stored is None else stored
    problems = _Problems(where)
    table = values.get("shaders") or {}
    for name, entry in table.items():
        if "presets" not in entry:
            problems.add(f"shaders.{name}: needs `presets`; no tier gives this look a pack preset")
    _shader_values(values, settings, problems)
    checked = sorted(name for name in names if "presets" in table.get(name, {}))
    if checked:
        facts = pack() if pack is not None else None
        for name in checked:
            if facts is None:
                problems.add(f"shaders.{name}: reap has no shader facts to check it against")
            else:
                for problem in shader_problems(name, table[name], facts):
                    problems.add(problem)
    library = library_of(values)
    named = _has(values, ("settings", "folders", "roms"))
    if library is not None and "games" in library.copy and named and no_folder(values["settings"]["folders"]["roms"]):
        problems.add("library.copy has games, and settings.folders.roms is none: reap couldn't tell an app where they are. Give"
                     " folders.roms a folder, or leave games out of library.copy")
    apps = values.get("apps", {})
    cores = values.get("cores", {})
    for system, spec in values.get("systems", {}).items():
        emulator = spec.get("emulator")
        if emulator not in apps:
            problems.add(f"systems.{system}.emulator: `{emulator}` is not an app{_hint(emulator, apps)}")
        elif emulator == "retroarch":
            core = spec.get("core")
            if not core:
                problems.add(f"systems.{system}: RetroArch needs a `core`")
                continue  # with no core, or no such core, nothing can say which options it has
            elif core not in cores:
                problems.add(f"systems.{system}.core: `{core}` is not a core{_hint(core, cores)}")
                continue
        if spec.get("options"):
            _system_options(f"systems.{system}.options", spec, problems, stored)
    for key, spec in apps.items():
        if not {"pack_id", "source", "package"} & spec.keys():  # a package alone: from extra-apks/ only
            problems.add(f"apps.{key}: needs a pack_id, a source, or a package (for an app that comes only from extra-apks/)")
        elif "package" not in spec and not is_package_name(str(spec.get("pack_id", ""))):
            problems.add(f"apps.{key}: `pack_id` {spec.get('pack_id')!r} is not a package name, so `package` is required")
        if spec.get("theme") and "name" not in spec["theme"]:
            problems.add(f"apps.{key}.theme: needs a `name`; a choice is one that theme has")
    for setting in settings.values():
        if not (setting.device_wide or setting.group == "folders" or setting.input is not None):
            continue  # no value means reap doesn't manage it
        path = ("device", setting.leaf) if setting.device_wide else ("settings", setting.group, setting.leaf)
        if not _has(values, path):
            problems.add(
                f"the built-in data gives no value for {'.'.join(path)}; a device setting, a folder and a rule's input"
                " each need a default (docs/topics/settings.md#adding-a-setting)"
            )
    problems.raise_if_any()
