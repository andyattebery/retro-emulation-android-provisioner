import pytest

from reap.appdata import Key, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import android, melondsfamily
from reap.scan.apps.android import CodeFile, Unread
from reap.scan.apps.melondsfamily import Spec
from reap.scan.tree import DictTree

PREFS = "me.magnum.example_preferences.xml"
STATE = "preferences-github.xml"
PKG = melondsfamily.PKG
SCREEN = "app/src/main/res/xml/pref_one.xml"
HEAD = """\
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen
        xmlns:android="http://schemas.android.com/apk/res/android"
        xmlns:app="http://schemas.android.com/apk/res-auto">
"""
RESOURCES = {
    melondsfamily.ARRAYS: '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string-array name="mode_values">\n        <item>off</item>\n        <item>auto</item>\n    </string-array>\n</resources>\n',
    melondsfamily.STRINGS: '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="preset">Shader preset</string>\n    <string name="flag">Flag</string>\n    <string name="mode">Mode</string>\n    <string-array name="mode_options">\n        <item>Off</item>\n        <item>Auto</item>\n    </string-array>\n</resources>\n',
    melondsfamily.THEME_STRINGS: '<?xml version="1.0" encoding="utf-8"?>\n<resources />\n',
    melondsfamily.THEME_STRINGS_V29: '<?xml version="1.0" encoding="utf-8"?>\n<resources />\n',
}


def tree(files):
    return DictTree(files)


def spec(code_files=(), constants_from=(), secrets=frozenset(), row_classes=(), built=(), unbuilt=(), markers=(), unread=(), beyond=()):
    """A Spec with only what code_keys and the sweep read; the place tokens are empty because these tests never reach them."""
    return Spec(
        source="https://example.invalid/app.git",
        flavor="gitHubProd",
        named_files=(),
        code_files=tuple(code_files),
        constants_from=tuple(constants_from),
        saves_tokens=(),
        rom_branch="",
        states_tokens=(),
        rom_tokens=(),
        sram_tokens=(),
        grant_tokens=(),
        bios_places=(),
        secrets=secrets,
        row_classes=tuple(row_classes),
        built=tuple(built),
        unbuilt=tuple(unbuilt),
        markers=tuple(markers),
        unread=tuple(unread),
        beyond=tuple(beyond),
    )


def code_keys(files, code_files, constants_from=(), screen_kinds=None, editors=()):
    keys, where = [], {}
    android.code_keys(tree(files), spec(code_files, constants_from), {"default": PREFS, "github": STATE}, list(editors), screen_kinds or {}, keys, where)
    return keys, where


def screen_keys(screen_text, extra_files=None, rows=()):
    files = {SCREEN: HEAD + screen_text, **RESOURCES, **(extra_files or {})}
    read = tree(files)
    keys, where = [], {}
    elements = melondsfamily.screen_keys(read, {"pref_one": (SCREEN, files[SCREEN])}, melondsfamily.Resources(read), PREFS, keys, where, frozenset(), tuple(rows))
    return keys, elements


# --- custom classes and screens -------------------------------------------------------------------------


def test_a_custom_class_with_a_multiline_constructor_is_read_for_its_parent():
    locked = PKG + "ui/settings/preferences/InGameLockedListPreference.kt"
    files = {
        locked: """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedListPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = androidx.preference.R.attr.dialogPreferenceStyle,
) : ListPreference(context, attrs, defStyleAttr) {
    var isInGameLocked: Boolean = false
}
""",
    }
    assert melondsfamily.custom_kind("me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference", tree(files), set(), SCREEN) == "enum"
    files[locked] = files[locked].replace(") : ListPreference(context, attrs, defStyleAttr) {", ") : Preference(context, attrs) {")
    with pytest.raises(ScanError, match=r"pref_one\.xml: .*InGameLockedListPreference .*persists nothing this scanner knows"):
        melondsfamily.custom_kind("me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference", tree(files), set(), SCREEN)


LOCKED_ROW = PKG + "ui/settings/preferences/InGameLockedPreference.kt"
LOCKED_ROW_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : Preference(context, attrs) {
    var isInGameLocked: Boolean = false
}
"""
LOCKED_ROW_SCREEN = """\
    <me.magnum.melonds.ui.settings.preferences.InGameLockedPreference
            android:key="input_key_mapping"
            android:title="@string/flag" />
    <SwitchPreference
            android:key="kept"
            android:title="@string/flag"
            android:defaultValue="true" />
</PreferenceScreen>
"""


def test_a_listed_row_class_stores_nothing_unless_it_persists():
    keys, elements = screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: LOCKED_ROW_KT}, rows=("me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",))
    assert [key.key for key in keys] == [("kept",)] and "input_key_mapping" not in elements
    with pytest.raises(ScanError, match=r"pref_one\.xml: .*InGameLockedPreference .*persists nothing this scanner knows"):
        screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: LOCKED_ROW_KT})
    persisting = LOCKED_ROW_KT.replace("    var isInGameLocked: Boolean = false\n", "    override fun onClick() {\n        persistBoolean(true)\n    }\n")
    with pytest.raises(ScanError, match=r"pref_one\.xml: .*InGameLockedPreference is listed as a row that stores nothing, but it persists a value"):
        screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: persisting}, rows=("me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",))
    persisting_long = persisting.replace("persistBoolean(true)", "persistLong(1L)")
    with pytest.raises(ScanError, match=r"InGameLockedPreference is listed as a row that stores nothing, but it persists a value"):
        screen_keys(LOCKED_ROW_SCREEN, {LOCKED_ROW: persisting_long}, rows=("me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",))
    defaulted = LOCKED_ROW_SCREEN.replace('android:key="input_key_mapping"\n', 'android:key="input_key_mapping"\n            android:defaultValue="true"\n')
    with pytest.raises(ScanError, match="input_key_mapping is a plain Preference with a default"):
        screen_keys(defaulted, {LOCKED_ROW: LOCKED_ROW_KT}, rows=("me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",))


def test_a_non_persistent_element_stores_nothing():
    keys, elements = screen_keys("""\
    <SwitchPreference
            android:key="flag"
            android:title="@string/flag"
            android:persistent="false" />
    <SwitchPreference
            android:key="kept"
            android:title="@string/flag"
            android:defaultValue="true" />
</PreferenceScreen>
""")
    assert [key.key for key in keys] == [("kept",)] and "flag" not in elements
    with pytest.raises(ScanError, match=r"pref_one\.xml: flag isn't persistent but has a default"):
        screen_keys("""\
    <SwitchPreference
            android:key="flag"
            android:title="@string/flag"
            android:persistent="false"
            android:defaultValue="true" />
</PreferenceScreen>
""")


def test_a_list_whose_entries_are_set_in_code_is_a_string():
    keys, _elements = screen_keys("""\
    <ListPreference
            android:key="preset"
            android:title="@string/preset" />
    <ListPreference
            android:key="mode"
            android:title="@string/mode"
            android:entries="@array/mode_options"
            android:entryValues="@array/mode_values"
            android:defaultValue="auto" />
</PreferenceScreen>
""")
    assert keys[0] == Key(PREFS, ("preset",), "string", label="Shader preset")
    assert keys[1].type == "enum" and keys[1].values == (("off", "Off"), ("auto", "Auto"))
    with pytest.raises(ScanError, match="preset has no @array reference for its entries"):
        screen_keys("""\
    <ListPreference
            android:key="preset"
            android:title="@string/preset"
            android:entryValues="@array/mode_values" />
</PreferenceScreen>
""")


# --- code keys -------------------------------------------------------------------------------------------


def test_a_long_literal_drops_its_suffix():
    assert android.literal("0L)") == "0"
    assert android.literal("-1L),") == "-1"
    assert android.literal("7)") == "7"
    assert android.literal('"x")') == "x"
    assert android.literal("System.currentTimeMillis())") is None


SETTINGS_KT = """\
package me.magnum.melonds.impl

class Settings(private val preferences: SharedPreferences) {
    val theme get() = preferences.getString("theme", THEME_SYSTEM) ?: THEME_SYSTEM
    val scale get() = preferences.getInt("scale", Core.DEFAULT_SCALE)
    val offset get() = preferences.getLong("offset", OFFSET)
    val shown get() = preferences.getBoolean("shown", SHOWN)
    val mode get() = preferences.getString(
        "mode",
        MODE,
    )
    val filter get() = preferences.getString(
        "filter",
        "linear",
    )
    val folder get() = preferences.getString("folder", NONE)
    val started get() = preferences.getLong("started", now())
    val size get() = preferences.getInt("size", SIZE)
    val title get() = preferences.getString("title", THEME_SYSTEM + "!")
    val name get() = preferences.getString("name", NAME)
    val network get() = preferences.getString("network", OFF)

    companion object {
        const val THEME_SYSTEM = "system" // as the phone's
        // const val THEME_SYSTEM = "light"
        private const val OFFSET: Long = -5L
        const val SHOWN = true
        const val MODE =
            "auto"
        val NONE = null
        const val SIZE = 2 * 3
        const val NAME = "$THEME_SYSTEM.name"
        const val OFF = "off"
    }
    object Kai {
        const val OFF = "disconnected"
    }
}
"""
CORE_KT = "package me.magnum.melonds.impl\n\nclass Core {\n    companion object {\n        const val DEFAULT_SCALE = 1\n        const val THEME_SYSTEM = \"core\"\n    }\n}\n"


def test_a_default_given_by_a_constant_is_its_value():
    settings, core = PKG + "impl/Settings.kt", PKG + "impl/Core.kt"
    files = {settings: SETTINGS_KT, core: CORE_KT}
    keys, _where = code_keys(files, (CodeFile(settings),), constants_from=((core, "Core"), (core, None)))
    assert {key.key[0]: (key.type, key.default) for key in keys} == {
        "theme": ("string", "system"),  # the file's own constant, not Core's of the same name, nor the commented-out one
        "scale": ("int", "1"), "offset": ("int", "-5"), "shown": ("bool", "true"), "mode": ("string", "auto"), "filter": ("string", "linear"),
        # none, never a wrong one: not a const val, a call, a sum, a sum with a constant, a template, two values for one name
        "folder": ("string", None), "started": ("int", None), "size": ("int", None), "title": ("string", None), "name": ("string", None), "network": ("string", None),
    }
    keys, _where = code_keys(files, (CodeFile(settings),))  # a constant in a file this scanner wasn't told about
    assert {key.key[0]: key.default for key in keys}["scale"] is None


@pytest.mark.parametrize("named", ['"net_" + "peers"', '"${NET}_peers"', '"peers"\n        const val KEY = "other"'])
def test_a_key_named_by_a_constant_the_source_doesnt_spell_out_is_a_scanner_problem(named):
    settings = PKG + "impl/Settings.kt"
    text = f'class Settings(private val preferences: SharedPreferences) {{\n    val peers get() = preferences.getString(KEY, "")\n    companion object {{\n        const val KEY = {named}\n    }}\n}}\n'
    with pytest.raises(ScanError, match=r"Settings\.kt:2: the key is KEY, which isn't a string literal or constant this scanner reads"):
        code_keys({settings: text}, (CodeFile(settings),))
    keys, _where = code_keys({settings: text.replace(named, '"peers"  // the consoles\' addresses\n        // const val KEY = "old_peers"')}, (CodeFile(settings),))
    assert keys == [Key(PREFS, ("peers",), "string", "")]


OWN = "class Settings(private val preferences: SharedPreferences) {\n    val peers get() = preferences.getString(KEY, OFF)\n    companion object {\n        %s\n        %s\n    }\n}\n"


@pytest.mark.parametrize("value", ['"a" + "b"', '"${NET}"', '"a" /* the consoles */', '"a"\n        const val {name} = "b"'])
def test_a_files_own_constant_is_never_read_as_another_files_of_the_same_name(value):
    settings, shared = PKG + "impl/Settings.kt", PKG + "impl/Constants.kt"
    own = {name: f"const val {name} = " + value.replace("{name}", name) for name in ("KEY", "OFF")}
    plain = {"KEY": 'const val KEY = "peers"', "OFF": 'const val OFF = "off"'}
    other = 'const val KEY = "other_key"\nconst val OFF = "other_default"\n'

    def read(key, off):
        return code_keys({settings: OWN % (key, off), shared: other}, (CodeFile(settings),), constants_from=((shared, None),))[0]

    assert read(plain["KEY"], plain["OFF"]) == [Key(PREFS, ("peers",), "string", "off")]  # its own, over the other file's
    assert read(plain["KEY"], own["OFF"]) == [Key(PREFS, ("peers",), "string")]  # its own, not spelled out: no default
    with pytest.raises(ScanError, match=r"Settings\.kt:2: the key is KEY, which isn't a string literal or constant this scanner reads"):
        read(own["KEY"], plain["OFF"])


def test_a_screen_key_with_no_default_takes_the_codes_constant():
    settings = PKG + "impl/Settings.kt"
    keys, where = [Key(PREFS, ("theme",), "string")], {}
    android.code_keys(tree({settings: SETTINGS_KT}), spec((CodeFile(settings),)), {"default": PREFS}, [], {"theme": "string"}, keys, where)
    assert keys[0] == Key(PREFS, ("theme",), "string", "system")


def test_a_layout_names_only_what_its_app_has():
    layout = android.Layout(settings="android/settings.gradle.kts")
    assert (layout.java, layout.main_screen, layout.screen_dirs, layout.arrays, layout.strings, layout.values) == ("", "", (), "", "", ())
    for unready in (layout, android.Layout(settings="s", main_screen="pref_main"), android.Layout(settings="s", screen_dirs=("res/xml/",))):
        with pytest.raises(ScanError, match="this scanner's Layout names no main screen or no folder of preference screens"):
            android.screens(tree({}), layout=unready)
    with pytest.raises(TypeError):
        android.Layout("android/settings.gradle.kts")  # by name only: two threads add layouts, and the fields are all text


LIB = PKG + "impl/ShaderLibrary.kt"
LIB_KT = """\
package me.magnum.melonds.impl

class ShaderLibrary(private val preferences: SharedPreferences) {
    companion object {
        const val KEY_LIBRARY_VERSION = "video_shader_library_version"
    }

    private fun record() {
        preferences.edit().putLong(KEY_LIBRARY_VERSION, System.currentTimeMillis()).apply()
    }
}
"""
REPO = PKG + "impl/Repository.kt"


def test_a_constant_named_through_a_class_resolves():
    files = {
        LIB: LIB_KT,
        REPO: """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    private fun libraryVersion(): Long {
        return preferences.getLong(ShaderLibrary.KEY_LIBRARY_VERSION, 0L)
    }
}
""",
    }
    keys, where = code_keys(files, (CodeFile(REPO), CodeFile(LIB)), constants_from=((LIB, "ShaderLibrary"),))
    assert keys == [Key(PREFS, ("video_shader_library_version",), "int", "0")]
    assert where[key_item(PREFS, ("video_shader_library_version",))] == f"{REPO}:5"
    with pytest.raises(ScanError, match=r"Repository\.kt:5: the key is ShaderLibrary\.KEY_LIBRARY_VERSION, which isn't a string literal or constant"):
        code_keys(files, (CodeFile(REPO),))


def test_a_call_split_over_lines_is_read_as_one_call():
    files = {
        REPO: """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    fun channel(): String {
        return preferences.getString(
            KEY_CHANNEL,
            Channel.STABLE.preferenceValue,
        )!!
    }

    companion object {
        private const val KEY_CHANNEL = "github_update_channel"
    }
}
""",
    }
    keys, where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("github_update_channel",), "string")]
    assert where[key_item(PREFS, ("github_update_channel",))] == f"{REPO}:5"


UPDATES = "app/src/gitHubProd/java/me/magnum/melonds/github/repositories/Updates.kt"
UPDATES_KT = """\
package me.magnum.melonds.github.repositories

class Updates(private val settingsPreferences: SharedPreferences, private val statePreferences: SharedPreferences) {
    companion object {
        private const val KEY_SKIP_VERSION = "github_updates_skip_version"
        private const val KEY_LAST_UPDATE_CHECK = "github_updates_last_check"
    }

    fun skip(version: String) {
        statePreferences.edit {
            putString(KEY_SKIP_VERSION, version)
        }
    }

    fun shouldCheck(): Boolean {
        val enabled = settingsPreferences.getBoolean("github_check_for_updates", true)
        val last = statePreferences.getLong(KEY_LAST_UPDATE_CHECK, -1L)
        return enabled && last < 0
    }
}
"""
ROUTED = CodeFile(UPDATES, receivers=(("settingsPreferences", "default"), ("statePreferences", "github")))


def test_a_class_holding_two_preference_files_is_routed_by_receiver():
    keys, where = code_keys({UPDATES: UPDATES_KT}, (ROUTED,))
    assert sorted(keys, key=lambda key: (key.file, key.key)) == [
        Key(PREFS, ("github_check_for_updates",), "bool", "true"),
        Key(STATE, ("github_updates_last_check",), "int", "-1"),
        Key(STATE, ("github_updates_skip_version",), "string"),
    ]
    assert where[key_item(STATE, ("github_updates_skip_version",))] == f"{UPDATES}:11"


PROFILE = "app/src/main/java/me/magnum/melonds/multiplayer/Profile.kt"
PROFILE_KT = """\
package me.magnum.melonds.multiplayer

object Profile {
    fun load(context: Context): Profile {
        val preferences = PreferenceManager.getDefaultSharedPreferences(context.applicationContext)
        return Profile(
            name = preferences.getString("nickname", "Player").orEmpty(),
            symbol = context.applicationContext.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)
                .getString("symbol", "star").orEmpty(),
        )
    }

    fun save(context: Context, name: String, symbol: String): Boolean {
        val saved = PreferenceManager.getDefaultSharedPreferences(context.applicationContext).edit()
            .putString("nickname", name)
            .commit()
        return saved && context.applicationContext.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)
            .edit().putString("symbol", symbol).commit()
    }
}
"""
CHAINED = CodeFile(PROFILE, receivers=(("preferences", "default"),))


def test_a_call_chained_on_the_call_that_opens_a_file_goes_to_that_file():
    keys, where = code_keys({PROFILE: PROFILE_KT}, (CHAINED,))
    assert sorted(keys, key=lambda key: (key.file, key.key)) == [
        Key(PREFS, ("nickname",), "string", "Player"),
        Key(STATE, ("symbol",), "string", "star"),
    ]
    assert where[key_item(STATE, ("symbol",))] == f"{PROFILE}:9"
    writes = PROFILE_KT[: PROFILE_KT.index("    fun load")] + PROFILE_KT[PROFILE_KT.index("    fun save") :]
    keys, _where = code_keys({PROFILE: writes}, (CHAINED,))
    assert {(key.file, key.key[0]) for key in keys} == {(PREFS, "nickname"), (STATE, "symbol")}


def test_a_call_chained_on_an_opener_the_scanner_cant_place_is_a_scanner_problem():
    files = {PROFILE: PROFILE_KT.replace('getSharedPreferences("preferences-github", Context.MODE_PRIVATE)\n                .get', 'getSharedPreferences("other", Context.MODE_PRIVATE)\n                .get')}
    with pytest.raises(ScanError, match=r"Profile\.kt:9: a preference call on other\.xml, which isn't a preferences file this scanner names"):
        code_keys(files, (CHAINED,))
    files = {PROFILE: PROFILE_KT.replace('context.applicationContext.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)\n            .edit()', "store(context)\n            .edit()")}
    with pytest.raises(ScanError, match=r"Profile\.kt:18: a preference write through something\.edit, which this scanner doesn't route to a file"):
        code_keys(files, (CHAINED,))
    files = {PROFILE: PROFILE_KT.replace('context.applicationContext.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)\n                .get', "store(context)\n                .get")}
    with pytest.raises(ScanError, match=r"Profile\.kt:9: a preference read on something, which this scanner doesn't route to a file"):
        code_keys(files, (CHAINED,))


def test_an_unrouted_receiver_is_a_scanner_problem():
    files = {UPDATES: UPDATES_KT.replace('settingsPreferences.getBoolean("github_check_for_updates", true)', 'otherPreferences.getBoolean("github_check_for_updates", true)')}
    with pytest.raises(ScanError, match=r"Updates\.kt:16: a preference read on otherPreferences, which this scanner doesn't route to a file"):
        code_keys(files, (ROUTED,))
    files = {UPDATES: UPDATES_KT.replace("        statePreferences.edit {\n            putString(KEY_SKIP_VERSION, version)\n        }", "        putString(KEY_SKIP_VERSION, version)")}
    with pytest.raises(ScanError, match=r"Updates\.kt:10: a preference write with no \.edit before it, which this scanner can't route to a file"):
        code_keys(files, (ROUTED,))
    files = {UPDATES: UPDATES_KT.replace("    }\n\n    fun shouldCheck", '    }\n\n    private fun writeEnabled(editor: SharedPreferences.Editor) { editor.putBoolean("github_check_for_updates", true) }\n\n    fun shouldCheck')}
    with pytest.raises(ScanError, match=r"Updates\.kt:15: a preference write with no \.edit before it, which this scanner can't route to a file"):
        code_keys(files, (ROUTED,))
    files = {UPDATES: UPDATES_KT.replace("    }\n\n    fun shouldCheck", '    }\n\n    private fun <T> List<T>.ext(items: List<T>) {\n        editor.putBoolean("github_check_for_updates", true)\n    }\n\n    fun shouldCheck')}
    with pytest.raises(ScanError, match=r"Updates\.kt:16: a preference write with no \.edit before it, which this scanner can't route to a file"):
        code_keys(files, (ROUTED,))
    for annotation in ('@Deprecated("x")', '@Deprecated("Use foo()")'):
        files = {UPDATES: UPDATES_KT.replace("    }\n\n    fun shouldCheck", f'    }}\n\n    {annotation} fun old(editor: SharedPreferences.Editor) {{\n        editor.putBoolean("github_check_for_updates", true)\n    }}\n\n    fun shouldCheck')}
        with pytest.raises(ScanError, match=r"Updates\.kt:16: a preference write with no \.edit before it, which this scanner can't route to a file"):
            code_keys(files, (ROUTED,))


BACKUP = PKG + "impl/SettingsBackupManager.kt"
BACKUP_KT = """\
package me.magnum.melonds.impl

class SettingsBackupManager(private val preferences: SharedPreferences) {
    companion object {
        private const val SETTINGS_MIRROR_FALLBACK_URI = "settings_mirror_fallback_uri"
    }

    fun rememberMirrorFallback(treeUri: Uri) {
        preferences.edit().putString(SETTINGS_MIRROR_FALLBACK_URI, treeUri.toString()).apply()
    }

    private fun restoreSettingsJson(json: JSONObject) {
        val editor = preferences.edit()
        for (key in json.keys()) {
            when (val value = json.get(key)) {
                is Boolean -> editor.putBoolean(key, value)
                is Double -> editor.putFloat(key, value.toFloat())
                is String -> editor.putString(key, value)
            }
        }
        editor.apply()
    }

    private fun createCheatsJson(): JSONObject {
        cursor.use {
            row.put(column, it.getLong(columnIndex))
        }
    }
}
"""


def test_a_skipped_function_is_not_read():
    keys, _where = code_keys({BACKUP: BACKUP_KT}, (CodeFile(BACKUP, skip=("restoreSettingsJson", "createCheatsJson")),))
    assert keys == [Key(PREFS, ("settings_mirror_fallback_uri",), "string")]


def test_calls_outside_a_skipped_function_are_still_read():
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt:16: the key is key, which isn't a string literal or constant"):
        code_keys({BACKUP: BACKUP_KT}, (CodeFile(BACKUP, skip=("createCheatsJson",)),))


def test_a_skipped_function_must_exist():
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt: no function restoreAll to skip"):
        code_keys({BACKUP: BACKUP_KT}, (CodeFile(BACKUP, skip=("restoreAll", "restoreSettingsJson", "createCheatsJson")),))


def test_a_key_named_inside_a_skipped_function_is_a_scanner_problem():
    for call, key in (('editor.putBoolean("settings_mirror_enabled", true)', "settings_mirror_enabled"), ("editor.putString(SETTINGS_MIRROR_FALLBACK_URI, json.toString())", "settings_mirror_fallback_uri")):
        named = BACKUP_KT.replace("        val editor = preferences.edit()\n", f"        val editor = preferences.edit()\n        {call}\n")
        with pytest.raises(ScanError, match=rf"SettingsBackupManager\.kt:14: restoreSettingsJson is skipped, but it names the key '{key}'"):
            code_keys({BACKUP: named}, (CodeFile(BACKUP, skip=("restoreSettingsJson", "createCheatsJson")),))


# BACKUP_KT with a brace inside a string in the skipped restoreSettingsJson, and a keyed function after it.
RESTORE_KT = BACKUP_KT.replace("        for (key in json.keys()) {\n", '        for (key in json.keys()) {\n            if (key.startsWith("{")) continue\n').replace(
    "    private fun createCheatsJson", '    fun rememberRestore(at: String) {\n        preferences.edit().putString("settings_last_restore", at).apply()\n    }\n\n    private fun createCheatsJson'
)
RESTORE_KEYS = [Key(PREFS, ("settings_mirror_fallback_uri",), "string"), Key(PREFS, ("settings_last_restore",), "string")]
SKIP_BOTH = (CodeFile(BACKUP, skip=("restoreSettingsJson", "createCheatsJson")),)


def test_a_skipped_body_ends_at_its_own_closing_brace():
    keys, _where = code_keys({BACKUP: RESTORE_KT}, SKIP_BOTH)
    assert keys == RESTORE_KEYS
    for close in ("    } // end restore\n", "    }  \n"):
        closed = RESTORE_KT.replace("        editor.apply()\n    }\n", "        editor.apply()\n" + close)
        keys, _where = code_keys({BACKUP: closed}, SKIP_BOTH)
        assert keys == RESTORE_KEYS
    unclosed = RESTORE_KT.split("        editor.apply()\n")[0]
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt:12: restoreSettingsJson's body never closes"):
        code_keys({BACKUP: unclosed}, (CodeFile(BACKUP, skip=("restoreSettingsJson",)),))
    unbraced = RESTORE_KT.replace("        editor.apply()\n    }\n", "        editor.apply()\n")  # dedents to the next function's signature, not a }
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt:12: restoreSettingsJson's body never closes"):
        code_keys({BACKUP: unbraced}, SKIP_BOTH)


def test_a_brace_that_opens_again_continues_a_skipped_body():
    caught = RESTORE_KT.replace("    private fun restoreSettingsJson(json: JSONObject) {\n", "    private fun restoreSettingsJson(json: JSONObject) = try {\n").replace(
        "        editor.apply()\n    }\n", "        editor.apply()\n    } catch (e: JSONException) {\n        editor.putString(errorKey, e.message)\n    }\n"
    )
    keys, _where = code_keys({BACKUP: caught}, SKIP_BOTH)
    assert keys == RESTORE_KEYS


def test_tabs_and_spaces_mixed_around_a_skipped_function_are_a_scanner_problem():
    tabbed = RESTORE_KT.replace("    private fun restoreSettingsJson(json: JSONObject) {\n", "\tprivate fun restoreSettingsJson(json: JSONObject) {\n")
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt:12: the indentation around restoreSettingsJson mixes tabs and spaces"):
        code_keys({BACKUP: tabbed}, (CodeFile(BACKUP, skip=("restoreSettingsJson",)),))


def test_a_deeply_indented_line_is_read_in_linear_time():
    assert android._FUN.match(" " * 64 + "val x = foo(a, b)") is None


HELPER_KT = """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    companion object {
        private const val KEY_PRESET = "dual_screen_preset"
    }

    private inline fun <reified T> getEnumPreference(key: String, default: T): T where T : Enum<T> {
        val value = preferences.getString(key, default.name.lowercase()) ?: return default
        return runCatching { enumValueOfIgnoreCase<T>(value) }.getOrDefault(default)
    }

    private fun getTreeDocument(uri: Uri?, key: String): DocumentFile? {
        return runCatching { DocumentFile.fromTreeUri(context, uri) }.onFailure { Log.w(TAG, "bad $key") }.getOrNull()
    }

    fun mode(): FrameskipMode {
        return getEnumPreference("frameskip_mode", FrameskipMode.AUTO)
    }

    fun preset(): DualScreenPreset {
        return getEnumPreference(KEY_PRESET, DualScreenPreset.OFF)
    }
}
"""


def test_an_enum_helper_call_is_read_with_its_lowercased_default():
    keys, where = code_keys({REPO: HELPER_KT}, (CodeFile(REPO),), screen_kinds={"frameskip_mode": "enum"})
    assert keys == [Key(PREFS, ("dual_screen_preset",), "string", "off")]
    assert where[key_item(PREFS, ("dual_screen_preset",))] == f"{REPO}:22"
    keys, _where = code_keys({REPO: HELPER_KT}, (CodeFile(REPO),))
    assert keys[0] == Key(PREFS, ("frameskip_mode",), "string", "auto")


def test_an_unreadable_enum_helper_call_is_a_scanner_problem():
    files = {REPO: HELPER_KT.replace('getEnumPreference("frameskip_mode", FrameskipMode.AUTO)', "getEnumPreference(modeKey(), FrameskipMode.AUTO)")}
    with pytest.raises(ScanError, match=r"Repository\.kt:18: the key is modeKey\(\), which isn't a string literal or constant"):
        code_keys(files, (CodeFile(REPO),))


def test_an_unknown_key_helper_is_a_scanner_problem():
    files = {REPO: HELPER_KT.replace("getEnumPreference(key: String, default: T): T where T : Enum<T>", "readEnum(key: String, default: T): T where T : Enum<T>")}
    with pytest.raises(ScanError, match=r"Repository\.kt:8: readEnum takes a key and reads a preference with it, a key helper this scanner can't read"):
        code_keys(files, (CodeFile(REPO),))


def test_a_known_key_helper_is_pinned_by_its_body():
    files = {REPO: HELPER_KT.replace("preferences.getString(key, default.name.lowercase())", "preferences.getString(key, null)")}
    with pytest.raises(ScanError, match=r"Repository\.kt:8: getEnumPreference no longer reads getString\(key, default\.name\.lowercase\(\)\), so this scanner can't read its calls"):
        code_keys(files, (CodeFile(REPO),))
    files = {REPO: HELPER_KT.replace("        return runCatching { enumValueOfIgnoreCase", "        preferences.getString(KEY_PRESET, null)\n        return runCatching { enumValueOfIgnoreCase")}
    with pytest.raises(ScanError, match=r"Repository\.kt:10: getEnumPreference is a key helper, but it names the key 'dual_screen_preset'"):
        code_keys(files, (CodeFile(REPO),))


DEBUG_STATE = PKG + "debug/DebugCommandStateStore.kt"
DEBUG_STATE_KT = """\
package me.magnum.melonds.debug

internal object DebugCommandStateStore {
    private const val PREFERENCES_NAME = "debug_command_state"
    private const val KEY_LAST_ROM_URI = "last_rom_uri"

    fun getLastRomUri(context: Context): Uri? {
        val uri = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)
            .getString(KEY_LAST_ROM_URI, null)
            ?: return null
        return Uri.parse(uri)
    }
}
"""


def test_a_preferences_file_named_by_a_constant():
    places, where = {}, {}
    assert android.named_preferences_file(tree({DEBUG_STATE: DEBUG_STATE_KT}), DEBUG_STATE, places, where) == "debug_command_state.xml"
    assert list(places) == ["debug_command_state.xml"] and where[place_item("debug_command_state.xml")] == f"{DEBUG_STATE}:8"
    files = {DEBUG_STATE: DEBUG_STATE_KT.replace('private const val PREFERENCES_NAME = "debug_command_state"\n', "")}
    with pytest.raises(ScanError, match=r"DebugCommandStateStore\.kt:7: the preferences file is named by PREFERENCES_NAME, which isn't a string constant"):
        android.named_preferences_file(tree(files), DEBUG_STATE, {}, {})


SETTINGS_KTS = 'rootProject.name = "Example"\ninclude(":app")\ninclude(":common")\n'
REPO_KT = """\
package me.magnum.melonds.impl

class Repository(private val preferences: SharedPreferences) {
    fun enabled(): Boolean = preferences.getBoolean("flag", false)
}
"""
OTHER_KT = """\
package me.magnum.melonds.other

class Other(private val entryPoint: EntryPoint) {
    fun check() = entryPoint.sharedPreferences().getBoolean("other_flag", false)
}
"""
PLAIN_KT = "package me.magnum.melonds.other\n\nclass Plain {\n    fun nothing() = 1\n}\n"
OTHER = PKG + "other/Other.kt"
PLAIN = PKG + "other/Plain.kt"
COMMON = "common/src/main/java/me/magnum/common/Util.kt"
DEBUG = "app/src/debug/java/me/magnum/melonds/debug/Tool.kt"
SETS = dict(built=("main",), unbuilt=("debug", "test"), markers=("sharedpreferences",))


def swept(files, unread=(), opened=(), settings=SETTINGS_KTS, **sets):
    code = (CodeFile(REPO),)
    files = {melondsfamily.SETTINGS: settings, REPO: REPO_KT, COMMON: "object Util\n", **files}
    melondsfamily.sweep(tree(files), spec(code, unread=unread, **{**SETS, **sets}), {REPO}, set(opened))


def test_a_parsed_file_and_an_unmarked_file_need_no_entry():
    swept({PLAIN: PLAIN_KT, COMMON: "object Util\n"})


def test_a_marked_file_the_spec_neither_parses_nor_lists_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"^app/src/main/java/me/magnum/melonds/other/Other\.kt:4 touches sharedpreferences, and the scanner neither parses it nor lists it as unread$"):
        swept({OTHER: OTHER_KT})
    swept({OTHER: OTHER_KT}, unread=(Unread(OTHER, "a test double"),))


def test_the_sweep_fetches_only_the_files_it_reads():
    events = []

    class Recording(DictTree):
        def fetch(self, paths):
            events.append(sorted(paths))

        def read(self, path):
            events.append(path)
            return super().read(path)

    listed, opened = PKG + "other/Listed.kt", PKG + "other/Opened.kt"
    files = {melondsfamily.SETTINGS: SETTINGS_KTS, REPO: REPO_KT, COMMON: "object Util\n", PLAIN: PLAIN_KT, listed: OTHER_KT, opened: "val own: SharedPreferences\n", DEBUG: OTHER_KT, "app/src/main/res/values/strings.xml": "<resources/>"}
    melondsfamily.sweep(Recording(files), spec((CodeFile(REPO),), unread=(Unread(listed, "a test double"), Unread(opened, "read for its opener")), **SETS), {REPO}, {opened})
    # The fetch comes before the reads, and leaves out the parsed file, the listed one, an unbuilt set's and a resource.
    assert events == [melondsfamily.SETTINGS, [opened, PLAIN, COMMON], opened, PLAIN, COMMON]


def test_the_marker_matches_an_accessor_in_any_case():
    files = {OTHER: OTHER_KT.replace("sharedPreferences()", "SHAREDPREFERENCES()")}
    with pytest.raises(ScanError, match=r"other/Other\.kt:4 touches sharedpreferences"):
        swept(files)
    legacy = PKG + "other/Legacy.java"
    with pytest.raises(ScanError, match=r"other/Legacy\.java:4 touches sharedpreferences"):
        swept({legacy: "package me.magnum.melonds.other;\n\nclass Legacy {\n    private SharedPreferences preferences;\n}\n"})


def test_an_unbuilt_set_is_not_swept():
    swept({DEBUG: OTHER_KT})


def test_a_source_set_the_spec_doesnt_name_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"app/src/nightly is a source set this scanner names neither as built nor as unbuilt"):
        swept({"app/src/nightly/java/me/magnum/melonds/N.kt": PLAIN_KT})
    with pytest.raises(ScanError, match=r"^app/src/nightly is a source set"):  # the build's problem comes before any file's
        swept({"app/src/nightly/java/me/magnum/melonds/N.kt": PLAIN_KT, OTHER: OTHER_KT})


def test_every_included_module_is_swept():
    with pytest.raises(ScanError, match=r"common/src/main/java/me/magnum/common/Util\.kt:4 touches sharedpreferences"):
        swept({COMMON: OTHER_KT})
    with pytest.raises(ScanError, match=r"settings\.gradle\.kts isn't in the source"):
        melondsfamily.sweep(tree({REPO: REPO_KT}), spec((CodeFile(REPO),), **SETS), {REPO}, set())


def test_an_include_the_scanner_cant_read_is_a_scanner_problem():
    unreadable = r"settings\.gradle\.kts: an include the scanner can't read \(one module per include\(\":module\"\) call\)"
    with pytest.raises(ScanError, match=unreadable):
        swept({}, settings='include(":app", ":common")\n')
    with pytest.raises(ScanError, match=unreadable):
        swept({}, settings='include(":app")\ninclude(":common")\ninclude(":libs:extra")\n')
    with pytest.raises(ScanError, match=unreadable):  # a word ending in include is no call, so it can't stand in for one
        swept({"x/src/main/java/me/magnum/x/X.kt": OTHER_KT}, settings='include(":common", ":x")\nmyinclude(":app")\n')
    with pytest.raises(ScanError, match=r'settings\.gradle\.kts: no include\(":module"\) line'):
        swept({}, settings='rootProject.name = "Example"\n')


def test_an_include_build_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"^settings\.gradle\.kts: includeBuild is a composite build this scanner can't sweep$"):
        swept({}, settings=SETTINGS_KTS + 'includeBuild("../library")\n')


def test_an_included_module_with_no_source_set_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"extra/src/ has no source set at this commit"):
        swept({}, settings=SETTINGS_KTS + 'include(":extra")\n')
    moved = {"extra/build.gradle.kts": "plugins {}\n", "libs/extra/src/main/java/me/magnum/extra/Extra.kt": OTHER_KT}
    with pytest.raises(ScanError, match=r"extra/src/ has no source set at this commit"):
        swept(moved, settings=SETTINGS_KTS + 'include(":extra")\n')


APP_MODULE_KT = """\
package me.magnum.melonds.di

object AppModule {
    fun preferences(context: Context): SharedPreferences = PreferenceManager.getDefaultSharedPreferences(context)
}
"""


def test_a_getter_or_setter_in_a_file_read_only_for_its_opener_is_a_scanner_problem():
    swept({melondsfamily.APP_MODULE: APP_MODULE_KT}, opened=(melondsfamily.APP_MODULE,))
    reading = APP_MODULE_KT.replace("\n}\n", '\n\n    fun flag(context: Context) = preferences(context).getBoolean("x", false)\n}\n')
    message = r"^app/src/main/java/me/magnum/melonds/di/AppModule\.kt:6 holds a preferences getter or setter the scanner doesn't read$"
    with pytest.raises(ScanError, match=message):
        swept({melondsfamily.APP_MODULE: reading}, opened=(melondsfamily.APP_MODULE,))
    with pytest.raises(ScanError, match=message):
        swept({melondsfamily.APP_MODULE: reading}, opened=(melondsfamily.APP_MODULE,), unread=(Unread(melondsfamily.APP_MODULE, "listed by mistake"),))


def test_the_sweep_reports_every_file_at_once_each_with_its_first_marked_line():
    util = "package me.magnum.common\n\nclass Util(private val preferences: SharedPreferences)\n"
    with pytest.raises(ScanError) as found:
        swept({OTHER: OTHER_KT, COMMON: util})
    both = f"2 files touch sharedpreferences, and the scanner neither parses them nor lists them as unread:\n  {OTHER}:4\n  {COMMON}:3"
    assert str(found.value) == both
    reading = APP_MODULE_KT.replace("\n}\n", '\n\n    fun flag(context: Context) = preferences(context).getBoolean("x", false)\n}\n')
    with pytest.raises(ScanError) as found:  # a getter in an opened file joins the same error, at its call's line
        swept({OTHER: OTHER_KT, COMMON: util, melondsfamily.APP_MODULE: reading}, opened=(melondsfamily.APP_MODULE,))
    assert str(found.value) == f"{both}\n{melondsfamily.APP_MODULE}:6 holds a preferences getter or setter the scanner doesn't read"
    second = PKG + "di/OtherModule.kt"
    with pytest.raises(ScanError) as found:
        swept({melondsfamily.APP_MODULE: reading, second: reading}, opened=(melondsfamily.APP_MODULE, second))
    assert str(found.value) == f"2 files hold a preferences getter or setter the scanner doesn't read:\n  {melondsfamily.APP_MODULE}:6\n  {second}:6"


def test_an_unread_path_the_commit_lacks_is_ignored():
    swept({}, unread=(Unread(PKG + "gone/Later.kt", "added in a later release"),))


def test_a_spec_with_markers_needs_built_sets():
    with pytest.raises(ValueError, match="markers without built source sets"):
        spec((), markers=("sharedpreferences",))


def test_a_marker_not_in_lower_case_or_a_set_both_built_and_unbuilt_is_a_spec_problem():
    with pytest.raises(ValueError, match="a marker must be lower case: SharedPreferences"):
        spec((), built=("main",), markers=("SharedPreferences",))
    with pytest.raises(ValueError, match="a source set is both built and unbuilt: main"):
        spec((), built=("main",), unbuilt=("debug", "main"), markers=("sharedpreferences",))


def test_a_constant_whose_value_is_on_the_next_line_resolves():
    files = {
        REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    companion object {\n        private const val KEY_LATCH =\n            "video_renderer_debug_latch_trace_enabled"\n    }\n\n    fun latch() = preferences.getBoolean(KEY_LATCH, false)\n}\n',
    }
    keys, _where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("video_renderer_debug_latch_trace_enabled",), "bool", "false")]


MULTI_SELECT = """\
    <MultiSelectListPreference
        android:key="input_cycle_layout_ids"
        android:title="@string/cycle_layouts"
        android:summary="@string/cycle_layouts_summary"
        app:iconSpaceReserved="false" />
</PreferenceScreen>
"""
MULTI_SELECT_STRINGS = {
    melondsfamily.STRINGS: '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <string name="cycle_layouts">Layouts for cycling</string>\n    <string name="cycle_layouts_summary">Choose the layouts used by the Cycle layout shortcut.</string>\n</resources>\n',
}


def test_a_multi_select_element_is_a_string_set_with_no_values_and_no_default():
    keys, _elements = screen_keys(MULTI_SELECT, MULTI_SELECT_STRINGS)
    assert keys == [Key(PREFS, ("input_cycle_layout_ids",), "string_set", label="Layouts for cycling")]


def test_a_multi_select_with_entry_values_is_a_scanner_problem():
    for attribute in ('android:entryValues="@array/layouts"', 'android:entries="@array/layouts"'):
        screen = MULTI_SELECT.replace('app:iconSpaceReserved="false" />', f'{attribute}\n        app:iconSpaceReserved="false" />')
        with pytest.raises(ScanError, match=r"pref_one\.xml: input_cycle_layout_ids is a MultiSelectListPreference with entry values, which this scanner doesn't record"):
            screen_keys(screen, MULTI_SELECT_STRINGS)


def test_a_multi_select_with_a_default_is_a_scanner_problem():
    screen = MULTI_SELECT.replace('app:iconSpaceReserved="false" />', 'android:defaultValue="@array/layouts"\n        app:iconSpaceReserved="false" />')
    with pytest.raises(ScanError, match=r"pref_one\.xml: input_cycle_layout_ids is a MultiSelectListPreference with a default, which this scanner doesn't record"):
        screen_keys(screen, MULTI_SELECT_STRINGS)


def test_a_code_only_string_set_read_is_a_string_set():
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun ids() = preferences.getStringSet("input_cycle_layout_ids", null)\n}\n'}
    keys, _where = code_keys(files, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("input_cycle_layout_ids",), "string_set")]


def test_a_picker_screen_key_agrees_with_a_string_set_read():
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun dir() = preferences.getStringSet("sram_dir", emptySet())\n}\n'}
    keys, _where = code_keys(files, (CodeFile(REPO),), screen_kinds={"sram_dir": "picker_uri"})
    assert keys == []
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun ids() = preferences.getStringSet("input_cycle_layout_ids", null)\n}\n'}
    keys, _where = code_keys(files, (CodeFile(REPO),), screen_kinds={"input_cycle_layout_ids": "string_set"})
    assert keys == []
    files = {REPO: 'package me.magnum.melonds.impl\n\nclass Repository(private val preferences: SharedPreferences) {\n    fun ids() = preferences.getString("input_cycle_layout_ids", null)\n}\n'}
    with pytest.raises(ScanError, match="input_cycle_layout_ids is read as string, but its screen stores string_set"):
        code_keys(files, (CodeFile(REPO),), screen_kinds={"input_cycle_layout_ids": "string_set"})


RESOURCE_KT = """\
package me.magnum.melonds.impl

class Repository(private val context: Context, private val preferences: SharedPreferences) {
    private fun migrate() {
        val directory = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
        val profile = directory?.let { DSiProfile(UUID.randomUUID().toString(), context.getString(me.magnum.melonds.R.string.dsi_profile_initial), it) }
        val name = context.getString(R.string.dsi_profile_initial)
        val value = preferences.getString("dsi_profiles", null) ?: return
    }
}
"""
SCORE_KT = """\
package me.magnum.melonds.common.retroachievements

class AndroidRAUserProfileStore(private val sharedPreferences: SharedPreferences) : RAUserProfileStore {

    private companion object {
        const val SCORE_KEY = "ra_profile_score"
        const val SOFTCORE_SCORE_KEY = "ra_profile_softcore_score"
    }

    private fun readProfile(): RAUserProfile? {
        return RAUserProfile(
            score = readScore(SCORE_KEY),
            softcoreScore = readScore(SOFTCORE_SCORE_KEY),
        )
    }

    private fun readScore(key: String): Long = try {
        sharedPreferences.getLong(key, 0L)
    } catch (_: ClassCastException) {
        sharedPreferences.getInt(key, 0).toLong().also { score ->
            sharedPreferences.edit { putLong(key, score) }
        }
    }
}
"""
STORE = PKG + "common/retroachievements/AndroidRAUserProfileStore.kt"


def test_a_string_resource_read_is_not_a_preference_read():
    keys, where = code_keys({REPO: RESOURCE_KT}, (CodeFile(REPO),))
    assert keys == [Key(PREFS, ("dsi_bios_dir",), "string_set"), Key(PREFS, ("dsi_profiles",), "string")]
    assert where[key_item(PREFS, ("dsi_profiles",))] == f"{REPO}:8"


def test_a_fixed_default_helper_is_read_at_its_call_sites():
    keys, where = code_keys({STORE: SCORE_KT}, (CodeFile(STORE),))
    assert keys == [Key(PREFS, ("ra_profile_score",), "int", "0"), Key(PREFS, ("ra_profile_softcore_score",), "int", "0")]
    assert where[key_item(PREFS, ("ra_profile_score",))] == f"{STORE}:12"


def test_a_helper_call_in_the_wrong_shape_is_a_scanner_problem():
    files = {STORE: SCORE_KT.replace("readScore(SCORE_KEY)", "readScore(SCORE_KEY, Score.DEFAULT)")}
    with pytest.raises(ScanError, match=r"AndroidRAUserProfileStore\.kt:12: readScore is called with two arguments, not the one its rule reads"):
        code_keys(files, (CodeFile(STORE),))
    files = {REPO: HELPER_KT.replace('getEnumPreference("frameskip_mode", FrameskipMode.AUTO)', 'getEnumPreference("frameskip_mode")')}
    with pytest.raises(ScanError, match=r"Repository\.kt:18: getEnumPreference is called with one argument, not the two its rule reads"):
        code_keys(files, (CodeFile(REPO),))


def test_a_fixed_default_helper_without_its_token_is_a_scanner_problem():
    files = {STORE: SCORE_KT.replace("sharedPreferences.getLong(key, 0L)", "sharedPreferences.getLong(key, -1L)")}
    with pytest.raises(ScanError, match=r"AndroidRAUserProfileStore\.kt:17: readScore no longer reads getLong\(key, 0L\), so this scanner can't read its calls"):
        code_keys(files, (CodeFile(STORE),))


def test_an_empty_fixed_default_is_recorded_as_given(monkeypatch):
    monkeypatch.setitem(melondsfamily.KNOWN_HELPERS, "readScore", android.Helper("getLong(key, 0L)", "int", ""))
    keys, _where = code_keys({STORE: SCORE_KT}, (CodeFile(STORE),))
    assert keys[0] == Key(PREFS, ("ra_profile_score",), "int", "")


def test_a_helper_call_naming_a_key_in_a_skipped_body_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"AndroidRAUserProfileStore\.kt:12: readProfile is skipped, but it names the key 'ra_profile_score'"):
        code_keys({STORE: SCORE_KT}, (CodeFile(STORE, skip=("readProfile",)),))


def test_a_helper_called_in_a_file_that_doesnt_define_it_is_a_scanner_problem():
    start = SCORE_KT.index("    private fun readScore(")
    end = SCORE_KT.index("    }\n}\n") + len("    }\n")
    files = {STORE: SCORE_KT[:start] + SCORE_KT[end:]}
    with pytest.raises(ScanError, match=r"AndroidRAUserProfileStore\.kt:12: readScore is called here, but this file defines no readScore this scanner reads"):
        code_keys(files, (CodeFile(STORE),))
