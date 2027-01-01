"""Obtainium's scanner: its settings, the import that takes them, and its app list, read from ImranR98/Obtainium's Dart.

Obtainium keeps its settings in Flutter's preferences file, in its own storage, which adb can't reach. Its "Obtainium import"
reads a file you pick, and puts the settings in it into that file: a settings copy the app only reads (`read`).

Files read:

- lib/providers/settings_provider.dart: nearly every setting. Each call on the preferences names its key as a text, or is in
  one of the helpers in HELPERS, which are compared whole, since each key's type and default rest on what they do;
- lib/app_sources/: the fields each source has on the Source-specific screen, the tokens among them, and the three keys two
  sources keep for themselves;
- lib/providers/apps_provider_import_export.dart: what the import takes, and which settings the export calls secret;
- lib/pages/ and lib/utils/nav_helper.dart: the way to the import and what it says at the end, with the words from
  assets/translations/en.json;
- lib/providers/apps_provider_lifecycle.dart, apps_provider.dart and lib/models/app.dart: the app list, one file for each app,
  which reap reads back. What reap.obtainium.applist goes by is pinned here;
- pubspec.yaml and android/app/build.gradle.kts: the version and the build.

Every Dart file under lib/ that reaches the settings is swept: a call whose key this can't tell is a scanner problem, and so is
Android code that opens preferences.

Keys go by the app's own names, as its import has them. In the preferences file Flutter's plugin puts `flutter.` before each.

The functions the import goes through (IMPORT, APPLY, IMPORT_DATA) are compared whole, token for token, because a pin can't
tell a call that is made from one that a new condition skips. Spacing, comments and the formatter's commas never count.

The release is the one reap installs: Obtainium isn't in the pack, so it's the one the built-in source picks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from reap.appdata import Alternative, Build, Carried, Facts, Key, Place, Read, Scan, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps.dart import Argument, Source
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, source_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/ImranR98/Obtainium.git"
FLAVOR = "normal"
SETTINGS = "lib/providers/settings_provider.dart"
TRANSFER = "lib/providers/apps_provider_import_export.dart"
PROVIDER = "lib/providers/apps_provider.dart"
LIFECYCLE = "lib/providers/apps_provider_lifecycle.dart"
APP = "lib/models/app.dart"
SOURCES = "lib/app_sources/"
APP_SOURCE = SOURCES + "app_source.dart"
HOME = "lib/pages/apps.dart"
SETTINGS_PAGE = "lib/pages/settings.dart"
IMPORT_PAGE = "lib/pages/import_export.dart"
NAVIGATION = "lib/utils/nav_helper.dart"
ENGLISH = "assets/translations/en.json"
PUBSPEC = "pubspec.yaml"
GRADLE = "android/app/build.gradle.kts"
FILES = (SETTINGS, TRANSFER, PROVIDER, LIFECYCLE, APP, APP_SOURCE, HOME, SETTINGS_PAGE, IMPORT_PAGE, NAVIGATION, ENGLISH, PUBSPEC, GRADLE)
PREFS = "FlutterSharedPreferences.xml"
COPY = "import"

BEYOND = (
    "what its plugins keep beside its settings in the preferences file, the language easy_localization saves among them",
    "the type a setting has in the preferences file: Flutter's plugin keeps a decimal and a list as text",
    "the default of searchDeselected, which Obtainium works out from its sources as it runs",
    "the label and the screen of each setting",
    "the settings of one app's entry, which are in its file in app_data, and may hold a token of its own",
    "the links Obtainium takes, which reap.obtainium.link writes",
    "the import's words in another language than English",
    "Import from Downloads, which only a TV shows, and what Android's picker shows",
)

# The helpers every setting goes through.
HELPERS = {
    "_get": "final value = prefs?.get(key); if (value is T) return value; return null;",
    "_getBool": "_get<bool>(key)",
    "_getInt": "_get<int>(key)",
    "_getDouble": "_get<double>(key)",
    "_getString": "_get<String>(key)",
    "getSettingString": "final String? str = _getString(settingId); return str?.isNotEmpty == true ? str : null;",
    "setSettingString": "prefs?.setString(settingId, value); notifyListeners();",
    "getSettingBool": "return _getBool(settingId) ?? false;",
    "setSettingBool": "prefs?.setBool(settingId, value); notifyListeners();",
    "_bgGuardMode": """
        final stored = _getString(key);
        if (stored != null && BgGuardMode.values.any((m) => m.name == stored)) { return BgGuardMode.values.byName(stored); }
        final legacy = _getBool(legacyKey);
        if (legacy != null) { return legacy ? BgGuardMode.checksOnly : BgGuardMode.checksAndUpdates; }
        return BgGuardMode.checksAndUpdates;""",
    "_setBgGuardMode": "prefs?.setString(key, mode.name); notifyListeners();",
}
_GETS = {
    "_getBool": "bool", "_getInt": "int", "_getDouble": "float", "_getString": "string", "getSettingString": "string", "getSettingBool": "bool",
    "getString": "string", "getStringList": "string_set",
}
_SETS = {
    "setBool": "bool", "setInt": "int", "setDouble": "float", "setString": "string", "setStringList": "string_set",
    "setSettingString": "string", "setSettingBool": "bool",
}
_LITERAL = {"bool": r"true|false", "int": r"\d+", "float": r"\d+\.\d+"}
# Outside the settings provider, the calls that take whatever key a screen's field or an imported file has.
COMPUTED = {
    (SETTINGS_PAGE, "item . key"), (SETTINGS_PAGE, "key"), (APP_SOURCE, "e . key"), (TRANSFER, "key"),
}
NO_DEFAULT = frozenset({"searchDeselected"})  # saved, with a default no source line gives

# The import: what it takes of a file with no schemaVersion, as the pack's and reap's have none, and what it does with it.
IMPORT = """
    dynamic decodedJSON;
    try { decodedJSON = jsonDecode(appsJSON); } catch (e) { throw ObtainiumError('${tr('failedToImport')}: ${e.toString()}'); }
    final hasSchemaVersion = decodedJSON is Map && decodedJSON.containsKey('schemaVersion');
    List<App> importedApps;
    ExportSchema? schema;
    try {
      if (hasSchemaVersion) {
        schema = ExportSchema.fromJson(decodedJSON as Map<String, dynamic>);
        importedApps = schema.apps.map(appFromStoredJson).toList();
      } else {
        final newFormat = decodedJSON is! List;
        importedApps = ((newFormat ? decodedJSON['apps'] : decodedJSON) as List<dynamic>).map((e) => appFromStoredJson(e)).toList();
      }
    } catch (e) { throw ObtainiumError('${tr('failedToImport')}: ${e.toString()}'); }
    for (final app in importedApps) {
      if (!isValidAppId(app.id)) {
        AppLogger.warn('Rejected import with unsafe app ID: ${app.id}');
        throw ObtainiumError(tr('invalidInput'));
      }
    }
    await waitForAppsToLoad();
    for (var i = 0; i < importedApps.length; i++) {
      final a = importedApps[i];
      final installedInfo = await getInstalledInfo(a.id);
      importedApps[i] = prepareImportedApp(a, realInstalledVersionOf(a, installedInfo));
    }
    await saveApps(importedApps, onlyIfExists: false);
    bool hasSettings = false;
    if (hasSchemaVersion && schema != null) {
      if (schema.settings != null) { hasSettings = true; _applyImportedSettings(schema.settings!); }
    } else if (decodedJSON is! List && decodedJSON['settings'] != null) {
      hasSettings = true;
      _applyImportedSettings(decodedJSON['settings'] as Map<String, Object?>);
    }
    return MapEntry<List<App>, bool>(importedApps, hasSettings);"""
APPLY = """
    settingsMap.forEach((key, value) {
      if (value is int) { settingsProvider.prefs?.setInt(key, value); }
      else if (value is double) { settingsProvider.prefs?.setDouble(key, value); }
      else if (value is bool) { settingsProvider.prefs?.setBool(key, value); }
      else if (value is List) { settingsProvider.prefs?.setStringList(key, value.whereType<String>().toList()); }
      else if (value is String) { settingsProvider.setSettingString(key, value); }
    });"""
UNDER = "settings"  # where a file has the settings, in IMPORT
# From the file's text to the message: it asks before it writes over an app it has, and says what it took.
IMPORT_DATA = """
    final appsProvider = context.read<AppsProvider>();
    final settingsProvider = context.read<SettingsProvider>();
    try { jsonDecode(data); } catch (e) { throw ObtainiumError(tr('invalidInput')); }
    final conflictCount = appsProvider.appIdsInImportJSON(data).where((id) => appsProvider.apps.containsKey(id)).length;
    if (conflictCount > 0) {
      if (!context.mounted) return;
      final proceed = await showConfirmDialog(
        context,
        title: tr('importX', args: [tr('appsString').toLowerCase()]),
        content: Text(tr('importOverwriteWarning', args: [conflictCount.toString()])),
        confirmText: tr('continue'),
      );
      if (!proceed) return;
    }
    final value = await appsProvider.import(data);
    appsProvider.addMissingCategories(settingsProvider);
    if (!context.mounted) return;
    showMessage(
      '${tr('importedX', args: [plural('apps', value.key.length).toLowerCase()])}${value.value ? ' + ${tr('settings').toLowerCase()}' : ''}',
      context,
    );"""

# What reap.obtainium.applist goes by, each in one function: (file, function, code).
APP_LIST = (
    (LIFECYCLE, "_writeAppJson", "'${(await getAppsDir()).path}/${app.id}.json'"),
    (LIFECYCLE, "_writeAppJson", "jsonEncode(app.toJson())"),
    (APP, "toJson", "'id': id"),
    (APP, "toJson", "'url': url"),
    (APP, "toJson", "'overrideSource': overrideSource"),
    (APP, "toJson", "'additionalSettings': jsonEncode(additionalSettings)"),
    (APP, "isTempId", "return RegExp(r'^[0-9]+$').hasMatch(app.id) || RegExp(r'^[0-9a-f]{12}$').hasMatch(app.id);"),
    (LIFECYCLE, "reconcileInstallStatus", "app = autoDisableVersionDetection(app);"),
    (APP, "autoDisableVersionDetection", "setInstalledVersionMatch(settings, InstalledVersionMatch.off);"),
    (APP, "setInstalledVersionMatch", "settings[versionDetectionSetting] = match != InstalledVersionMatch.off;"),
)
_FOLDER = re.compile(r"'\$\{\(await getAppStorageDir\(\)\)\.path\}/([\w-]+)'")
_EXPORTS = re.compile(r"removeWhere \( \( (?:\w+|\w+ , \w+) \) => \w+ \. endsWith \( '([^']+)' \) \)")
_VERSION = re.compile(r"^version: (\d+(?:\.\d+)+)\+\d+$", re.MULTILINE)


def newest(cache: GitCache, http: Http | None = None) -> Release:
    """The release reap installs, by the source in defaults.yaml, at its tag's commit."""
    return source_release(cache, SOURCE, "obtainium", http or Http())


def scan(tree: Tree) -> Scan:
    tree.fetch([*FILES, *(path for path in tree.paths(SOURCES) if path.endswith(".dart"))])
    where: dict[str, str] = {}
    files = {path: Source(tree.read(path), path) for path in FILES if path.endswith(".dart")}
    suffix = _secret_suffix(files[TRANSFER])
    keys = _keys(tree, files, suffix, where)
    places = {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)),
        COPY: _import(files, _english(tree.read(ENGLISH)), where),
        "app_data": _app_data(files, where),
    }
    where[place_item(PREFS)] = files[SETTINGS].at(files[SETTINGS].one("prefs = await SharedPreferences.getInstance();", "the preferences"))
    version, where["version"] = _version(tree.read(PUBSPEC))
    return Scan(Facts(_build(tree.read(GRADLE), where), version, places, None, keys), where)


# --- settings ----------------------------------------------------------------------------------------


@dataclass
class _Setting:
    """What the calls that name a key say of it."""

    at: str
    gets: set[str] = field(default_factory=set)
    sets: set[str] = field(default_factory=set)
    defaults: set[str] = field(default_factory=set)
    values: tuple[tuple[str, str | None], ...] | None = None


def _keys(tree: Tree, files: dict[str, Source], suffix: str, where: dict[str, str]) -> tuple[Key, ...]:
    found: dict[str, _Setting] = {}
    _provider(files[SETTINGS], found)
    _sweep(tree, files, found)
    passwords = _fields(tree, files[APP_SOURCE], found)
    for name in sorted(passwords):
        if not name.endswith(suffix):
            raise ScanError(f"{found[name].at}: {name} is a password field, but the export leaves out only what ends in {suffix}")
    keys = []
    for name, setting in found.items():
        where[key_item(PREFS, (name,))] = setting.at
        keys.append(_key(name, setting, name.endswith(suffix)))
    return tuple(keys)


def _key(name: str, setting: _Setting, secret: bool) -> Key:
    """One key. What writes it says its type: a getter may also try the type an older version wrote."""
    types = setting.sets or setting.gets
    if len(types) != 1 or (setting.gets and not types <= setting.gets):
        raise ScanError(f"{setting.at}: {name} is written as {_or(setting.sets)} and read as {_or(setting.gets)}")
    if len(setting.defaults) > 1:
        raise ScanError(f"{setting.at}: {name} has more than one default: {_or(setting.defaults)}")
    type, default = next(iter(types)), next(iter(setting.defaults), None)
    if default is None and setting.sets and type != "string" and name not in NO_DEFAULT:
        raise ScanError(f"{setting.at}: no default this scanner can read for {name}")
    return Key(PREFS, (name,), "enum" if setting.values else type, default=default, values=setting.values, secret=secret, saved=bool(setting.sets))


def _or(words: set[str]) -> str:
    return " or ".join(sorted(words)) or "nothing"


def _provider(source: Source, found: dict[str, _Setting]) -> None:
    """Every key the settings provider names."""
    what = "how a setting is read and written"
    skipped = [source.same(name, code, what) for name, code in HELPERS.items()]
    for index in [*_calls(source), *source.find("_bgGuardMode("), *source.find("_setBgGuardMode(")]:
        if not any(start <= index < end for start, end in skipped) and not source.declares(index):
            _call(source, index, found, None)
    _prefs(source)
    enums = {source.tokens[index + 1]: _members(source, index) for index in source.find("enum") if source.tokens[index + 2] == "{"}
    for name in _getters(source):
        _choice(source, name, enums, found)
    _colour(source, found)


def _calls(source: Source) -> list[int]:
    """Where each call that reads or writes a setting has its name."""
    return [index for index, token in enumerate(source.tokens[:-1]) if (token in _GETS or token in _SETS) and source.tokens[index + 1] == "("]


def _call(source: Source, index: int, found: dict[str, _Setting], computed: set[tuple[str, str]] | None) -> None:
    """A call's key, its type and its default."""
    method, arguments = source.tokens[index], source.arguments(index + 1)
    if not arguments:
        raise ScanError(f"{source.at(index)}: {method} names no key")
    guard = method in ("_bgGuardMode", "_setBgGuardMode")
    for argument, type in ((arguments[0], "string"), (arguments[1], "bool")) if method == "_bgGuardMode" else ((arguments[0], None),):
        name = source.string(argument.start, argument.end) or source.constant(source.text(argument.start, argument.end))
        if name is None:
            if computed is not None and (source.path, source.text(argument.start, argument.end)) in computed:
                continue
            raise ScanError(f"{source.at(index)}: {method} takes the key {source.text(argument.start, argument.end)}, which this scanner can't tell")
        setting = found.setdefault(name, _Setting(source.at(index)))
        if method in _SETS or method == "_setBgGuardMode":
            setting.sets.add(_SETS.get(method, "string"))
            continue
        setting.gets.add(type or _GETS[method])
        if not guard:
            default = _default(source, index, _GETS[method])
            if default is not None:
                setting.defaults.add(default)


def _default(source: Source, index: int, type: str) -> str | None:
    """What a read comes to where nothing is set: the value after its ??, or what a comparison takes a missing one for."""
    after = source.close(index + 1) + 1
    sign, value = source.tokens[after], source.tokens[after + 1]
    if source.tokens[index] == "getSettingBool":
        return "false"
    if sign == "??":
        if re.fullmatch(_LITERAL.get(type, "(?!)"), value) and source.tokens[after + 2] in (";", ")"):
            return value
        if type == "string" and source.tokens[after + 2] == ";":
            return source.string(after + 1, after + 2) or None  # an empty text is no text to getSettingString
        return None
    if type == "bool" and sign in ("==", "!=") and value in ("true", "false"):
        return "false" if value == "true" else "true"
    return None


def _prefs(source: Source) -> None:
    """Every use of the preferences is one this scanner reads, or a removal, and they are opened as they are, with no prefix of
    Obtainium's own."""
    declared = source.one("SharedPreferences? prefs;", "the preferences")
    opened = source.one("prefs = await SharedPreferences.getInstance();", "the preferences")
    for index, token in enumerate(source.tokens):
        if token.startswith("SharedPreferences") and index not in (declared, opened + 3):
            raise ScanError(f"{source.at(index)}: the preferences are set up in a way this scanner doesn't read: {source.text(index, index + 4)}")
        if token == "prefs" and index not in (declared + 2, opened):
            dot, method, bracket = source.tokens[index + 1 : index + 4]
            if dot not in (".", "?.") or bracket != "(" or (method not in _GETS and method not in _SETS and method not in ("get", "remove")):
                raise ScanError(f"{source.at(index)}: a use of the preferences this scanner doesn't read: {source.text(index, index + 4)}")
    if len(source.find("prefs?.get(")) != 1:
        raise ScanError(f"{source.at(source.find('prefs?.get(')[-1])}: a setting read with no type")


def _getters(source: Source) -> list[str]:
    return [source.tokens[index + 1] for index in source.find("get") if source.tokens[index + 2] in ("{", "=>")]


def _members(source: Source, index: int) -> list[str]:
    """An enum's names, in order. One with more to it than names isn't read."""
    items = source.arguments(index + 2)
    if any(item.end - item.start != 1 for item in items):
        raise ScanError(f"{source.at(index)}: {source.tokens[index + 1]} is more than a list of names, which this scanner doesn't read")
    return [source.tokens[item.start] for item in items]


def _choice(source: Source, getter: str, enums: dict[str, list[str]], found: dict[str, _Setting]) -> None:
    """A getter that holds what is stored against a list: an enum's names, or two texts it names itself. The key is the one it
    reads as `stored`, and the default is what its last return comes to."""
    start, end = source.body(getter, "a setting's getter")
    guards = source.find("_bgGuardMode(", start, end)
    if guards:
        start, end = source.body("_bgGuardMode", "a setting's getter")
        name = source.string(guards[0] + 2, guards[0] + 3)
    else:
        stored = source.find("final stored =", start, end)
        if not stored:
            if source.find(".values", start, end):
                raise ScanError(f"{source.at(start)}: {getter} goes by an enum, but not by what it has stored, which this scanner doesn't read")
            return
        call = next(index for index in range(stored[0], end) if source.tokens[index] == "(") - 1
        name = source.string(call + 2, call + 3)
    used = {source.tokens[index] for index in range(start, end - 2) if source.tokens[index + 1 : index + 3] == [".", "values"]}
    last = start + max((index for index, token in enumerate(source.tokens[start:end]) if token == "return"), default=0) + 1
    setting = found.get(name or "")
    if setting is None:
        raise ScanError(f"{source.at(start)}: {getter} reads what it has stored by a key this scanner can't tell")
    if not used:
        if setting.gets == {"string"}:
            setting.values, default = _texts(source, getter, last, end)
            setting.defaults = {default}
        return  # a number with a floor (updateInterval)
    if len(used) != 1 or not used <= enums.keys():
        raise ScanError(f"{source.at(start)}: {getter} goes by {_or(used)}, not by one enum of this file")
    kind = used.pop()
    names = enums[kind]
    chosen = re.fullmatch(rf"(?:\(? ?_getBool \( '\w+' \) (?:== (?:true|false)|\?\? false \)) \? {kind} \. \w+(?: \. name)? : )?{kind} \. (\w+)(?: \. name)? ;", source.text(last, end))
    if chosen is None or chosen[1] not in names:
        raise ScanError(f"{source.at(last)}: {getter}'s default isn't one this scanner can read: {source.text(last, end)}")
    by_number = "int" in setting.gets
    values = tuple((str(number), name) if by_number else (name, None) for number, name in enumerate(names))
    setting.values, setting.defaults = values, {str(names.index(chosen[1])) if by_number else chosen[1]}


def _texts(source: Source, getter: str, start: int, end: int) -> tuple[tuple[tuple[str, None], ...], str]:
    """`stored == 'a' || stored == 'b' ? stored! : 'c'`: the three texts, and the last, which is the default."""
    text = source.text(start, end)
    if not re.fullmatch(r"stored == '\w+'(?: \|\| stored == '\w+')* \? stored ! : '\w+' ;", text):
        raise ScanError(f"{source.at(start)}: {getter} holds what it has stored against something this scanner doesn't read: {text}")
    texts = re.findall(r"'(\w+)'", text)
    return tuple((value, None) for value in texts), texts[-1]


def _colour(source: Source, found: dict[str, _Setting]) -> None:
    """themeColor's default, a colour this file names, as the whole number it is stored as."""
    what = "the theme colour's default"
    start, end = source.body("themeColor", what)
    source.one("final int? colorCode = _getInt('themeColor'); return (colorCode != null) ? Color(colorCode) : obtainiumThemeColor;", what, start, end)
    number = source.tokens[source.one("const Color obtainiumThemeColor = Color(", what) + 6]
    if not re.fullmatch(r"0x[0-9a-fA-F]{8}", number):
        raise ScanError(f"{source.path}: {what} is {number}, not a colour's number")
    found["themeColor"].defaults.add(str(int(number, 16)))


def _sweep(tree: Tree, files: dict[str, Source], found: dict[str, _Setting]) -> None:
    """The keys the rest of lib/ names, in every file that reaches the settings."""
    calls = [f"{method}(" for method in (*_GETS, *_SETS)]
    marked = {path for path, _line in tree.lines_holding(["SharedPreferences", "prefs", *calls], (".dart",)) if path.startswith("lib/")}
    for path in sorted(marked - {SETTINGS}):
        source = files[path] if path in files else Source(tree.read(path), path)
        for index, token in enumerate(source.tokens):
            if token.startswith("SharedPreferences"):
                raise ScanError(f"{source.at(index)}: the preferences are opened outside {SETTINGS}")
            if token == "prefs" and source.tokens[index - 1] in (".", "?.") and source.tokens[index + 1] != "==":
                method = source.tokens[index + 2] if source.tokens[index + 1] in (".", "?.") else None
                if method not in _GETS and method not in _SETS and (path, method) not in ((TRANSFER, "get"), (TRANSFER, "getKeys")):
                    raise ScanError(f"{source.at(index)}: a use of the preferences this scanner doesn't read: {source.text(index, index + 4)}")
        for index in _calls(source):
            if source.tokens[index - 1] in (".", "?.") and _on_settings(source, index):
                _call(source, index, found, COMPUTED)
    opened = [path for path, _line in tree.lines_holding(["SharedPreferences"], (".kt", ".java")) if path.startswith("android/app/src/")]
    if opened:
        raise ScanError(f"{opened[0]}: Android code that opens preferences, which this scanner doesn't read")


def _on_settings(source: Source, index: int) -> bool:
    """Whether a call is on the preferences or by a name only the settings provider has: an app's own settings have a
    getString too."""
    return source.tokens[index] in HELPERS or source.tokens[index - 2] == "prefs"


def _fields(tree: Tree, base: Source, found: dict[str, _Setting]) -> set[str]:
    """The keys of the Source-specific screen's fields, and which of them are passwords. Its screen reads and writes each."""
    what, getter = "the sources' own settings", "sourceConfigSettingFormItems"
    passwords: set[str] = set()
    base.same(getter, "[]", what)
    for path in sorted({path for path, _line in tree.lines_holding([f"get {getter}"], (".dart",)) if path.startswith("lib/")} - {APP_SOURCE}):
        source = Source(tree.read(path), path)
        start, end = source.body(getter, what)
        if source.tokens[start] != "[" or source.close(start) != end - 1:
            raise ScanError(f"{source.at(start)}: {what} are more than a list, which this scanner doesn't read")
        for item in source.arguments(start):
            _field(source, item, found, passwords, what)
    if not passwords:
        raise ScanError(f"{SOURCES}: {what} have no password field")
    return passwords


def _field(source: Source, item: Argument, found: dict[str, _Setting], passwords: set[str], what: str) -> None:
    """One field: a text or a switch, or a call to a function of the file that is one."""
    start = item.start
    if source.tokens[start].startswith("_") and source.tokens[start + 1] == "(" and source.close(start + 1) == item.end - 1:
        start, _end = source.body(source.tokens[start], what)
    kind = source.tokens[start]
    if kind not in ("GeneratedFormTextField", "GeneratedFormSwitch"):
        raise ScanError(f"{source.at(item.start)}: a field this scanner doesn't read: {source.text(item.start, item.start + 3)}")
    key, *rest = source.arguments(start + 1)
    name = source.string(key.start, key.end) or source.constant(source.text(key.start, key.end))
    if name is None:
        raise ScanError(f"{source.at(start)}: a field with the key {source.text(key.start, key.end)}, which this scanner can't tell")
    setting = found.setdefault(name, _Setting(source.at(start)))
    switch = kind == "GeneratedFormSwitch"
    setting.gets.add("bool" if switch else "string")
    setting.sets.add("bool" if switch else "string")
    if switch:
        setting.defaults.add("false")  # by getSettingBool, which its screen and its source read it with
    for argument in rest:
        if argument.name == "password":
            if source.text(argument.start, argument.end) not in ("true", "false"):
                raise ScanError(f"{source.at(argument.start)}: whether {name} is a password isn't said outright")
            if source.tokens[argument.start] == "true":
                passwords.add(name)


def _secret_suffix(source: Source) -> str:
    """How a secret's key ends, by what the export leaves out of an entry's settings and of the app's."""
    start, end = source.body("generateExportJSON", "what the export leaves out")
    endings = _EXPORTS.findall(source.text(start, end))
    if len(endings) != 2 or len(set(endings)) != 1:
        raise ScanError(f"{source.at(start)}: what the export leaves out isn't one ending, of an entry's settings and of the app's: {endings}")
    return endings[0]


# --- the import --------------------------------------------------------------------------------------


def _import(files: dict[str, Source], english: dict[str, object], where: dict[str, str]) -> Place:
    """The file the import takes: the settings in it, each replacing its own and no other, and how it is asked for."""
    what = "what the import takes"
    files[TRANSFER].same("import", IMPORT, what)
    files[TRANSFER].same("_applyImportedSettings", APPLY, what)
    page = files[IMPORT_PAGE]
    data, _end = page.same("_importData", IMPORT_DATA, "how the import ends")
    start, end = page.body("_runObtainiumImport", "how the import starts")
    page.one("file = await FilePicker.pickFile();", "how the import starts", start, end)
    page.one("await _importData(context, data);", "how the import starts", start, end)
    where[place_item(COPY)] = page.at(data)
    return Place("file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried(PREFS, (UNDER,)),),
                 read=Read("asked", _steps(files, english), _says(english), _word(english, "continue")))


def _steps(files: dict[str, Source], english: dict[str, object]) -> tuple[str, ...]:
    """What to tap, from the app list on: the button that opens the settings, the row whose page has the import, the import."""
    what = "the way to the import"
    nav = files[NAVIGATION]
    nav.one("SettingsPage()", what, *nav.body("pushSettingsPage", what))
    return (
        _word(english, _tapped(files[HOME], "IconButton(", "onPressed", "NavHelper.pushSettingsPage(", "tooltip", what)),
        _word(english, _tapped(files[SETTINGS_PAGE], "_settingsRow(", "onTap", "ImportSection()", "title", what)),
        _word(english, _tapped(files[IMPORT_PAGE], "ActionListTile(", "onTap", "_runObtainiumImport(", "label", what)),
    )


def _tapped(source: Source, widget: str, action: str, does: str, label: str, what: str) -> str:
    """The name of the words on the one `widget` whose `action` does something: one that is always there."""
    found = []
    for index in source.find(widget):
        tapped = [each for each in source.arguments(index + 1) if each.name == action]
        if tapped and source.find(does, tapped[0].start, tapped[0].end):
            found.append(index)
    if len(found) != 1:
        raise ScanError(f"{source.path}: {what}: {len(found)} of its {widget}…) lead to {does}…), not one")
    hidden = source.condition(found[0])
    if hidden is not None:
        raise ScanError(f"{source.at(hidden)}: {what}: what leads to {does}…) isn't always shown")
    words = source.argument(found[0] + 1, label, what)
    name = source.string(words.start + 2, words.end - 1) if source.tokens[words.start : words.start + 2] == ["tr", "("] else None
    if name is None:
        raise ScanError(f"{source.at(words.start)}: {what}: a {label} this scanner doesn't read: {source.text(words.start, words.end)}")
    return name


def _english(text: str) -> dict[str, object]:
    try:
        words = json.loads(text)
    except ValueError as exc:
        raise ScanError(f"{ENGLISH}: not readable JSON ({exc})") from exc
    if not isinstance(words, dict):
        raise ScanError(f"{ENGLISH}: not a map of words")
    return words


def _word(english: dict[str, object], name: str, holes: int = 0) -> str:
    """The English text called `name`, with as many {} as it should have, and no link to another text."""
    text = english.get(name)
    if not isinstance(text, str) or not text or text.count("{}") != holes or "{" in text.replace("{}", "") or "@:" in text:
        raise ScanError(f"{ENGLISH}: {name} isn't a text with {holes} gaps: {text!r}")
    return text


def _says(english: dict[str, object]) -> dict[str, str]:
    """The message at the end of an import that had settings, for one app and for any other number, as IMPORT_DATA puts it together."""
    counted = english.get("apps")
    if not isinstance(counted, dict) or set(counted) != {"one", "other"}:
        raise ScanError(f"{ENGLISH}: apps isn't a text for one and a text for any other number: {counted!r}")
    return {
        number: _word(english, "importedX", 1).replace("{}", _word(counted, number, 1).lower().replace("{}", "{n}")) + f" + {_word(english, 'settings').lower()}"
        for number in ("one", "other")
    }


# --- the app list, the build -------------------------------------------------------------------------


def _app_data(files: dict[str, Source], where: dict[str, str]) -> Place:
    """The folder with a file for each app, in the app's external storage, or its own where that can't be had."""
    what = "the app list"
    for path, name, code in APP_LIST:
        files[path].one(code, what, *files[path].body(name, what))
    provider, lifecycle = files[PROVIDER], files[LIFECYCLE]
    start, end = provider.body("getAppStorageDir", what)
    provider.one("final extDir = await getExternalStorageDirectory(); if (extDir != null) {", what, start, end)
    provider.one("return extDir;", what, start, end)
    start, end = lifecycle.body("getAppsDir", what)
    for index in range(start, end):
        if match := _FOLDER.fullmatch(lifecycle.tokens[index]):
            where[place_item("app_data")] = lifecycle.at(index)
            return Place("folder", at=(Alternative("app_external", match[1]), Alternative("private", when="fallback")))
    raise ScanError(f"{lifecycle.at(start)}: {what}: getAppsDir names no folder this scanner reads")


def _version(text: str) -> tuple[str, str]:
    match = _VERSION.search(text)
    if match is None:
        raise ScanError(f"{PUBSPEC}: no version: line with a version and a build number")
    return match[1], f"{PUBSPEC}:{text.count(chr(10), 0, match.start()) + 1}"


def _build(text: str, where: dict[str, str]) -> Build:
    """The flavour the release workflow builds, which adds nothing to the package. Its target SDK is Flutter's own, which no
    file of Obtainium's gives."""
    lines = [line.split("//")[0].rstrip() for line in text.splitlines()]
    package = re.findall(r'^\s*applicationId = "([\w.]+)"$', "\n".join(lines), re.MULTILINE)
    target = re.findall(r"^\s*targetSdk = (\d+|flutter\.targetSdkVersion)$", "\n".join(lines), re.MULTILINE)
    flavor = re.search(rf'create\("{FLAVOR}"\) \{{([^}}]*)\}}', "\n".join(lines))
    if len(package) != 1 or len(target) != 1:
        raise ScanError(f"{GRADLE}: not one applicationId and one targetSdk this scanner reads")
    if flavor is None or not re.search(r'applicationIdSuffix = ""$', flavor[1], re.MULTILINE):
        raise ScanError(f"{GRADLE}: no {FLAVOR} flavour whose package has no suffix")
    where["build"] = f"{GRADLE}:{next(number for number, line in enumerate(lines, 1) if 'applicationId = ' in line)}"
    return Build(package[0], FLAVOR, int(target[0]) if target[0].isdigit() else None)
