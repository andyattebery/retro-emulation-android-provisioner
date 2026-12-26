"""ARMSX2's scanner on a made-up tree in the shape of its source at 3.0.6."""

import json

import pytest

from reap.appdata import Alternative, Build, Carried, Input, Key, Mover, Native, Place, Written, key_item, data_dir, load_mapping, load_stored, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import armsx2
from reap.scan.apps.armsx2 import CARDS, CONFIG, CORE, GRADLE, LAYOUT, MAPPINGS, MODES, NATIVE, NATIVE_APP, PKG, PREFS, RELEASE_APK, RENDERER, RUNTIME, SETUP, SETUP_MODEL, STATES, STORE, VIDEO
from reap.scan.tree import DictTree
from tests.armsx2_tree import SETTINGS_FILES
from tests.fakenet import FakeWeb

MAPPINGS_KT = '''package com.armsx2.input

object ControllerMappings {
    val actions = listOf(
        Action("dpad_up", "D-Pad Up", KeyEvent.KEYCODE_DPAD_UP, KeyEvent.KEYCODE_DPAD_UP),
        Action("cross", "Cross", KeyEvent.KEYCODE_BUTTON_A, KeyEvent.KEYCODE_BUTTON_A),
        // The DualShock2 Analog button.
        Action("analog", "Analog (toggle)", 200, KeyEvent.KEYCODE_UNKNOWN),
    )

    private const val KEY_PREFIX = "pad.map."
    fun physicalFor(action: Action, player: Int = 0): Int =
        resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)

    enum class SysHotkey(val prefKey: String, val label: String) {
        MENU("pad.menu.keycode", "Menu / Pause"),

        // Bindable screenshot.
        FAST_FORWARD_TOGGLE("pad.fastforwardtoggle.keycode", "Fast Forward (toggle)"),
        SAVE_SLOT_0("pad.saveslot0.keycode", "Save State To Slot 0")  // the last one, with no comma
    }

    private const val MOD_SUFFIX = ".mod"
    private fun buildRuntimeBindings(serial: String?): RuntimeBindings {
        val targets = buildMap {
            actions.forEach { action ->
                put(physical, action.targetKeyCode)
            }
        }
        val hotkeys = SysHotkey.values().map { action ->
        }
    }
    fun hotkeyCode(h: SysHotkey): Int =
        MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)
    fun hotkeyModCode(h: SysHotkey): Int =
        MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)
}
'''
RUNTIME_KT = '''package com.armsx2.runtime

        fun internalBiosDir(context: Context): File =
            File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")
        private fun internalDataRoot(context: Context): String =
            context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath
        private fun resolveDataRoot(context: Context): String {
            val chosen = systemDirPosix() ?: return internalDataRoot(context)
            return chosen
        }
        @Volatile private var lastInitDataRoot: String? = null
        fun currentInitDataRoot(): String? = lastInitDataRoot
        private fun kickoffEmucoreInit() {
            lastInitDataRoot = lastInitDataRoot ?: resolveDataRoot(applicationContext)
        }
        fun start() {
                    applyRendererPrefs()
        }
        private fun applyRendererPrefs() {
            resolved.applyTo()
        }
        prefs = applicationContext.getSharedPreferences("ARMSX2", MODE_PRIVATE)
        systemDir.value = prefs.getString("systemDir", null)
        bios.value = prefs.getString("bios", null)
            val newJson = prefs.getString("romsDirs", null)
            val target = File(internalBiosDir(applicationContext).apply { mkdirs() }, src.name)
'''
SETUP_KT = '''    val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        uri?.let(viewModel::addGameFolder)
    }
    val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        uri?.let { u ->
            runCatching {
                context.contentResolver.takePersistableUriPermission(u, FLAGS)
            }
            com.armsx2.runtime.MainActivityRuntime.resolveTreeUriToPosix(u.toString())
                ?.let(viewModel::selectCustomStorage)
        }
    }
'''
MODEL_KT = '''    fun addGameFolder(uri: Uri) {
        runCatching {
            context.contentResolver.takePersistableUriPermission(uri, FLAGS)
        }
        MainActivityRuntime.setRomsDirs(updated)
    }
                if (!MainActivityRuntime.prefs.edit().putString("systemDir", selected).commit()) {
'''
FILES = {
    LAYOUT.settings: 'rootProject.name = "ARMSX2"\ninclude(":app")\n',
    MAPPINGS: MAPPINGS_KT,
    RUNTIME: RUNTIME_KT,
    **SETTINGS_FILES,
    SETUP: SETUP_KT,
    SETUP_MODEL: MODEL_KT,
    CARDS: '    private fun cardDirectory(): File = File(MainActivityRuntime.assetCopyRoot(getApplication()), "memcards")\n',
    STATES: '            .flatMap { base -> listOf("sstates", "savestates").map { File(base, it) } }\n',
    NATIVE_APP: '\t\t\tbiosFolder = externalFilesDir.getAbsolutePath() + java.io.File.separator + "bios";\n',
    NATIVE: '''    EmuFolders::DataRoot = _szPath;
        Path::Combine(EmuFolders::DataRoot, "PCSX2-Android.ini");
Java_kr_co_iefriends_pcsx2_NativeApp_setSetting(JNIEnv *env, jclass clazz,
                                                 jstring p_section) {
        Host::SetBaseStringSettingValue(section.c_str(), key.c_str(), value.c_str());
}
''',
    CORE: '''	Savestates = LoadPathFromSettings(si, DataRoot, "Savestates", "sstates");
	MemoryCards = LoadPathFromSettings(si, DataRoot, "MemoryCards", "memcards");
''',
    VIDEO: '''static inline constexpr GSVector4i VideoModeOffsets[6] = {
	GSVector4i::cxpr(640, 224, 642, 25),
	GSVector4i::cxpr(640, 256, 676, 36),
};
static inline constexpr GSVector4i VideoModeOffsetsOverscan[6] = {
	GSVector4i::cxpr(711, 240, 498, 17),
};
	videomode = static_cast<int>(videoModeIn) - 1;
	const GSVector4i offsets = !GSConfig.PCRTCOverscan ? VideoModeOffsets[videomode] : VideoModeOffsetsOverscan[videomode];
	const bool is_full_height = interlaced || GSConfig.InterlaceMode == GSInterlaceMode::Off;
	resolution.x = std::min(resolution.x, offsets.x);
	resolution.y = std::min(resolution.y, is_full_height ? offsets.y << 1 : offsets.y);
''',
    MODES: "enum class GSVideoMode : u8\n{\n\tUnknown,\n\tNTSC,\n\tPAL,\n};\n",
    RENDERER: '''	const GSVector2i resolution = PCRTCDisplays.GetResolution();
	fs = GSVector2i(static_cast<int>(static_cast<float>(resolution.x) * GetUpscaleMultiplier()),
		static_cast<int>(static_cast<float>(resolution.y) * GetUpscaleMultiplier()));
	if (EmuConfig.CurrentAspectRatio == AspectRatioType::RAuto4_3_3_2)
	{
		if (is_progressive)
			targetAr = 3.0f / 2.0f;
		else
			targetAr = 4.0f / 3.0f;
''',
    GRADLE: '''val armsx2ApplicationId = providers.gradleProperty("armsx2.applicationId").orElse("com.armsx2")
        applicationId = armsx2ApplicationId.get()
        targetSdk = 37
        versionName = providers.gradleProperty("armsx2.versionName").orNull ?: "2.6.1"
        create("github") {
''',
    RELEASE_APK: '"$GRADLE" -p "$ROOT_DIR" :app:assembleGithubRelease \\\n\t-Parmsx2.versionName="$VN" \\\n',
}


PUSH = "the push of the settings into the INI at a game start no longer has"


def scanned(release="3.0.6", **changed):
    return armsx2.scan(DictTree({**FILES, **changed.get("files", {})}, release))


def edited(path, old, new):
    assert FILES[path].count(old) == 1
    return {"files": {path: FILES[path].replace(old, new)}}


def test_the_hotkeys_and_binds_are_keys_of_the_private_file():
    scan = scanned()
    assert {key.key for key in scan.facts.keys if key.key[0] == "config.global"} >= {("config.global", "renderer"), ("config.global", "fxaa")}  # test_scan_armsx2settings.py has them all
    keys = {key.key[0]: key for key in scan.facts.keys if len(key.key) == 1}
    assert set(keys) == {
        "pad.menu.keycode", "pad.menu.keycode.mod", "pad.fastforwardtoggle.keycode", "pad.fastforwardtoggle.keycode.mod",
        "pad.saveslot0.keycode", "pad.saveslot0.keycode.mod", "pad.map.dpad_up", "pad.map.cross", "pad.map.analog", "systemDir", "bios", "romsDirs",
    }
    assert keys["pad.menu.keycode.mod"] == Key(PREFS, ("pad.menu.keycode.mod",), "button", default="0", label="Menu / Pause")
    assert keys["pad.map.cross"] == Key(PREFS, ("pad.map.cross",), "button", default="96", label="Cross")
    assert (keys["pad.map.cross"].default, keys["pad.map.dpad_up"].default, keys["pad.map.analog"].default) == ("96", "19", "0")
    assert (keys["systemDir"].type, keys["romsDirs"].type) == ("path", "string")
    assert scan.where[key_item(PREFS, ("pad.menu.keycode",))] == f"{MAPPINGS}:16"


def test_the_places_build_version_and_input():
    facts = scanned().facts
    grant = (Mover("picker", kept="grant"),)
    assert facts.places == {
        PREFS: Place("file", format="preferences", keys_from="own", at=(Alternative("private", "shared_prefs/ARMSX2.xml"),)),
        "armsx2-settings.json": Place(
            "file", format="json", keys_from="carried", at=(Alternative("data", "armsx2-settings.json"),),
            carries=(Carried(PREFS, ("global",), ("config.global",)),), written=Written("always"),
        ),
        "bios": Place("folder", purpose="bios", at=(Alternative("app_external", "bios"),)),
        "data": Place("folder", purpose="data", at=(Alternative("app_external"),), moved_by=grant, marker="PCSX2-Android.ini"),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=grant),
        "saves": Place("folder", purpose="saves", at=(Alternative("data", "memcards"),)),
        "states": Place("folder", purpose="states", at=(Alternative("data", "sstates"),)),
    }
    assert (facts.build, facts.version, facts.input, facts.systems) == (Build("com.armsx2", "github", 37), "3.0.6", Input("by_keycode", None), None)


def test_the_settings_copys_name_and_the_path_it_carries_the_settings_under_are_the_sources():
    renamed = scanned(**edited(STORE, 'BACKUP_FILENAME = "armsx2-settings.json"', 'BACKUP_FILENAME = "settings-copy.json"')).facts.places
    assert "armsx2-settings.json" not in renamed and renamed["settings-copy.json"].at == (Alternative("data", "settings-copy.json"),)
    moved = scanned(**edited(STORE, 'root.put("global", ', 'root.put("all", ')).facts.places["armsx2-settings.json"]
    assert moved.carries == (Carried(PREFS, ("all",), ("config.global",)),)


def test_every_item_says_where_it_was_found():
    scan = scanned()
    items = {key_item(key.file, key.key) for key in scan.facts.keys} | {place_item(name) for name in scan.facts.places} | {"build", "version", "input", "native"}
    assert set(scan.where) == items
    assert scan.where[place_item("armsx2-settings.json")] == f"{STORE}:19"


def test_a_games_1x_size_is_the_consoles_ntsc_mode():
    scan = scanned()
    assert scan.facts.native == Native((640, 448), 1.333)
    assert scan.where["native"] == f"{VIDEO}:2, {VIDEO}:1, {RENDERER}:9"
    with pytest.raises(ScanError, match=rf"^{CONFIG}:\d+: the 1x size is the one with config.global/showOverscan at false, and its default is true now: "):
        scanned(**edited(CONFIG, "val showOverscan: Boolean = false", "val showOverscan: Boolean = true"))
    with pytest.raises(ScanError, match=rf"^{RENDERER}: .*, which native width rests on, matches nothing"):
        scanned(**edited(RENDERER, "(resolution.y) * GetUpscaleMultiplier()", "(resolution.y) * GetOutputScale()"))


def test_a_scan_that_isnt_told_its_release_is_a_scanner_problem():
    with pytest.raises(ScanError, match="names no version, and the scan wasn't told its release"):
        scanned(release=None)


@pytest.mark.parametrize(
    "old, new, message",
    [
        ('MENU("pad.menu.keycode", "Menu / Pause"),', 'MENU("pad.menu.keycode", R.string.menu),', r"ControllerMappings\.kt:16: not an entry of the hotkey list this scanner reads: MENU"),
        ('Action("cross", "Cross", ', 'Action("cross", label = "Cross", ', r"ControllerMappings\.kt:6: not an entry of the bind list this scanner reads: Action"),
        ('200, KeyEvent.KEYCODE_UNKNOWN),', '200, KeyEvent.KEYCODE_ASSIST),', r"ControllerMappings\.kt:8: analog's default is KEYCODE_ASSIST, whose number this scanner doesn't know"),
        ('MOD_SUFFIX = ".mod"', 'MOD_SUFFIX = ".held"', r"ControllerMappings\.kt: the hotkey list no longer has"),
        ('"Fast Forward (toggle)"', '"Fast Forward \\u0028toggle)"', r"ControllerMappings\.kt:19: not an entry of the hotkey list this scanner reads"),
        ('"pad.saveslot0.keycode"', '"pad.menu.keycode"', r"ControllerMappings\.kt:20: pad\.menu\.keycode is listed twice, first at .*ControllerMappings\.kt:16"),
        ('"cross", "Cross"', '"dpad_up", "Cross"', r"ControllerMappings\.kt:6: pad\.map\.dpad_up is listed twice, first at .*ControllerMappings\.kt:5"),
        ('"Analog (toggle)"', '"Analog $x"', r"ControllerMappings\.kt:8: not an entry of the bind list this scanner reads"),
        ("KEYCODE_UNKNOWN),\n    )\n", "KEYCODE_UNKNOWN),\n    )\n        .plus(moreActions)\n", r"ControllerMappings\.kt:9: the bind list goes on after its last entry"),
        ('KEY_PREFIX = "pad.map."', 'KEY_PREFIX = "pad.bind."', r"ControllerMappings\.kt: the bind list no longer has"),
    ],
)
def test_a_changed_hotkey_or_bind_list_is_a_scanner_problem(old, new, message):
    with pytest.raises(ScanError, match=message):
        scanned(**edited(MAPPINGS, old, new))


def test_an_empty_list_and_one_that_never_ends_are_scanner_problems():
    start, rest = MAPPINGS_KT.split("    enum class SysHotkey", 1)
    header, body = rest.split("\n", 1)
    _entries, after = body.split("\n    }\n", 1)
    with pytest.raises(ScanError, match="the hotkey list is empty"):
        scanned(files={MAPPINGS: f"{start}    enum class SysHotkey{header}\n    }}\n{after}"})
    with pytest.raises(ScanError, match="the hotkey list never ends"):
        scanned(files={MAPPINGS: f"{start}{after}\n    enum class SysHotkey{header}\n        // nothing after this\n"})


@pytest.mark.parametrize(
    "path, old, new, message",
    [
        (RUNTIME, "            resolved.applyTo()\n        }\n", "        }\n        fun onExport() {\n            resolved.applyTo()\n        }\n", PUSH),
        (SETUP, "val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree", "val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument", "the ROM folders' picker no longer has"),
        (SETUP, "val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree", "val customFolderPicker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument", "the data folder's picker no longer has"),
        (CONFIG, "withOwnCard().pushFields()", "withOwnCard().exportFields()", PUSH),
        (CONFIG, "private fun pushFields() {", "private fun pushAll() {", PUSH),
        (SETUP, "val folderPicker =", "val romPicker =", "the ROM folders' picker no longer has"),
        (SETUP_MODEL, 'putString("systemDir", selected)', 'putString("dataDir", selected)', "the data folder's pick no longer has"),
        (SETUP_MODEL, "        MainActivityRuntime.setRomsDirs(updated)\n    }\n", "        MainActivityRuntime.setRomsDirs(updated)\n", "a ROM folder's pick never ends"),
        (STORE, '= "armsx2-settings.json"', "= PREFIX + SUFFIX", "the settings copy's name isn't a constant this scanner reads: BACKUP_FILENAME"),
        (STORE, "MainActivityRuntime.currentInitDataRoot()", "MainActivityRuntime.cacheRoot()", "the settings copy's folder no longer has"),
        (STORE, "return File(root, BACKUP_FILENAME)", 'return File(File(root, "backup"), BACKUP_FILENAME)', "the settings copy's folder no longer has"),
        (STORE, 'KEY_GLOBAL = "config.global"', 'KEY_GLOBAL = "config.v2"', "the settings copy carries config.v2, not config.global, which the scanner reads the settings from"),
        (STORE, "if (key == KEY_GLOBAL) root", "if (key == KEY_SHARED) root", "the keys the settings copy carries are put in it in a way this scanner doesn't read"),
        (STORE, 'root.put("global", forEdit(raw as String, SettingsScope.Global))', 'root.put("global", raw.hashCode())', "the keys the settings copy carries are put in it in a way this scanner doesn't read"),
        # a whole body each: a line gone, changed or new
        (STORE, "toGlobalJson().toString()) }\n        written()\n", "toGlobalJson().toString()) }\n", r"ConfigStore\.kt:11: saveGlobal, which writes the settings copy, isn't as this scanner knows it: '}', not 'written\(\)'"),
        (STORE, "toGlobalJson().toString()) }\n        written()\n", "toGlobalJson().toString()) }\n        if (prefs.mirrorOn) written()\n", "saveGlobal, which writes the settings copy, "),
        (STORE, "writes.intValue++\n        writeBackupMirror()\n", "writes.intValue++\n", "written, which writes the settings copy, "),
        (STORE, "mirrorSnapshot(MainActivityRuntime.prefs.all)", "mirrorSnapshot(gamePrefs.all)", "writeBackupMirror, which writes the settings copy, "),
        (STORE, "replaceMirror(file) {", "replaceMirror(old) {", "writeBackupMirror, which writes the settings copy, "),
        (STORE, "val file = backupFile() ?: return", "val file = oldFile() ?: return", "writeBackupMirror, which writes the settings copy, "),
        (STORE, "val file = backupFile() ?: return\n", 'val file = backupFile() ?: return\n        if (!MainActivityRuntime.prefs.getBoolean("mirror", false)) return\n', "writeBackupMirror, which writes the settings copy, "),
        (STORE, "forEdit(raw as String, SettingsScope.Global))", "forEdit(raw as String, SettingsScope.Global)?.let(::onlyChanged))", "mirrorSnapshot, which writes the settings copy, "),
        (STORE, 'root.put("games", games)\n', 'root.put("games", games)\n        root.remove("global")\n', "mirrorSnapshot, which writes the settings copy, "),
        (STORE, "        for ((key, raw) in values) {\n", '        for ((key, raw) in values) {\n            if (key == KEY_GLOBAL) root.put("all", forEdit(raw as String, SettingsScope.Global))\n', "mirrorSnapshot, which writes the settings copy, "),
        (RUNTIME, "currentInitDataRoot(): String? = lastInitDataRoot", "currentInitDataRoot(): String? = privateRoot", "the settings copy's folder no longer has the line "),
        (RUNTIME, "currentInitDataRoot(): String? = lastInitDataRoot", "currentInitDataRoot(): String? = lastInitDataRoot?.let(::cached)", "the settings copy's folder no longer has the line "),
        (RUNTIME, "lastInitDataRoot ?: resolveDataRoot(", "lastInitDataRoot ?: cacheRoot(", "the settings copy's folder no longer has the line "),
        (CARDS, '"memcards"', '"cards"', "the memory card folder no longer has"),
        (CORE, '"sstates"', '"states"', "the save state folder no longer has"),
        (GRADLE, "targetSdk = 37", "targetSdk = libs.versions.target.get()", "no targetSdk this scanner reads"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            targetSdk = 36\n', "targetSdk is set somewhere this scanner doesn't read"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            applicationIdSuffix = ".gh"\n', "applicationIdSuffix is set somewhere this scanner doesn't read"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            applicationId = "com.armsx2.github"\n', "applicationId is set somewhere this scanner doesn't read"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            versionNameSuffix = "-github"\n', "versionNameSuffix is set somewhere this scanner doesn't read"),
        (RELEASE_APK, ":app:assembleGithubRelease", ':app:assembleGithubRelease -Parmsx2.applicationId="$ID"', "armsx2.applicationId is set somewhere this scanner doesn't read"),
        (GRADLE, "applicationId = armsx2ApplicationId.get()", 'applicationId = "org.armsx2"', "the application id no longer has"),
        (GRADLE, 'versionName = providers.gradleProperty("armsx2.versionName").orNull ?: "2.6.1"', 'versionName = "3.1"', "the version name the release script passes in no longer has"),
        (GRADLE, 'create("github") {\n', 'create("github") {\n            versionName = "3.1"\n', "versionName is set somewhere this scanner doesn't read"),
        (RELEASE_APK, ":app:assembleGithubRelease", ":app:assemblePlayRelease", "the release build no longer has"),
    ],
)
def test_a_fact_that_moved_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        scanned(**edited(path, old, new))


def test_the_named_files_are_fetched_in_one_go_before_any_is_read():
    calls = []

    class Recording(DictTree):
        def fetch(self, paths):
            calls.append((sorted(paths), len(self.reads)))

    armsx2.scan(Recording(FILES, "3.0.5"))
    assert calls[0] == (sorted(armsx2.FILES), 0) and len(calls) == 3  # then those of the 1x size, and the sweep's own


def test_newest_is_the_packs_github_pick(tmp_path):
    def release(tag, date, prerelease=False):
        assets = [{"name": f"ARMSX2-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]
        return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": assets}

    class Tags:
        root = tmp_path

        def tags(self, url):
            return {name: f"{name}-commit" for name in ("3.0.4", "3.0.5", "3.0.6", "nightly-20261220")}  # 3.0.6: tagged, not released

    entry = {"id": "com.armsx2", "name": "ARMSX2", "url": "https://github.com/ARMSX2/ARMSX2", "overrideSource": "GitHub",
             "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"})}
    pack = "https://example.invalid/obtainium-emulation-pack-v9.0.0.json"
    web = FakeWeb({
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": pack}]}),
        pack: json.dumps({"apps": [entry]}),
        "https://api.github.com/repos/ARMSX2/ARMSX2/releases?per_page=100": json.dumps(
            [release("3.0.5", "2026-12-22T16:53:39Z"), release("nightly-20261220", "2026-12-23T00:00:00Z", prerelease=True), release("3.0.4", "2026-12-18T03:38:11Z")]
        ),
    })
    picked = armsx2.newest(Tags(), Http(transport=web), tmp_path / "packs")
    assert (picked.name, picked.ref, picked.commit) == ("3.0.5", "refs/tags/3.0.5", "3.0.5-commit")
    assert list((tmp_path / "packs").rglob("*.json")) and not (tmp_path.parent / "cache").exists()  # the pack is kept where it was told


# Every piece of the source a fact rests on, one per line, but for the 1x size and config.global's settings
# (test_scan_armsx2settings.py). Each is commented out in turn, which must stop the scan.
PINNED = [
    (MAPPINGS, 'private const val MOD_SUFFIX = ".mod"'),
    (MAPPINGS, "MainActivityRuntime.prefs.getInt(h.prefKey, KeyEvent.KEYCODE_UNKNOWN)"),
    (MAPPINGS, "MainActivityRuntime.prefs.getInt(h.prefKey + MOD_SUFFIX, KeyEvent.KEYCODE_UNKNOWN)"),
    (MAPPINGS, "val hotkeys = SysHotkey.values().map { action ->"),
    (MAPPINGS, 'private const val KEY_PREFIX = "pad.map."'),
    (MAPPINGS, "resolveInt(playerPrefix(player) + KEY_PREFIX + action.id, action.defaultPhysicalKeyCode)"),
    (MAPPINGS, "actions.forEach { action ->"),
    (MAPPINGS, "put(physical, action.targetKeyCode)"),
    (RUNTIME, 'File(context.getExternalFilesDir(null) ?: context.dataDir, "bios")'),
    (RUNTIME, "context.getExternalFilesDir(null)?.absolutePath ?: context.dataDir.absolutePath"),
    (RUNTIME, "val chosen = systemDirPosix() ?: return internalDataRoot(context)"),
    (RUNTIME, "fun currentInitDataRoot(): String? = lastInitDataRoot"),
    (RUNTIME, "lastInitDataRoot = lastInitDataRoot ?: resolveDataRoot(applicationContext)"),
    (RUNTIME, "                    applyRendererPrefs()\n"),
    (RUNTIME, "resolved.applyTo()"),
    (RUNTIME, 'prefs = applicationContext.getSharedPreferences("ARMSX2", MODE_PRIVATE)'),
    (RUNTIME, 'systemDir.value = prefs.getString("systemDir", null)'),
    (RUNTIME, 'bios.value = prefs.getString("bios", null)'),
    (RUNTIME, 'val newJson = prefs.getString("romsDirs", null)'),
    (RUNTIME, "val target = File(internalBiosDir(applicationContext).apply { mkdirs() }, src.name)"),
    (CONFIG, 'put("EmuCore/Speedhacks", "EECycleRate"'),
    (CONFIG, "else NativeApp.setSetting(section, key, type, value)"),
    (SETUP, "uri?.let(viewModel::addGameFolder)"),
    (SETUP, "context.contentResolver.takePersistableUriPermission(u, FLAGS)"),
    (SETUP, "?.let(viewModel::selectCustomStorage)"),
    (SETUP_MODEL, "context.contentResolver.takePersistableUriPermission(uri, FLAGS)"),
    (SETUP_MODEL, "MainActivityRuntime.setRomsDirs(updated)"),
    (SETUP_MODEL, "if (!MainActivityRuntime.prefs.edit()"),
    (STORE, 'private const val KEY_GLOBAL = "config.global"'),
    (STORE, "internal const val BACKUP_FILENAME ="),
    (STORE, "private fun backupFile(): File? {"),
    (STORE, "val root = MainActivityRuntime.currentInitDataRoot()"),
    (STORE, "return File(root, BACKUP_FILENAME)"),
    (STORE, "internal fun mirrorSnapshot("),
    (STORE, 'if (key == KEY_GLOBAL) root.put("global", '),
    (STORE, "fun saveGlobal(s: Settings) {"),
    (STORE, "        written()\n    }\n\n    fun clearOverrides("),
    (STORE, "private fun written() {"),
    (STORE, "        writeBackupMirror()\n"),
    (STORE, "private fun writeBackupMirror() {"),
    (STORE, "val file = backupFile() ?: return"),
    (STORE, "val root = mirrorSnapshot(MainActivityRuntime.prefs.all)"),
    (STORE, "replaceMirror(file) {"),
    (STORE, "if (!canEdit(KEY_GLOBAL, SettingsScope.Global)) return"),
    (STORE, "if (!MainActivityRuntime.prefs.getBoolean(KEY_FOLDER_RECONCILE, false)) return"),
    (CARDS, "private fun cardDirectory()"),
    (STATES, ".flatMap { base ->"),
    (NATIVE_APP, "biosFolder = externalFilesDir"),
    (NATIVE, "EmuFolders::DataRoot = _szPath;"),
    (NATIVE, 'Path::Combine(EmuFolders::DataRoot, "PCSX2-Android.ini");'),
    (NATIVE, "Host::SetBaseStringSettingValue("),
    (CORE, "Savestates = "),
    (CORE, "MemoryCards = "),
    (GRADLE, "val armsx2ApplicationId"),
    (GRADLE, "applicationId = armsx2ApplicationId.get()"),
    (GRADLE, "targetSdk = 37"),
    (GRADLE, "versionName = "),
    (GRADLE, 'create("github") {'),
    (RELEASE_APK, '"$GRADLE" -p "$ROOT_DIR" :app:assembleGithubRelease'),
    (RELEASE_APK, '-Parmsx2.versionName="$VN"'),
]


@pytest.mark.parametrize("path, piece", PINNED)
def test_a_piece_commented_out_stops_the_scan(path, piece):
    comment = "# " if path.endswith(".sh") else "// "
    start = piece[: len(piece) - len(piece.lstrip())]
    with pytest.raises(ScanError):
        scanned(**edited(path, piece, start + comment + piece.lstrip()))


@pytest.mark.parametrize(
    "path, old, new",
    [
        (MAPPINGS, "SysHotkey.values().map { action ->", "SysHotkey.entries.map { hotkey ->"),
        (MAPPINGS, "        // Bindable screenshot.\n", "        /**\n         * Bindable screenshot.\n         */\n"),
        (RUNTIME, "val target = File(internalBiosDir(applicationContext).apply { mkdirs() }, src.name)", "val moved = File(internalBiosDir(applicationContext).apply { mkdirs() }, old.name)"),
        (RUNTIME, "            resolved.applyTo()\n", "            settings.applyTo()\n"),
        (CONFIG, "cpu.eeCycleRate.toString()", "cpu.eeCycleRate.coerceIn(-3, 3).toString()"),
        (SETUP, "val folderPicker = rememberLauncherForActivityResult(ActivityResultContracts", "val folderPicker = rememberLauncherForActivityResult(\n        ActivityResultContracts"),
        (SETUP_MODEL, 'putString("systemDir", selected)', 'putString("systemDir", path)'),  # as it was until 3.0.3
        (SETUP_MODEL, "MainActivityRuntime.setRomsDirs(updated)", "MainActivityRuntime.setRomsDirs(folders)"),
        (STORE, "        writes.intValue++\n", "        // Every screen that reads the store runs again.\n        writes.intValue++\n\n"),
        (GRADLE, '?: "2.6.1"', '?: "3.0.5"'),
    ],
)
def test_a_release_that_only_tidies_its_code_still_scans(path, old, new):
    assert scanned(**edited(path, old, new)).facts == scanned().facts


def test_a_settings_copy_code_in_a_block_comment_has_gone():
    call = "        written()\n    }\n\n    fun clearOverrides("
    with pytest.raises(ScanError, match="saveGlobal, which writes the settings copy, "):
        scanned(**edited(STORE, call, call.replace("written()", "/*\n        written()\n        */")))


def test_a_new_file_that_uses_the_apps_accessor_is_a_scanner_problem():
    new = PKG + "ui/NewThing.kt"
    with pytest.raises(ScanError, match=r"ui/NewThing\.kt:3 touches mainactivityruntime\.prefs, and the scanner neither parses it nor lists it as unread"):
        scanned(files={new: 'package com.armsx2.ui\n\nval on = MainActivityRuntime.prefs.getBoolean("new.thing", true)\n'})
    for line in ("import com.armsx2.runtime.MainActivityRuntime.Companion.prefs", "SharedPreferences own;", "MainActivityRuntime.Companion.getPrefs();", "RecentGamesAccess.prefs(this)"):
        with pytest.raises(ScanError, match=r"ui/NewThing\.kt:1 touches "):
            scanned(files={new: line + "\n"})
    scanned(files={new: "package com.armsx2.ui\n\nval on = true\n"})
    with pytest.raises(ScanError, match=r"app/src/github/java/com/armsx2/Own\.kt:1 touches mainactivityruntime\.prefs"):
        scanned(files={PKG.replace("/main/", "/github/") + "Own.kt": "MainActivityRuntime.prefs\n"})
    for name in ("play", "test", "testGithub", "androidTest"):  # not in the release
        scanned(files={PKG.replace("/main/", f"/{name}/") + "Own.kt": "MainActivityRuntime.prefs\n"})


def test_the_stored_scan_holds_what_the_mapping_names():
    stored, mapping = load_stored(data_dir() / "apps", "armsx2"), load_mapping(data_dir() / "apps", "armsx2")
    names = [key.key[0] for key in stored.facts.keys if len(key.key) == 1]  # the rest are config.global's
    hotkeys = [name for name in names if name.endswith(".keycode")]
    assert hotkeys and {f"{name}.mod" for name in hotkeys} == {name for name in names if name.endswith(".mod")}
    assert {name for name in names if not name.startswith("pad.")} == {"systemDir", "bios", "romsDirs"}
    labels = {key.label for key in stored.facts.keys}
    named = [route.where.partition(": ")[2] for name, route in mapping.settings.items() if name.startswith("hotkeys.")]
    assert len(named) == 6 and set(named) <= labels
    assert {"Cross", "Circle", "Square", "Triangle"} <= labels
    assert mapping.uses() == mapping.shows()  # every route is by hand
