"""hakuX's scanner (reap.scan.apps.hakux) on a made-up tree in the shape of hakuX's source at v1.3.0. Its Gradle
project is in a subfolder and its Spec names no key helpers, so this also covers the generic readers for both."""

import json
import re

import pytest

from reap.appdata import Alternative, Build, Input, Key, Mover, Native, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, hakux
from reap.scan.apps.native import at_defaults
from reap.scan.tree import DictTree
from tests.fakenet import FakeWeb

PREFS = "x1box_prefs.xml"
BINDS = "controllers.json"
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

  /** The picture's shape: auto, 4:3 or stretch. */
  var aspectRatio: String
    get() = sp.getString(NativeCoreActivity.PREF_ASPECT, NativeCoreActivity.ASPECT_AUTO) ?: NativeCoreActivity.ASPECT_AUTO
    set(value) = sp.edit { putString(NativeCoreActivity.PREF_ASPECT, value) }

  var upscaleFilter: String
    get() = sp.getString(NativeCoreActivity.PREF_UPSCALE, NativeCoreActivity.UPSCALE_BILINEAR)
      ?: NativeCoreActivity.UPSCALE_BILINEAR
    set(value) = sp.edit { putString(NativeCoreActivity.PREF_UPSCALE, value) }

  var showHitches: Boolean
    get() = sp.getBoolean(KEY_HITCHES, true)
    set(value) = sp.edit { putBoolean(KEY_HITCHES, value) }

  var language: String
    get() = sp.getString(KEY_LANGUAGE, LANG_AUTO) ?: LANG_AUTO
    set(value) = sp.edit { putString(KEY_LANGUAGE, value) }

  var theme: String
    get() = sp.getString(KEY_THEME, THEME_SYSTEM) ?: THEME_SYSTEM
    set(value) = sp.edit { putString(KEY_THEME, value) }

  var clockOffset: Long?
    get() = if (sp.contains(KEY_CLOCK_OFFSET)) sp.getLong(KEY_CLOCK_OFFSET, 0L) else null
    set(value) = sp.edit { if (value == null) remove(KEY_CLOCK_OFFSET) else putLong(KEY_CLOCK_OFFSET, value) }

  /** normal (4:3) or widescreen. */
  var screenFormat: String
    get() = sp.getString(KEY_SCREEN_FORMAT, FORMAT_NORMAL) ?: FORMAT_NORMAL
    set(value) = sp.edit { putString(KEY_SCREEN_FORMAT, value) }

  var video720p: Boolean
    get() = sp.getBoolean(KEY_720P, false)
    set(value) = sp.edit { putBoolean(KEY_720P, value) }

  var video1080i: Boolean
    get() = sp.getBoolean(KEY_1080I, false)
    set(value) = sp.edit { putBoolean(KEY_1080I, value) }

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
    private const val KEY_HITCHES = "show_hitches"
    private const val KEY_LANGUAGE = "console_language"
    const val LANG_AUTO = "auto"
    private const val KEY_SCREEN_FORMAT = "video_screen_format"
    const val FORMAT_NORMAL = "normal"
    private const val KEY_720P = "video_720p"
    private const val KEY_1080I = "video_1080i"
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
    const val PREF_ASPECT = "aspect_ratio"
    const val ASPECT_AUTO = "auto"
    const val PREF_UPSCALE = "upscale_filter"
    const val UPSCALE_BILINEAR = "bilinear"
    const val UPSCALE_SGSR = "sgsr"
  }
}
"""
SCREEN_KT = """\
package com.rfandango.haku_x.ui.settings

import com.rfandango.haku_x.BuildConfig

@Composable
fun SettingsScreen(onBack: () -> Unit) {
  val prefs = remember { AppPrefs(context) }
  var uncapped by remember { mutableStateOf(prefs.uncapped) }
  var showHitches by remember { mutableStateOf(prefs.showHitches) }
  val pickFolder = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri: Uri? ->
    prefs.gamesFolders = folders + uri
  }
  SubScreen(title = stringResource(R.string.settings_title), onBack = onBack) { padding ->
    Column(Modifier.padding(padding)) {
      Section(stringResource(R.string.settings_section_display))
      SwitchItem(
        title = stringResource(R.string.settings_uncap),
        summary = stringResource(R.string.settings_uncap_desc) + " " + stringResource(R.string.settings_next_start),
        checked = uncapped,
        onChange = { uncapped = it; prefs.uncapped = it },
      )
      ListItem(
        headlineContent = { Text(stringResource(R.string.settings_aspect)) },
        modifier = Modifier.clickable { aspectDialog = true },
      )
      if (BuildConfig.DEBUG) {
        SwitchItem(
          title = stringResource(R.string.settings_show_hitches),
          summary = null,
          checked = showHitches,
          onChange = { showHitches = it; prefs.showHitches = it },
        )
      }
      NetworkSettings(prefs, onInsignia)

      Section(stringResource(R.string.settings_section_graphics))
      // the title's own resolution, times this
      ListItem(
        headlineContent = { Text(stringResource(R.string.settings_scale)) },
        modifier = Modifier.clickable { scaleDialog = true },
      )
      ListItem(
        headlineContent = { Text(stringResource(R.string.settings_upscale)) },
        modifier = Modifier.clickable { upscaleDialog = true },
      )
      ListItem(
        headlineContent = { Text(stringResource(R.string.settings_language)) },
        modifier = Modifier.clickable { languageDialog = true },
      )
    }
  }
  if (languageDialog) {
    ChoiceDialog(
      title = stringResource(R.string.settings_language),
      options = LANGUAGES.map { it to languageLabel(it) },
      onPick = { language = it; prefs.language = it; languageDialog = false },
    )
  }
  if (clockDialog) {
    ChoiceDialog(
      title = stringResource(R.string.settings_clock),
      options = listOf(false to stringResource(R.string.settings_clock_phone)),
      onPick = { set ->
        prefs.clockOffset = null
      },
    )
  }
  if (aspectDialog) {
    ChoiceDialog(
      title = stringResource(R.string.settings_aspect),
      options = ASPECTS.map { it to stringResource(aspectLabel(it)) },
      onPick = { aspect = it; prefs.aspectRatio = it; aspectDialog = false },
    )
  }
  if (upscaleDialog) {
    ChoiceDialog(
      title = stringResource(R.string.settings_upscale),
      options = UPSCALERS.map { it to stringResource(upscaleLabel(it)) },
      onPick = { upscale = it; prefs.upscaleFilter = it; upscaleDialog = false },
    )
  }
  if (scaleDialog) {
    ChoiceDialog(
      title = stringResource(R.string.settings_scale),
      options = SCALES.map { it to scaleLabel(it) },
      onPick = { scale = it; prefs.renderScale = it; scaleDialog = false },
    )
  }
}

/** The render scales: native, then 2x and 3x. */
internal val SCALES = (1..3).toList()

@Composable
internal fun scaleLabel(value: Int) = if (value == 1) stringResource(R.string.settings_scale_native) else "${value}x"

internal val ASPECTS = listOf("auto", "4:3", "stretch")

internal val UPSCALERS = listOf(NativeCoreActivity.UPSCALE_BILINEAR, NativeCoreActivity.UPSCALE_SGSR)

internal fun aspectLabel(value: String) = when (value) {
  "4:3" -> R.string.settings_aspect_4_3
  "stretch" -> R.string.settings_aspect_stretch
  else -> R.string.settings_aspect_auto
}

internal fun upscaleLabel(value: String) = when (value) {
  NativeCoreActivity.UPSCALE_SGSR -> R.string.settings_upscale_sgsr
  else -> R.string.settings_upscale_bilinear
}
"""
TEXTS_XML = """\
<resources>
  <string name="settings_title">Settings</string>
  <string name="settings_section_display">Display</string>
  <string name="settings_section_graphics">Graphics</string>
  <string name="settings_uncap">Uncapped frame rate</string>
  <string name="settings_aspect">Aspect ratio</string>
  <string name="settings_aspect_auto">Auto (the game\\'s own)</string>
  <string name="settings_aspect_4_3">4:3</string>
  <string name="settings_aspect_stretch">Stretch to the screen</string>
  <string name="settings_scale">Resolution scale</string>
  <string name="settings_scale_native">1x (native)</string>
  <string name="settings_upscale">Upscaling filter</string>
  <string name="settings_upscale_bilinear">Bilinear</string>
  <string name="settings_upscale_sgsr">Snapdragon GSR</string>
  <string name="settings_language">Language</string>
  <string name="xinput_a">A</string>
  <string name="xinput_b">B</string>
  <string name="xinput_x">X</string>
  <string name="xinput_y">Y</string>
  <string name="xinput_black">Black</string>
  <string name="xinput_white">White</string>
  <string name="xinput_start">Start</string>
  <string name="xinput_back">Back</string>
  <string name="xinput_lthumb">Left stick click</string>
  <string name="xinput_rthumb">Right stick click</string>
  <string name="xinput_dpad_up">D-pad up</string>
  <string name="xinput_dpad_down">D-pad down</string>
  <string name="xinput_dpad_left">D-pad left</string>
  <string name="xinput_dpad_right">D-pad right</string>
  <string name="xinput_lt">Left trigger</string>
  <string name="xinput_rt">Right trigger</string>
  <string name="xinput_ls_x">Left stick, horizontal</string>
  <string name="xinput_ls_y">Left stick, vertical</string>
  <string name="xinput_rs_x">Right stick, horizontal</string>
  <string name="xinput_rs_y">Right stick, vertical</string>
</resources>
"""
DISPLAY_C = """\
static uint32_t sd_height(uint32_t cur, unsigned hz)
{
    if (cur == 480 || cur == 576) {
        return cur;
    }
    return hz == 50 ? 576 : 480;
}
static bool mode_size(uint32_t cur, uint32_t *w, uint32_t *h, uint32_t *seq)
{
    static const uint32_t k_w[] = { 640, 720, 1280, 1920 };
    for (unsigned i = 0; bytes && i < ARRAY_SIZE(k_w); i++) {
        if (k_w[i] * bytes == pitch) {
            *w = k_w[i];
            *h = k_w[i] == 1920 ? 1080 : k_w[i] == 1280 ? 720 : sd_height(cur, hz);
        }
    }
}
"""
DEVICE_C = "static void cmd_device(const HleCmdDevice *c, bool reset)\n{\n    hle_disp_init(c->disp_w * scale, c->disp_h * scale);\n}\n"
PRESENT_C = """\
static void place(uint32_t fw, uint32_t fh, uint32_t ww, uint32_t wh, float *sx, float *sy)
{
    float fa = (float)fw / (float)fh;
    switch (g_aspect) {
    default:
        if (g_widescreen && fa < 1.6f) {
            fa = 16.0f / 9.0f;
        }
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
CONTROLLERS_KT = """\
package com.rfandango.haku_x.data

/** The Duke's inputs, as a mapping binds them. */
enum class XInput(val stick: Boolean = false) {
  A, B, X, Y, BLACK, WHITE, START, BACK, LTHUMB, RTHUMB,
  DPAD_UP, DPAD_DOWN, DPAD_LEFT, DPAD_RIGHT, LT, RT,
  LS_X(true), LS_Y(true), RS_X(true), RS_Y(true),
}

data class PadProfile(
  val bind: Map<XInput, List<Binding>>,
  val deadzoneL: Float = 0f,
) {
  fun toJson(): JSONObject = JSONObject().apply {
    put("bind", JSONObject().apply {
      for ((input, list) in bind) put(input.name, JSONArray(list.map { it.encode() }))
    })
  }
}

class PadOut {
  companion object {
    val DIGITAL = mapOf(XInput.DPAD_UP to 0x01, XInput.START to 0x10)
  }
}

object Controllers {
  private const val FILE = "controllers.json"

  fun defaults(d: InputDevice?): PadProfile {
    fun has(axis: Int) = d?.getMotionRange(axis) != null
    fun trigger(main: Int, key: Int): List<Binding> = buildList {
      if (has(main)) add(Binding.Axis(main, 1))
      add(Binding.Key(key))
    }
    fun key(vararg codes: Int) = codes.map { Binding.Key(it) }
    fun dpad(axis: Int, dir: Int, code: Int) =
      if (hat) listOf(Binding.Axis(axis, dir), Binding.Key(code)) else key(code)
    return PadProfile(
      mapOf(
        XInput.A to key(KeyEvent.KEYCODE_BUTTON_A),
        XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),
        XInput.X to key(KeyEvent.KEYCODE_BUTTON_X),
        XInput.Y to key(KeyEvent.KEYCODE_BUTTON_Y),
        XInput.BLACK to key(KeyEvent.KEYCODE_BUTTON_R1),
        XInput.WHITE to key(KeyEvent.KEYCODE_BUTTON_L1),
        XInput.START to key(KeyEvent.KEYCODE_BUTTON_START),
        XInput.BACK to if (select) key(KeyEvent.KEYCODE_BUTTON_SELECT)
                       else key(KeyEvent.KEYCODE_BUTTON_SELECT, KeyEvent.KEYCODE_BACK),
        XInput.LTHUMB to key(KeyEvent.KEYCODE_BUTTON_THUMBL),
        XInput.RTHUMB to key(KeyEvent.KEYCODE_BUTTON_THUMBR),
        XInput.DPAD_UP to dpad(MotionEvent.AXIS_HAT_Y, -1, KeyEvent.KEYCODE_DPAD_UP),
        XInput.DPAD_DOWN to dpad(MotionEvent.AXIS_HAT_Y, 1, KeyEvent.KEYCODE_DPAD_DOWN),
        XInput.DPAD_LEFT to dpad(MotionEvent.AXIS_HAT_X, -1, KeyEvent.KEYCODE_DPAD_LEFT),
        XInput.DPAD_RIGHT to dpad(MotionEvent.AXIS_HAT_X, 1, KeyEvent.KEYCODE_DPAD_RIGHT),
        XInput.LT to trigger(MotionEvent.AXIS_LTRIGGER, KeyEvent.KEYCODE_BUTTON_L2),
        XInput.RT to trigger(MotionEvent.AXIS_RTRIGGER, KeyEvent.KEYCODE_BUTTON_R2),
        /* Android's Y axes point down, the Duke's up */
        XInput.LS_X to listOf(Binding.Axis(MotionEvent.AXIS_X, 1)),
        XInput.LS_Y to listOf(Binding.Axis(MotionEvent.AXIS_Y, -1)),
        XInput.RS_X to listOf(Binding.Axis(rsx, 1)),
        XInput.RS_Y to listOf(Binding.Axis(rsy, -1)),
      ),
    )
  }

  /** The whole configuration, as stored. */
  data class Config(
    val slots: List<PlayerSlot> = List(PLAYERS) { PlayerSlot() },
    val profiles: Map<String, PadProfile> = emptyMap(),
    val names: Map<String, String> = emptyMap(),
  ) {
    fun profileFor(d: InputDevice): PadProfile =
      profiles[unitKey(d)] ?: profiles[modelKey(d)] ?: defaults(d)
  }

  fun load(context: Context): Config {
    val f = File(context.filesDir, FILE)
    if (!f.exists()) return Config()
    return try {
      parse(f)
    } catch (_: Exception) {
      Config()
    }
  }

  fun save(context: Context, c: Config) {
    val f = File(context.filesDir, FILE)
    val tmp = File(context.filesDir, "$FILE.tmp")
    tmp.writeText(c.toJson().toString())
    tmp.renameTo(f)
  }
}
"""
MAPPING_KT = """\
package com.rfandango.haku_x.ui.controllers

/** The Duke's inputs, as the screen names them. */
private val INPUT_NAMES = mapOf(
  XInput.A to R.string.xinput_a, XInput.B to R.string.xinput_b, XInput.X to R.string.xinput_x,
  XInput.Y to R.string.xinput_y, XInput.BLACK to R.string.xinput_black, XInput.WHITE to R.string.xinput_white,
  XInput.START to R.string.xinput_start, XInput.BACK to R.string.xinput_back,
  XInput.LTHUMB to R.string.xinput_lthumb, XInput.RTHUMB to R.string.xinput_rthumb,
  XInput.DPAD_UP to R.string.xinput_dpad_up, XInput.DPAD_DOWN to R.string.xinput_dpad_down,
  XInput.DPAD_LEFT to R.string.xinput_dpad_left, XInput.DPAD_RIGHT to R.string.xinput_dpad_right,
  XInput.LT to R.string.xinput_lt, XInput.RT to R.string.xinput_rt,
  XInput.LS_X to R.string.xinput_ls_x, XInput.LS_Y to R.string.xinput_ls_y,
  XInput.RS_X to R.string.xinput_rs_x, XInput.RS_Y to R.string.xinput_rs_y,
)

@Composable
fun ControllerMappingScreen(deviceId: Int, onBack: () -> Unit) {
  for (input in XInput.entries) {
    ListItem(
      headlineContent = { Text(stringResource(INPUT_NAMES.getValue(input))) },
    )
  }
}
"""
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
    hakux.SCREEN: SCREEN_KT,
    hakux.TEXTS: TEXTS_XML,
    hakux.DISPLAY: DISPLAY_C,
    hakux.DEVICE: DEVICE_C,
    hakux.PRESENT: PRESENT_C,
    hakux.SETUP: SETUP_KT,
    hakux.STORAGE: STORAGE_KT,
    hakux.HDD_STORE: HDD_STORE_KT,
    hakux.XBOX_HDD: XBOX_HDD_KT,
    hakux.STATES: STATES_KT,
    hakux.CONTROLLERS: CONTROLLERS_KT,
    hakux.MAPPING_SCREEN: MAPPING_KT,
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
        BINDS: Place("file", format="hakux_binds", keys_from="own", at=(Alternative("private", f"files/{BINDS}"),)),
        "roms": Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),)),
        "saves": Place("folder", purpose="saves", at=(Alternative("private", "files/native/hdd/Partition1/UDATA"),)),
        "states": Place("folder", purpose="states", at=(Alternative("private", "files/native/states"),)),
    }


def test_the_keys_with_what_the_settings_screen_shows_of_them():
    display, graphics = ("Settings", "Display"), ("Settings", "Graphics")
    shapes = (("auto", "Auto (the game's own)"), ("4:3", "4:3"), ("stretch", "Stretch to the screen"))
    assert tuple(key for key in scan().facts.keys if key.file == PREFS) == (
        Key(PREFS, ("app_theme",), "string", "system"),
        Key(PREFS, ("aspect_ratio",), "enum", "auto", values=shapes, label="Aspect ratio", menu_path=display),
        Key(PREFS, ("console_clock_offset",), "int", "0"),
        Key(PREFS, ("console_language",), "string", "auto", label="Language", menu_path=graphics),  # its labels aren't read
        Key(PREFS, ("current_game_title",), "string"),
        Key(PREFS, ("gamesFolders",), "string"),
        Key(PREFS, ("render_scale",), "enum", "1", values=(("1", "1x (native)"), ("2", "2x"), ("3", "3x")), label="Resolution scale", menu_path=graphics),
        Key(PREFS, ("show_fps",), "bool", "true"),  # read only by the core's activity
        Key(PREFS, ("show_hitches",), "bool", "true"),  # shown only by a debug build
        Key(PREFS, ("uncap_fps",), "bool", "false", label="Uncapped frame rate", menu_path=display),
        Key(PREFS, ("upscale_filter",), "enum", "bilinear", values=(("bilinear", "Bilinear"), ("sgsr", "Snapdragon GSR")), label="Upscaling filter", menu_path=graphics),
        Key(PREFS, ("video_1080i",), "bool", "false"),
        Key(PREFS, ("video_720p",), "bool", "false"),
        Key(PREFS, ("video_screen_format",), "string", "normal"),
    )


def test_each_input_is_a_key_with_its_default_where_that_is_one_button_on_any_pad():
    assert {key for key in scan().facts.keys if key.file == BINDS} == {
        Key(BINDS, ("A",), "binding", "96", label="A"),
        Key(BINDS, ("B",), "binding", "97", label="B"),
        Key(BINDS, ("X",), "binding", "99", label="X"),
        Key(BINDS, ("Y",), "binding", "100", label="Y"),
        Key(BINDS, ("BLACK",), "binding", "103", label="Black"),
        Key(BINDS, ("WHITE",), "binding", "102", label="White"),
        Key(BINDS, ("START",), "binding", "108", label="Start"),
        Key(BINDS, ("BACK",), "binding", None, label="Back"),
        Key(BINDS, ("LTHUMB",), "binding", "106", label="Left stick click"),
        Key(BINDS, ("RTHUMB",), "binding", "107", label="Right stick click"),
        Key(BINDS, ("DPAD_UP",), "binding", None, label="D-pad up"),
        Key(BINDS, ("DPAD_DOWN",), "binding", None, label="D-pad down"),
        Key(BINDS, ("DPAD_LEFT",), "binding", None, label="D-pad left"),
        Key(BINDS, ("DPAD_RIGHT",), "binding", None, label="D-pad right"),
        Key(BINDS, ("LT",), "binding", None, label="Left trigger"),
        Key(BINDS, ("RT",), "binding", None, label="Right trigger"),
        Key(BINDS, ("LS_X",), "binding", None, label="Left stick, horizontal"),
        Key(BINDS, ("LS_Y",), "binding", None, label="Left stick, vertical"),
        Key(BINDS, ("RS_X",), "binding", None, label="Right stick, horizontal"),
        Key(BINDS, ("RS_Y",), "binding", None, label="Right stick, vertical"),
    }


def test_a_games_1x_size_is_its_480_lines():
    got = scan()
    assert got.facts.native == Native((640, 480), 1.333)
    assert got.where["native"] == f"{hakux.DISPLAY}:10, {hakux.DISPLAY}:6, {hakux.PRESENT}:3"
    with pytest.raises(ScanError, match=rf"^{hakux.DEVICE}: .*, which native width rests on, matches nothing"):
        scan(replaced(hakux.DEVICE, "c->disp_w * scale", "c->disp_w"))
    with pytest.raises(ScanError, match=rf"^{hakux.DISPLAY}: .*, which native aspect rests on, matches nothing"):
        scan(replaced(hakux.DISPLAY, "{ 640, 720", "{ 704, 720"))  # the shape is stated for these two numbers


def test_a_1x_size_read_at_another_default_is_a_scanner_problem():
    for written, now in (("true", "its default is true"), ("defaultHd()", "its default can't be read")):
        with pytest.raises(ScanError, match=rf"^{hakux.PREFS}:\d+: the 1x size is the one with video_720p at false, and {now} now: "):
            scan(replaced(hakux.PREFS, "sp.getBoolean(KEY_720P, false)", f"sp.getBoolean(KEY_720P, {written})"))
    with pytest.raises(ScanError, match="^the 1x size is the one with video_720p at false, and it is gone now: "):
        at_defaults([], {("video_720p",): "false"}, {})


def test_the_build_the_version_and_the_input():
    facts = scan().facts
    assert facts.build == Build("com.rfandango.haku_x", None, 36)
    assert (facts.version, facts.input, facts.systems) == ("1.3.0", Input("by_keycode", None), None)


def test_where_covers_every_fact():
    got = scan()
    expected = {"build", "version", "input", "native"} | {place_item(name) for name in got.facts.places} | {key_item(k.file, k.key) for k in got.facts.keys}
    assert set(got.where) == expected
    assert got.where[place_item("saves")] == f"{hakux.HDD_STORE}:8"
    assert got.where[place_item(BINDS)] == f"{hakux.CONTROLLERS}:28"
    assert got.where[key_item(BINDS, ("B",))] == f"{hakux.CONTROLLERS}:42, {hakux.MAPPING_SCREEN}:5"  # the default, then the label
    assert got.where[key_item(BINDS, ("RS_Y",))] == f"{hakux.CONTROLLERS}:62, {hakux.MAPPING_SCREEN}:13"
    assert got.where["build"] == f"{hakux.GRADLE}:5" and got.where["version"] == f"{hakux.GRADLE}:10"
    assert got.where[key_item(PREFS, ("render_scale",))] == f"{hakux.PREFS}:21, {hakux.SCREEN}:38"  # the getter, then the row
    assert got.where[key_item(PREFS, ("show_hitches",))] == f"{hakux.PREFS}:35"


# --- what a release may change -------------------------------------------------------------------------

LOADED = "  fun load(context: Context): Config {\n    val f = File(context.filesDir, FILE)\n"
SAVED = "  fun save(context: Context, c: Config) {\n    val f = File(context.filesDir, FILE)\n"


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
    (hakux.CONTROLLERS, 'FILE = "controllers.json"', 'FILE = "pads.json"'),
    (hakux.CONTROLLERS, LOADED, LOADED.replace("context.filesDir", "context.getExternalFilesDir(null)")),  # one of the two
    (hakux.CONTROLLERS, SAVED, SAVED.replace("context.filesDir", "context.getExternalFilesDir(null)")),
    (hakux.CONTROLLERS, LOADED, LOADED.replace("(context: Context)", "(context: Context, name: String)")),
    (hakux.CONTROLLERS, "tmp.renameTo(f)", "tmp.renameTo(File(context.noBackupFilesDir, FILE))"),
    (hakux.CONTROLLERS, "profiles: Map<String, PadProfile> = emptyMap(),", "profiles: Map<String, PadProfile> = SHIPPED,"),
    (hakux.CONTROLLERS, "put(input.name, ", "put(input.name.lowercase(), "),
    (hakux.CONTROLLERS, "if (!f.exists()) return Config()", "if (!f.exists()) return shipped(context)"),
    (hakux.CONTROLLERS, "?: defaults(d)", "?: known(d) ?: defaults(d)"),
    (hakux.CONTROLLERS, "codes.map { Binding.Key(it) }", "codes.map { Binding.Key(swapped(it)) }"),
    (hakux.MAPPING_SCREEN, "INPUT_NAMES.getValue(input)", "nameOf(input)"),
])
def test_a_line_a_fact_rests_on_that_changed_is_a_scanner_problem(path, old, new):
    with pytest.raises(ScanError, match=f"^{path}: .* no longer has the line "):  # a fallback added beside the old path too
        scan(replaced(path, old, new))


def test_an_input_that_starts_on_two_buttons_has_no_default():
    two = replaced(hakux.CONTROLLERS, "XInput.B to key(KeyEvent.KEYCODE_BUTTON_B)", "XInput.B to key(KeyEvent.KEYCODE_BUTTON_B, KeyEvent.KEYCODE_BUTTON_C)")
    assert [key.default for key in scan(two).facts.keys if key.file == BINDS and key.key in {("A",), ("B",)}] == ["96", None]


@pytest.mark.parametrize("path, old, new, problem", [
    # the inputs
    (hakux.CONTROLLERS, "enum class XInput(", "enum class Duke(", ": XInput isn't one list of inputs this scanner reads"),
    (hakux.CONTROLLERS, "RS_Y(true),\n}", "RS_Y(true);\n\n  fun held() = stick\n}", ": XInput isn't one list of inputs this scanner reads"),
    # the default map
    (hakux.CONTROLLERS, "RS_Y(true),\n", "RS_Y(true), GUIDE,\n", ": the default map has nothing for GUIDE"),
    (hakux.CONTROLLERS, "        XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),\n", "        XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),\n        XInput.B to key(KeyEvent.KEYCODE_BUTTON_C),\n", ":43: the default map has B twice"),
    (hakux.CONTROLLERS, "        XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),\n", "        XInput.B to key(KeyEvent.KEYCODE_BUTTON_B),\n        *shoulders(),\n", ":43: the default map has an entry this scanner doesn't read: *shoulders()"),
    (hakux.CONTROLLERS, "key(KeyEvent.KEYCODE_BUTTON_Y)", "key(KeyEvent.KEYCODE_ASSIST)", ":44: Y's default is KeyEvent.KEYCODE_ASSIST, whose number this scanner doesn't know"),
    (hakux.CONTROLLERS, "key(KeyEvent.KEYCODE_BUTTON_Y)", "key(north)", ":44: Y's default is north, whose number this scanner doesn't know"),
    (hakux.CONTROLLERS, "    return PadProfile(\n", "    if (d?.vendorId == 0x54c) return SONY\n    return PadProfile(\n", ": defaults doesn't return one map of binds this scanner reads"),
    (hakux.CONTROLLERS, "Axis(rsy, -1)),\n      ),\n    )\n", "Axis(rsy, -1)),\n      ),\n    ).swapFaceButtons()\n", ": defaults doesn't return one map of binds this scanner reads"),
    (hakux.CONTROLLERS, "Axis(rsy, -1)),\n      ),\n", "Axis(rsy, -1)),\n      ) + extra(d),\n", ": defaults doesn't return one map of binds this scanner reads"),
    (hakux.CONTROLLERS, "fun defaults(d: InputDevice?): PadProfile {", "fun defaults(d: InputDevice?) = pad(d) {", ": defaults doesn't return one map of binds this scanner reads"),
    # the names
    (hakux.MAPPING_SCREEN, "XInput.RS_X to R.string.xinput_rs_x, ", "", ": INPUT_NAMES has nothing for RS_X"),
    (hakux.MAPPING_SCREEN, "XInput.RS_X to R.string.xinput_rs_x, ", "XInput.RS_X to R.string.xinput_rs_x, XInput.RS_X to R.string.xinput_ls_x, ", ":13: INPUT_NAMES has RS_X twice"),
    (hakux.MAPPING_SCREEN, "R.string.xinput_b,", "nameOf(b),", ":5: B's label isn't one of the app's texts: nameOf(b)"),
    (hakux.MAPPING_SCREEN, "INPUT_NAMES = mapOf(", "INPUT_NAMES = inputNames(", ": INPUT_NAMES isn't a map this scanner reads"),
    (hakux.TEXTS, 'name="xinput_b"', 'name="xinput_bee"', f": no string xinput_b, which {hakux.MAPPING_SCREEN} refers to"),
])
def test_binds_this_scanner_cant_read_are_a_scanner_problem(path, old, new, problem):
    with pytest.raises(ScanError) as caught:
        scan(replaced(path, old, new))
    assert str(caught.value) == f"{path}{problem}"


UNCAP = "        onChange = { uncapped = it; prefs.uncapped = it },\n"


@pytest.mark.parametrize("old, new, problem", [
    # a row, or what it sets, in another shape
    (UNCAP, UNCAP.replace("uncapped = it }", "renderScale = it }"), "settings_scale is the second row for render_scale, after "),
    (UNCAP, UNCAP + "        enabled = hd,\n", "settings_uncap is given enabled, which this scanner doesn't read"),
    ("      Section(stringResource(R.string.settings_section_display))\n", "      Section(stringResource(R.string.settings_section_display))\n      if (tv) return@Column\n", "settings_uncap's row may not be there: the return of line "),
    ("Section(stringResource(R.string.settings_section_graphics))", "Section(stringResource(R.string.settings_section_graphics), visible = tv)", "a heading is given visible, which this scanner doesn't read"),
    ("title = stringResource(R.string.settings_uncap)", 'title = stringResource(R.string.settings_uncap) + " (beta)"', 'a title that isn\'t one of the app\'s texts: stringResource(R.string.settings_uncap) + " (beta)"'),
    (UNCAP, UNCAP.replace("= it }", "= it }.andRestart()"), "settings_uncap doesn't set a property of AppPrefs in a way this scanner reads"),
    ("      SwitchItem(\n        title = stringResource(R.string.settings_uncap),", "      if (tv) SwitchItem(\n        title = stringResource(R.string.settings_uncap),", "settings_uncap's row isn't straight in the list, so it may only be there on some condition"),
    # a setting shown by something else, or by a part of the screen in another file
    ("  if (scaleDialog) {\n", "  if (BuildConfig.DEBUG) {\n    Log.d(TAG, prefs.sharpness)\n  }\n  if (sharpnessDialog) {\n    SliderDialog(onPick = { prefs.sharpness += it })\n  }\n  if (scaleDialog) {\n", "sharpness is a setting this scanner finds no row for"),
    ("  if (scaleDialog) {\n", "  if (sharpnessDialog) {\n    SharpnessDialog(prefs)\n  }\n  if (scaleDialog) {\n", "the settings are handed to something this scanner doesn't read"),
    ("      NetworkSettings(prefs, onInsignia)\n", "      networkSettings(prefs, onInsignia)\n", "the list has networkSettings, which this scanner doesn't read"),
    ("language = it; languageDialog = false }", "language = it; languageDialog = false; restart() }", "settings_language doesn't set a property of AppPrefs in a way this scanner reads"),
    # what the rows are under
    ("      Section(stringResource(R.string.settings_section_graphics))\n", "      if (hd) {\n        Section(stringResource(R.string.settings_section_graphics))\n      }\n", "Section where this can't tell which rows it is a heading for"),
    ("      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "      if (hd) {\n        Text(stringResource(R.string.settings_section_graphics))\n      }\n      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_aspect))", "Text where this can't tell which rows it is a heading for"),
    ("Section(stringResource(R.string.settings_section_graphics))", "ListItem(headlineContent = { Text(stringResource(R.string.settings_section_graphics)) })", "ListItem where this can't tell which rows it is a heading for"),
    ("Section(stringResource(R.string.settings_section_graphics))", 'Section("Graphics")', 'a title that isn\'t one of the app\'s texts: "Graphics"'),
    ("Section(stringResource(R.string.settings_section_graphics))", "if (hd) SectionHeader(stringResource(R.string.settings_section_graphics))", "the list has SectionHeader, which this scanner doesn't read"),
    ("      Section(stringResource(R.string.settings_section_graphics))\n", "", "settings_language's row comes after a part in another file, so what is above it isn't known"),
    ("/** The render scales", "@Composable\nfun Pacing() {\n  SwitchItem(title = stringResource(R.string.settings_uncap), onChange = { v = it; prefs.showHitches = it })\n}\n\n/** The render scales",
     "settings_uncap's row isn't in the screen's list, so what is above it isn't known"),
    ("if (BuildConfig.DEBUG) {", "if (BuildConfig.DEBUG && hitches) {", "what a debug build shows, told apart in a way this scanner doesn't read"),
    # a choice's dialog, its values and their labels
    ("clickable { scaleDialog = true }", "clickable(onClick = openScale)", "settings_scale's dialog isn't opened by one row with its title"),
    ("Text(stringResource(R.string.settings_scale)) }", "Text(stringResource(R.string.settings_scale_native)) }", "settings_scale's dialog isn't opened by one row with its title"),
    ("SCALES.map { it to scaleLabel(it) }", "SCALES.map { it to scaleLabel(it) } + custom", "options this scanner doesn't read: SCALES.map { it to scaleLabel(it) } + custom"),
    ("(1..3).toList()", "(1..3).toList() + 6", "SCALES isn't a list this scanner reads"),
    ("NativeCoreActivity.UPSCALE_BILINEAR, ", "NativeCoreActivity.UPSCALE_LANCZOS, ", "UPSCALERS isn't a list this scanner reads"),
    ('"auto", "4:3", "stretch"', '"auto", "4:3", "16:9", "stretch"', "aspectLabel gives auto and 16:9 one label"),
    ('  "4:3" -> R.string', '  "4:3", "16:10" -> R.string', 'aspectLabel gives a label in a way this scanner doesn\'t read: "4:3", "16:10" -> R.string.settings_aspect_4_3'),
    ("  NativeCoreActivity.UPSCALE_SGSR -> R.string", "  NativeCoreActivity.UPSCALE_FSR -> R.string", "upscaleLabel gives a label in a way this scanner doesn't read: NativeCoreActivity.UPSCALE_FSR -> R.string.settings_upscale_sgsr"),
    ("fun upscaleLabel(value: String) = when (value) {", "fun upscaleLabel(value: String) = when (value.lowercase()) {", "upscaleLabel isn't a function this scanner reads"),
    ('else "${value}x"', 'else "×$value"', "scaleLabel isn't a function this scanner reads"),
    ('  "stretch" -> R.string.settings_aspect_stretch\n', '  "stretch" -> R.string.settings_aspect_stretch\n  "4:3" -> R.string.settings_aspect_auto\n', 'aspectLabel gives a label in a way this scanner doesn\'t read: "4:3" -> R.string.settings_aspect_auto'),
    ("internal val SCALES", "object Short {\n  fun scaleLabel(value: Int) = if (value == 1) stringResource(R.string.settings_scale) else \"${value}\"\n}\n\ninternal val SCALES", "scaleLabel isn't a function this scanner reads"),
])
def test_a_settings_screen_that_changed_shape_is_a_scanner_problem(old, new, problem):
    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: {re.escape(problem)}"):
        scan(replaced(hakux.SCREEN, old, new))


def test_what_a_list_names_is_passed_over(monkeypatch):
    monkeypatch.setattr(hakux, "PARTS", {*hakux.PARTS, "Spacer"})
    assert scan(replaced(hakux.SCREEN, "    Column(Modifier.padding(padding)) {\n", "    Spacer(Modifier.height(8.dp))\n    Column(Modifier.padding(padding)) {\n")).facts == scan().facts
    monkeypatch.setattr(hakux, "LEFT", {**hakux.LEFT, "settings_uncap": "", "HdrDialog": ""})
    shown = SCREEN_KT.replace("      SwitchItem(\n        title = stringResource(R.string.settings_uncap)", "      if (hd) SwitchItem(\n        title = stringResource(R.string.settings_uncap)")
    shown = shown.replace("      NetworkSettings(", "      if (net) NetworkSettings(").replace("  if (scaleDialog) {\n", "  if (hdr) HdrDialog(prefs)\n  if (scaleDialog) {\n")
    keys = {key.key: key for key in scan({hakux.SCREEN: shown}).facts.keys}
    assert keys["uncap_fps",] == Key(PREFS, ("uncap_fps",), "bool", "false") and keys["render_scale",].label == "Resolution scale"


def test_a_choice_whose_row_only_a_debug_build_shows_is_as_if_it_had_none():
    row = "      ListItem(\n        headlineContent = { Text(stringResource(R.string.settings_scale)) },\n        modifier = Modifier.clickable { scaleDialog = true },\n      )\n"
    keys = {key.key: key for key in scan(replaced(hakux.SCREEN, row, f"      if (BuildConfig.DEBUG) {{\n{row}      }}\n")).facts.keys}
    assert keys["render_scale",] == Key(PREFS, ("render_scale",), "int", "1")


@pytest.mark.parametrize("written", ["Resolution <b>scale</b>", "Resolution scale (%1$s)", "Resolution\\u00a0scale", "@string/settings_scale_native", 'The "resolution" scale', "Resolution\n    scale"])
def test_a_text_the_app_doesnt_show_as_it_is_written_is_a_scanner_problem(written):
    with pytest.raises(ScanError, match=rf"^{hakux.TEXTS}:10: settings_scale is a text this scanner doesn't read: "):
        scan(replaced(hakux.TEXTS, ">Resolution scale<", f">{written}<"))


def test_a_property_the_settings_class_file_has_twice_is_a_scanner_problem():
    again = 'class GamePrefs(private val sp: SharedPreferences) {\n  var renderScale: Int\n    get() = sp.getInt("game_scale", 1)\n    set(value) = sp.edit { putInt("game_scale", value) }\n}\n'
    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: settings_scale doesn't set a property of AppPrefs in a way this scanner reads$"):
        scan({hakux.PREFS: APP_PREFS_KT + again})


@pytest.mark.parametrize("name, old, new", [
    ("uncapped", "PREF_UNCAP, false)\n", "PREF_UNCAP, false).not()\n"),  # its label would say the opposite
    ("uncapped", "PREF_UNCAP, false)\n", "PREF_UNCAP, false)\n      && !showHitches\n"),
    ("renderScale", "NativeCoreActivity.DEFAULT_SCALE)\n", "NativeCoreActivity.DEFAULT_SCALE) + 1\n"),
    ("aspectRatio", "?: NativeCoreActivity.ASPECT_AUTO\n", "?: NativeCoreActivity.UPSCALE_SGSR\n"),
    ("upscaleFilter", "      ?: NativeCoreActivity.UPSCALE_BILINEAR\n", "      ?.lowercase() ?: NativeCoreActivity.UPSCALE_BILINEAR\n"),
])
def test_a_getter_that_changes_what_the_file_holds_is_a_scanner_problem(name, old, new):
    line = APP_PREFS_KT[: APP_PREFS_KT.index(f"  var {name}:")].count("\n") + 1
    with pytest.raises(ScanError, match=rf"^{hakux.PREFS}:{line}: {name}, which settings_\w+ sets, isn't one key read and written as it is$"):
        scan(replaced(hakux.PREFS, old, new))


def test_a_text_or_a_default_the_screen_doesnt_have_is_a_scanner_problem():
    with pytest.raises(ScanError, match=f"^{hakux.TEXTS}: no string settings_scale, which {hakux.SCREEN} refers to$"):
        scan(replaced(hakux.TEXTS, 'name="settings_scale"', 'name="settings_render_scale"'))
    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}:\d+: render_scale's default '5' isn't one of the values its row offers$"):
        scan(replaced(hakux.CORE, "DEFAULT_SCALE = 1", "DEFAULT_SCALE = 5"))
    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}: not one screen with a list$"):
        scan(replaced(hakux.SCREEN, "  SubScreen(title = ", "  Scaffold(title = "))
    with pytest.raises(ScanError, match=rf"^{hakux.SCREEN}: no setting this scanner reads$"):
        scan({hakux.SCREEN: 'SubScreen(title = stringResource(R.string.settings_title)) {\n  Section(stringResource(R.string.settings_section_display))\n}\n'})


def test_a_settings_screen_that_only_moved_things_around_still_scans():
    tidied = SCREEN_KT.replace("        checked = uncapped,\n" + UNCAP, "        // on by default\n" + UNCAP + "        checked = uncapped,\n")
    tidied = tidied.replace('listOf("auto", "4:3", "stretch")', 'listOf(\n  "auto",  // the game\'s\n  "4:3",\n  "stretch",\n)')
    display = "      Section(stringResource(R.string.settings_section_display))\n"
    debug = '      if (BuildConfig.DEBUG) {\n        Section("Debug")\n        DebugPanel(prefs)\n        SwitchItem(title = "Raw", onChange = { raw = it })\n      }\n'
    tidied = tidied.replace(display, display + debug)  # whatever only a debug build shows
    assert tidied.count("// ") == SCREEN_KT.count("// ") + 2 and "DebugPanel" in tidied and scan({hakux.SCREEN: tidied}).facts == scan().facts


@pytest.mark.parametrize("text, marker", [
    (MARKED, "sharedpreferences"), ('package x\n\nclass Net\nval Context.net by preferencesDataStore(name = "network")\n', "datastore"),
])
def test_a_new_file_touching_preferences_is_a_scanner_problem(text, marker):
    path = hakux.PKG + "data/NewStore.kt"
    with pytest.raises(ScanError, match=f"^{path}:4 touches {marker}, and the scanner neither parses it nor lists it as unread$"):
        scan({path: text})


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
    assert len(scan(replaced(path, old, new)).facts.keys) == len(scan().facts.keys)


def test_a_renamed_preferences_file_takes_its_keys_with_it():
    changes = {hakux.PREFS: APP_PREFS_KT.replace('NAME = "x1box_prefs"', 'NAME = "hakux_prefs"'), hakux.CORE: CORE_KT.replace('"x1box_prefs"', '"hakux_prefs"')}
    facts = scan(changes).facts
    assert "hakux_prefs.xml" in facts.places and {key.file for key in facts.keys} == {BINDS, "hakux_prefs.xml"}
