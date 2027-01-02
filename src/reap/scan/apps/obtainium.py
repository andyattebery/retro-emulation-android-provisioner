"""Obtainium's scanner: its settings, the import that takes them, and its app list, read from ImranR98/Obtainium's Dart.

Obtainium keeps its settings in Flutter's preferences file, in its own storage, which adb can't reach. Its "Obtainium import"
reads a file you pick, and puts the settings in it into that file: a settings copy the app only reads (`read`).

Files read:

- lib/providers/settings_provider.dart: nearly every setting. Each call on the preferences names its key as a text, or is in
  one of the helpers in HELPERS, which are compared whole, since each key's type and default rest on what they do;
- lib/app_sources/: the fields each source has on the Source-specific screen, the tokens among them, and the three keys two
  sources keep for themselves. That the screen writes each field to the settings, and that the sources read it there;
- lib/providers/apps_provider_import_export.dart: what the import takes, and which settings the export calls secret;
- lib/pages/ and lib/utils/nav_helper.dart: the way to the import and what it says at the end, with the words from
  assets/translations/en.json;
- lib/providers/apps_provider_lifecycle.dart, apps_provider.dart and lib/models/app.dart: the app list, one file for each app,
  which reap reads back. What reap.obtainium.applist goes by is pinned here;
- pubspec.yaml and android/app/build.gradle.kts: the version and the build.

Every Dart file under lib/ that reaches the settings is swept: a call whose key this can't tell is a scanner problem, and so is
Android code that opens preferences.

Keys go by the app's own names, as its import has them. In the preferences file Flutter's plugin puts `flutter.` before each.

The functions the facts rest on most (SAME) are compared whole, token for token, because a pin can't tell a call that is made
from one that a new condition skips: how a setting is read and written, the import from its tap to its message, and where the
app list is. Spacing, comments and the formatter's commas never count.

The release is the one reap installs: Obtainium isn't in the pack, so it's the one the built-in source picks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from reap.appdata import Alternative, Build, Carried, Facts, Key, Place, Read, Scan, TurnsOff, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps.dart import Argument, Source, tokens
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
    "what a function does that a setting or a tap goes through, beyond those in SAME: a source that reads its fields from elsewhere, or a page that hides the one in it",
    "a value Obtainium sets by itself where you set none, as it starts or where it moves an older version's setting",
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
    "getBool": "bool", "getInt": "int", "getDouble": "float", "getString": "string", "getStringList": "string_set",
}
_SETS = {
    "setBool": "bool", "setInt": "int", "setDouble": "float", "setString": "string", "setStringList": "string_set",
    "setSettingString": "string", "setSettingBool": "bool",
}
# What a file outside the provider may call: names only it has. An app's own settings have a getString too.
_PUBLIC = tuple(name for name in HELPERS if not name.startswith("_"))
_IN_TEXT = re.compile(rf"\b(?:prefs|{'|'.join(HELPERS)})\b")
_LITERAL = {"bool": r"true|false", "int": r"\d+", "float": r"\d+\.\d+"}
NO_DEFAULT = frozenset({"searchDeselected"})  # saved, with a default no source line gives
# Secret though the export has them: AppGallery's session, whose signature Obtainium's requests to it carry.
SECRETS = frozenset({"huaweiAppGallery-session"})

# The Source-specific screen writes each field it shows, and a source reads its own, but for an app whose entry has one.
FORM = """
    final settingsProvider = context.read<SettingsProvider>();
    final allSourceConfigItems = context.read<SourceProvider>().sources.expand((e) => e.sourceConfigSettingFormItems).map((e) => e.clone()).toList();
    for (var item in allSourceConfigItems) {
      if (item is GeneratedFormSwitch) { item.value = settingsProvider.getSettingBool(item.key); }
      else { item.value = settingsProvider.getSettingString(item.key); }
    }
    return GeneratedForm(
      tileMode: true,
      items: allSourceConfigItems.map((e) => [e]).toList(),
      onValueChanges: (values, valid, isBuilding) {
        if (valid && !isBuilding) {
          values.forEach((key, value) {
            final formItem = allSourceConfigItems.where((i) => i.key == key).firstOrNull;
            if (formItem is GeneratedFormSwitch) { settingsProvider.setSettingBool(key, value == true); }
            else { settingsProvider.setSettingString(key, value ?? ''); }
          });
        }
      },
    );"""
VALUES = """
    final Map<String, String> results = {};
    for (var e in sourceConfigSettingFormItems) {
      var val = hostChanged && !hostIdenticalDespiteAnyChange
          ? (additionalSettings[e.key] ?? (e is GeneratedFormSwitch ? false : ''))
          : (additionalSettings[e.key] is String && (additionalSettings[e.key] as String).isNotEmpty)
          ? additionalSettings[e.key]
          : (e is GeneratedFormSwitch ? settingsProvider.getSettingBool(e.key).toString() : settingsProvider.getSettingString(e.key));
      if (val != null) {
        if (e is GeneratedFormSwitch) { val = val.toString(); }
        results[e.key] = val;
      }
    }
    return results;"""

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
# From the tap to the file's text, whatever file it is.
PICK = """
    final settingsProvider = context.read<SettingsProvider>();
    settingsProvider.selectionClick();
    final PlatformFile? file;
    try { file = await FilePicker.pickFile(); } catch (e) { if (context.mounted) _showImportError(e, context); return; }
    if (file == null) { if (context.mounted) showMessage(tr('cancelled'), context); return; }
    if (mounted) { setState(() { importInProgress = true; }); }
    try {
      final String data;
      if (file.path != null) { data = await File(file.path!).readAsString(); }
      else {
        final bytesData = await file.readAsBytes();
        if (bytesData.isEmpty) { throw ObtainiumError(tr('noFilePickerAvailable')); }
        data = utf8.decode(bytesData);
      }
      if (!context.mounted) return;
      await _importData(context, data);
    } catch (e) { if (context.mounted) _showImportError(e, context); }
    finally { if (mounted) { setState(() { importInProgress = false; }); } }"""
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

# After an import the categories get what the apps in the list have, and are written again.
CATEGORIES = """
    final cats = Map<String, int>.from(settingsProvider.categories);
    apps.forEach((key, value) {
      for (var c in value.app.categories) { if (!cats.containsKey(c)) { cats[c] = generateRandomLightColor().toARGB32(); } }
    });
    settingsProvider.setCategories(cats, appsProvider: this);"""
OPEN_SETTINGS = """
    Navigator.of(context).push(
      MaterialPageRoute(traversalEdgeBehavior: traversalEdgeBehaviorFor(context), builder: (_) => const SettingsPage()),
    );"""
STORAGE = """
    try {
      final extDir = await getExternalStorageDirectory();
      if (extDir != null) {
        if (!extDir.existsSync()) { extDir.createSync(recursive: true); }
        return extDir;
      }
    } catch (_) {}
    return await getApplicationDocumentsDirectory();"""
APPS_DIR = """
    final cached = cachedAppsDir;
    if (cached != null && cached.existsSync()) return cached;
    cachedAppsDir = null;
    final Directory appsDir = Directory('${(await getAppStorageDir()).path}/<folder>');
    try { if (!appsDir.existsSync()) { appsDir.createSync(recursive: true); } }
    catch (_) {
      final fallbackDir = Directory('${(await getApplicationDocumentsDirectory()).path}/<folder>');
      if (!fallbackDir.existsSync()) { fallbackDir.createSync(recursive: true); }
      return cachedAppsDir = fallbackDir;
    }
    return cachedAppsDir = appsDir;"""
WRITE = """
    if (!isValidAppId(app.id)) {
      AppLogger.warn('Refusing to write app JSON with unsafe ID: ${app.id}');
      throw ObtainiumError(tr('invalidInput'));
    }
    Future<void> attempt() async {
      final String filePath = '${(await getAppsDir()).path}/${app.id}.json';
      final String tmpPath = '$filePath.${DateTime.now().microsecondsSinceEpoch}-${_saveTempCounter++}.tmp';
      await File(tmpPath).writeAsString(jsonEncode(app.toJson()), flush: true);
      await File(tmpPath).rename(filePath);
    }
    try { await attempt(); } on FileSystemException { cachedAppsDir = null; await attempt(); }"""
PLACEHOLDER = "return RegExp(r'^[0-9]+$').hasMatch(app.id) || RegExp(r'^[0-9a-f]{12}$').hasMatch(app.id);"
# What an import leaves of an entry: all it says, but for the version installed here. So its last check is the entry's own,
# which is how reap sees an import land that changes nothing else.
CHECKED = "lastUpdateCheck: json['lastUpdateCheck'] == null ? null : DateTime.fromMicrosecondsSinceEpoch(json['lastUpdateCheck'])"
PREPARED = "return app.copyWith(installedVersion: resolveImportedInstalledVersion(app, deviceInstalledVersion), allowIdChange: false);"
# What Obtainium turns off itself in an entry, which it does as it saves one (APP_LIST), and what it then writes of each.
OFF = """
    settings[installedVersionMatchSetting] = match.name;
    settings[versionDetectionSetting] = match != InstalledVersionMatch.off;
    settings[useVersionCodeAsOSVersionSetting] = match == InstalledVersionMatch.code;"""
TURN_OFF = """
    final settings = Map<String, dynamic>.from(app.additionalSettings);
    setInstalledVersionMatch(settings, InstalledVersionMatch.off);
    addAutoDisabledSettingNotice(settings, versionDetectionSetting, versionFormatMismatchReason);
    return app.copyWith(additionalSettings: settings);"""
TURNED_OFF, WITH_IT = "versionDetectionSetting", {"installedVersionMatchSetting": "off", "useVersionCodeAsOSVersionSetting": False}
# The functions compared whole, and what a difference in each is about.
SAME = (
    *((SETTINGS, name, code, "how a setting is read and written") for name, code in HELPERS.items()),
    (SETTINGS_PAGE, "_buildSourceSpecificForm", FORM, "where the sources' own settings are kept"),
    (APP_SOURCE, "getSourceConfigValues", VALUES, "where the sources' own settings are kept"),
    (TRANSFER, "import", IMPORT, "what the import takes"),
    (TRANSFER, "_applyImportedSettings", APPLY, "what the import takes"),
    (IMPORT_PAGE, "_runObtainiumImport", PICK, "how the import starts"),
    (IMPORT_PAGE, "_importData", IMPORT_DATA, "how the import ends"),
    (LIFECYCLE, "addMissingCategories", CATEGORIES, "what the import changes beside its settings"),
    (NAVIGATION, "pushSettingsPage", OPEN_SETTINGS, "the way to the import"),
    (PROVIDER, "getAppStorageDir", STORAGE, "the app list"),
    (LIFECYCLE, "_writeAppJson", WRITE, "the app list"),
    (APP, "isTempId", PLACEHOLDER, "the app list"),
    (APP, "setInstalledVersionMatch", OFF, "the app list"),
    (APP, "autoDisableVersionDetection", TURN_OFF, "the app list"),
    (TRANSFER, "prepareImportedApp", PREPARED, "the app list"),
)

# What else reap.obtainium.applist goes by, each in one function: (file, function, code).
APP_LIST = (
    (LIFECYCLE, "reconcileInstallStatus", "app = autoDisableVersionDetection(app);"),
)
# The widgets around what is tapped: each shows what it is given, and asks for no tap of its own.
HOME_AROUND = frozenset({"CustomAppBar", "CustomScrollView", "Scrollbar", "RefreshIndicator", "GestureDetector", "Scaffold", "PopScope"})
ROW_AROUND = frozenset({"shapeCardTiles", "Column"})
TILE_AROUND = frozenset({"ConnectedCard", "Column"})
PAGE = ("Column", "_pushPage", "_settingsRow")  # from the import out to its row
# The names reap reads in an app's file, each with what toJson puts there.
ENTRY = {"id": "id", "url": "url", "overrideSource": "overrideSource", "additionalSettings": "jsonEncode ( additionalSettings )",
         "lastUpdateCheck": "lastUpdateCheck ?. microsecondsSinceEpoch"}
_FOLDER = re.compile(r"'\$\{\(await getAppStorageDir\(\)\)\.path\}/([\w-]+)'")
_EXPORTS = re.compile(r"removeWhere \( \( (?:\w+|\w+ , \w+) \) => \w+ \. endsWith \( '([^']+)' \) \)")
# All the export does, around the one ending it leaves out of an entry's settings and of the app's.
EXPORT = """
    int shouldExportSettings = settingsProvider.exportSettings;
    if (overrideExportSettings != null) { shouldExportSettings = overrideExportSettings; }
    final appList = apps.values
        .where((e) => appIds == null || appIds.contains(e.app.id))
        .where((e) => !settingsProvider.exportInstalledOnly || e.app.installedVersion != null)
        .map((e) {
          final json = e.app.toJson();
          if (shouldExportSettings < 2) {
            final additionalSettings = jsonDecode(json['additionalSettings'] as String) as Map<String, dynamic>;
            additionalSettings.removeWhere((key, _) => key.endsWith('<suffix>'));
            json['additionalSettings'] = jsonEncode(additionalSettings);
          }
          return json;
        })
        .toList();
    Map<String, dynamic>? settingsMap;
    if (shouldExportSettings > 0) {
      final settingsValueKeys = settingsProvider.prefs?.getKeys().toSet();
      if (shouldExportSettings < 2) { settingsValueKeys?.removeWhere((k) => k.endsWith('<suffix>')); }
      settingsMap = Map<String, Object?>.fromEntries(
        (settingsValueKeys?.map((key) => MapEntry(key, settingsProvider.prefs?.get(key))).toList()) ?? [],
      );
    }
    final schema = ExportSchema(
      schemaVersion: currentExportSchemaVersion,
      exportedAt: DateTime.now().toIso8601String(),
      appVersion: kPackageVersion,
      apps: appList,
      settings: settingsMap,
    );
    return schema.toJson();"""
# The getters that are read, each with nothing in it that changes what the setting says: a switch or a number, with its default;
_READ = r"(?:_getBool|_getInt|_getDouble|getSettingBool|prefs \?\. get(?:Bool|Int|Double))"
_READS = re.compile(rf"(?<!\w){_READ} \(")
_ONE = rf"{_READ} \( \S+ \)"
_GETTER = re.compile(rf"(?:return )?{_ONE}(?: \?\? [\w.]+)?(?: ;)?|final stored = {_ONE} \?\? [\w.]+ ; return stored < 0 \? 0(?:\.0)? : stored ;")
# the theme's colour, as a number;
COLOUR = "final int? colorCode = _getInt('themeColor'); return (colorCode != null) ? Color(colorCode) : obtainiumThemeColor;"
# and a choice of the enum {kind}, kept as its place in it or by its name. An older version's switch may decide where none is kept.
_KEPT = r"final stored = (?P<call>\w+|prefs \?\. \w+) \( (?P<key>\S+) \) ; "
_OLD = r"(?:final (?P<old>\w+) = _getBool \( \S+ \) ; if \( (?P=old) != null \) \{{ return (?P=old) \? {kind} \. \w+ : {kind} \. \w+ ; \}} )?"
_NONE = (r"return (?:\(? ?_getBool \( '\w+' \) (?:== (?:true|false)|\?\? false \)) \? {kind} \. \w+(?: \. name)? : )?"
         r"{kind} \. (?P<default>\w+)(?: \. name)? ;")
# A choice of texts the getter names itself: `stored == 'a' || stored == 'b' ? stored! : 'c'`.
_NAMED_TEXTS = r"return stored == '\w+'(?: \|\| stored == '\w+')* \? stored ! : '(?P<default>\w+)' ;"
_BY_PLACE = (_KEPT + r"if \( stored != null && stored >= 0 && stored < {kind} \. values \. length \) \{{ return {kind} \. values \[ stored \] ; \}} " + _OLD + _NONE)
_BY_NAME = (_KEPT + r"if \( stored != null && {kind} \. values \. any \( \( (?P<each>\w+) \) => (?P=each) \. name == stored \) \) \{{ "
            r"return (?:stored|{kind} \. values \. byName \( stored \)) ; \}} " + _OLD + _NONE)
_VERSION = re.compile(r"^version: (\d+(?:\.\d+)+)\+\d+$", re.MULTILINE)


def newest(cache: GitCache, http: Http | None = None) -> Release:
    """The release reap installs, by the source in defaults.yaml, at its tag's commit."""
    return source_release(cache, SOURCE, "obtainium", http or Http())


def scan(tree: Tree) -> Scan:
    tree.fetch([*FILES, *(path for path in tree.paths(SOURCES) if path.endswith(".dart"))])
    where: dict[str, str] = {}
    files = {path: Source(tree.read(path), path) for path in FILES if path.endswith(".dart")}
    compared: dict[str, list[tuple[int, int]]] = {}
    for path, name, code, what in SAME:
        compared.setdefault(path, []).append(files[path].same(name, code, what))
    suffix, export = _secret_suffix(files[TRANSFER])
    compared[TRANSFER].append(export)
    keys = _keys(tree, files, compared, suffix, where)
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
    stored: set[str] = field(default_factory=set)  # what each write gives it, as the source has it
    defaults: set[str] = field(default_factory=set)
    values: tuple[tuple[str, str | None], ...] | None = None


def _keys(tree: Tree, files: dict[str, Source], compared: dict[str, list[tuple[int, int]]], suffix: str, where: dict[str, str]) -> tuple[Key, ...]:
    """Every setting. In the functions compared whole, a call may take whatever key a screen's field or an imported file has."""
    found: dict[str, _Setting] = {}
    _provider(files[SETTINGS], found, compared[SETTINGS])
    _sweep(tree, files, found, compared)
    passwords = _fields(tree, files[APP_SOURCE], found)
    for name in sorted(passwords):
        if not name.endswith(suffix):
            raise ScanError(f"{found[name].at}: {name} is a password field, but the export leaves out only what ends in {suffix}")
    if gone := SECRETS - found.keys():
        raise ScanError(f"{SOURCES}: no setting is called {_or(gone)} any more, and what replaced it may be a secret")
    keys = []
    for name, setting in found.items():
        where[key_item(PREFS, (name,))] = setting.at
        keys.append(_key(name, setting, name.endswith(suffix) or name in SECRETS))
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


def _within(index: int, ranges: list[tuple[int, int]]) -> bool:
    return any(start <= index < end for start, end in ranges)


def _provider(source: Source, found: dict[str, _Setting], helpers: list[tuple[int, int]]) -> None:
    """Every key the settings provider names."""
    if (part := next((index for index in source.find("part") if source.peek(index + 1)[:1] in ("'", '"')), None)) is not None:
        raise ScanError(f"{source.at(part)}: a part of the settings in another file, which this scanner doesn't read")
    for index, token in enumerate(source.tokens):
        if not _within(index, helpers) and (token in HELPERS or token in _GETS or token in _SETS):
            called = source.peek(index + 1) == "("
            if called and source.declares(index) or token == "_get" and source.tokens[index - 1] == "?" and source.peek(index + 1) == "<":
                continue
            if not called or token == "_get":
                raise ScanError(f"{source.at(index)}: {token} used in a way this scanner doesn't read: {source.text(index, index + 4)}")
            _call(source, index, found)
    _prefs(source)
    _texts_hold_none(source)
    enums = {source.tokens[index + 1]: _members(source, index) for index in source.find("enum") if source.tokens[index + 2] == "{"}
    chosen = {name for name, start, end in source.getters() if _choice(source, name, start, end, enums, found)}
    _plain(source, chosen | {"themeColor"})
    _colour(source, found)


def _call(source: Source, index: int, found: dict[str, _Setting]) -> None:
    """A call's key, its type and its default."""
    method, arguments = source.tokens[index], source.arguments(index + 1)
    if len(arguments) < (2 if method in _SETS or method in ("_bgGuardMode", "_setBgGuardMode") else 1):
        raise ScanError(f"{source.at(index)}: {method} names no key, or no value for it")
    guard = method in ("_bgGuardMode", "_setBgGuardMode")
    for argument, type in ((arguments[0], "string"), (arguments[1], "bool")) if method == "_bgGuardMode" else ((arguments[0], None),):
        name = source.string(argument.start, argument.end) or source.constant(source.text(argument.start, argument.end))
        if name is None:
            raise ScanError(f"{source.at(index)}: {method} takes the key {source.text(argument.start, argument.end)}, which this scanner can't tell")
        setting = found.setdefault(name, _Setting(source.at(index)))
        if method in _SETS or method == "_setBgGuardMode":
            setting.sets.add(_SETS.get(method, "string"))
            setting.stored.add(source.text(arguments[1].start, arguments[1].end))
            continue
        setting.gets.add(type or _GETS[method])
        if not guard:
            default = _default(source, index, _GETS[method], name)
            if default is not None and source.peek(source.close(index + 1) + 1) == "??" and not _stands_alone(source, index):
                raise ScanError(f"{source.at(index)}: {name} has a default that something else may decide, which this scanner doesn't read")
            if default is not None:
                setting.defaults.add(default)


def _stands_alone(source: Source, index: int) -> bool:
    """Whether a read, with what it is on, is all that is returned, kept or given: not one side of a condition."""
    while source.tokens[index - 1] in (".", "?."):
        index = source.close(index - 2) if source.tokens[index - 2] == ")" else index - 2
    before = source.tokens[index - 1]
    if before == "(" and source.peek(source.close(index - 1) + 1) == "?":  # `(… ?? false) ? a : b`, of a getter that is read whole
        before = source.tokens[index - 2]
    return before in ("return", "=", "=>", ",", ":") or before == "(" and re.fullmatch(r"\w+", source.tokens[index - 2]) is not None


def _default(source: Source, index: int, type: str, name: str) -> str | None:
    """What a read comes to where nothing is set: the value after its ??, or what a comparison takes a missing one for. None
    where it says neither. A ?? with something else after it is a scanner problem."""
    after = source.close(index + 1) + 1
    sign, value = source.peek(after), source.peek(after + 1)
    if source.tokens[index] == "getSettingBool":
        return "false"
    if sign == "??":
        text = source.string(after + 1, after + 2) if after + 1 < len(source.tokens) else None
        if source.peek(after + 2) in (";", ")", ",") and (text is not None if type == "string" else re.fullmatch(_LITERAL.get(type, "(?!)"), value)):
            return (text or None) if type == "string" else value  # an empty text is no text to getSettingString
        if name in NO_DEFAULT:
            return None
        raise ScanError(f"{source.at(index)}: no default this scanner can read for {name}")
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
            dot, method, bracket = (source.peek(index + ahead) for ahead in (1, 2, 3))
            if dot not in (".", "?.") or bracket != "(" or (method not in _GETS and method not in _SETS and method not in ("get", "remove")):
                raise ScanError(f"{source.at(index)}: a use of the preferences this scanner doesn't read: {source.text(index, index + 4)}")
    if len(source.find("prefs?.get(")) != 1:
        raise ScanError(f"{source.at(source.find('prefs?.get(')[-1])}: a setting read with no type")


def _plain(source: Source, read: set[str]) -> None:
    """Every getter that reads a switch or a number gives it as it is, or its default, and nothing else decides. `read` are those
    read already."""
    for name, start, end in source.getters():
        text = source.text(start, end)
        if name not in read and _READS.search(text) and not _GETTER.fullmatch(text):
            raise ScanError(f"{source.at(start)}: {name} gives more than its setting and a default: {text}")


def _texts_hold_none(source: Source) -> None:
    """A text is one token, so a call in its ${…} isn't read."""
    for index, token in enumerate(source.tokens):
        if token[-1] in ("'", '"') and "${" in token and _IN_TEXT.search(token):
            raise ScanError(f"{source.at(index)}: a use of the settings inside a text, which this scanner doesn't read: {token}")


def _members(source: Source, index: int) -> list[str]:
    """An enum's names, in order. One with more to it than names isn't read."""
    items = source.arguments(index + 2)
    if any(item.end - item.start != 1 for item in items):
        raise ScanError(f"{source.at(index)}: {source.tokens[index + 1]} is more than a list of names, which this scanner doesn't read")
    return [source.tokens[item.start] for item in items]


def _choice(source: Source, getter: str, start: int, end: int, enums: dict[str, list[str]], found: dict[str, _Setting]) -> bool:
    """Whether a getter holds what is stored against a list, an enum's names or texts it names itself, which are then the
    setting's values. Its whole body has to be one this knows, so that nothing else decides what it gives."""
    guard = re.fullmatch(r"_bgGuardMode \( (\S+) , \S+ \)", source.text(start, end))
    if guard:  # the helper, which is compared whole, has the choice
        start, end = source.body("_bgGuardMode", "a setting's getter")
    text = source.text(start, end)
    used = {source.tokens[index] for index in range(start, end) if source.tokens[index + 1 : index + 3] == [".", "values"]}
    if not used and not (text.startswith("final stored = _getString ") and "stored ==" in text):
        return False
    if len(used) > 1 or not used <= enums.keys():
        raise ScanError(f"{source.at(start)}: {getter} goes by {_or(used)}, not by one enum of this file")
    kind = next(iter(used), "")
    place, name = (re.fullmatch(form.format(kind=kind), text) for form in (_BY_PLACE, _BY_NAME)) if kind else (None, re.fullmatch(_KEPT + _NAMED_TEXTS, text))
    chosen = place or name
    if chosen is None:
        raise ScanError(f"{source.at(start)}: {getter}'s default, or how it goes by what it has stored, isn't what this scanner can read: {text}")
    key = guard[1] if guard else chosen["key"]
    setting = found.get(key[1:-1] if key[0] in "'\"" else source.constant(key) or "")
    if setting is None:
        raise ScanError(f"{source.at(start)}: {getter} reads what it has stored by a key this scanner can't tell")
    if not kind:
        texts = re.findall(r"== '(\w+)'", text)
        setting.values, setting.defaults = tuple((value, None) for value in [*texts, chosen["default"]]), {chosen["default"]}
        return True
    names, default = enums[kind], chosen["default"]
    if default not in names:
        raise ScanError(f"{source.at(start)}: {getter}'s default, {default}, isn't in {kind}")
    written = r"\w+ \. index" if place else r"(?:\w+ \. )?\w+ \. name|\w+ \? \w+ \. \w+ \. name : \w+ \. \w+ \. name|resolved|mode"
    if not all(re.fullmatch(written, each) for each in setting.stored):
        raise ScanError(f"{source.at(start)}: {getter} isn't stored by its {'place' if place else 'name'} in {kind}: {_or(setting.stored)}")
    setting.values = tuple((str(number), each) if place else (each, None) for number, each in enumerate(names))
    setting.defaults = {str(names.index(default)) if place else default}
    return True


def _colour(source: Source, found: dict[str, _Setting]) -> None:
    """themeColor's default, a colour this file names, as the whole number it is stored as."""
    what = "the theme colour's default"
    source.same("themeColor", COLOUR, what)
    number = source.tokens[source.one("const Color obtainiumThemeColor = Color(", what) + 6]
    if not re.fullmatch(r"0x[0-9a-fA-F]{8}", number):
        raise ScanError(f"{source.path}: {what} is {number}, not a colour's number")
    found["themeColor"].defaults.add(str(int(number, 16)))


def _sweep(tree: Tree, files: dict[str, Source], found: dict[str, _Setting], compared: dict[str, list[tuple[int, int]]]) -> None:
    """The keys the rest of lib/ names, in every file that reaches the settings: from an extension of the provider too, which
    names nothing before a call."""
    marked = {path for path, _line in tree.lines_holding(["SharedPreferences", "prefs", *_PUBLIC], (".dart",)) if path.startswith("lib/")}
    for path in sorted(marked - {SETTINGS}):
        source = files[path] if path in files else Source(tree.read(path), path)
        _plain(source, set())
        _texts_hold_none(source)
        for index, token in enumerate(source.tokens):
            if token.startswith("SharedPreferences"):
                raise ScanError(f"{source.at(index)}: the preferences are opened outside {SETTINGS}")
            if token == "prefs" and source.peek(index + 1) != "==":
                method = source.peek(index + 2) if source.peek(index + 1) in (".", "?.") else None
                if method not in _GETS and method not in _SETS and method != "remove" and not _within(index, compared.get(path, [])):
                    raise ScanError(f"{source.at(index)}: a use of the preferences this scanner doesn't read: {source.text(index, index + 4)}")
            if (token in _PUBLIC or token in (*_GETS, *_SETS) and index > 1 and source.tokens[index - 2] == "prefs") and not _within(index, compared.get(path, [])):
                if source.peek(index + 1) != "(":
                    raise ScanError(f"{source.at(index)}: {token} used in a way this scanner doesn't read: {source.text(index, index + 4)}")
                _call(source, index, found)
    opened = [path for path, _line in tree.lines_holding(["SharedPreferences"], (".kt", ".java")) if path.startswith("android/app/src/")]
    if opened:
        raise ScanError(f"{opened[0]}: Android code that opens preferences, which this scanner doesn't read")


def _fields(tree: Tree, base: Source, found: dict[str, _Setting]) -> set[str]:
    """The keys of the Source-specific screen's fields, and which of them are passwords. Its screen reads and writes each (FORM)."""
    what, getter = "the sources' own settings", "sourceConfigSettingFormItems"
    passwords: set[str] = set()
    base.same(getter, "[]", what)
    for path in sorted({path for path, _line in tree.lines_holding(["getSourceConfigValues"], (".dart",)) if path.startswith("lib/")} - {APP_SOURCE}):
        source = Source(tree.read(path), path)
        for index in source.find("getSourceConfigValues("):
            if source.declares(index):
                raise ScanError(f"{source.at(index)}: {what} are read another way by one source, which this scanner doesn't read")
    for path in sorted({path for path, _line in tree.lines_holding([getter], (".dart",)) if path.startswith("lib/")} - {APP_SOURCE}):
        source = Source(tree.read(path), path)
        named = [index for index in source.find(getter) if source.tokens[index - 1] not in (".", "?.") or source.tokens[index - 2] == "this"]
        if not named:
            continue  # it only asks the sources for theirs
        if len(named) != 1 or source.tokens[named[0] - 1] != "get":
            raise ScanError(f"{source.at(named[-1])}: {what} are given by something else than a getter, which this scanner doesn't read")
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
    if source.peek(start + 1) != "(":
        raise ScanError(f"{source.at(start)}: a field made in a way this scanner doesn't read: {source.text(start, start + 4)}")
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


def _secret_suffix(source: Source) -> tuple[str, tuple[int, int]]:
    """How a secret's key ends, by what the export leaves out of an entry's settings and of the app's, and where the export is."""
    what = "what the export leaves out"
    start, end = source.body("generateExportJSON", what)
    endings = _EXPORTS.findall(source.text(start, end))
    if len(endings) != 2 or len(set(endings)) != 1:
        raise ScanError(f"{source.at(start)}: {what} isn't one ending, of an entry's settings and of the app's: {endings}")
    return endings[0], source.same("generateExportJSON", EXPORT.replace("<suffix>", endings[0]), what)


# --- the import --------------------------------------------------------------------------------------


def _import(files: dict[str, Source], english: dict[str, object], where: dict[str, str]) -> Place:
    """The file the import takes: the settings in it, each replacing its own, and how it is asked for. SAME has what the import
    does, and that it writes the categories again after (CATEGORIES)."""
    page = files[IMPORT_PAGE]
    where[place_item(COPY)] = page.at(page.body("_runObtainiumImport", "how the import starts")[0])
    return Place("file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried(PREFS, (UNDER,)),),
                 read=Read("asked", _steps(files, english), _says(english), _word(english, "continue")))


def _steps(files: dict[str, Source], english: dict[str, object]) -> tuple[str, ...]:
    """What to tap, from the app list on: the button that opens the settings, the row whose page has the import, the import."""
    what, settings = "the way to the import", files[SETTINGS_PAGE]
    section = settings.one("ImportSection()", what)
    start, end = settings.body("_pushPage", what)
    if settings.find("Navigator.of(context).push(", start, end) != [start] or not settings.find("childBuilder(ctx)", start, end):
        raise ScanError(f"{settings.at(start)}: {what}: _pushPage does more than show the page")
    settings.one("onTap: () { context.read<SettingsProvider>().selectionClick(); onTap(); }", what, *settings.body("_settingsRow", what))
    page = settings.around(section)
    if page[: len(PAGE)] != list(PAGE) or settings.condition(section) is not None:
        raise ScanError(f"{settings.at(section)}: {what}: the import isn't always straight on the page its row opens: it is in {', '.join(page)}")
    return (
        _word(english, _tapped(files[HOME], "IconButton(", "onPressed", "() { NavHelper.pushSettingsPage(context); }", "tooltip", HOME_AROUND, what)),
        _word(english, _tapped(settings, "_settingsRow(", "onTap", None, "title", ROW_AROUND, what, section)),
        _word(english, _tapped(files[IMPORT_PAGE], "ActionListTile(", "onTap", "importInProgress ? null : () => _runObtainiumImport(context)", "label", TILE_AROUND, what)),
    )


def _tapped(source: Source, widget: str, action: str, does: str | None, label: str, around: frozenset[str], what: str, holds: int = -1) -> str:
    """The name of the words on the one `widget` whose `action` is the code `does`, or has the token at `holds` in it. It is always
    there, and nothing but the widgets in `around` is around it: another might hide it, or want a tap of its own."""
    found = []
    for index in source.find(widget):
        for each in source.arguments(index + 1):
            if each.name == action and (source.tokens[each.start : each.end] == tokens(does) if does else each.start <= holds < each.end):
                found.append(index)
    if len(found) != 1:
        raise ScanError(f"{source.path}: {what}: {len(found)} of its {widget}…) lead to it, not one")
    hidden = source.condition(found[0])
    if hidden is not None:
        raise ScanError(f"{source.at(hidden)}: {what}: its {widget}…) isn't always shown")
    if others := [name for name in source.around(found[0]) if name not in around]:
        raise ScanError(f"{source.at(found[0])}: {what}: its {widget}…) is in {', '.join(others)}, which this scanner doesn't know")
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


def _named(app: Source, constant: str) -> str:
    """The setting of an entry that one of the source's constants names."""
    start = app.one(f"const String {constant} =", "the app list") + 4
    if not (match := re.fullmatch(r"'(\w+)'", app.peek(start))) or app.peek(start + 1) != ";":
        raise ScanError(f"{app.at(start)}: the app list: {constant} isn't a name")
    return match[1]


def _app_data(files: dict[str, Source], where: dict[str, str]) -> Place:
    """The folder with a file for each app, in the app's external storage, or its own where that can't be had."""
    what = "the app list"
    for path, name, code in APP_LIST:
        files[path].one(code, what, *files[path].body(name, what))
    app = files[APP]
    app.one(CHECKED, what)
    start, end = app.body("toJson", what)
    written = [app.text(each.start, each.end) for each in app.arguments(start)] if app.tokens[start] == "{" and app.close(start) == end - 1 else []
    if not written or any(each.startswith("...") for each in written):
        raise ScanError(f"{app.at(start)}: {what}: toJson isn't just a list of names, which this scanner doesn't read")
    for name, value in ENTRY.items():
        if [each for each in written if each.startswith(f"'{name}' :")] != [f"'{name}' : {value}"]:
            raise ScanError(f"{app.at(start)}: {what}: toJson doesn't write {name} once, as {value}")
    lifecycle = files[LIFECYCLE]
    start, end = lifecycle.body("getAppsDir", what)
    for index in range(start, end):
        if match := _FOLDER.fullmatch(lifecycle.tokens[index]):
            lifecycle.same("getAppsDir", APPS_DIR.replace("<folder>", match[1]), what)
            where[place_item("app_data")] = lifecycle.at(index)
            turns_off = TurnsOff(_named(app, TURNED_OFF), {_named(app, name): value for name, value in WITH_IT.items()})
            return Place("folder", at=(Alternative("app_external", match[1]), Alternative("private", when="fallback")), turns_off=turns_off)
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
