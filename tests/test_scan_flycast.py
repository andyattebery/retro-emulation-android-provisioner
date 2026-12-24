import json
import re

import pytest

from reap.appdata import Alternative, Apps, BiosFile, Build, Input, Mover, Native, Place, data_folder_moves, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, flycast
from reap.scan.apps.flycastoptions import OPTION_CPP, OPTION_H
from tests.fakenet import FakeWeb
from tests.flycast_tree import FILES, edit, line_of, tree
from tests.test_settings_step import STORAGE, TREE, bench, install, nova_device, planned

CFG, PAD = flycast.CFG, flycast.PAD
PREFS = "com.flycast.emulator_preferences.xml"
HOME = (Alternative("data", "data"),)


def keys_of(scan, file=CFG):
    return {key.key: key for key in scan.facts.keys if key.file == file}


def test_the_scanner_is_registered():
    assert SCANNERS["flycast"] is flycast
    assert flycast.SOURCE == "https://github.com/flyinghead/flycast.git"


def test_keys_come_with_types_defaults_and_values():
    keys = keys_of(flycast.scan(tree()))
    assert len(keys) == 30
    assert (keys["config", "Dynarec.Enabled"].type, keys["config", "Dynarec.Enabled"].default) == ("bool", "yes")
    assert keys["config", "rend.PixelBufferSize"].type == "int"
    assert keys["config", "pvr.rend"].type == "enum"
    assert keys["config", "pvr.rend"].values[0] == ("0", "OpenGL")
    assert keys["config", "Dreamcast.ContentPath"].type == "string"  # a list, joined by ;
    assert keys["network", "LocalPort"].default is None


def test_a_string_the_settings_screen_shows_as_one_folder_is_a_path():
    keys = keys_of(flycast.scan(tree()))
    assert [name for name, key in keys.items() if key.type == "path"] == [("config", "Dreamcast.SavePath"), ("config", "Dreamcast.VMUPath")]


def test_secrets():
    keys = keys_of(flycast.scan(tree()))
    assert {name for name, key in keys.items() if key.secret} == {("achievements", "Token"), ("achievements", "UserName"), ("network", "ISPUsername")}


def test_a_key_named_like_a_secret_that_isnt_listed_is_a_scanner_problem():
    for name in ("ServerPassword", "DCNetPasswd", "ApiKey", "StreamKey", "Login", "AuthCode", "RAUser", "AccessToken"):
        with pytest.raises(ScanError, match=rf"network\.{name} is named like a secret"):
            flycast.scan(edit(OPTION_CPP, '"DNS", "dns.flyca.st"', f'"{name}", ""'))
    with pytest.raises(ScanError, match=r"option\.cpp: no longer has achievements\.Token, which the scanner keeps secret"):
        flycast.scan(edit(OPTION_CPP, '("Token", ""', '("Tok", ""'))


def test_a_switch_named_like_a_secret_is_no_secret():
    assert not keys_of(flycast.scan(edit(OPTION_CPP, '"Dreamcast.AutoLoadState"', '"aica.BypassDSP"')))["config", "aica.BypassDSP"].secret


def test_an_option_with_no_name_is_no_key():  # it lives in memory only: the load drops an entry with no name
    keys = keys_of(flycast.scan(edit(OPTION_CPP, '"Dreamcast.AutoLoadState"', '""')))
    assert len(keys) == 29 and ("config", "") not in keys


def test_two_options_with_one_key_are_a_scanner_problem():
    with pytest.raises(ScanError, match=r"option\.cpp:9: config\.Dynarec\.Enabled is declared twice"):
        flycast.scan(edit(OPTION_CPP, '"Dreamcast.AutoLoadState"', '"Dynarec.Enabled"'))


def test_the_home_folder_is_fixed_and_its_preference_private():
    scan = flycast.scan(tree())
    assert scan.facts.places["data"] == Place("folder", purpose="data", at=(Alternative("app_external"), Alternative("private", when="fallback")))
    assert scan.facts.places[PREFS] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),))
    assert keys_of(scan, PREFS)[("home_directory",)].type == "path"


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (flycast.ANDROID_CPP, "\t\tset_user_config_dir(filesPath);\n", "\t\tset_user_config_dir(filesPath);\n\t\tset_user_config_dir(picked);\n", r"Android\.cpp: sets the home or data folder 5 times \(1, 4, 6, 9, 10\), not 4, counting each opening of the screen that picks one, so it may no longer be fixed"),
        (flycast.GUI, "\tset_user_data_dir(data_path);\n", "\tset_user_data_dir(data_path);\n\tset_user_data_dir(other);\n", r"gui\.cpp: sets the home or data folder 6 times"),
        (flycast.GUI, "\tset_user_config_dir(selection);\n", "", r"gui\.cpp: sets the home or data folder 4 times \(3, 8, 12, 13\), not 5"),
        # v2.3 had a Change button in its settings that opened the first run's folder screen again
        (flycast.SETTINGS_UI, "void addContentPath(bool start)\n{\n", "void addContentPath(bool start)\n{\n\tif (ImGui::Button(T(\"Change\"))) gui_setState(GuiState::Onboarding);\n", r"settings_general\.cpp: sets the home or data folder 1 times"),
        (flycast.SETTINGS_UI, "void addContentPath(bool start)\n{\n", "void addContentPath(bool start)\n{\n\tif (ImGui::Button(T(\"Change\"))) gui_open_onboarding();\n", r"settings_general\.cpp: sets the home or data folder 1 times"),
        (flycast.ACTIVITY, "            homeDir = getDefaultHomeDir();", "            homeDir = getDefaultHomeDir();\n            app.SaveAndroidSettings(picked);", r"BaseGLActivity\.java: names SaveAndroidSettings 1 times, not 0"),
        (flycast.STORAGE, "            addStorageCallback(uri.toString());", "            addStorageCallback(uri.toString());\n        activity.prefs.edit().putString(Config.pref_home, uri.getPath()).apply();", r"AndroidStorage\.java:5 touches pref_home"),
        (flycast.STORAGE, "            addStorageCallback(uri.toString());", "            addStorageCallback(uri.toString());\n        app.SaveAndroidSettings(uri.getPath());", r"AndroidStorage\.java:5 touches saveandroidsettings"),
        (flycast.STDCLASS, "std::string get_game_save_prefix()", "void move_home(const std::string& dir) { set_user_config_dir(dir); set_user_data_dir(dir); }\nstd::string get_game_save_prefix()", r"stdclass\.cpp: sets the home or data folder 4 times"),
        (flycast.SETTINGS_UI, "        g_currentPathList->push_back(selection);", "        set_user_config_dir(selection); g_currentPathList->push_back(selection);", r"settings_general\.cpp: sets the home or data folder 1 times \(3\), not 0"),
        (flycast.NULLDC, "\t\t\tgui_open_onboarding();\n", "\t\t\tgui_open_onboarding();\n\t\tgui_open_onboarding();\n", r"nullDC\.cpp: sets the home or data folder 2 times \(3, 4\), not 1"),
        (flycast.ACTIVITY, "File dir = getExternalFilesDir(null);", "File dir = getExternalMediaDirs()[0];", r"BaseGLActivity\.java: the default home folder no longer has"),
        (flycast.CONFIG_JAVA, "pref_home", "pref_root", r"Config\.java: no pref_home"),
        (flycast.ACTIVITY, "            homeDir = getDefaultHomeDir();", '            homeDir = getDefaultHomeDir();\n            prefs.getBoolean("first_run", true);', r'BaseGLActivity\.java:11: reads or writes a preference this scanner doesn\'t know'),
        (flycast.APPLICATION, "Config.pref_home, homeDirectory", "Config.pref_other, homeDirectory", r"Emulator\.java:8: reads or writes a preference this scanner doesn't know: Config\.pref_other"),
        (flycast.ACTIVITY, "R.string.init_failed_message", '"init_failed_message"', r'BaseGLActivity\.java:13: reads or writes a preference this scanner doesn\'t know: "init_failed_message"'),
        # a folder the user picked, kept in the known preference; a getter of another receiver, its name on the next line
        (flycast.ACTIVITY, "    private String getDefaultHomeDir() {", "    void picked(String folder) {\n        prefs.edit().putString(Config.pref_home, folder).apply();\n    }\n\n    private String getDefaultHomeDir() {", r"BaseGLActivity\.java: writes the home folder's preference 2 times, not once"),
        (flycast.ACTIVITY, "            homeDir = getDefaultHomeDir();", '            homeDir = getDefaultHomeDir();\n            other.getBoolean(\n                    "first_run", true);', r'BaseGLActivity\.java:12: reads or writes a preference this scanner doesn\'t know: "first_run"'),
    ],
)
def test_a_home_folder_that_may_move_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        flycast.scan(edit(path, old, new))


@pytest.mark.parametrize("path", ["core/ui/mover.cpp", "core/ui/mover.h", flycast.NATIVE + "mover.cpp"])
def test_a_native_file_read_for_nothing_else_may_not_move_the_home_folder_or_define_an_option(path):
    for line in ("set_user_config_dir(picked);", "set_user_data_dir(picked);"):
        with pytest.raises(ScanError, match=rf"{re.escape(path)}: sets the home or data folder 1 times \(2\), not 0"):
            flycast.scan(tree(**{path: f"// new\n{line}\n"}))
    for line in ('config::Option<bool> Voice("DCNetVoice", true, "network");', 'OptionString Voice("DCNetVoice");', "class VoiceOption : public config::Option<bool> {"):
        with pytest.raises(ScanError, match=rf"{re.escape(path)}:2: defines an option, and this scanner reads them in core/cfg/option\.cpp alone"):
            flycast.scan(tree(**{path: f"// new\n{line}\n"}))
    flycast.scan(tree(**{path: "// set_user_config_dir(picked);\n", "core/windows/mover.cpp": "set_user_config_dir(picked);\n"}))  # a comment, and a file Android doesn't build


@pytest.mark.parametrize("path", [flycast.GUI, flycast.ANDROID_CPP, flycast.STDCLASS])
def test_a_file_that_sets_the_home_folder_may_not_define_an_option(path):
    with pytest.raises(ScanError, match=rf"{re.escape(path)}:\d+: defines an option"):
        flycast.scan(tree(**{path: FILES[path] + 'static config::Option<bool> Voice("DCNetVoice", true, "network");\n'}))


def test_option_h_may_not_define_an_option():  # its own reader takes the option classes and the extern lines there
    header = FILES[OPTION_H].replace("} // namespace config", 'inline Option<bool> Voice("DCNetVoice", true, "network");\n} // namespace config')
    with pytest.raises(ScanError, match=r"option\.h:\d+: defines an option, and this scanner reads them in core/cfg/option\.cpp alone"):
        flycast.scan(tree(**{OPTION_H: header}))


def test_the_config_file_keeps_what_flycast_doesnt_know():
    scan = flycast.scan(tree())
    assert scan.facts.places[CFG] == Place("file", format="ini", keys_from="own", keeps_foreign=True, at=(Alternative("data", CFG),))
    with pytest.raises(ScanError, match=r"ini\.cpp: the save no longer has"):
        flycast.scan(edit(flycast.INI_CPP, "for (const auto& [name, entry] : section.entries)", "for (const auto *option : options)"))
    with pytest.raises(ScanError, match=r"ini\.h: how a bool is written no longer has"):
        flycast.scan(edit(flycast.INI_H, '"yes" : "no"', '"true" : "false"'))


def test_the_game_and_bios_folders_are_picked_and_the_grant_kept():
    places = flycast.scan(tree()).facts.places
    assert places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    assert (places["bios"].purpose, places["bios"].at, places["bios"].moved_by) == ("bios", HOME, (Mover("picker", kept="grant"),))
    with pytest.raises(ScanError, match=r"AndroidStorage\.java: the folder picker no longer has"):
        flycast.scan(edit(flycast.STORAGE, "takePersistableUriPermission(uri, storageIntentPerms)", "grantUriPermission(uri)"))


def test_the_bios_folder_holds_the_boot_rom_and_the_sets_games_ask_for():
    boot = (BiosFile("dc_boot.bin", (2097152,)), BiosFile("dc_bios.bin", (2097152,)))
    # naomigd is in the table and no game asks for it; naomi-jp-d is a name for naomi's file
    assert flycast.scan(tree()).facts.places["bios"].holds == (*boot, BiosFile("hod2bios.zip"), BiosFile("naomi.zip"))
    commented = edit(flycast.NAOMI_ROMS, '        "hod2bios",\n        M2,', '        "hod2bios",    // Export only\n        M2,')
    assert flycast.scan(commented).facts.places["bios"].holds == (*boot, BiosFile("hod2bios.zip"), BiosFile("naomi.zip"))
    with pytest.raises(ScanError, match=r"naomi_roms\.cpp: no game asks for hod2bios, or the game list reads differently now"):
        flycast.scan(edit(flycast.NAOMI_ROMS, '        "hod2bios",\n        M2,', '        "hod2bios", M2,'))


def test_a_bios_pick_android_doesnt_show_is_a_scanner_problem():
    row = '    managePathList(T("BIOS Folders"), T("Select a BIOS folder"), config::BiosPath.get(),\n'
    with pytest.raises(ScanError, match=r"settings_general\.cpp: the BIOS folders' pick no longer has"):
        flycast.scan(edit(flycast.SETTINGS_UI, row, f"#if !defined(__ANDROID__)\n{row}#endif\n"))


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (flycast.NVMEM, '"%boot.bin;%bios.bin"', "names", r"no longer give the Dreamcast BIOS's names and size"),
        (flycast.EMULATOR_CPP, "16_MB;\n\t\tsettings.platform.bios_size = 2_MB;\n", "16_MB;\n", r"no longer give the Dreamcast BIOS's names and size"),  # NAOMI's isn't taken for it
        (flycast.NAOMI_CART, '".7z"', '".rar"', r"naomi_cart\.cpp: a NAOMI BIOS set no longer has"),
        (flycast.NAOMI_ROMS, '\t\t"naomi",\n\t\t{', '\t\t"naomi1",\n\t\t{', r"naomi_roms\.cpp: the BIOS table has no naomi"),
        (flycast.OSLIB, "std::string fullpath = get_readonly_data_path(name);\n\tfor", "std::string fullpath = get_bios_path(name);\n\tfor", r"oslib\.cpp: std::string findNaomiBios\( no longer has 'get_readonly_data_path\(name\)'"),
    ],
)
def test_a_changed_bios_lookup_is_a_scanner_problem(path, old, new, message):
    with pytest.raises(ScanError, match=message):
        flycast.scan(edit(path, old, new))


def test_saves_move_by_a_key_and_states_dont():
    places = flycast.scan(tree()).facts.places
    assert places["vmus"] == Place("folder", purpose="saves", at=HOME, moved_by=(Mover("key", file=CFG, key=("config", "Dreamcast.VMUPath")),))
    assert places["arcade_saves"] == Place("folder", purpose="saves", at=HOME, moved_by=(Mover("key", file=CFG, key=("config", "Dreamcast.SavePath")),))
    assert places["states"] == Place("folder", purpose="states", at=HOME)
    with pytest.raises(ScanError, match=r"oslib\.cpp: std::string getVmuPath\( no longer has"):
        flycast.scan(edit(flycast.OSLIB, "get_writable_data_path(vmuName)", "get_vmu_dir(vmuName)"))
    one = edit(OPTION_CPP, "Option<std::vector<std::string>, false> SavestatePath", "Option<std::string, false> SavestatePath")
    assert flycast.scan(one).facts.places["states"].moved_by == (Mover("key", file=CFG, key=("config", "Dreamcast.SavestatePath")),)
    gone = {path: "".join(line for line in FILES[path].splitlines(True) if " SavePath" not in line) for path in (OPTION_CPP, OPTION_H)}
    with pytest.raises(ScanError, match=r"option\.cpp: no SavePath option"):
        flycast.scan(tree(**gone))


def test_a_pads_file_and_the_actions_flycast_writes_in_it():
    scan = flycast.scan(tree())
    assert scan.facts.places[PAD] == Place(
        "file", format="flycast_mapping", keys_from="own", keeps_foreign=False, at=(Alternative("data", "mappings/Android_{controller}.cfg"),),
    )
    # axis_trigger_left, axis_right_x and axis_btn_a are later names of inputs that have one: Flycast never writes them
    assert {key: (k.type, k.default) for key, k in keys_of(scan, PAD).items()} == {
        ("btn_a",): ("binding", None), ("btn_menu",): ("binding", None), ("btn_trigger_left",): ("binding", None), ("axis2_left",): ("binding", None),
    }


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (flycast.MAPPING_CPP, '"btn_menu" },', '"btn_menu", true },', None),
        (flycast.MAPPING_CPP, '{ EMU_BTN_MENU, "emulator", "btn_menu" }', '{ EMU_BTN_MENU, SECTION, "btn_menu" }', r"mapping\.cpp:7: a row of button_list isn't an input, a section and a name"),
        (flycast.MAPPING_CPP, '"btn_a" },', '"btn_a" }, { DC_BTN_C, "dreamcast", "btn_c" },', r"mapping\.cpp:7: a row of button_list isn't"),
        (flycast.MAPPING_CPP, '\t{ EMU_BTN_MENU, "emulator", "btn_menu" },', '/*\n\t{ EMU_BTN_MENU, "emulator", "btn_menu" },\n*/', r"mapping\.cpp:7: a row of button_list isn't"),
        (flycast.MAPPING_CPP, '{ DC_AXIS2_LEFT, "", "axis2_left"', '{ DC_AXIS2_LEFT, "", AXIS2_LEFT', r"mapping\.cpp:19: a row of axis_list isn't"),
        # the row is hidden on Android; shown, its folder would be read before the home folder's
        (flycast.SETTINGS_UI, 'managePathList(T("Controller Mapping Folders")', '#endif\n#if defined(__ANDROID__)\n    managePathList(T("Controller Mapping Folders")', r"settings_general\.cpp:\d+: shows the folder a pad's file is in"),
        (flycast.NULLDC, "\t\tif (!config::open())", "\t\tconfig::MappingsPath.get().push_back(path);\n\t\tif (!config::open())", r"nullDC\.cpp:1: names MappingsPath"),
        (flycast.ANDROID_PAD, "\t\tsave_mapping();\n", "", r"android_gamepad\.h: a pad's file no longer has 'save_mapping\(\);'"),  # the file a first press makes
        (flycast.GAMEPAD, '\tmapping_file += ".cfg";', '\tmapping_file += "_v5";\n\tmapping_file += ".cfg";', r"gamepad_device\.cpp: builds a pad's file name in 16 lines, not 15"),
    ],
)
def test_a_pads_file_that_changed_is_a_scanner_problem(path, old, new, message):
    if message is None:  # a longer row still says its input and its name
        assert len(keys_of(flycast.scan(edit(path, old, new)), PAD)) == 4
        return
    with pytest.raises(ScanError, match=message):
        flycast.scan(edit(path, old, new))


def test_an_action_android_doesnt_have_is_no_key():
    changed = edit(flycast.MAPPING_CPP, '\t{ EMU_BTN_MENU, "emulator", "btn_menu" },', '#ifndef __ANDROID__\n\t{ EMU_BTN_MENU, "emulator", "btn_menu" },\n#endif')
    assert set(keys_of(flycast.scan(changed), PAD)) == {("btn_a",), ("btn_trigger_left",), ("axis2_left",)}


@pytest.mark.parametrize(("path", "signature", "token"), [(path, signature, token) for path, signature, tokens in flycast.PAD_LINES for token in tokens])
def test_every_line_a_pads_file_rests_on_is_needed(path, signature, token):
    text = FILES[path]
    at = text.index(token, text.index(signature) if signature else 0)  # some are in two functions: this one's
    for gone in ("gone", f"// {token}"):
        with pytest.raises(ScanError, match=re.escape(path)):
            flycast.scan(tree(**{path: text[:at] + gone + text[at + len(token):]}))


def test_build_version_and_input():
    scan = flycast.scan(tree())
    assert scan.facts.build == Build("com.flycast.emulator", None, 35)
    assert scan.facts.version == "v2.7"
    assert scan.facts.input == Input("by_keycode", None)
    assert scan.facts.systems is None
    assert (scan.where["build"], scan.where["version"]) == (line_of(flycast.GRADLE, "applicationId"), line_of(flycast.GRADLE, "versionName"))


def test_the_version_is_the_releases_tag():
    assert flycast.scan(tree(release="v2.8")).facts.version == "v2.8"
    with pytest.raises(ScanError, match=r"build\.gradle\.kts:13: the version is the release's tag, and the scan wasn't told it"):
        flycast.scan(tree(release=None))
    with pytest.raises(ScanError, match=r"build\.gradle\.kts: the version name no longer has"):
        flycast.scan(edit(flycast.GRADLE, "versionName = gitVersionName()", 'versionName = "2.7"'))


@pytest.mark.parametrize("shape", ["productFlavors {", 'applicationIdSuffix = ".dev"', 'versionNameSuffix = "-beta"'])
def test_more_than_one_build_is_a_scanner_problem(shape):
    with pytest.raises(ScanError, match=rf"build\.gradle\.kts: has {shape.split()[0]}, so there is more than one build"):
        flycast.scan(edit(flycast.GRADLE, "        minSdk = 21\n", f"        minSdk = 21\n        {shape}\n"))


def test_the_sweep_reads_a_gradle_project_in_a_subfolder():
    new = flycast.JAVA + "emu/Fresh.java"
    with pytest.raises(ScanError, match=r"emu/Fresh\.java:2 touches sharedpreferences, and the scanner neither parses it nor lists it as unread"):
        flycast.scan(tree(**{new: "package x;\nimport android.content.SharedPreferences;\n"}))
    with pytest.raises(ScanError, match=r"emu/Fresh\.java:1 touches datastore"):  # Android's other way to keep preferences
        flycast.scan(tree(**{new: "import androidx.datastore.preferences.core.Preferences;\n"}))
    with pytest.raises(ScanError, match=r"shell/android-studio/extra/src/ has no source set"):
        flycast.scan(edit(flycast.LAYOUT.settings, 'include(":flycast")', 'include(":flycast")\ninclude(":extra")'))
    with pytest.raises(ScanError, match=r"shell/android-studio/flycast/src/play is a source set this scanner names neither"):
        flycast.scan(tree(**{flycast.STUDIO + "flycast/src/play/java/A.java": ""}))
    flycast.scan(tree(**{"src/main/java/A.java": "SharedPreferences"}))  # outside the Gradle project: not the app's


def test_every_native_file_is_fetched_before_its_read():  # one by one, it's over 500 downloads
    made, fetched = tree(), set()
    made.fetch = fetched.update
    flycast.scan(made)
    assert {path for path in made.reads if path.endswith((".cpp", ".h"))} <= fetched


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match=r"oslib\.cpp isn't in the source"):
        flycast.scan(tree(**{flycast.OSLIB: None}))


def test_where_covers_every_fact():
    scan = flycast.scan(tree())
    expected = {"build", "version", "input", "native"} | {place_item(name) for name in scan.facts.places} | {key_item(key.file, key.key) for key in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.places) == 9
    assert scan.where[key_item(PAD, ("btn_menu",))] == line_of(flycast.MAPPING_CPP, '"btn_menu"')
    assert scan.where[key_item(CFG, ("config", "aica.Volume"))] == line_of(OPTION_H, '"aica.Volume"')
    assert scan.where["input"] == line_of(flycast.ANDROID_PAD, "DC_BTN_X")  # the Dreamcast's map, not the arcade one
    assert scan.where[place_item("data")] == line_of(flycast.ACTIVITY, "getExternalFilesDir")
    assert scan.where[place_item("bios")] == line_of(flycast.OSLIB, "std::string findNaomiBios(")
    for item, places in scan.where.items():
        for at in places.split(", "):  # the 1x size has a line for each of its numbers
            path, _colon, line = at.rpartition(":")
            assert path in FILES and 1 <= int(line) <= len(FILES[path].splitlines()), item


def test_the_1x_size_is_the_dreamcast_s_picture():
    scan = flycast.scan(tree())
    assert scan.facts.native == Native((640, 480), 1.333)
    assert scan.where["native"] == f"{flycast.VIDEO_UI}:3, {flycast.VIDEO_UI}:1, {flycast.TRANSFORM}:45"
    with pytest.raises(ScanError, match=r"settings_video\.cpp: .*, which gives native height, matches nothing"):
        flycast.scan(edit(flycast.VIDEO_UI, "vres[i] = scalings[i] * 480;", "vres[i] = heights[i];"))
    screen_only = FILES[flycast.TRANSFORM].replace("config::RenderResolution / 480.f", "scale()", 1)  # render-to-texture has the line too
    with pytest.raises(ScanError, match=r"transform_matrix\.cpp: .*, which native width rests on, matches nothing"):
        flycast.scan(tree(**{flycast.TRANSFORM: screen_only}))
    fills = edit(flycast.TRANSFORM, "\treturn aspectRatio", "\tif (config::StretchToFill)\n\t\treturn 1.f;\n\treturn aspectRatio")
    assert flycast.scan(fills).facts.native == Native((640, 480), 1.333)  # the lines under the number may change


@pytest.mark.parametrize(
    ("path", "token"),
    [
        (flycast.CFG_CPP, "cfgPath = get_writable_config_path(filename);"),
        (flycast.INI_H, "ss.precision(7);"),
        (flycast.INI_CPP, "set(curSection, entry, value);"),
        (flycast.STDCLASS, "return get_writable_data_path(settings.content.fileName);"),
        (flycast.ANDROID_PAD, "set_button(DC_BTN_X, AKEYCODE_BUTTON_X);"),
        (flycast.NULLDC, "if (!config::open())"),
        (flycast.ANDROID_CPP, 'std::string data_path = path + "data/";'),
        (flycast.ANDROID_CPP, "set_user_data_dir(data_path);"),
        (flycast.INI_CPP, "if (entry.empty())"),
        (flycast.ACTIVITY, "homeDir = getDefaultHomeDir();"),
        (flycast.SETTINGS_UI, "contentPath.push_back(path);"),
        (flycast.SETTINGS_UI, "g_currentPathList->push_back(selection);"),
        (flycast.SETTINGS_UI, "config::BiosPath.get(),"),
        (flycast.OSLIB, "\t\tfor (const auto& path : config::BiosPath.get())"),
        (flycast.OSLIB, 'config::SavePath.get() + "/"'),
        (flycast.OSLIB, "return get_game_save_prefix();"),
        (flycast.OSLIB, "return get_writable_data_path(state_file);"),
        (flycast.GRADLE, '"git", "describe"'),
    ],
)
def test_every_line_a_fact_rests_on_is_needed(path, token):
    with pytest.raises(ScanError, match=re.escape(path)):
        flycast.scan(edit(path, token, "gone"))
    with pytest.raises(ScanError, match=re.escape(path)):
        flycast.scan(edit(path, token, f"// {token}"))  # a comment isn't the line


class Tags:
    """A git cache that knows each tag's commit."""

    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_newest_is_the_packs_pick_not_the_highest_tag(tmp_path):
    def release(tag, date, *apks):
        return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": False, "draft": False, "assets": [{"name": apk, "browser_download_url": f"https://example.invalid/{apk}"} for apk in apks]}

    pack = "https://example.invalid/obtainium-emulation-pack-v9.0.0.json"
    settings = json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True})
    pages = {
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v9.0.0", "assets": [{"name": "obtainium-emulation-pack-v9.0.0.json", "browser_download_url": pack}]}),
        pack: json.dumps({"apps": [{"id": flycast.PACK_ID, "name": "Flycast", "url": "https://github.com/flyinghead/flycast", "overrideSource": "GitHub", "additionalSettings": settings}]}),
        "https://api.github.com/repos/flyinghead/flycast/releases?per_page=100": json.dumps([release("v2.3.2", "2024-05-13T20:26:52Z"), release("v2.3", "2024-03-16T15:33:50Z", "flycast-2.3.apk")]),
    }
    got = flycast.newest(Tags(["v2.3", "v2.3.2"]), Http(transport=FakeWeb(pages)), tmp_path)
    assert (got.name, got.ref, got.commit) == ("v2.3", "refs/tags/v2.3", "v2.3-commit")


# --- the shipped stored scan and mapping ---------------------------------------------------------------


def test_the_shipped_facts():
    facts = Apps().stored("flycast").facts
    assert (facts.version, facts.build) == ("v2.7", Build("com.flycast.emulator", None, 35))
    assert [sum(key.file == file for key in facts.keys) for file in (CFG, PREFS, PAD)] == [145, 1, 46]
    assert set(facts.places) == {"arcade_saves", "bios", "data", "roms", "states", "vmus", CFG, PREFS, PAD}
    assert [entry.name for entry in facts.places["bios"].holds] == ["dc_boot.bin", "dc_bios.bin", "airlbios.zip", "awbios.zip", "f355bios.zip", "f355dlx.zip", "hod2bios.zip", "naomi.zip", "naomi2.zip", "segasp.zip"]
    assert not data_folder_moves(facts)  # so apps.flycast.data_folder is refused


def test_the_release_s_own_version_name_isnt_newer_than_the_mapping(tmp_path):
    def newer(name):
        dev = nova_device()
        dev.switch = "1"
        install(dev, flycast.PACK_ID, 35, name)
        b = bench(tmp_path / name, dev, [planned(tmp_path / name, "flycast", flycast.PACK_ID, target_sdk=35, permissions=())])
        return [note for note in b.step.plan(b.run, b.earlier).notes if "newer than its mapping" in note]

    assert newer("v2.7-1-g44e4c7b50") == []  # the v2.7 APK's, built one empty commit after the tag
    assert newer("v2.8-1-g0123abc") == ["flycast: v2.8-1-g0123abc is newer than its mapping (v2.7); written anyway"]


def test_dreamcast_and_naomi_each_get_their_own_folder_to_pick(tmp_path):
    def picks(name, *picked):
        dev = nova_device()
        dev.switch = "1"
        install(dev, flycast.PACK_ID, 35, "v2.7", uid=10200)
        dev.grant_table = "  * UID 10200 holds:\n" + "".join(f"    UriPermission{{3f2a {TREE}primary%3AROMs%2F{system} [user 0]}}\n" for system in picked)
        dev.remote_dirs |= {f"{STORAGE}/ROMs/{system}" for system in picked}
        config = "systems: {sega_dreamcast: {enabled: true}, sega_naomi: {enabled: true}}\n"
        b = bench(tmp_path / name, dev, [planned(tmp_path / name, "flycast", flycast.PACK_ID, target_sdk=35, permissions=())], config=config)
        return [line.split("pick ", 2)[-1] for line in b.step.plan(b.run, b.earlier).lines if line.startswith("  pick ")]

    dreamcast, naomi = (f"{STORAGE}/ROMs/{system} as flycast's roms folder" for system in ("dreamcast", "naomi"))
    assert picks("neither") == [dreamcast, naomi]
    assert picks("one", "naomi") == [dreamcast]
    assert picks("both", "dreamcast", "naomi") == []
