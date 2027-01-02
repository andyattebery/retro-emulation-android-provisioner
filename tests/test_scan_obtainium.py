import json

import pytest

from reap.appdata import Alternative, Build, Carried, Key, Place, Read, TurnsOff, load_mapping
from reap.appdata.common import data_dir
from reap.errors import ScanError
from reap.net import Http
from reap.scan.apps import SCANNERS, obtainium
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb
from tests.test_scan_release import Tags, release

PREFS = obtainium.PREFS
GITHUB, FORGEJO = "lib/app_sources/github.dart", "lib/app_sources/codeberg.dart"
HELPERS = "\n".join(
    f"  T {name}(String key) {'=>' if code.startswith('_get<') else '{'} {code}{';' if code.startswith('_get<') else ' }'}" for name, code in obtainium.HELPERS.items()
)
SETTINGS = """\
import 'package:shared_preferences/shared_preferences.dart';
const Color obtainiumThemeColor = Color(0xFF6438B5);

enum ThemeSettings { system, light, dark }

enum GroupByMode { none, category, source }

enum BgGuardMode { nothing, checksOnly, checksAndUpdates }

class SettingsProvider with ChangeNotifier {
  SharedPreferences? prefs;

  Future<void> _initializeSettings() async {
    prefs = await SharedPreferences.getInstance();
  }

""" + HELPERS + """

  void _migrate() {
    if (_getString('groupBy') != null) return;
    final legacy = _getBool('groupByCategory');
    if (legacy != null) {
      prefs?.setString('groupBy', legacy ? GroupByMode.category.name : GroupByMode.none.name);
      prefs?.remove('groupByCategory');
    }
  }

  ThemeSettings get theme {
    final stored = _getInt('theme');
    if (stored != null && stored >= 0 && stored < ThemeSettings.values.length) {
      return ThemeSettings.values[stored];
    }
    return ThemeSettings.system;
  }

  set theme(ThemeSettings t) {
    prefs?.setInt('theme', t.index);
  }

  Color get themeColor {
    final int? colorCode = _getInt('themeColor');
    return (colorCode != null) ? Color(colorCode) : obtainiumThemeColor;
  }

  set themeColor(Color c) {
    prefs?.setInt('themeColor', c.toARGB32());
  }

  String get groupBy {
    final stored = _getString('groupBy');
    if (stored != null && GroupByMode.values.any((m) => m.name == stored)) {
      return stored;
    }
    return _getBool('groupByCategory') == true ? GroupByMode.category.name : GroupByMode.none.name;
  }

  String get mode {
    final stored = _getString('mode');
    return stored == 'shizuku' || stored == 'dhizuku' ? stored! : 'auto';
  }

  set mode(String m) {
    prefs?.setString('mode', m);
  }

  BgGuardMode get guard => _bgGuardMode('guard', 'legacyGuard');

  set guard(BgGuardMode mode) => _setBgGuardMode('guard', mode);

  int get interval {
    final stored = _getInt('interval') ?? 360;
    return stored < 0 ? 0 : stored;
  }

  set interval(int min) {
    prefs?.setInt('interval', min);
  }

  double get slider => _getDouble('slider') ?? 6.0;

  set slider(double val) {
    prefs?.setDouble('slider', val);
  }

  bool get pinUpdates {
    return _getBool('pinUpdates') ?? true;
  }

  set pinUpdates(bool value) {
    // prefs?.setBool('commentedOut', value);
    prefs?.setBool('pinUpdates', value);
  }

  String? get exportName => getSettingString('exportName');

  set exportName(String? val) {
    prefs?.setString('exportName', val!);
  }

  List<String> get searchDeselected {
    return prefs?.getStringList('searchDeselected') ?? SourceProvider().sources.map((s) => s.id).toList();
  }

  set searchDeselected(List<String> list) {
    prefs?.setStringList('searchDeselected', list);
  }
}
"""
TRANSFER = """\
App prepareImportedApp(App app, String? deviceInstalledVersion) {
  """ + obtainium.PREPARED + """
}

extension AppsProviderImportExport on AppsProvider {
  Map<String, dynamic> generateExportJSON({List<String>? appIds, int? overrideExportSettings}) {""" + obtainium.EXPORT.replace("<suffix>", "-creds") + """
  }

  Future<MapEntry<List<App>, bool>> import(String appsJSON) async {""" + obtainium.IMPORT + """
  }

  void _applyImportedSettings(Map<String, dynamic> settingsMap) {""" + obtainium.APPLY + """
  }
}
"""
IMPORT_PAGE = """\
class _ImportSectionState extends State<ImportSection> {
  Widget build(BuildContext context) {
    return Column(
      children: [
        if (importInProgress) const LinearProgressIndicator(),
        ConnectedCard(
          child: ActionListTile(
            label: tr('obtainiumImport'),
            onTap: importInProgress ? null : () => _runObtainiumImport(context),
          ),
        ),
        ActionListTile(label: tr('importFromURLList'), onTap: () => _other(context)),
      ],
    );
  }

  Future<void> _runObtainiumImport(BuildContext context) async {""" + obtainium.PICK + """
  }

  Future<void> _importData(BuildContext context, String data) async {""" + obtainium.IMPORT_DATA + """
  }
}
"""
ENGLISH = {
    "settings": "Settings", "importExport": "Import/export", "obtainiumImport": "Obtainium import", "importedX": "Imported {}",
    "apps": {"one": "{} App", "other": "{} Apps"}, "continue": "Continue",
}
GRADLE = """\
android {
    defaultConfig {
        applicationId = "dev.imranr.obtainium"
        targetSdk = flutter.targetSdkVersion
    }
    productFlavors {
        create("normal") {
            dimension = "default"
            applicationIdSuffix = ""
        }
        create("fdroid") {
            applicationIdSuffix = ".fdroid"
        }
    }
}
"""
APPGALLERY = "lib/app_sources/huaweiappgallery.dart"
FILES = {
    obtainium.SETTINGS: SETTINGS,
    obtainium.TRANSFER: TRANSFER,
    obtainium.IMPORT_PAGE: IMPORT_PAGE,
    obtainium.PROVIDER: "Future<Directory> getAppStorageDir() async {" + obtainium.STORAGE + "\n}\n",
    obtainium.LIFECYCLE: """\
extension AppsProviderLifecycle on AppsProvider {
  Future<Directory> getAppsDir() async {""" + obtainium.APPS_DIR.replace("<folder>", "app_data") + """
  }

  void addMissingCategories(SettingsProvider settingsProvider) {""" + obtainium.CATEGORIES + """
  }

  Future<void> _writeAppJson(App app) async {""" + obtainium.WRITE + """
  }

  App? reconcileInstallStatus(App app, PackageInfo? installedInfo) {
    app = autoDisableVersionDetection(app);
    return app;
  }
}
""",
    obtainium.APP: """\
class App {
  Map<String, dynamic> toJson() => {
    'id': id,
    'url': url,
    'additionalSettings': jsonEncode(additionalSettings),
    'overrideSource': overrideSource,
    'lastUpdateCheck': lastUpdateCheck?.microsecondsSinceEpoch,
  };

  factory App.fromJson(Map<String, dynamic> json) {
    return App(
      id: json['id'] as String,
      """ + obtainium.CHECKED + """,
    );
  }
}

const String installedVersionMatchSetting = 'installedVersionMatch';
const String versionDetectionSetting = 'versionDetection';
const String useVersionCodeAsOSVersionSetting = 'useVersionCodeAsOSVersion';

bool isTempId(App app) {
  """ + obtainium.PLACEHOLDER + """
}

void setInstalledVersionMatch(Map<String, dynamic> settings, InstalledVersionMatch match) {""" + obtainium.OFF + """
}

App autoDisableVersionDetection(App app) {""" + obtainium.TURN_OFF + """
}
""",
    obtainium.APP_SOURCE: """\
abstract class AppSource {
  List<GeneratedFormItem> get sourceConfigSettingFormItems => [];

  Map<String, String> values(SettingsProvider settingsProvider) {
    return app.settings.getString('anAppsOwn');
  }

  Future<Map<String, String>> getSourceConfigValues(Map<String, dynamic> additionalSettings, SettingsProvider settingsProvider) async {""" + obtainium.VALUES + """
  }
}
""",
    GITHUB: """\
class GitHub extends AppSource {
  @override
  List<GeneratedFormItem> get sourceConfigSettingFormItems => [
    GeneratedFormTextField('github-creds', label: tr('githubPATLabel'), password: true, required: false),
    GeneratedFormTextField('GHReqPrefix', label: tr('GHReqPrefix')),
    GeneratedFormSwitch('checkRepoRename', label: tr('repoRenamedCheck'), value: false),
  ];
}
""",
    FORGEJO: """\
class Codeberg extends AppSource {
  static const String _tokenKey = 'forgejo-creds';

  @override
  List<GeneratedFormItem> get sourceConfigSettingFormItems => [_tokenFormItem(isDefaultHost: true)];

  GeneratedFormTextField _tokenFormItem({required bool isDefaultHost}) => GeneratedFormTextField(_tokenKey, password: true);

  Future<String> token(SettingsProvider settingsProvider) async => settingsProvider.getSettingString(_tokenKey) ?? '';
}
""",
    APPGALLERY: "class HuaweiAppGallery extends AppSource {\n  static const String _sessionKey = 'huaweiAppGallery-session';\n\n  void keep(SettingsProvider sp) {\n    sp.setSettingString(_sessionKey, sp.getSettingString(_sessionKey)!);\n  }\n}\n",
    obtainium.HOME: """\
class AppsPageState extends State<AppsPage> {
  Widget build(BuildContext context) {
    if (loading) {
      start();
    }
    return CustomAppBar(
      actions: [
        if (settingsProvider.isTV) IconButton(onPressed: toggle, tooltip: tr('close')),
        IconButton(
          onPressed: () {
            NavHelper.pushSettingsPage(context);
          },
          tooltip: tr('settings'),
        ),
      ],
    );
  }
}
""",
    obtainium.NAVIGATION: "class NavHelper {\n  static void pushSettingsPage(BuildContext context) {" + obtainium.OPEN_SETTINGS + "\n  }\n}\n",
    obtainium.SETTINGS_PAGE: """\
class _SettingsPageState extends State<SettingsPage> {
  Widget build(BuildContext context) {
    return Column(
      children: shapeCardTiles([
        _settingsRow(
          context,
          title: tr('importExport'),
          onTap: () => _pushPage(context, title: tr('importExport'), childBuilder: (_) => Column(children: [const ImportSection()])),
        ),
        _settingsRow(context, title: tr('updates'), onTap: () => _pushPage(context, title: tr('updates'))),
      ]),
    );
  }

  Widget _settingsRow(BuildContext context, {required String title, required VoidCallback onTap}) {
    return ListTile(title: Text(title), onTap: () { context.read<SettingsProvider>().selectionClick(); onTap(); });
  }

  void _pushPage(BuildContext context, {required String title, required Widget Function(BuildContext) childBuilder}) {
    Navigator.of(context).push(MaterialPageRoute(builder: (ctx) => Scaffold(body: childBuilder(ctx))));
  }

  Widget _buildSourceSpecificForm(BuildContext context) {
""" + obtainium.FORM + """
  }

  bool get ready => settingsProvider.prefs == null;
}
""",
    obtainium.ENGLISH: json.dumps(ENGLISH),
    obtainium.PUBSPEC: "name: obtainium\n\nversion: 1.7.6+2364\n",
    obtainium.GRADLE: GRADLE,
    "android/app/src/main/kotlin/MainActivity.kt": "class MainActivity : FlutterActivity()\n",
    "test/settings_test.dart": "void main() { SharedPreferences.setMockInitialValues({'fromATest': true}); }\n",
}


def scan(changes=None):
    return obtainium.scan(DictTree({**FILES, **(changes or {})}, "v1.7.6"))


def replaced(path, old, new):
    assert FILES[path].count(old) >= 1, old
    return {path: FILES[path].replace(old, new)}


def keys(facts):
    return {key.key[0]: key for key in facts.keys}


def test_the_scanner_is_registered_and_its_mapping_sets_nothing():
    assert SCANNERS["obtainium"] is obtainium
    assert load_mapping(data_dir() / "apps", "obtainium").sets_nothing


def test_newest_is_the_release_reap_installs(tmp_path):
    made = [release("v1.8.0-beta", "2026-12-20T00:00:00Z", prerelease=True), release("v1.7.6", "2026-12-18T00:00:00Z"), release("v1.7.5", "2026-12-01T00:00:00Z")]
    http = Http(transport=FakeWeb({"https://api.github.com/repos/ImranR98/Obtainium/releases?per_page=100": json.dumps(made)}))
    found = obtainium.newest(Tags(["v1.7.5", "v1.7.6", "v1.8.0-beta"]), http)
    assert (found.name, found.commit) == ("v1.7.6", "v1.7.6-commit")


def test_each_setting_with_its_type_its_default_and_whether_it_is_secret():
    def key(name, type, default=None, **fields):
        return Key(PREFS, (name,), type, default, **fields)

    assert keys(scan().facts) == {each.key[0]: each for each in (
        key("theme", "enum", "0", values=(("0", "system"), ("1", "light"), ("2", "dark"))),
        key("themeColor", "int", "4284758197"),
        key("groupBy", "enum", "none", values=(("none", None), ("category", None), ("source", None))),
        key("groupByCategory", "bool", "false", saved=False),  # an older version's, only read
        key("mode", "enum", "auto", values=(("shizuku", None), ("dhizuku", None), ("auto", None))),
        key("guard", "enum", "checksAndUpdates", values=(("nothing", None), ("checksOnly", None), ("checksAndUpdates", None))),
        key("legacyGuard", "bool", saved=False),
        key("interval", "int", "360"),
        key("slider", "float", "6.0"),
        key("pinUpdates", "bool", "true"),
        key("exportName", "string"),
        key("searchDeselected", "string_set"),
        key("github-creds", "string", secret=True),
        key("GHReqPrefix", "string"),
        key("checkRepoRename", "bool", "false"),
        key("forgejo-creds", "string", secret=True),
        key("huaweiAppGallery-session", "string", secret=True),
    )}


def test_the_places_and_how_the_import_is_asked_for():
    assert scan().facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)),
        "app_data": Place("folder", at=(Alternative("app_external", "app_data"), Alternative("private", when="fallback")),
                          turns_off=TurnsOff("versionDetection", {"installedVersionMatch": "off", "useVersionCodeAsOSVersion": False})),
        "import": Place(
            "file", format="json", keys_from="carried", at=(Alternative("none"),), carries=(Carried(PREFS, ("settings",)),),
            read=Read("asked", ("Settings", "Import/export", "Obtainium import"),
                      {"one": "Imported {n} app + settings", "other": "Imported {n} apps + settings"}, "Continue"),
        ),
    }


def test_the_build_and_the_version():
    facts = scan().facts
    assert facts.build == Build("dev.imranr.obtainium", "normal", None) and facts.version == "1.7.6"
    assert scan(replaced(obtainium.GRADLE, "flutter.targetSdkVersion", "37")).facts.build.target_sdk == 37


def test_where_covers_every_fact():
    found = scan()
    facts = found.facts
    assert set(found.where) == {f"key {PREFS} {name}" for name in keys(facts)} | {f"place {name}" for name in facts.places} | {"build", "version"}
    for path, line in (at.rsplit(":", 1) for at in found.where.values()):
        assert 0 < int(line) <= len(FILES[path].splitlines())


def test_what_upstream_may_change_freely_is_read():
    added = keys(scan(replaced(obtainium.SETTINGS, "  bool get pinUpdates {", "  bool get more => _getBool('more') ?? false;\n  set more(bool v) { prefs?.setBool('more', v); }\n  bool get pinUpdates {")).facts)
    assert added["more"] == Key(PREFS, ("more",), "bool", "false")
    english = json.dumps({**ENGLISH, "obtainiumImport": "Import a file", "importedX": "Took in {}"})
    read = scan({obtainium.ENGLISH: english}).facts.places["import"].read
    assert read.steps[-1] == "Import a file" and read.says["other"] == "Took in {n} apps + settings"
    assert scan(replaced(obtainium.TRANSFER, "bool hasSettings = false;", "// said at the end\n    bool hasSettings =\n        false;")).facts == scan().facts
    assert keys(scan(replaced(FORGEJO, "'forgejo-creds'", "'codeberg-creds'")).facts)["codeberg-creds"].secret


@pytest.mark.parametrize("path, old, new, problem", [
    # the settings
    (obtainium.SETTINGS, "_getInt('interval') ?? 360", "_getInt('interval') ?? (fallback)", "no default this scanner can read for interval"),
    (obtainium.SETTINGS, "getSettingString('exportName')", "getSettingString('exportName') ?? fallback", "no default this scanner can read for exportName"),
    (APPGALLERY, "'huaweiAppGallery-session'", "'appGallerySession'", "no setting is called huaweiAppGallery-session any more"),
    (obtainium.SETTINGS, "prefs?.setInt('interval', min)", "prefs?.setString('interval', '$min')", "interval is written as string and read as int"),
    (obtainium.SETTINGS, "  bool get pinUpdates {", "  bool get pins => _getBool('pinUpdates') ?? false;\n  bool get pinUpdates {", "pinUpdates has more than one default"),
    (obtainium.SETTINGS, "_getBool('pinUpdates')", "_getBool('pin$what')", r"_getBool takes the key 'pin\$what', which this scanner can't tell"),
    (obtainium.SETTINGS, "return _getBool(settingId) ?? false;", "return _getBool(settingId) ?? true;", "getSettingBool has changed"),
    (obtainium.SETTINGS, "prefs = await", "SharedPreferences.setPrefix('o.');\n    prefs = await", "the preferences are set up in a way"),
    (obtainium.SETTINGS, "prefs?.remove('groupByCategory')", "prefs?.clear()", r"a use of the preferences this scanner doesn't read: prefs \?\. clear"),
    (obtainium.SETTINGS, "{ system, light, dark }", "{ system(0), light(1); const ThemeSettings(this.n); }", "ThemeSettings is more than a list of names"),
    (obtainium.SETTINGS, "return ThemeSettings.system;", "return isTV ? ThemeSettings.dark : ThemeSettings.system;", "theme's default, or how it goes by"),
    (obtainium.SETTINGS, "t.index", "t.index + 1", "theme isn't stored by its place in ThemeSettings"),
    (obtainium.SETTINGS, "GroupByMode.values.any((m) => m.name", "GroupByMode.values.any((m) => m.label", "groupBy's default, or how it goes by what it has stored"),
    (obtainium.SETTINGS, "    final stored = _getInt('theme');", "    if (isTV) return ThemeSettings.dark;\n    final stored = _getInt('theme');", "theme's default, or how it goes by"),
    (obtainium.SETTINGS, "_getInt('theme');", "_getInt('theme')?.remainder(2);", "theme's default, or how it goes by"),
    (obtainium.SETTINGS, "legacy ? GroupByMode.category.name : GroupByMode.none.name", "legacy.code", "groupBy isn't stored by its name in GroupByMode"),
    (obtainium.SETTINGS, "  void _migrate() {", "  bool first() => !isTV && (_getBool('firstRun') ?? true);\n  void _migrate() {", "firstRun has a default that something else may decide"),
    (obtainium.SETTINGS, "  void _migrate() {", "  Object? any() => _get('any');\n  void _migrate() {", "_get used in a way"),
    (obtainium.SETTINGS, "  void _migrate() {", "  String shown() => 'x${_getString('shown')}';\n  void _migrate() {", "a use of the settings inside a text"),
    (obtainium.SETTINGS, "return _getBool('pinUpdates') ?? true;", "if (isTV) return true; return prefs?.getBool('pinUpdates') ?? true;", "pinUpdates gives more than"),
    (obtainium.SETTINGS, "    return _getBool('pinUpdates')", "    if (isTV) return false;\n    return _getBool('pinUpdates')", "pinUpdates gives more than its setting and a default"),
    (obtainium.SETTINGS, "_getBool('pinUpdates') ??", "_get<bool>('pinUpdates') ??", "_get used in a way this scanner doesn't read"),
    (obtainium.SETTINGS, "return _getBool('pinUpdates') ?? true;", "return ['pinUpdates'].map(_getBool).first ?? true;", "_getBool used in a way this scanner doesn't read"),
    (obtainium.SETTINGS, "const Color", "part 'more.dart';\nconst Color", "a part of the settings in another file"),
    (obtainium.SETTINGS, "stored == 'dhizuku' ?", "known(stored) ?", "mode's default, or how it goes by"),
    (obtainium.SETTINGS, "Color(0xFF6438B5)", "Color(seed)", "the theme colour's default is seed"),
    # which are secret
    (GITHUB, "'github-creds'", "'githubToken'", "githubToken is a password field, but the export leaves out only what ends in -creds"),
    (GITHUB, "password: true", "password: hidden", "whether github-creds is a password isn't said outright"),
    (GITHUB, "GeneratedFormSwitch(", "GeneratedFormDropdown(", "a field this scanner doesn't read: GeneratedFormDropdown"),
    (GITHUB, "=> [", "=> super.sourceConfigSettingFormItems + [", "the sources' own settings are more than a list"),
    (obtainium.TRANSFER, "settingsValueKeys?.removeWhere((k) => k.endsWith('-creds'));", "{}", "what the export leaves out isn't one ending"),
    (obtainium.TRANSFER, "    final schema = ExportSchema(", "    settingsMap?.remove('huaweiAppGallery-session');\n    final schema = ExportSchema(", "generateExportJSON has changed"),
    (GITHUB, "class GitHub extends AppSource {", "class GitHub extends AppSource {\n  Future<Map<String, String>> getSourceConfigValues(a, b) async => vault;", "read another way by one source"),
    (GITHUB, "GeneratedFormTextField('github", "GeneratedFormTextField.secret('github", "a field made in a way"),
    (obtainium.SETTINGS_PAGE, "Navigator.of(context).push(", "if (!await asked()) return; Navigator.of(context).push(", "_pushPage does more than show the page"),
    (obtainium.SETTINGS_PAGE, "onTap(); }", "if (ok) onTap(); }", "the way to the import: `onTap"),
    (GITHUB, "get sourceConfigSettingFormItems => [", "sourceConfigSettingFormItems = [", "are given by something else than a getter"),
    (obtainium.APP_SOURCE, "settingsProvider.getSettingString(e.key)", "secrets.read(e.key)", "getSourceConfigValues has changed"),
    (obtainium.SETTINGS_PAGE, "settingsProvider.setSettingString(key, value ?? '')", "secrets.write(key, value)", "_buildSourceSpecificForm has changed"),
    # what the import takes, and how it ends
    (obtainium.TRANSFER, "settingsMap.forEach((key, value) {", "settingsMap.forEach((key, value) { if (key.endsWith('-creds')) return;", "_applyImportedSettings has changed"),
    (obtainium.TRANSFER, "decodedJSON['settings'] as Map", "decodedJSON['preferences'] as Map", "import has changed: `'preferences'"),
    (obtainium.TRANSFER, "bool hasSettings = false;", "await settingsProvider.reset(); bool hasSettings = false;", "import has changed"),
    (obtainium.LIFECYCLE, "if (!cats.containsKey(c))", "if (!cats.containsKey(c) && !locked)", "addMissingCategories has changed"),
    (obtainium.IMPORT_PAGE, "if (!proceed) return;", "if (!proceed || locked) return;", "_importData has changed"),
    (obtainium.IMPORT_PAGE, "FilePicker.pickFile()", "FilePicker.pickFile(type: FileType.custom)", "_runObtainiumImport has changed"),
    (obtainium.IMPORT_PAGE, "    settingsProvider.selectionClick();", "    settingsProvider.selectionClick(); if (!await asked()) return;", "_runObtainiumImport has changed"),
    # the way to it
    (obtainium.IMPORT_PAGE, "        ConnectedCard(", "        if (!isTV) ConnectedCard(", "isn't always shown"),
    (obtainium.IMPORT_PAGE, "    return Column(", "    if (isTV) { return Nothing(); }\n    return Column(", "isn't always shown"),
    (obtainium.IMPORT_PAGE, "label: tr('obtainiumImport')", "label: title", "a label this scanner doesn't read: title"),
    (obtainium.IMPORT_PAGE, "ConnectedCard(", "ExpansionTile(", "is in ExpansionTile, which this scanner doesn't know"),
    (obtainium.IMPORT_PAGE, "importInProgress ? null", "importInProgress || locked ? null", "0 of its ActionListTile"),
    (obtainium.SETTINGS_PAGE, "const ImportSection()", "const TransferSection()", "is there 0 times"),
    (obtainium.SETTINGS_PAGE, "const ImportSection()", "if (!isTV) const ImportSection()", "isn't always straight on the page"),
    (obtainium.SETTINGS_PAGE, "const ImportSection()", "Visibility(visible: shown, child: const ImportSection())", "it is in Visibility, Column, _pushPage"),
    (obtainium.HOME, "NavHelper.pushSettingsPage(context);", "NavHelper.pushMenu(context);", "0 of its IconButton"),
    (obtainium.NAVIGATION, "const SettingsPage()", "const MenuPage()", "pushSettingsPage has changed"),
    (obtainium.ENGLISH, '"Imported {}"', '"Imported {count}"', "importedX isn't a text with 1 gaps"),
    (obtainium.ENGLISH, '"one": "{} App", ', "", "apps isn't a text for one"),
    (obtainium.ENGLISH, '"Continue"', '""', "continue isn't a text"),
    # the app list, the build
    (obtainium.LIFECYCLE, "/${app.id}.json", "/${app.id}.db", "_writeAppJson has changed"),
    (obtainium.LIFECYCLE, "if (cached != null &&", "if (private != null &&", "getAppsDir has changed"),
    (obtainium.LIFECYCLE, "'${(await getAppStorageDir()).path}/app_data'", "folder", "getAppsDir names no folder"),
    (obtainium.PROVIDER, "return extDir;", "return inside(extDir);", "getAppStorageDir has changed"),
    (obtainium.APP, "    'url': url,", "    'url': url, 'url': encode(url),", "toJson doesn't write url once"),
    (obtainium.APP, "lastUpdateCheck?.microsecondsSinceEpoch,\n  };", "lastUpdateCheck?.microsecondsSinceEpoch,\n  }..remove('url');", "toJson isn't just a list of names"),
    (obtainium.APP, "jsonEncode(additionalSettings)", "additionalSettings", "the app list"),
    (obtainium.APP, "match == InstalledVersionMatch.code", "match != InstalledVersionMatch.name", "setInstalledVersionMatch has changed"),
    (obtainium.APP, "settings, versionDetectionSetting, versionFormat", "settings, installedVersionMatchSetting, versionFormat", "autoDisableVersionDetection has changed"),
    (obtainium.APP, "= 'versionDetection'", "= '$prefix-detection'", "versionDetectionSetting isn't a name"),
    (obtainium.APP, "json['lastUpdateCheck'] == null ? null", "json['lastUpdateCheck'] == null ? DateTime.now()", "the app list: `lastUpdateCheck"),
    (obtainium.APP, "lastUpdateCheck?.microsecondsSinceEpoch", "checked", "toJson doesn't write lastUpdateCheck once"),
    (obtainium.TRANSFER, "allowIdChange: false", "allowIdChange: false, lastUpdateCheck: now", "prepareImportedApp has changed"),
    (obtainium.APP, "{12}", "{16}", "isTempId has changed"),
    (obtainium.PUBSPEC, "1.7.6+2364", "next", "no version: line"),
    (obtainium.GRADLE, 'applicationIdSuffix = ""', 'applicationIdSuffix = ".gh"', "no normal flavour"),
    (obtainium.GRADLE, "targetSdk =", "targetSdkVersion =", "not one applicationId and one targetSdk"),
])
def test_what_no_longer_says_a_fact_is_a_scanner_problem(path, old, new, problem):
    with pytest.raises(ScanError, match=problem):
        scan(replaced(path, old, new))


@pytest.mark.parametrize("path, text, problem", [
    ("lib/main.dart", "void main() async { (await SharedPreferences.getInstance()).setBool('a', true); }", "lib/main.dart:1: the preferences are opened outside"),
    ("lib/main.dart", "void main() { final p = settings.prefs; }", "lib/main.dart:1: a use of the preferences this scanner doesn't read"),
    ("lib/more.dart", "extension on SettingsProvider { void wipe() => prefs?.clear(); }", "a use of the preferences this scanner doesn't read: prefs \\?\\. clear"),
    ("lib/more.dart", "extension on SettingsProvider { bool hidden(String n) => getSettingBool('hide-$n'); }", "getSettingBool takes the key"),
    ("lib/more.dart", "final read = settings.getSettingString;", "getSettingString used in a way this scanner doesn't read"),
    ("lib/more.dart", "void f(SettingsProvider s) => s.setSettingBool('a');", "setSettingBool names no key, or no value for it"),
    ("lib/more.dart", "String f(SettingsProvider s) => 'x${s.getSettingBool('a')}';", "a use of the settings inside a text"),
    ("lib/more.dart", "extension on SettingsProvider { bool get a { if (isTV) return true; return getSettingBool('a'); } }", "a gives more than its setting and a default"),
    ("lib/main.dart", "void main() { settings.getSettingString(name); }", "getSettingString takes the key name, which this scanner can't tell"),
    ("lib/app_sources/new.dart", "class New { List<GeneratedFormItem> get sourceConfigSettingFormItems { return [A()]; } }", "the sources' own settings are more than a list"),
    ("android/app/src/main/kotlin/MainActivity.kt", 'val p = getSharedPreferences("x", 0)', "MainActivity.kt: Android code that opens preferences"),
])
def test_another_file_that_reaches_the_settings_is_read_or_a_scanner_problem(path, text, problem):
    with pytest.raises(ScanError, match=problem):
        scan({path: text})


def test_a_setting_another_file_names_is_a_key():
    found = keys(scan({"lib/main.dart": "void main() { settings.prefs?.setString('fromMain', 'x'); settings.getSettingString('fromMain'); }"}).facts)
    assert found["fromMain"] == Key(PREFS, ("fromMain",), "string") and "anAppsOwn" not in found and "fromATest" not in found


def test_an_extension_of_the_settings_provider_names_keys_too():
    found = keys(scan({"lib/more.dart": (
        "extension More on SettingsProvider {\n  bool get a => getSettingBool('a');\n  set a(bool v) => setSettingBool('a', v);\n"
        "  int get b => prefs?.getInt('b') ?? 3;\n  set b(int v) { prefs?.setInt('b', v); }\n  void forget() { prefs?.remove('b'); }\n}\n"
        "bool last(SettingsProvider s) => s.getSettingBool('last');")}).facts)
    assert (found["a"], found["b"], found["last"]) == (
        Key(PREFS, ("a",), "bool", "false"), Key(PREFS, ("b",), "int", "3"), Key(PREFS, ("last",), "bool", "false", saved=False))
