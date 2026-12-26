import pytest

from reap.appdata import Alternative, BiosFile, Condition, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, melonds, melondsfamily
from reap.scan.tree import DictTree
from tests.melonds_tree import (
    BIND_KEYS,
    CODE_KEYS,
    FILES,
    FRAGMENTS,
    GITHUB,
    GITHUB_KEYS,
    GITHUB_XML,
    PREFS,
    SCREEN_KEYS,
    XML,
)


def tree(files=None):
    files = FILES if files is None else files
    return DictTree(files)


def edit(path, old, new):
    files = dict(FILES)
    assert files[path].count(old) == 1, (path, old)
    files[path] = files[path].replace(old, new)
    return files


def without(*paths):
    return {path: text for path, text in FILES.items() if path not in paths}


def key(scan, name, file=PREFS):
    return next(k for k in scan.facts.keys if k.file == file and k.key == (name,))


def names(scan, file=PREFS):
    return {k.key[0] for k in scan.facts.keys if k.file == file}


class Tags:
    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


def test_the_scanner_is_registered():
    assert SCANNERS["melonds"] is melonds
    assert melonds.SOURCE == "https://github.com/rafaelvcaetano/melonDS-android.git"


def test_newest_is_the_highest_nnn_tag():
    release = melonds.newest(Tags(["2.0.1", "2.0.0", "beta-1.10.0", "alpha-0.5", "1.0.0", "nightly-release"]))
    assert (release.name, release.ref, release.commit) == ("2.0.1", "refs/tags/2.0.1", "2.0.1-commit")


def test_screen_keys_come_with_types_defaults_labels_and_values():
    scan = melonds.scan(tree())
    assert names(scan) == SCREEN_KEYS | CODE_KEYS
    theme = key(scan, "theme")
    assert (theme.type, theme.default, theme.label) == ("enum", "light", "Theme")
    assert theme.values == (("light", "Light"), ("dark", "Dark"), ("system", "System default"))
    assert key(scan, "use_rom_dir") == Key(PREFS, ("use_rom_dir",), "bool", "true", label="Save next to ROM file")
    assert key(scan, "rom_cache_max_size") == Key(PREFS, ("rom_cache_max_size",), "int", "3", label="Maximum ROM cache size")
    assert key(scan, "enable_rewind") == Key(PREFS, ("enable_rewind",), "bool", "false", label="Rewind")
    assert key(scan, "firmware_settings_nickname") == Key(PREFS, ("firmware_settings_nickname",), "string", "Player", label="Nickname", secret=True)
    assert key(scan, "firmware_settings_language").values == (("1", "English"), ("2", "French"), ("0", "Japanese"))
    assert key(scan, "bios_dir") == Key(PREFS, ("bios_dir",), "picker_uri", label="DS BIOS directory")
    assert key(scan, "internal_mac_address") == Key(PREFS, ("internal_mac_address",), "string", label="MAC address")
    assert scan.where[key_item(PREFS, ("theme",))] == f"{XML}pref_general.xml:6"
    assert scan.where[key_item(PREFS, ("github_check_for_updates",))] == f"{GITHUB_XML}pref_general_updates.xml:6"


def test_screens_are_found_from_the_main_screen_through_fragments_and_includes():
    scan = melonds.scan(tree())
    assert key(scan, "rewind_period").default == "10"  # pref_rewind, through ms_includedPrefScreen
    assert key(scan, "use_custom_bios").default == "false"  # pref_custom_firmware, through pref_system's app:fragment row
    assert key(scan, "github_check_for_updates").default == "true"  # pref_general_updates, through addPreferencesFromResource
    files = edit(XML + "pref_system.xml", 'android:fragment="me.magnum.melonds.ui.settings.fragments.FirmwarePreferencesFragment"', 'android:fragment="me.magnum.melonds.ui.settings.fragments.SystemPreferencesFragment"')
    assert key(melonds.scan(tree(files)), "firmware_settings_nickname").label is None  # unreached screen: only the repository's getter names it


def test_a_master_switch_fragment_may_name_no_screen_when_the_switch_includes_one():
    scan = melonds.scan(tree())
    assert key(scan, "rewind_period").default == "10"  # RewindPreferencesFragment names no R.xml; the switch includes pref_rewind
    # A keyed element whose fragment names no screen and makes no getter or setter call isn't that key's editor.
    files = edit(XML + "pref_general.xml", '            app:ms_includedPrefScreen="xml/pref_rewind" />', " />")
    with pytest.raises(ScanError, match=r"RewindPreferencesFragment\.kt: .*names no R\.xml screen"):
        melonds.scan(tree(files))


def test_a_fragment_naming_no_screen_is_a_scanner_problem():
    files = edit(FRAGMENTS + "RomsPreferencesFragment.kt", "setPreferencesFromResource(R.xml.pref_roms, rootKey)", "setPreferencesFromResource(screenFor(this), rootKey)")
    with pytest.raises(ScanError, match=r"RomsPreferencesFragment\.kt: .*names no R\.xml screen"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_general.xml", 'app:ms_includedPrefScreen="xml/pref_rewind"', 'app:ms_includedPrefScreen="pref_rewind"')
    with pytest.raises(ScanError, match="ms_includedPrefScreen"):
        melonds.scan(tree(files))


NO_SCREEN_FRAGMENT_KT = """\
package me.magnum.melonds.ui.settings.fragments

class {name} : Fragment() {{
    private fun current(sharedPreferences: SharedPreferences): String {{
        return {call}
    }}
}}
"""


def test_an_app_fragment_naming_no_screen_on_an_element_that_stores_nothing_is_a_scanner_problem():
    files = edit(FRAGMENTS + "CustomFirmwarePreferencesFragment.kt", "setPreferencesFromResource(R.xml.pref_custom_firmware, rootKey)", "setPreferencesFromResource(screenFor(this), rootKey)")
    with pytest.raises(ScanError, match=r"CustomFirmwarePreferencesFragment\.kt: .*names no R\.xml screen"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_general.xml", 'android:key="backup_settings"', 'android:key="backup_settings"\n            app:fragment="me.magnum.melonds.ui.settings.fragments.BackupFragment"')
    files[FRAGMENTS + "BackupFragment.kt"] = NO_SCREEN_FRAGMENT_KT.format(name="BackupFragment", call='sharedPreferences.getString("backup_location", null)!!')
    with pytest.raises(ScanError, match=r"BackupFragment\.kt: .*names no R\.xml screen"):  # it makes a call, but a keyed plain row stores nothing
        melonds.scan(tree(files))


def mac_editor(call):
    """internal_mac_address opened in its own editor, a fragment that names no screen and makes `call` (line 5)."""
    files = edit(
        XML + "pref_internal_firmware_settings.xml",
        'android:key="internal_mac_address"',
        'android:key="internal_mac_address"\n            app:fragment="me.magnum.melonds.ui.settings.fragments.MacAddressFragment"',
    )
    files[FRAGMENTS + "MacAddressFragment.kt"] = NO_SCREEN_FRAGMENT_KT.format(name="MacAddressFragment", call=call)
    return files


def test_a_keys_editor_fragment_is_read_as_a_code_file():
    scan = melonds.scan(tree(mac_editor('sharedPreferences.getString("internal_mac_address", "00:09:BF:00:00:00")!!')))
    assert key(scan, "internal_mac_address") == Key(PREFS, ("internal_mac_address",), "string", "00:09:BF:00:00:00", label="MAC address")
    with pytest.raises(ScanError, match=r"MacAddressFragment\.kt:5: internal_mac_address is read as int, but its screen stores string"):
        melonds.scan(tree(mac_editor('sharedPreferences.getInt("internal_mac_address", 0).toString()')))
    with pytest.raises(ScanError, match=r"MacAddressFragment\.kt:5: the key is macKey\(\), which isn't a string literal or constant"):
        melonds.scan(tree(mac_editor("sharedPreferences.getString(macKey(), null)!!")))


def test_an_unknown_preference_element_is_a_scanner_problem():
    files = edit(XML + "pref_system.xml", "<SwitchPreference\n            android:key=\"enable_jit\"", "<CheckBoxPreference\n            android:key=\"enable_jit\"")
    with pytest.raises(ScanError, match=r"pref_system\.xml: a CheckBoxPreference element"):
        melonds.scan(tree(files))


def test_a_plain_preference_row_stores_nothing():
    scan = melonds.scan(tree())
    assert "backup_settings" not in names(scan) and "rom_cache_clear" not in names(scan)
    files = edit(XML + "pref_roms.xml", 'android:key="rom_cache_clear"', 'android:key="rom_cache_clear"\n            android:defaultValue="1"')
    with pytest.raises(ScanError, match="rom_cache_clear is a plain Preference with a default"):
        melonds.scan(tree(files))


def test_an_unresolved_string_or_array_is_a_scanner_problem():
    with pytest.raises(ScanError, match="no string jit"):
        melonds.scan(tree(edit(melonds.STRINGS, '<string name="jit">JIT</string>\n', "")))
    with pytest.raises(ScanError, match="no array theme_values"):
        melonds.scan(tree(edit(melonds.ARRAYS, 'name="theme_values"', 'name="theme_choices"')))


def test_an_enum_whose_values_and_labels_disagree_is_a_scanner_problem():
    with pytest.raises(ScanError, match="save_state_location has 3 values and 2 labels"):
        melonds.scan(tree(edit(melonds.STRINGS, "        <item>Internal directory</item>\n", "")))
    with pytest.raises(ScanError, match="save_state_location's default 'cloud' isn't one of its values"):
        melonds.scan(tree(edit(XML + "pref_save_files.xml", 'android:defaultValue="save_dir"', 'android:defaultValue="cloud"')))


def test_a_key_declared_on_two_screens_is_a_scanner_problem():
    files = edit(XML + "pref_rewind.xml", 'android:key="rewind_period"', 'android:key="enable_jit"')
    with pytest.raises(ScanError, match="enable_jit is declared on two screens"):
        melonds.scan(tree(files))


def test_code_only_keys_with_types_and_code_defaults():
    scan = melonds.scan(tree())
    assert key(scan, "rom_sorting_mode") == Key(PREFS, ("rom_sorting_mode",), "string", "alphabetically")
    assert key(scan, "rom_sorting_order") == Key(PREFS, ("rom_sorting_order",), "string")
    assert key(scan, "input_layout_id") == Key(PREFS, ("input_layout_id",), "string")
    assert key(scan, "last_version") == Key(PREFS, ("last_version",), "int", "6")
    assert key(scan, "ra_hash_library_last_updated") == Key(PREFS, ("ra_hash_library_last_updated",), "int", "0")
    assert key(scan, "ra_token") == Key(PREFS, ("ra_token",), "string", secret=True)
    assert scan.where[key_item(PREFS, ("last_version",))] == f"{melonds.MIGRATOR}:6"


def test_the_github_preferences_file_and_its_keys():
    scan = melonds.scan(tree())
    assert names(scan, GITHUB) == GITHUB_KEYS
    assert key(scan, "github_check_for_updates", GITHUB) == Key(GITHUB, ("github_check_for_updates",), "bool", "true")
    assert key(scan, "github_updates_last_check", GITHUB) == Key(GITHUB, ("github_updates_last_check",), "int", "-1")
    assert key(scan, "github_updates_skip_version", GITHUB) == Key(GITHUB, ("github_updates_skip_version",), "string")
    assert scan.facts.places[GITHUB] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{GITHUB}"),))


def test_every_call_on_a_line_is_read():
    files = edit(
        melonds.REPOSITORY,
        'preferences.getString("rom_sorting_mode", "alphabetically")!!',
        '(preferences.getString("rom_sorting_mode", "alphabetically") ?: preferences.getString("old_sorting_mode", "by_name"))!!',
    )
    scan = melonds.scan(tree(files))
    assert key(scan, "rom_sorting_mode") == Key(PREFS, ("rom_sorting_mode",), "string", "alphabetically")  # its own default, not the line's tail
    assert key(scan, "old_sorting_mode") == Key(PREFS, ("old_sorting_mode",), "string", "by_name")
    assert scan.where[key_item(PREFS, ("old_sorting_mode",))] == f"{melonds.REPOSITORY}:82"


def test_a_float_call_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getString("input_layout_id", null)', 'preferences.getFloat("speed_factor", 1.0f)')
    with pytest.raises(ScanError, match=r'SharedPreferencesSettingsRepository\.kt:131: getFloat names "speed_factor", a Float key, which this scanner doesn\'t type'):
        melonds.scan(tree(files))


def test_a_code_type_that_disagrees_with_the_screen_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getString("theme", "light")!!', 'preferences.getInt("theme", 1)')
    with pytest.raises(ScanError, match="theme is read as int, but its screen stores enum"):
        melonds.scan(tree(files))
    files = edit(melonds.RA_AUTH, "sharedPreferences.getString(TOKEN_KEY, null)", "sharedPreferences.getInt(TOKEN_KEY, 0)")
    with pytest.raises(ScanError, match="ra_token is read as int and elsewhere as string"):
        melonds.scan(tree(files))


def test_secrets():
    scan = melonds.scan(tree())
    assert {k.key[0] for k in scan.facts.keys if k.secret} == {"ra_token", "ra_username", "firmware_settings_nickname"}
    assert melonds.is_secret("ra_token") and not melonds.is_secret("internal_mac_address")


def test_a_moved_default_preferences_file_is_a_scanner_problem():
    files = edit(melonds.APP_MODULE, "PreferenceManager.getDefaultSharedPreferences(context)", 'context.getSharedPreferences("settings", Context.MODE_PRIVATE)')
    with pytest.raises(ScanError, match="AppModule.kt: the preferences provider no longer has"):
        melonds.scan(tree(files))
    files = edit(melonds.GITHUB_MODULE, '"preferences-github", Context.MODE_PRIVATE', "name, Context.MODE_PRIVATE")
    with pytest.raises(ScanError, match="GitHubProdModule.kt: no getSharedPreferences"):
        melonds.scan(tree(files))


def test_the_rom_folder_is_picked_and_kept_in_the_grant_table():
    scan = melonds.scan(tree())
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    assert scan.where[place_item("roms")] == f"{XML}pref_roms.xml:6"


def test_a_picker_that_no_longer_persists_its_grant_is_a_scanner_problem():
    files = edit(melonds.PERMISSIONS, "context.contentResolver.takePersistableUriPermission(directoryUri, flags)", "grants.add(directoryUri)")
    with pytest.raises(ScanError, match="UriPermissionManager.kt: the grant no longer has"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_roms.xml", 'app:persistPermissions="true"', 'app:persistPermissions="false"')
    with pytest.raises(ScanError, match="rom_search_dirs isn't a directory pick with persistPermissions"):
        melonds.scan(tree(files))


def test_saves_beside_scanned_roms_with_the_fallback_and_the_switch_then_pick_mover():
    scan = melonds.scan(tree())
    assert scan.facts.places["saves"] == Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=(Condition(PREFS, ("use_rom_dir",), "false"),)),),
    )
    assert scan.where[place_item("saves")] == f"{melonds.REPOSITORY}:104"


def test_a_changed_saves_rule_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, "if (rom.parentTreeUri != null) {", "if (rom.parentTreeUri != null && saveNextToRomFile()) {")
    with pytest.raises(ScanError, match="the saves rule no longer has"):
        melonds.scan(tree(files))
    files = edit(melonds.ROMS_REPOSITORY, "getRomFromUri(uri, null)", "getRomFromUri(uri, uri.parent)")
    with pytest.raises(ScanError, match="a ROM opened by URI no longer has"):
        melonds.scan(tree(files))
    files = edit(XML + "pref_save_files.xml", 'android:dependency="use_rom_dir"\n', "")
    with pytest.raises(ScanError, match="sram_dir no longer depends on use_rom_dir"):
        melonds.scan(tree(files))


def test_a_saves_rom_branch_that_no_longer_returns_the_roms_folder_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, "                getRomParentDirectory(rom)\n", "                getRomSearchRoot(rom)\n")
    with pytest.raises(ScanError, match=r"SharedPreferencesSettingsRepository\.kt:105: the saves rule's ROM branch no longer returns getRomParentDirectory\(rom\)"):
        melonds.scan(tree(files))
    files = edit(melonds.REPOSITORY, "uriHandler.getUriTreeDocument(rom.parentTreeUri)?.uri", "uriHandler.getUriTreeDocument(romSearchRoot(rom))?.uri")
    with pytest.raises(ScanError, match="the saves rule no longer has 'uriHandler.getUriTreeDocument"):
        melonds.scan(tree(files))


def test_a_saves_pick_that_no_longer_persists_its_grant_is_a_scanner_problem():
    files = edit(XML + "pref_save_files.xml", 'app:persistPermissions="true"', 'app:persistPermissions="false"')
    with pytest.raises(ScanError, match=r"pref_save_files\.xml: sram_dir isn't a directory pick with persistPermissions"):
        melonds.scan(tree(files))


def test_states_follow_saves_and_move_by_a_preference():
    scan = melonds.scan(tree())
    assert scan.facts.places["states"] == Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))
    assert scan.where[place_item("states")] == f"{melonds.REPOSITORY}:115"


def test_a_states_default_that_disagrees_with_the_screen_is_a_scanner_problem():
    files = edit(XML + "pref_save_files.xml", 'android:defaultValue="save_dir"', 'android:defaultValue="rom_dir"')
    with pytest.raises(ScanError, match="the states rule defaults to save_dir, but the screen's default is 'rom_dir'"):
        melonds.scan(tree(files))


def test_the_two_bios_folders_with_what_they_hold_and_the_dsi_marker():
    scan = melonds.scan(tree())
    picker = (Mover("picker", kept="grant"),)
    assert scan.facts.places["bios_ds"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=picker,
        holds=(BiosFile("bios7.bin", (0x4000,)), BiosFile("bios9.bin", (0x1000,)), BiosFile("firmware.bin", (0x20000, 0x40000, 0x80000))),
    )
    assert scan.facts.places["bios_dsi"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=picker, marker="nand.bin",
        holds=(BiosFile("bios7.bin", (0x10000,)), BiosFile("bios9.bin", (0x10000,)), BiosFile("firmware.bin", (0x20000,)), BiosFile("nand.bin")),
    )
    assert scan.where[place_item("bios_ds")] == f"{melonds.VERIFIER}:51"
    assert scan.where[place_item("bios_dsi")] == f"{melonds.VERIFIER}:56"


def test_a_bios_file_function_with_no_size_rule_is_a_scanner_problem():
    files = edit(melonds.VERIFIER, 'return getBiosFileStatus(configurationDir, "bios9.bin", 0x1000.toLong())', 'return getBiosFileStatus(configurationDir, "bios9.bin", expectedSize)')
    with pytest.raises(ScanError, match="getDSBios9Status has no size rule and no isFile check"):
        melonds.scan(tree(files))
    files = edit(melonds.VERIFIER, '"nand.bin" to this::getDSiNandStatus', '"nand.bin" to this::getDSiFirmwareStatus')
    with pytest.raises(ScanError, match=r"getDSiFirmwareStatus checks \['firmware.bin'\], not nand.bin"):
        melonds.scan(tree(files))
    files = edit(melonds.VERIFIER, "            ConsoleType.DSi -> mapOf(", "            ConsoleType.DSi -> emptyMap<String, (DocumentFile) -> ConfigurationDirResult.FileStatus>()\n            ConsoleType.GBA -> mapOf(")
    with pytest.raises(ScanError, match="BIOS tables for"):
        melonds.scan(tree(files))


def test_a_bios_picker_without_a_console_is_a_scanner_problem():
    files = edit(XML + "pref_custom_firmware.xml", 'app:consoleType="dsi"', 'app:consoleType="3ds"')
    with pytest.raises(ScanError, match="no screen picks the DSi BIOS folder"):
        melonds.scan(tree(files))


def test_a_picked_folder_with_a_default_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getStringSet("bios_dir", null)', 'preferences.getStringSet("bios_dir", setOf(defaultBiosDirectory()))')
    with pytest.raises(ScanError, match=r"SharedPreferencesSettingsRepository\.kt: the DS BIOS folder's getter no longer has"):
        melonds.scan(tree(files))


BINDS = melondsfamily.BINDS


def test_the_binds_file_is_a_private_place_with_a_key_for_each_input():
    scan = melonds.scan(tree())
    assert scan.facts.places[BINDS] == Place("file", format="melonds_binds", keys_from="own", at=(Alternative("private", f"files/{BINDS}"),))
    assert names(scan, BINDS) == BIND_KEYS
    assert {k for k in scan.facts.keys if k.file == BINDS} == {
        Key(BINDS, ("A",), "binding", "97", label="A"),
        Key(BINDS, ("B",), "binding", "96", label="B"),
        Key(BINDS, ("X",), "binding", "100", label="X"),
        Key(BINDS, ("Y",), "binding", "99", label="Y"),
        Key(BINDS, ("LEFT",), "binding", "15-,0-", label="Left"),
        Key(BINDS, ("RIGHT",), "binding", "15+,0+", label="Right"),
        Key(BINDS, ("UP",), "binding", "16-,1-", label="Up"),
        Key(BINDS, ("DOWN",), "binding", "16+,1+", label="Down"),
        Key(BINDS, ("L",), "binding", "102", label="L"),
        Key(BINDS, ("R",), "binding", "103", label="R"),
        Key(BINDS, ("START",), "binding", "108", label="Start"),
        Key(BINDS, ("SELECT",), "binding", "109", label="Select"),
        Key(BINDS, ("PAUSE",), "binding", "110", label="Pause"),
        Key(BINDS, ("HINGE",), "binding", "none", label="Toggle Lid"),
        Key(BINDS, ("FAST_FORWARD",), "binding", "none", label="Fast Forward (Toggle)"),
        Key(BINDS, ("MICROPHONE",), "binding", "none", label="Toggle Microphone"),
        Key(BINDS, ("RESET",), "binding", "none", label="Reset"),  # its text is another's name, @string/reset
        Key(BINDS, ("SWAP_SCREENS",), "binding", "none", label="Swap Screens"),
        Key(BINDS, ("QUICK_SAVE",), "binding", "none", label="Quick Save"),
        Key(BINDS, ("QUICK_LOAD",), "binding", "none", label="Quick Load"),
        Key(BINDS, ("REWIND",), "binding", "none", label="Rewind"),
    }
    assert scan.where[place_item(BINDS)] == f"{melonds.REPOSITORY}:10"
    assert scan.where[key_item(BINDS, ("B",))] == f"{melondsfamily.DEFAULT_BINDS}:14, {melondsfamily.INPUT_SCREEN}:14"  # the default, then the label
    assert scan.where[key_item(BINDS, ("REWIND",))] == f"{melondsfamily.CONTROLLER_CONFIGURATION}:26, {melondsfamily.INPUT_SCREEN}:33"  # no default bind


FILES_DIR = "File(context.filesDir, CONTROLLER_CONFIG_FILE)"
A_BIND = "InputConfig(Input.A, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_B)),"


@pytest.mark.parametrize("path, old, new, problem", [
    # where the file is, and what the app has without it
    (melonds.REPOSITORY, '"controller_config.json"', '"binds.json"', ": the binds file's name no longer has the line "),
    (melonds.REPOSITORY, FILES_DIR, "File(context.getExternalFilesDir(null), CONTROLLER_CONFIG_FILE)", ":16: the binds are read another way than this scanner knows: "),
    (melonds.REPOSITORY, "controllerConfigurationFactory.buildDefaultControllerConfiguration()", "shippedConfiguration(context)", ":22: the binds are read another way than this scanner knows: "),
    (melonds.REPOSITORY, "MutableStateFlow(initialConfiguration)", "MutableStateFlow(initialConfiguration.adapted())", ":25: the binds are read another way than this scanner knows: "),
    (melonds.REPOSITORY, "private val controllerConfiguration by lazy {", "private val controllerConfiguration by lazy(lock) {", ": how the binds are read no longer has the line "),
    (melondsfamily.INPUT_CONFIG_DTO, '@SerialName("input") val input: Input,', '@SerialName("input") val input: InputDto,', ": an input's name in the binds file no longer has the line "),
    (melondsfamily.MELON_MODULE, "DefaultControllerConfigurationFactory()", "DeviceControllerConfigurationFactory()", ": the class with the default binds no longer has the line "),
    (melondsfamily.CONTROLLER_CONFIGURATION, "?: InputConfig(input)", "?: fallback(input)", ": an input the default binds leave out no longer has the line "),
    (melondsfamily.CONTROLLER_CONFIGURATION, "configurableInput.map { input ->", "allInputs.map { input ->", ": the inputs a map has no longer has the line "),
    (melondsfamily.INPUT_CONFIG, "val assignment: Assignment = Assignment.None,", "val assignment: Assignment = Assignment.Key(null, 0),", ": an input with no bind no longer has the line "),
    (melondsfamily.INPUT_CONFIG, "val altAssignment: Assignment = Assignment.None,", "val altAssignment: Assignment = assignment,", ": an input with no second bind no longer has the line "),
    (melondsfamily.INPUT_SCREEN, "getInputName(config.input)", "nameOf(config.input)", ": the inputs' names on the screen no longer has the line "),
    # the inputs
    (melondsfamily.CONTROLLER_CONFIGURATION, "configurableInput = listOf(", "configurableInput = inputs(", ": configurableInput isn't one list of inputs this scanner reads"),
    (melondsfamily.CONTROLLER_CONFIGURATION, "            Input.B,\n", "            Input.B,\n            *extra,\n", ":8: configurableInput has an entry this scanner doesn't read: *extra"),
    (melondsfamily.CONTROLLER_CONFIGURATION, "            Input.B,\n", "            Input.B,\n            Input.B,\n", ":8: configurableInput has B twice"),
    # the default binds
    (melondsfamily.DEFAULT_BINDS, "return ControllerConfiguration(inputList)", "return ControllerConfiguration(inputList.reversed())", ": buildDefaultControllerConfiguration isn't one list of binds this scanner reads"),
    (melondsfamily.DEFAULT_BINDS, "        val inputList", "        if (isThor()) return thor()\n        val inputList", ": buildDefaultControllerConfiguration isn't one list of binds this scanner reads"),
    (melondsfamily.DEFAULT_BINDS, "val inputList = listOf(", "val inputList = binds(", ": buildDefaultControllerConfiguration isn't one list of binds this scanner reads"),
    (melondsfamily.DEFAULT_BINDS, A_BIND, A_BIND + "\n            " + A_BIND, ":14: the default binds have A twice"),
    (melondsfamily.DEFAULT_BINDS, A_BIND, "keyBind(Input.A),", ":13: the default binds have an entry this scanner doesn't read: keyBind(Input.A)"),
    (melondsfamily.DEFAULT_BINDS, A_BIND, "InputConfig(Input.A),", ":13: the default binds have an entry this scanner doesn't read: InputConfig(Input.A)"),
    (melondsfamily.DEFAULT_BINDS, "Key(null, KeyEvent.KEYCODE_BUTTON_B)", "Key(1, KeyEvent.KEYCODE_BUTTON_B)", ":13: A's default is a bind this scanner doesn't read: InputConfig.Assignment.Key(1, KeyEvent.KEYCODE_BUTTON_B)"),
    (melondsfamily.DEFAULT_BINDS, "KEYCODE_BUTTON_B", "KEYCODE_ASSIST", ":13: A's default is ASSIST, whose number this scanner doesn't know"),
    (melondsfamily.DEFAULT_BINDS, "AXIS_X, InputConfig.Assignment.Axis.Direction.NEGATIVE", "AXIS_TILT, InputConfig.Assignment.Axis.Direction.NEGATIVE", ":17: LEFT's default is TILT, whose number this scanner doesn't know"),
    # the names
    (melondsfamily.INPUT_SCREEN, "        Input.B -> R.string.input_b\n", "", ": getInputName has nothing for B"),
    (melondsfamily.INPUT_SCREEN, "        Input.B -> R.string.input_b\n", "        Input.B -> R.string.input_b\n        Input.B -> R.string.input_a\n", ":15: getInputName has B twice"),
    (melondsfamily.INPUT_SCREEN, "Input.B -> R.string.input_b", "Input.B -> nameOf(input)", ":14: getInputName has a line this scanner doesn't read: Input.B -> nameOf(input)"),
    (melondsfamily.INPUT_SCREEN, "return stringResource(resource)", "return stringResource(resource).uppercase()", ": getInputName isn't one list of names this scanner reads"),
    (melonds.STRINGS, 'name="input_b"', 'name="input_bee"', f": no string input_b, which {melondsfamily.INPUT_SCREEN} refers to"),
    (melonds.STRINGS, '<string name="reset">Reset<', '<string name="reset">@string/input_reset<', ": input_reset names itself"),
    (melonds.STRINGS, '<string name="reset">Reset<', '<string name="reset">Reset %1$s<', ":31: reset is a text this scanner doesn't read: Reset %1$s"),
])
def test_binds_this_scanner_cant_read_are_a_scanner_problem(path, old, new, problem):
    with pytest.raises(ScanError) as caught:
        melonds.scan(tree(edit(path, old, new)))
    said = str(caught.value)
    assert said.startswith(path + problem) if problem.endswith(" ") else said == path + problem


def test_the_lists_of_inputs_binds_and_names_have_to_agree():
    files = edit(melondsfamily.CONTROLLER_CONFIGURATION, "            Input.B,\n", "")
    with pytest.raises(ScanError, match=r"DefaultControllerConfigurationFactory\.kt:14: the default binds have B, which configurableInput doesn't"):
        melonds.scan(tree(files))
    files = edit(melondsfamily.CONTROLLER_CONFIGURATION, "            Input.B,\n", "            Input.B,\n            Input.LAYOUT,\n")
    with pytest.raises(ScanError, match=r"InputSetupScreen\.kt: getInputName has nothing for LAYOUT"):
        melonds.scan(tree(files))


def test_build_version_and_input():
    scan = melonds.scan(tree())
    assert (scan.facts.build.package, scan.facts.build.flavor, scan.facts.build.target_sdk) == ("me.magnum.melonds", "gitHubProd", 36)
    assert scan.facts.version == "2.0.1"
    assert scan.facts.input == Input("by_keycode", None)
    assert scan.where["build"] == f"{melonds.GRADLE}:9"
    assert scan.where["version"] == f"{melonds.APP_CONFIG}:8"
    assert scan.where["input"] == f"{melonds.INPUT_PROCESSOR}:5"


def test_a_release_built_from_another_variant_is_a_scanner_problem():
    files = edit(melonds.WORKFLOW, ":app:assembleGitHubProdRelease", ":app:assembleGitHubNightlyRelease")
    with pytest.raises(ScanError, match="the release is built from gitHubNightly, playStoreProd, not gitHubProd"):
        melonds.scan(tree(files))
    files = edit(melonds.GRADLE, 'create("prod")', 'create("production")')
    with pytest.raises(ScanError, match=r"the product flavors no longer has 'create\(\"prod\"\)'"):
        melonds.scan(tree(files))


def test_an_application_id_suffix_on_the_released_variant_is_a_scanner_problem():
    assert melonds.scan(tree()).facts.build.package == "me.magnum.melonds"  # nightly's and debug's suffixes aren't the release's
    files = edit(melonds.GRADLE, '            dimension = "build"\n            isDefault = true\n', '            dimension = "build"\n            isDefault = true\n            applicationIdSuffix = ".prod"\n')
    with pytest.raises(ScanError, match=r"build\.gradle\.kts:36: the released variant has an applicationIdSuffix, so the package isn't applicationId"):
        melonds.scan(tree(files))
    files = edit(melonds.GRADLE, "            isMinifyEnabled = true\n", '            isMinifyEnabled = true\n            applicationIdSuffix = ".release"\n')
    with pytest.raises(ScanError, match=r"build\.gradle\.kts:18: the released variant has an applicationIdSuffix"):
        melonds.scan(tree(files))


def test_an_unresolved_target_sdk_is_a_scanner_problem():
    files = edit(melonds.APP_CONFIG, "const val compileSdkVersion = 36", "const val compileSdkVersion = latestSdk()")
    with pytest.raises(ScanError, match="can't resolve"):
        melonds.scan(tree(files))
    files = edit(melonds.GRADLE, "        targetSdk = AppConfig.targetSdkVersion\n", "")
    with pytest.raises(ScanError, match="defaultConfig has no applicationId or no targetSdk"):
        melonds.scan(tree(files))


def test_an_unhandled_input_processor_is_a_scanner_problem():
    files = edit(melonds.INPUT_PROCESSOR, "controllerConfiguration.keyToInput(keyEvent.keyCode)", "controllerConfiguration.keyToInput(keyEvent.deviceId, keyEvent.keyCode)")
    with pytest.raises(ScanError, match="InputProcessor.kt: the key handler no longer has"):
        melonds.scan(tree(files))


def test_a_missing_file_is_a_scanner_problem():
    with pytest.raises(ScanError, match="SramProvider.kt isn't in the source"):
        melonds.scan(tree(without(melonds.SRAM)))
    with pytest.raises(ScanError, match=r"pref_save_files\.xml: no such screen"):
        melonds.scan(tree(without(XML + "pref_save_files.xml")))


def test_where_covers_every_fact():
    scan = melonds.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(k.file, k.key) for k in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.keys) == 48 and len(scan.facts.places) == 8


def test_the_whole_commit_is_fetched_before_the_first_read():
    fetches = []

    class Recording(DictTree):
        def fetch(self, paths):
            fetches.append((list(paths), len(self.reads)))

    recording = Recording(FILES)
    melonds.scan(recording)
    assert fetches[0] == (recording.paths(), 0)


def test_the_sweep_is_quiet_and_a_new_class_touching_preferences_is_a_scanner_problem():
    melonds.scan(tree())
    for entry in melonds.SPEC.unread:
        assert "sharedpreferences" in FILES[entry.path].lower(), entry.path
    files = dict(FILES)
    files[melondsfamily.PKG + "impl/NewStore.kt"] = "class NewStore(private val preferences: SharedPreferences)\n"
    with pytest.raises(ScanError, match=r"impl/NewStore\.kt:1 touches sharedpreferences"):
        melonds.scan(tree(files))
