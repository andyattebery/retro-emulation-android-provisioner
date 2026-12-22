"""hakuX's scanner (reap.scan.apps.hakux) on a made-up tree in the shape of hakuX's source at v1.3.0. Its Gradle
project is in a subfolder and its Spec names no key helpers, so this also covers the generic readers for both."""

import json

import pytest

from reap.appdata import Alternative, Build, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, hakux
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb

PREFS = "x1box_prefs.xml"
SETTINGS_KTS = 'pluginManagement {\n  repositories { google() }\n}\nrootProject.name = "hakuX"\ninclude(":app")\n'
GRADLE_KTS = """\
android {
  namespace = "com.rfandango.haku_x"

  defaultConfig {
    applicationId = "com.rfandango.haku_x"
    minSdk = 28
    targetSdk = 36

    versionCode = 9
    versionName = "1.3.0"
  }

  buildTypes {
    debug {
      applicationIdSuffix = ".debug"
    }
    release {
      isMinifyEnabled = true
    }
  }
}
"""
APP_PREFS_KT = """\
package com.rfandango.haku_x.data

class AppPrefs(context: Context) {
  private val sp = context.getSharedPreferences(NAME, Context.MODE_PRIVATE)

  var gamesFolders: List<Uri>
    get() {
      val list = sp.getString(KEY_GAMES_FOLDERS, null)
        ?: return emptyList()
      return list.lines().map(Uri::parse)
    }
    set(value) = sp.edit {
      putString(KEY_GAMES_FOLDERS, value.joinToString("\\n"))
    }

  var uncapped: Boolean
    get() = sp.getBoolean(NativeCoreActivity.PREF_UNCAP, false)
    set(value) = sp.edit { putBoolean(NativeCoreActivity.PREF_UNCAP, value) }

  var renderScale: Int
    get() = sp.getInt(NativeCoreActivity.PREF_SCALE, NativeCoreActivity.DEFAULT_SCALE)
    set(value) = sp.edit { putInt(NativeCoreActivity.PREF_SCALE, value) }

  var theme: String
    get() = sp.getString(KEY_THEME, THEME_SYSTEM) ?: THEME_SYSTEM
    set(value) = sp.edit { putString(KEY_THEME, value) }

  var clockOffset: Long?
    get() = if (sp.contains(KEY_CLOCK_OFFSET)) sp.getLong(KEY_CLOCK_OFFSET, 0L) else null
    set(value) = sp.edit { if (value == null) remove(KEY_CLOCK_OFFSET) else putLong(KEY_CLOCK_OFFSET, value) }

  fun rememberLaunch(title: String?) {
    sp.edit(commit = true) {
      putString("current_game_title", title)
    }
  }

  companion object {
    const val NAME = "x1box_prefs"
    private const val KEY_GAMES_FOLDERS = "gamesFolders"
    private const val KEY_THEME = "app_theme"
    const val THEME_SYSTEM = "system"
    private const val KEY_CLOCK_OFFSET = "console_clock_offset"
  }
}
"""
CORE_KT = """\
package com.rfandango.haku_x

class NativeCoreActivity : SDLActivity() {
  private fun hddDir() = File(filesDir, "native/hdd")

  override fun onResume() {
    val prefs = getSharedPreferences("x1box_prefs", Context.MODE_PRIVATE)
    fpsOn = prefs.getBoolean("show_fps", true)
    title = getString(R.string.overlay_menu_exit)
  }

  private fun lastTitle() =
    getSharedPreferences(AppPrefs.NAME, Context.MODE_PRIVATE).getString("current_game_title", null)

  companion object {
    const val PREF_UNCAP = "uncap_fps"
    const val PREF_SCALE = "render_scale"
    const val DEFAULT_SCALE = 1
  }
}
"""
SETUP_KT = """\
package com.rfandango.haku_x.ui.setup

fun SetupScreen(onDone: () -> Unit) {
  val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->
    if (uri != null) {
      Storage.persistPermission(context, uri)
      prefs.gamesFolderUri = uri
    }
  }
}
"""
STORAGE_KT = "package com.rfandango.haku_x.data\n\nobject Storage {\n  fun persistPermission(context: Context, uri: Uri) {\n    context.contentResolver.takePersistableUriPermission(uri, flags)\n  }\n}\n"
HDD_STORE_KT = """\
package com.rfandango.haku_x.data.hdd

class HddStore(context: Context) {
  val native = File(context.filesDir, "native")
  val root = File(native, "hdd")

  fun saves(): List<Title> {
    val udata = child(XboxHdd.folder(root, 1), "UDATA") ?: return emptyList()
    return titles(udata)
  }
}
"""
XBOX_HDD_KT = 'package com.rfandango.haku_x.data.hdd\n\nobject XboxHdd {\n  fun folder(root: File, part: Int) = File(root, "Partition$part")\n}\n'
STATES_KT = 'package com.rfandango.haku_x.data\n\nclass SaveStateStore(context: Context) {\n  private val root = File(context.filesDir, "native/states")\n}\n'
CONTROLLERS_KT = "package com.rfandango.haku_x.data\n\nobject Controllers {\n  fun defaults() = mapOf(\n    XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),\n    XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),\n  )\n}\n"
MARKED = "package com.rfandango.haku_x.data\n\nclass Marked(context: Context, game: String) {\n  private val sp = context.getSharedPreferences(NAME, Context.MODE_PRIVATE)\n  fun get(key: Key) = sp.getString(\"$game/${key.name}\", null)\n}\n"
PLAIN = "package com.rfandango.haku_x.ui\n\nclass Plain\n"
# Spelled out here, not taken from the scanner, so a file or a line it drops fails a test.
UNREAD = [
    "android/app/src/main/java/com/rfandango/haku_x/data/GameSettings.kt",
    "android/app/src/main/java/com/rfandango/haku_x/data/PreviousVersion.kt",
    "android/app/src/main/java/com/rfandango/haku_x/data/Mods.kt",
    "android/app/src/main/java/org/libsdl/app/HIDDeviceManager.java",
]
FILES = {
    "android/settings.gradle.kts": SETTINGS_KTS,
    hakux.GRADLE: GRADLE_KTS,
    hakux.PREFS: APP_PREFS_KT,
    hakux.CORE: CORE_KT,
    hakux.SETUP: SETUP_KT,
    hakux.STORAGE: STORAGE_KT,
    hakux.HDD_STORE: HDD_STORE_KT,
    hakux.XBOX_HDD: XBOX_HDD_KT,
    hakux.STATES: STATES_KT,
    hakux.CONTROLLERS: CONTROLLERS_KT,
    **{path: MARKED for path in UNREAD},
    hakux.PKG + "ui/Plain.kt": PLAIN,
    "android/app/src/debug/java/com/rfandango/haku_x/Tool.kt": MARKED,
    "android/app/src/test/java/com/rfandango/haku_x/PrefsTest.kt": MARKED,
    "native/core/core.c": "/* sharedpreferences: not the app's code */\n",
}


def scan(changes=None):
    return hakux.scan(DictTree({**FILES, **(changes or {})}))


def replaced(path, old, new):
    """The tree with one text of one file changed."""
    assert old in FILES[path], old
    return {path: FILES[path].replace(old, new)}


# --- the release ---------------------------------------------------------------------------------------

PACK_FILE = "https://example.invalid/obtainium-emulation-pack.json"


class Tags:
    def tags(self, url):
        assert url == hakux.SOURCE
        return {name: f"{name}-commit" for name in ("1.1.3", "v1.2.0", "v1.3.0", "v1.4.0")}


def release(tag, date, assets=True, prerelease=False):
    apk = [{"name": f"hakuX-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]
    return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": apk if assets else []}


def test_the_scanner_is_registered():
    assert SCANNERS["hakux"] is hakux
    assert (hakux.SOURCE, hakux.PACK_ID) == ("https://github.com/rfandango/hakuX.git", "com.rfandango.haku_x")


def test_newest_is_the_release_the_pack_installs(tmp_path):
    entry = {"id": hakux.PACK_ID, "name": "hakuX", "url": "https://github.com/rfandango/hakuX", "overrideSource": "GitHub", "additionalSettings": "{}"}
    pages = {
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": PACK_FILE}]}),
        PACK_FILE: json.dumps({"apps": [entry]}),
        "https://api.github.com/repos/rfandango/hakuX/releases?per_page=100": json.dumps(
            [release("v1.4.0", "2026-12-20T00:00:00Z", prerelease=True), release("v1.3.0", "2026-10-31T12:43:13Z"), release("1.1.3", "2026-03-04T08:55:50Z")]
        ),
    }
    got = hakux.newest(Tags(), Http(transport=FakeWeb(pages)), tmp_path)
    assert (got.name, got.ref, got.commit) == ("v1.3.0", "refs/tags/v1.3.0", "v1.3.0-commit")  # v1.4.0 is the higher tag, and a prerelease


# --- the scan ------------------------------------------------------------------------------------------


def test_the_places():
    assert scan().facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),)),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)),
        "saves": Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),)),
        "states": Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),)),
    }


def test_the_keys_with_their_types_and_defaults():
    assert scan().facts.keys == (
        Key(PREFS, ("app_theme",), "string", "system"),
        Key(PREFS, ("console_clock_offset",), "int", "0"),
        Key(PREFS, ("current_game_title",), "string"),
        Key(PREFS, ("gamesFolders",), "string"),
        Key(PREFS, ("render_scale",), "int", "1"),
        Key(PREFS, ("show_fps",), "bool", "true"),  # read only by the core's activity
        Key(PREFS, ("uncap_fps",), "bool", "false"),
    )


def test_the_build_the_version_and_the_input():
    facts = scan().facts
    assert facts.build == Build("com.rfandango.haku_x", None, 36)
    assert (facts.version, facts.input, facts.systems) == ("1.3.0", Input("by_keycode", None), None)


def test_where_covers_every_fact():
    got = scan()
    expected = {"build", "version", "input"} | {place_item(name) for name in got.facts.places} | {key_item(k.file, k.key) for k in got.facts.keys}
    assert set(got.where) == expected
    assert got.where[place_item("saves")] == f"{hakux.HDD_STORE}:8"
    assert got.where["build"] == f"{hakux.GRADLE}:5" and got.where["version"] == f"{hakux.GRADLE}:10"


# --- what a release may change -------------------------------------------------------------------------


@pytest.mark.parametrize("path, old, new", [
    (hakux.SETUP, "OpenDocumentTree()", "OpenDocument()"),
    (hakux.SETUP, "Storage.persistPermission(context, uri)", "Storage.remember(context, uri)"),
    (hakux.STORAGE, "takePersistableUriPermission(uri, flags)", "grantUriPermission(name, uri, flags)"),
    (hakux.HDD_STORE, 'child(XboxHdd.folder(root, 1), "UDATA")', 'child(XboxHdd.folder(root, 2), "UDATA")'),
    (hakux.HDD_STORE, 'File(context.filesDir, "native")', 'File(context.getExternalFilesDir(null), "native")'),
    (hakux.HDD_STORE, 'File(context.filesDir, "native")', 'File(context.filesDir, "native").takeIf { it.isDirectory } ?: moved(context)'),
    (hakux.HDD_STORE, 'File(native, "hdd")', 'prefs.hddFolder ?: File(native, "hdd")'),
    (hakux.XBOX_HDD, '"Partition$part"', '"P$part"'),
    (hakux.CORE, 'File(filesDir, "native/hdd")', 'AppPrefs(this).hddFolder ?: File(filesDir, "native/hdd")'),
    (hakux.STATES, "private val root = File(context.filesDir, \"native/states\")",
     'private val root = File(context.getExternalFilesDir(null), "states")\n  init { adopt(File(context.filesDir, "native/states")) }'),
    (hakux.CONTROLLERS, "XInput.A to key(KeyEvent.KEYCODE_BUTTON_A)", "XInput.A to key(KeyEvent.KEYCODE_BUTTON_B)"),
])
def test_a_line_a_fact_rests_on_that_changed_is_a_scanner_problem(path, old, new):
    with pytest.raises(ScanError, match=f"^{path}: .* no longer has the line "):  # a fallback added beside the old path too
        scan(replaced(path, old, new))


def test_the_unread_files_are_these_four_each_with_a_reason():
    scan()  # quiet with all four there, each marked
    assert [entry.path for entry in hakux.SPEC.unread] == UNREAD and all(entry.why for entry in hakux.SPEC.unread)


@pytest.mark.parametrize("text, marker", [
    (MARKED, "sharedpreferences"), ('package x\n\nclass Net\nval Context.net by preferencesDataStore(name = "network")\n', "datastore"),
])
def test_a_new_file_touching_preferences_is_a_scanner_problem(text, marker):
    path = hakux.PKG + "data/NewStore.kt"
    with pytest.raises(ScanError, match=f"^{path}:4 touches {marker}, and the scanner neither parses it nor lists it as unread$"):
        scan({path: text})


def test_a_new_module_or_source_set_is_a_scanner_problem():
    with pytest.raises(ScanError, match="^android/app/src/play is a source set this scanner names neither as built nor as unbuilt$"):
        scan({"android/app/src/play/java/com/rfandango/haku_x/P.kt": PLAIN})
    with pytest.raises(ScanError, match="^android/core/src/ has no source set at this commit$"):  # a module beside the settings file, not at the root
        scan({"android/settings.gradle.kts": SETTINGS_KTS + 'include(":core")\n', "core/src/main/java/C.kt": PLAIN})


@pytest.mark.parametrize(
    "old, new, problem",
    [
        ("  buildTypes {", '  productFlavors {\n  }\n  buildTypes {', ":13: product flavors, which this scanner doesn't read"),
        ("      isMinifyEnabled = true", '      applicationIdSuffix = ".beta"', ":18: an applicationIdSuffix other than the debug build's"),
        ("      isMinifyEnabled = true", '      versionNameSuffix = "-beta"', ":18: a versionNameSuffix, so versionName isn't the version the app shows"),
        ('    versionName = "1.3.0"', "    versionName = libs.versions.app.get()", ": 0 lines set versionName to a literal, not one"),
        ("    targetSdk = 36", "    targetSdk = compileSdk", ": 0 lines set targetSdk to a literal, not one"),
        ("    minSdk = 28", '    applicationId = "com.rfandango.haku_x2"', ": 2 lines set applicationId to a literal, not one"),
    ],
)
def test_a_build_this_scanner_cant_read_is_a_scanner_problem(old, new, problem):
    with pytest.raises(ScanError) as caught:
        scan(replaced(hakux.GRADLE, old, new))
    assert str(caught.value) == f"{hakux.GRADLE}{problem}"


OPENS = r"opens the preferences file .*, not x1box_prefs\.xml"
OTHERWISE = r"\w+ opens preferences in a way this scanner doesn't read"


@pytest.mark.parametrize("path, after, line", [(hakux.PREFS, "  var uncapped: Boolean\n", 17), (hakux.CORE, "  override fun onResume() {\n", 7)])
@pytest.mark.parametrize("opened, problem", [
    ('getSharedPreferences("other_prefs", Context.MODE_PRIVATE)', OPENS),
    ("getSharedPreferences(AppPrefs.OTHER, Context.MODE_PRIVATE)", OPENS),
    ('getSharedPreferences(\n      "other_prefs", Context.MODE_PRIVATE)', OPENS),
    ("PreferenceManager.getDefaultSharedPreferences(context)", OTHERWISE),
    ("getPreferences(Context.MODE_PRIVATE)", OTHERWISE),
    ('EncryptedSharedPreferences.create(context, "secure", key)', OTHERWISE),
    ('DataStoreFactory.create(serializer)', OTHERWISE),
])
def test_a_second_preferences_file_in_a_code_file_is_a_scanner_problem(path, after, line, opened, problem):
    with pytest.raises(ScanError, match=rf"^{path}:{line}: {problem}"):
        scan(replaced(path, after, f"{after}    val other = {opened}\n"))


def test_a_delegate_to_a_store_is_a_second_file_too():
    with pytest.raises(ScanError, match=rf"^{hakux.PREFS}:3: preferencesDataStore opens preferences in a way this scanner doesn't read$"):
        scan(replaced(hakux.PREFS, "class AppPrefs(", 'val Context.net by preferencesDataStore(name = "network")\nclass AppPrefs('))


@pytest.mark.parametrize("path, old, new", [
    (hakux.CORE, "class NativeCoreActivity", "import android.content.SharedPreferences\n\nclass NativeCoreActivity"),
    (hakux.PREFS, "private val sp = ", "private val sp: SharedPreferences = "),
    (hakux.PREFS, "class AppPrefs(", "/**\n * The SharedPreferences (not a DataStore) both processes read.\n */\nclass AppPrefs("),
])
def test_naming_the_type_is_not_opening_a_second_file(path, old, new):
    assert len(scan(replaced(path, old, new)).facts.keys) == 7


def test_a_preferences_file_whose_name_isnt_spelled_out_is_a_scanner_problem():
    with pytest.raises(ScanError, match=rf"^{hakux.PREFS}:4: the preferences file is named by NAME, which isn't a string constant this scanner reads$"):
        scan(replaced(hakux.PREFS, 'NAME = "x1box_prefs"', 'NAME = "x1box_prefs" + "_v2"'))


def test_a_renamed_preferences_file_takes_its_keys_with_it():
    changes = {hakux.PREFS: APP_PREFS_KT.replace('NAME = "x1box_prefs"', 'NAME = "hakux_prefs"'), hakux.CORE: CORE_KT.replace('"x1box_prefs"', '"hakux_prefs"')}
    facts = scan(changes).facts
    assert "hakux_prefs.xml" in facts.places and {key.file for key in facts.keys} == {"hakux_prefs.xml"}
