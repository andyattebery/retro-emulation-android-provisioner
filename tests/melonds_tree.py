"""The made-up melonDS-android tree the scanner tests read: every file melonDS's scanner names, in the shape of
the real source at 2.0.1, and one stub file in each other module the build includes, for the sweep. WatermelonDS's
tests overlay it with the fork's files."""

from reap.scan.apps import melonds, melondsfamily

PREFS = "me.magnum.melonds_preferences.xml"
GITHUB = "preferences-github.xml"
XML = "app/src/main/res/xml/"
GITHUB_XML = "app/src/gitHub/res/xml/"
FRAGMENTS = "app/src/main/java/me/magnum/melonds/ui/settings/fragments/"
PREFERENCES = "app/src/main/java/me/magnum/melonds/ui/settings/preferences/"

APP_CONFIG_KT = """\
object AppConfig {
    const val compileSdkVersion = 36
    const val targetSdkVersion = compileSdkVersion
    const val minSdkVersion = 24
    const val ndkVersion = "28.0.13004108"

    const val versionCode = 40
    const val versionName = "2.0.1"
}
"""

GRADLE_KTS = """\
plugins {
    id("com.android.application")
}

android {
    namespace = "me.magnum.melonds"
    compileSdk = AppConfig.compileSdkVersion
    defaultConfig {
        applicationId = "me.magnum.melonds"
        minSdk = AppConfig.minSdkVersion
        targetSdk = AppConfig.targetSdkVersion
        versionCode = AppConfig.versionCode
        versionName = AppConfig.versionName
    }
    buildTypes {
        getByName("release") {
            isMinifyEnabled = true
        }
        getByName("debug") {
            applicationIdSuffix = ".dev"
        }
    }
    flavorDimensions.add("version")
    flavorDimensions.add("build")
    productFlavors {
        create("playStore") {
            dimension = "version"
        }
        create("gitHub") {
            dimension = "version"
            isDefault = true
        }
        create("prod") {
            dimension = "build"
            isDefault = true
        }
        create("nightly") {
            dimension = "build"
            applicationIdSuffix = ".nightly"
        }
    }
}
"""

WORKFLOW = """\
      - name: Build
        run: |
          chmod +x ./gradlew
          ./gradlew :app:assembleGitHubProdRelease
      - name: Create GitHub Release
        with:
          artifacts: app/build/outputs/apk/gitHubProd/release/app-gitHub-prod-release.apk

  playstore-release:
    steps:
      - name: Build
        run: |
          ./gradlew :app:assemblePlayStoreProdRelease
      - name: Create Play Store Release
        with:
          releaseFiles: app/build/outputs/apk/playStoreProd/release/app-playStore-prod-release.apk
"""

SETTINGS_KTS = 'enableFeaturePreview("TYPESAFE_PROJECT_ACCESSORS")\n\ninclude(":app")\ninclude(":common")\ninclude(":masterswitch")\ninclude(":rcheevos-api")\n'

HEAD = """\
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen
        xmlns:android="http://schemas.android.com/apk/res/android"
        xmlns:app="http://schemas.android.com/apk/res-auto">
"""

PREF_MAIN = HEAD + """\
    <Preference
            android:title="@string/category_general"
            android:fragment="me.magnum.melonds.ui.settings.fragments.GeneralPreferencesFragment" />
    <Preference
            android:title="@string/category_roms"
            android:fragment="me.magnum.melonds.ui.settings.fragments.RomsPreferencesFragment" />
    <Preference
            android:title="@string/category_save_files"
            android:fragment="me.magnum.melonds.ui.settings.fragments.SaveFilesPreferencesFragment" />
    <Preference
            android:title="@string/category_system"
            android:fragment="me.magnum.melonds.ui.settings.fragments.SystemPreferencesFragment" />
</PreferenceScreen>
"""

PREF_GENERAL = HEAD + """\
    <ListPreference
            android:key="theme"
            android:title="@string/theme"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/theme_options"
            android:entryValues="@array/theme_values"
            android:defaultValue="light" />

    <com.smp.masterswitchpreference.MasterSwitchPreference
            android:key="enable_rewind"
            android:title="@string/rewind"
            app:iconSpaceReserved="false"
            android:fragment="me.magnum.melonds.ui.settings.fragments.RewindPreferencesFragment"
            android:defaultValue="false"
            app:ms_includedPrefScreen="xml/pref_rewind" />

    <Preference
            android:key="backup_settings"
            android:title="@string/backup_settings"
            app:isPreferenceVisible="@bool/settings_backup_restore_enabled"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
"""

PREF_REWIND = HEAD + """\
    <SeekBarPreference
            android:key="rewind_period"
            android:title="@string/rewind_period"
            app:iconSpaceReserved="false"
            android:defaultValue="10"
            app:min="1"
            android:max="60" />
</PreferenceScreen>
"""

PREF_ROMS = HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="rom_search_dirs"
            android:title="@string/rom_search_directory"
            app:iconSpaceReserved="false"
            app:selection="multi"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <SeekBarPreference
            android:key="rom_cache_max_size"
            android:title="@string/max_rom_cache_size"
            app:iconSpaceReserved="false"
            android:defaultValue="3"
            app:min="0"
            android:max="6" />

    <Preference
            android:key="rom_cache_clear"
            android:title="@string/clear_extracted_rom_cache"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
"""

PREF_SAVE_FILES = HEAD + """\
    <SwitchPreference
            android:key="use_rom_dir"
            android:title="@string/save_next_rom"
            app:iconSpaceReserved="false"
            android:defaultValue="true"
            android:disableDependentsState="true" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="sram_dir"
            android:title="@string/save_file_directory"
            android:dependency="use_rom_dir"
            app:iconSpaceReserved="false"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <ListPreference
            android:key="save_state_location"
            android:title="@string/save_state_location"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/save_state_locations"
            android:entryValues="@array/save_state_location_values"
            android:defaultValue="save_dir" />
</PreferenceScreen>
"""

PREF_SYSTEM = HEAD + """\
    <SwitchPreference
            android:key="enable_jit"
            android:title="@string/jit"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />

    <Preference
            android:title="@string/custom_firmware"
            app:fragment="me.magnum.melonds.ui.settings.fragments.CustomFirmwarePreferencesFragment" />

    <Preference
            android:title="@string/internal_firmware_settings"
            android:fragment="me.magnum.melonds.ui.settings.fragments.FirmwarePreferencesFragment" />
</PreferenceScreen>
"""

PREF_CUSTOM_FIRMWARE = HEAD + """\
    <SwitchPreference
            android:key="use_custom_bios"
            android:title="@string/use_custom_bios"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="bios_dir"
            android:title="@string/bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="ds" />

    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="dsi_bios_dir"
            android:title="@string/dsi_bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="dsi" />
</PreferenceScreen>
"""

PREF_FIRMWARE = HEAD + """\
    <EditTextPreference
            android:key="firmware_settings_nickname"
            android:title="@string/firmware_nickname"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:defaultValue="Player" />

    <ListPreference
            android:key="firmware_settings_language"
            android:title="@string/firmware_language"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/firmware_settings_language_options"
            android:entryValues="@array/firmware_settings_language_values"
            android:defaultValue="1" />

    <me.magnum.melonds.ui.settings.preferences.FirmwareColourPickerPreference
            android:key="firmware_settings_colour"
            android:title="@string/firmware_favourite_colour"
            app:iconSpaceReserved="false" />

    <me.magnum.melonds.ui.settings.preferences.MacAddressPreference
            android:key="internal_mac_address"
            android:title="@string/mac_address"
            app:iconSpaceReserved="false"/>
</PreferenceScreen>
"""

PREF_UPDATES_MAIN = """\
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen>
    <!-- Empty on purpose since not all builds have update options -->
</PreferenceScreen>
"""

PREF_UPDATES_GITHUB = HEAD + """\
    <SwitchPreference
        android:key="github_check_for_updates"
        android:title="@string/check_for_updates"
        app:iconSpaceReserved="false"
        android:defaultValue="true" />
</PreferenceScreen>
"""

# A file the scanners list as unread holds the sweep's marker: a stub where the tree has no fixture for it, and
# in a fragment the line a real one marks with.
MARKED = "package me.magnum.melonds\n\nclass Stub(private val preferences: SharedPreferences)\n"
LISTENER = "        preferenceManager.sharedPreferences?.registerOnSharedPreferenceChangeListener(this)\n"


def fragment(name, screen, extra=""):
    return f"""\
package me.magnum.melonds.ui.settings.fragments

class {name} : PreferenceFragmentCompat() {{
    override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {{
        setPreferencesFromResource(R.xml.{screen}, rootKey)
{extra}    }}
}}
"""


REWIND_FRAGMENT_KT = """\
package me.magnum.melonds.ui.settings.fragments

class RewindPreferencesFragment : MasterSwitchPreferenceFragment(), PreferenceFragmentTitleProvider {
    override fun getTitle() = getString(R.string.rewind)
}
"""

ARRAYS_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string-array name="theme_values">
        <item>light</item>
        <item>dark</item>
        <item>system</item>
    </string-array>
    <string-array name="save_state_location_values">
        <item>save_dir</item>
        <item>rom_dir</item>
        <item>internal_dir</item>
    </string-array>
    <string-array name="firmware_settings_language_values">
        <item>1</item>
        <item>2</item>
        <item>0</item>
    </string-array>
</resources>
"""

STRINGS_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="theme">Theme</string>
    <string name="rewind">Rewind</string>
    <string name="rewind_period">Rewind period</string>
    <string name="backup_settings">Backup settings</string>
    <string name="rom_search_directory">ROM search directory</string>
    <string name="max_rom_cache_size">Maximum ROM cache size</string>
    <string name="clear_extracted_rom_cache">Clear extracted ROM cache</string>
    <string name="save_next_rom">Save next to ROM file</string>
    <string name="save_file_directory">Save file directory</string>
    <string name="save_state_location">Save state location</string>
    <string name="jit">JIT</string>
    <string name="use_custom_bios">Use custom BIOS/firmware</string>
    <string name="bios_directory">DS BIOS directory</string>
    <string name="dsi_bios_directory">DSi BIOS directory</string>
    <string name="firmware_nickname">Nickname</string>
    <string name="firmware_language">Language</string>
    <string name="firmware_favourite_colour">Favourite colour</string>
    <string name="mac_address">MAC address</string>
    <string name="check_for_updates">Check for updates</string>
    <string name="theme_option_light">Light</string>
    <string name="theme_option_dark">Dark</string>
    <string name="theme_option_system_default">System default</string>
    <string name="category_general">General</string>
    <string name="category_roms">ROMs</string>
    <string name="category_save_files">Save files</string>
    <string name="category_system">System</string>
    <string name="custom_firmware">Custom firmware</string>
    <string name="internal_firmware_settings">Internal firmware settings</string>
    <string name="reset">Reset</string>
    <string name="input_a">A</string>
    <string name="input_b">B</string>
    <string name="input_x">X</string>
    <string name="input_y">Y</string>
    <string name="input_left">Left</string>
    <string name="input_right">Right</string>
    <string name="input_up">Up</string>
    <string name="input_down">Down</string>
    <string name="input_l">L</string>
    <string name="input_r">R</string>
    <string name="input_start">Start</string>
    <string name="input_select">Select</string>
    <string name="input_lid">Toggle Lid</string>
    <string name="input_pause">Pause</string>
    <string name="input_fast_forward">Fast Forward (Toggle)</string>
    <string name="input_microphone">Toggle Microphone</string>
    <string name="input_reset">@string/reset</string>
    <string name="input_swap_screens">Swap Screens</string>
    <string name="input_quick_save">Quick Save</string>
    <string name="input_quick_load">Quick Load</string>
    <string-array name="save_state_locations">
        <item>Save file directory</item>
        <item>ROM directory</item>
        <item>Internal directory</item>
    </string-array>
    <string-array name="firmware_settings_language_options">
        <item>English</item>
        <item>French</item>
        <item>Japanese</item>
    </string-array>
</resources>
"""

STRINGS_THEME_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools">
    <string-array name="theme_options" tools:ignore="InconsistentArrays">
        <item>@string/theme_option_light</item>
        <item>@string/theme_option_dark</item>
    </string-array>
</resources>
"""

STRINGS_THEME_V29_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<resources xmlns:tools="http://schemas.android.com/tools">
    <string-array name="theme_options" tools:ignore="InconsistentArrays">
        <item>@string/theme_option_light</item>
        <item>@string/theme_option_dark</item>
        <item>@string/theme_option_system_default</item>
    </string-array>
</resources>
"""

STORAGE_PICKER_KT = """\
package me.magnum.melonds.ui.settings.preferences

open class StoragePickerPreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    var persistPermissions: Boolean

    fun onDirectoryPicked(uri: Uri?) {
        if (uri != null) {
            val dirs = setOf(uri.toString())
            persistStringSet(dirs)
        }
    }
}
"""

BIOS_PICKER_KT = """\
package me.magnum.melonds.ui.settings.preferences

class BiosDirectoryPickerPreference(context: Context, attrs: AttributeSet?) : StoragePickerPreference(context, attrs) {
    init {
        persistPermissions = true
    }
}
"""

COLOUR_PICKER_KT = """\
package me.magnum.melonds.ui.settings.preferences

class FirmwareColourPickerPreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    override fun onClick() {
        persistInt(selectedColour)
    }
}
"""

MAC_ADDRESS_KT = """\
package me.magnum.melonds.ui.settings.preferences

class MacAddressPreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    override fun onClick() {
        persistString(address)
    }
}
"""

REPOSITORY_KT = """\
package me.magnum.melonds.impl

class SharedPreferencesSettingsRepository(
    private val context: Context,
    private val preferences: SharedPreferences,
    private val controllerConfigurationFactory: ControllerConfigurationFactory,
) : SettingsRepository {

    companion object {
        private const val CONTROLLER_CONFIG_FILE = "controller_config.json"
    }

    @OptIn(ExperimentalSerializationApi::class)
    private val controllerConfiguration by lazy {
        val initialConfiguration = try {
            val configFile = File(context.filesDir, CONTROLLER_CONFIG_FILE)
            configFile.inputStream().use {
                val loadedConfiguration = json.decodeFromStream<ControllerConfigurationDto>(it)
                loadedConfiguration.toControllerConfiguration()
            }
        } catch (_: Exception) {
            controllerConfigurationFactory.buildDefaultControllerConfiguration()
        }

        MutableStateFlow(initialConfiguration)
    }

    private fun setDefaultThemeIfRequired() {
        if (preferences.getString("theme", null) != null)
            return

        val defaultTheme = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) "system" else "light"
        preferences.edit {
            putString("theme", defaultTheme)
        }
    }

    override fun getTheme(): Theme {
        val themePreference = preferences.getString("theme", "light")!!
        return Theme.valueOf(themePreference.uppercase())
    }

    override fun getRomSearchDirectories(): Array<Uri> {
        val dirPreference = preferences.getStringSet("rom_search_dirs", emptySet())
        return dirPreference?.map { it.toUri() }?.toTypedArray() ?: emptyArray()
    }

    override fun getRomCacheMaxSize(): SizeUnit {
        val cacheSizeStepPreference = preferences.getInt("rom_cache_max_size", 3)
        return SizeUnit.MB(128) * 2.0.pow(cacheSizeStepPreference)
    }

    override fun getFirmwareConfiguration(): FirmwareConfiguration {
        return FirmwareConfiguration(
                preferences.getString("firmware_settings_nickname", "Player")!!,
                preferences.getString("firmware_settings_language", "1")!!.toInt(),
                preferences.getInt("firmware_settings_colour", 0),
                preferences.getString("internal_mac_address", null),
        )
    }

    override fun useCustomBios(): Boolean {
        return preferences.getBoolean("use_custom_bios", false)
    }

    override fun getDsBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getDsiBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun isJitEnabled(): Boolean {
        val defaultJitEnabled = Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()
        return preferences.getBoolean("enable_jit", defaultJitEnabled)
    }

    override fun getRomSortingMode(): SortingMode {
        val sortingMode = preferences.getString("rom_sorting_mode", "alphabetically")!!
        return SortingMode.valueOf(sortingMode.uppercase())
    }

    override fun getRomSortingOrder(): SortingOrder {
        val sortingOrder = preferences.getString("rom_sorting_order", null)
        return if (sortingOrder == null) getRomSortingMode().defaultOrder else SortingOrder.valueOf(sortingOrder.uppercase())
    }

    override fun saveNextToRomFile(): Boolean {
        return preferences.getBoolean("use_rom_dir", true)
    }

    override fun getSaveFileDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("sram_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getSaveFileDirectory(rom: Rom): Uri {
        return if (!saveNextToRomFile() && getSaveFileDirectory() != null) {
            getSaveFileDirectory()!!
        } else {
            if (rom.parentTreeUri != null) {
                getRomParentDirectory(rom)
            } else {
                val externalFilesDir = context.getExternalFilesDir(null)
                val saveFileDirectory = File(externalFilesDir, "saves")
                Uri.fromFile(saveFileDirectory)
            }
        }
    }

    override fun getSaveStateLocation(rom: Rom): SaveStateLocation {
        val locationPreference = preferences.getString("save_state_location", "save_dir")!!
        return SaveStateLocation.valueOf(locationPreference.uppercase())
    }

    override fun getSaveStateDirectory(rom: Rom): Uri? {
        return when (getSaveStateLocation(rom)) {
            SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)
            SaveStateLocation.ROM_DIR -> getRomParentDirectory(rom)
            SaveStateLocation.INTERNAL_DIR -> {
                val saveStateDir = File(context.getExternalFilesDir(null), "savestates")
                DocumentFile.fromFile(saveStateDir).uri
            }
        }
    }

    override fun getSelectedLayoutId(): UUID {
        val id = preferences.getString("input_layout_id", null)
        return id?.let { UUID.fromString(it) } ?: LayoutConfiguration.DEFAULT_ID
    }

    override fun setDsBiosDirectory(directoryUri: Uri) {
        preferences.edit {
            putStringSet("bios_dir", setOf(directoryUri.toString()))
        }
    }

    override fun setRomSortingMode(sortingMode: SortingMode) {
        preferences.edit {
            putString("rom_sorting_mode", sortingMode.toString().lowercase())
        }
    }

    override fun setSelectedLayoutId(layoutId: UUID) {
        preferences.edit {
            putString("input_layout_id", layoutId.toString())
        }
    }

    private fun getRomParentDirectory(rom: Rom): Uri {
        return rom.parentTreeUri?.let {
            uriHandler.getUriTreeDocument(rom.parentTreeUri)?.uri
        } ?: throw Exception("Could not determine ROMs parent document")
    }
}
"""

APP_MODULE_KT = """\
package me.magnum.melonds.di

object AppModule {
    @Provides
    @Singleton
    fun provideSharedPreferences(@ApplicationContext context: Context): SharedPreferences {
        return PreferenceManager.getDefaultSharedPreferences(context)
    }
}
"""

GITHUB_MODULE_KT = """\
package me.magnum.melonds.di

object GitHubProdModule {
    @Provides
    fun provideUpdatesRepository(@ApplicationContext context: Context): UpdatesRepository {
        val gitHubPreferences = context.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)
        return GitHubProdUpdatesRepository(gitHubPreferences)
    }
}
"""

UPDATES_KT = """\
package me.magnum.melonds.github.repositories

import me.magnum.melonds.github.PREF_KEY_GITHUB_CHECK_FOR_UPDATES

class GitHubProdUpdatesRepository(private val preferences: SharedPreferences) : UpdatesRepository {
    companion object {
        private const val KEY_SKIP_VERSION = "github_updates_skip_version"
        private const val KEY_LAST_UPDATE_CHECK = "github_updates_last_check"
    }

    override fun skipUpdate(update: AppUpdate) {
        preferences.edit {
            putString(KEY_SKIP_VERSION, update.newVersion.toString())
        }
    }

    private fun shouldCheckForUpdates(): Boolean {
        val updateCheckEnabled = preferences.getBoolean(PREF_KEY_GITHUB_CHECK_FOR_UPDATES, true)
        val lastCheckUpdateTimestamp = preferences.getLong(KEY_LAST_UPDATE_CHECK, -1)
        return updateCheckEnabled && lastCheckUpdateTimestamp < 0
    }

    private fun isUpdateSkipped(update: AppUpdate): Boolean {
        val skipVersionString = preferences.getString(KEY_SKIP_VERSION, null) ?: return false
        return skipVersionString == update.newVersion.toString()
    }

    private fun recordCheck(currentDate: Date) {
        preferences.edit {
            putLong(KEY_LAST_UPDATE_CHECK, currentDate.time)
        }
    }
}
"""

GITHUB_CONSTANTS_KT = """\
package me.magnum.melonds.github

const val APK_CONTENT_TYPE = "application/vnd.android.package-archive"

const val PREF_KEY_GITHUB_CHECK_FOR_UPDATES = "github_check_for_updates"
"""

RA_AUTH_KT = """\
package me.magnum.melonds.common.retroachievements

class AndroidRAUserAuthStore(private val sharedPreferences: SharedPreferences) : RAUserAuthStore {

    private companion object {
        const val USERNAME_KEY = "ra_username"
        const val TOKEN_KEY = "ra_token"
    }

    override suspend fun storeUserAuth(userAuth: RAUserAuth) {
        sharedPreferences.edit {
            putString(USERNAME_KEY, userAuth.username)
            putString(TOKEN_KEY, userAuth.token)
        }
    }

    override suspend fun getUserAuth(): RAUserAuth? {
        val username = sharedPreferences.getString(USERNAME_KEY, null) ?: return null
        val token = sharedPreferences.getString(TOKEN_KEY, null) ?: return null
        return RAUserAuth(username, token)
    }
}
"""

RA_REPOSITORY_KT = """\
package me.magnum.melonds.impl

class AndroidRetroAchievementsRepository(private val sharedPreferences: SharedPreferences) {
    companion object {
        const val RA_HASH_LIBRARY_LAST_UPDATED = "ra_hash_library_last_updated"
    }

    private fun recordUpdate() {
        sharedPreferences.edit {
            putLong(RA_HASH_LIBRARY_LAST_UPDATED, Clock.System.now().toEpochMilliseconds())
        }
    }

    private fun lastUpdate(): Long {
        val hashLibraryLastUpdateTimestamp = sharedPreferences.getLong(RA_HASH_LIBRARY_LAST_UPDATED, 0)
        return hashLibraryLastUpdateTimestamp
    }
}
"""

MIGRATOR_KT = """\
package me.magnum.melonds.migrations

class Migrator(private val sharedPreferences: SharedPreferences) {
    fun performMigrations() {
        sharedPreferences.edit {
            putLong("last_version", getCurrentVersion())
        }
    }

    private fun getLastVersion(): Long {
        // 6 is the version at which migrations started being supported
        return sharedPreferences.getLong("last_version", 6)
    }
}
"""

BACKUP_MANAGER_KT = """\
package me.magnum.melonds.impl

class SettingsBackupManager(private val context: Context, private val preferences: SharedPreferences) {
    fun restore(treeUri: Uri) {
        val root = DocumentFile.fromTreeUri(context, treeUri) ?: return
        val settingsDoc = root.findFile("settings.json") ?: return
        val json = JSONObject(settingsDoc.readText())
        val editor = preferences.edit()
        for (key in json.keys()) {
            when (val value = json.get(key)) {
                is Boolean -> editor.putBoolean(key, value)
                is String -> editor.putString(key, value)
            }
        }
        editor.apply()
    }
}
"""

PICKER_CONTRACT_KT = """\
package me.magnum.melonds.common.contracts

class DirectoryPickerContract(private val permissions: Permission) : ActivityResultContract<Uri?, Uri?>() {
    override fun createIntent(context: Context, input: Uri?): Intent {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
        intent.addFlags(
            permissions.toFlags() or
            Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or
            Intent.FLAG_GRANT_PREFIX_URI_PERMISSION
        )
        return intent
    }
}
"""

PERMISSIONS_KT = """\
package me.magnum.melonds.common

class UriPermissionManager(private val context: Context) {
    fun persistDirectoryPermissions(directoryUri: Uri, permission: Permission) {
        val flags = permission.toFlags()
        context.contentResolver.takePersistableUriPermission(directoryUri, flags)
    }
}
"""

HELPER_KT = """\
package me.magnum.melonds.ui.settings

class PreferenceFragmentHelper(private val fragment: PreferenceFragmentCompat, private val uriPermissionManager: UriPermissionManager) {
    private val preferences: SharedPreferences = PreferenceManager.getDefaultSharedPreferences(fragment.requireContext())

    private fun setupStoragePickerPreference(storagePreference: StoragePickerPreference) {
        if (storagePreference.persistPermissions) {
            storagePreference.addOnPreferenceChangeListener { _, newValue ->
                (newValue as? Set<String>)?.firstOrNull()?.let {
                    uriPermissionManager.persistDirectoryPermissions(it.toUri(), storagePreference.permissions)
                }
                false
            }
        }
    }
}
"""

ROM_LIST_KT = """\
package me.magnum.melonds.ui.romlist

class RomListViewModel(private val settingsRepository: SettingsRepository, private val uriPermissionManager: UriPermissionManager) : ViewModel() {
    fun addRomSearchDirectory(directoryUri: Uri) {
        uriPermissionManager.persistDirectoryPermissions(directoryUri, Permission.READ_WRITE)
        settingsRepository.addRomSearchDirectory(directoryUri)
    }
}
"""

ROMS_REPOSITORY_KT = """\
package me.magnum.melonds.impl

class FileSystemRomsRepository : RomsRepository {
    override fun getRomAtUri(uri: Uri): Rom? {
        return romFileProcessorFactory.getFileRomProcessorForDocument(uri)?.getRomFromUri(uri, null)
    }

    private suspend fun findCachedRomFiles(directory: DocumentFile, collector: FlowCollector<Rom>) {
        for (file in directory.listFiles()) {
            romFileProcessorFactory.getFileRomProcessorForDocument(file)?.let { fileRomProcessor ->
                fileRomProcessor.getRomFromUri(file.uri, directory.uri)?.let { collector.emit(it) }
            }
        }
    }
}
"""

SRAM_KT = """\
package me.magnum.melonds.impl.emulator

class SramProvider(private val settingsRepository: SettingsRepository) {
    fun getSramForRom(rom: Rom): Uri {
        val romFileName = romDocument?.name ?: throw SramLoadException("Cannot determine SRAM file name")
        val sramFileName = romFileName.replaceAfterLast('.', "sav", "$romFileName.sav")
        return rootDocument.findFile(sramFileName)?.uri ?: throw SramLoadException("no save")
    }
}
"""

VERIFIER_KT = """\
package me.magnum.melonds.impl

class FileSystemConfigurationDirectoryVerifier(private val context: Context) : ConfigurationDirectoryVerifier {

    private fun getDSBios7Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios7.bin", 0x4000.toLong())
    }

    private fun getDSBios9Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios9.bin", 0x1000.toLong())
    }

    private fun getDSFirmwareStatus(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        val firmwareDocument = configurationDir.findFile("firmware.bin") ?: return ConfigurationDirResult.FileStatus.MISSING
        return when (it.length) {
            0x20000.toLong(),
            0x40000.toLong(),
            0x80000.toLong() -> ConfigurationDirResult.FileStatus.PRESENT
            else -> ConfigurationDirResult.FileStatus.INVALID
        }
    }

    private fun getDSiBios7Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios7.bin", 0x10000.toLong())
    }

    private fun getDSiBios9Status(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        return getBiosFileStatus(configurationDir, "bios9.bin", 0x10000.toLong())
    }

    private fun getDSiFirmwareStatus(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        val firmwareDocument = configurationDir.findFile("firmware.bin") ?: return ConfigurationDirResult.FileStatus.MISSING
        return when (it.length) {
            0x20000.toLong() -> ConfigurationDirResult.FileStatus.PRESENT
            else -> ConfigurationDirResult.FileStatus.INVALID
        }
    }

    private fun getDSiNandStatus(configurationDir: DocumentFile): ConfigurationDirResult.FileStatus {
        val firmwareDocument = configurationDir.findFile("nand.bin")
        return if (firmwareDocument?.isFile == true) ConfigurationDirResult.FileStatus.PRESENT else ConfigurationDirResult.FileStatus.MISSING
    }

    private fun getBiosFileStatus(configurationDir: DocumentFile, fileName: String, requiredSize: Long): ConfigurationDirResult.FileStatus {
        val biosDocument = configurationDir.findFile(fileName) ?: return ConfigurationDirResult.FileStatus.MISSING
        return if (biosDocument.length() == requiredSize) ConfigurationDirResult.FileStatus.PRESENT else ConfigurationDirResult.FileStatus.INVALID
    }

    private fun getRequiredFilesVerifiers(consoleType: ConsoleType): Map<String, (DocumentFile) -> ConfigurationDirResult.FileStatus> {
        return when(consoleType) {
            ConsoleType.DS -> mapOf(
                    "bios7.bin" to this::getDSBios7Status,
                    "bios9.bin" to this::getDSBios9Status,
                    "firmware.bin" to this::getDSFirmwareStatus
            )
            ConsoleType.DSi -> mapOf(
                    "bios7.bin" to this::getDSiBios7Status,
                    "bios9.bin" to this::getDSiBios9Status,
                    "firmware.bin" to this::getDSiFirmwareStatus,
                    "nand.bin" to this::getDSiNandStatus
            )
        }
    }
}
"""

INPUT_PROCESSOR_KT = """\
package me.magnum.melonds.ui.emulator.input

class InputProcessor(private val controllerConfiguration: ControllerConfiguration) : IInputListener {
    override fun onKeyEvent(keyEvent: KeyEvent): Boolean {
        val input = controllerConfiguration.keyToInput(keyEvent.keyCode) ?: return false
        return true
    }
}
"""

CONTROLLER_CONFIGURATION_KT = """\
package me.magnum.melonds.domain.model

class ControllerConfiguration(configList: List<InputConfig>) {
    companion object {
        private val configurableInput = listOf(
            Input.A,
            Input.B,
            Input.X,
            Input.Y,
            Input.LEFT,
            Input.RIGHT,
            Input.UP,
            Input.DOWN,
            Input.L,
            Input.R,
            Input.START,
            Input.SELECT,
            Input.HINGE,
            Input.PAUSE,
            Input.FAST_FORWARD,
            Input.MICROPHONE,
            Input.RESET,
            Input.SWAP_SCREENS,
            Input.QUICK_SAVE,
            Input.QUICK_LOAD,
            Input.REWIND,
        )
    }

    val inputMapper: List<InputConfig>

    init {
        inputMapper = configurableInput.map { input ->
            // Find config in the config list, or fallback to a default config without assignments
            configList.firstOrNull { it.input == input } ?: InputConfig(input)
        }
    }
}
"""

INPUT_CONFIG_KT = """\
package me.magnum.melonds.domain.model

data class InputConfig(
    val input: Input,
    val assignment: Assignment = Assignment.None,
    val altAssignment: Assignment = Assignment.None,
) {

    sealed class Assignment(open val deviceId: Int?) {
        data object None : Assignment(null)
        data class Key(override val deviceId: Int?, val keyCode: Int) : Assignment(deviceId)
    }
}
"""

INPUT_CONFIG_DTO_KT = """\
package me.magnum.melonds.impl.dtos.input

@Serializable
data class InputConfigDto(
    @SerialName("input") val input: Input,
    @SerialName("assignment") val assignment: AssignmentDto,
    @SerialName("altAssignment") val altAssignment: AssignmentDto = AssignmentDto.None,
)
"""

DEFAULT_BINDS_KT = """\
package me.magnum.melonds.impl.input

import android.view.KeyEvent
import android.view.MotionEvent
import me.magnum.melonds.domain.model.ControllerConfiguration
import me.magnum.melonds.domain.model.Input
import me.magnum.melonds.domain.model.InputConfig

class DefaultControllerConfigurationFactory : ControllerConfigurationFactory {

    override fun buildDefaultControllerConfiguration(): ControllerConfiguration {
        val inputList = listOf(
            InputConfig(Input.A, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_B)),
            InputConfig(Input.B, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_A)),
            InputConfig(Input.X, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_Y)),
            InputConfig(Input.Y, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_X)),
            InputConfig(Input.LEFT, InputConfig.Assignment.Axis(null, MotionEvent.AXIS_HAT_X, InputConfig.Assignment.Axis.Direction.NEGATIVE), InputConfig.Assignment.Axis(null, MotionEvent.AXIS_X, InputConfig.Assignment.Axis.Direction.NEGATIVE)),
            InputConfig(Input.RIGHT, InputConfig.Assignment.Axis(null, MotionEvent.AXIS_HAT_X, InputConfig.Assignment.Axis.Direction.POSITIVE), InputConfig.Assignment.Axis(null, MotionEvent.AXIS_X, InputConfig.Assignment.Axis.Direction.POSITIVE)),
            InputConfig(Input.UP, InputConfig.Assignment.Axis(null, MotionEvent.AXIS_HAT_Y, InputConfig.Assignment.Axis.Direction.NEGATIVE), InputConfig.Assignment.Axis(null, MotionEvent.AXIS_Y, InputConfig.Assignment.Axis.Direction.NEGATIVE)),
            InputConfig(Input.DOWN, InputConfig.Assignment.Axis(null, MotionEvent.AXIS_HAT_Y, InputConfig.Assignment.Axis.Direction.POSITIVE), InputConfig.Assignment.Axis(null, MotionEvent.AXIS_Y, InputConfig.Assignment.Axis.Direction.POSITIVE)),
            InputConfig(Input.L, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_L1)),
            InputConfig(Input.R, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_R1)),
            InputConfig(Input.START, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_START)),
            InputConfig(Input.SELECT, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_SELECT)),
            InputConfig(Input.PAUSE, InputConfig.Assignment.Key(null, KeyEvent.KEYCODE_BUTTON_MODE)),
        )

        return ControllerConfiguration(inputList)
    }
}
"""

MELON_MODULE_KT = """\
package me.magnum.melonds.di

object MelonModule {
    @Provides
    @Singleton
    fun provideControllerConfigurationFactory(): ControllerConfigurationFactory {
        return DefaultControllerConfigurationFactory()
    }

    @Provides
    @Singleton
    fun provideSettingsRepository(@ApplicationContext context: Context, sharedPreferences: SharedPreferences, controllerConfigurationFactory: ControllerConfigurationFactory): SettingsRepository {
        return SharedPreferencesSettingsRepository(context, sharedPreferences, controllerConfigurationFactory)
    }
}
"""

INPUT_SCREEN_KT = """\
package me.magnum.melonds.ui.inputsetup.ui

@Composable
private fun InputItem(config: InputConfig) {
    Text(
        text = getInputName(config.input) ?: "",
    )
}

@Composable
private fun getInputName(input: Input): String? {
    val resource = when (input) {
        Input.A -> R.string.input_a
        Input.B -> R.string.input_b
        Input.X -> R.string.input_x
        Input.Y -> R.string.input_y
        Input.LEFT -> R.string.input_left
        Input.RIGHT -> R.string.input_right
        Input.UP -> R.string.input_up
        Input.DOWN -> R.string.input_down
        Input.L -> R.string.input_l
        Input.R -> R.string.input_r
        Input.START -> R.string.input_start
        Input.SELECT -> R.string.input_select
        Input.HINGE -> R.string.input_lid
        Input.PAUSE -> R.string.input_pause
        Input.FAST_FORWARD -> R.string.input_fast_forward
        Input.MICROPHONE -> R.string.input_microphone
        Input.RESET -> R.string.input_reset
        Input.SWAP_SCREENS -> R.string.input_swap_screens
        Input.QUICK_SAVE -> R.string.input_quick_save
        Input.QUICK_LOAD -> R.string.input_quick_load
        Input.REWIND -> R.string.rewind
        else -> return null
    }

    return stringResource(resource)
}
"""

FILES = {
    melonds.APP_CONFIG: APP_CONFIG_KT,
    melonds.GRADLE: GRADLE_KTS,
    melonds.WORKFLOW: WORKFLOW,
    melondsfamily.SETTINGS: SETTINGS_KTS,
    XML + "pref_main.xml": PREF_MAIN,
    XML + "pref_general.xml": PREF_GENERAL,
    XML + "pref_rewind.xml": PREF_REWIND,
    XML + "pref_roms.xml": PREF_ROMS,
    XML + "pref_save_files.xml": PREF_SAVE_FILES,
    XML + "pref_system.xml": PREF_SYSTEM,
    XML + "pref_custom_firmware.xml": PREF_CUSTOM_FIRMWARE,
    XML + "pref_internal_firmware_settings.xml": PREF_FIRMWARE,
    XML + "pref_general_updates.xml": PREF_UPDATES_MAIN,
    GITHUB_XML + "pref_general_updates.xml": PREF_UPDATES_GITHUB,
    FRAGMENTS + "GeneralPreferencesFragment.kt": fragment("GeneralPreferencesFragment", "pref_general", "        addPreferencesFromResource(R.xml.pref_general_updates)\n" + LISTENER),
    FRAGMENTS + "RomsPreferencesFragment.kt": fragment("RomsPreferencesFragment", "pref_roms"),
    FRAGMENTS + "SaveFilesPreferencesFragment.kt": fragment("SaveFilesPreferencesFragment", "pref_save_files"),
    FRAGMENTS + "SystemPreferencesFragment.kt": fragment("SystemPreferencesFragment", "pref_system"),
    FRAGMENTS + "CustomFirmwarePreferencesFragment.kt": fragment("CustomFirmwarePreferencesFragment", "pref_custom_firmware"),
    FRAGMENTS + "FirmwarePreferencesFragment.kt": fragment("FirmwarePreferencesFragment", "pref_internal_firmware_settings"),
    FRAGMENTS + "RewindPreferencesFragment.kt": REWIND_FRAGMENT_KT,
    melonds.ARRAYS: ARRAYS_XML,
    melonds.STRINGS: STRINGS_XML,
    melonds.THEME_STRINGS: STRINGS_THEME_XML,
    melonds.THEME_STRINGS_V29: STRINGS_THEME_V29_XML,
    PREFERENCES + "StoragePickerPreference.kt": STORAGE_PICKER_KT,
    melonds.BIOS_PICKER: BIOS_PICKER_KT,
    PREFERENCES + "FirmwareColourPickerPreference.kt": COLOUR_PICKER_KT,
    PREFERENCES + "MacAddressPreference.kt": MAC_ADDRESS_KT,
    melonds.REPOSITORY: REPOSITORY_KT,
    melonds.APP_MODULE: APP_MODULE_KT,
    melonds.GITHUB_MODULE: GITHUB_MODULE_KT,
    melonds.UPDATES: UPDATES_KT,
    melonds.GITHUB_CONSTANTS: GITHUB_CONSTANTS_KT,
    melonds.RA_AUTH: RA_AUTH_KT,
    melonds.RA_REPOSITORY: RA_REPOSITORY_KT,
    melonds.MIGRATOR: MIGRATOR_KT,
    melonds.BACKUP_MANAGER: BACKUP_MANAGER_KT,
    melonds.PICKER_CONTRACT: PICKER_CONTRACT_KT,
    melonds.PERMISSIONS: PERMISSIONS_KT,
    melonds.PREFERENCE_HELPER: HELPER_KT,
    melonds.ROM_LIST: ROM_LIST_KT,
    melonds.ROMS_REPOSITORY: ROMS_REPOSITORY_KT,
    melonds.SRAM: SRAM_KT,
    melonds.VERIFIER: VERIFIER_KT,
    melonds.INPUT_PROCESSOR: INPUT_PROCESSOR_KT,
    melondsfamily.CONTROLLER_CONFIGURATION: CONTROLLER_CONFIGURATION_KT,
    melondsfamily.INPUT_CONFIG: INPUT_CONFIG_KT,
    melondsfamily.INPUT_CONFIG_DTO: INPUT_CONFIG_DTO_KT,
    melondsfamily.DEFAULT_BINDS: DEFAULT_BINDS_KT,
    melondsfamily.MELON_MODULE: MELON_MODULE_KT,
    melondsfamily.INPUT_SCREEN: INPUT_SCREEN_KT,
    # A file in each other module settings.gradle.kts includes: the sweep needs a source set in every one.
    "common/src/main/java/me/magnum/common/Stub.kt": "class Stub\n",
    "masterswitch/src/main/java/me/magnum/masterswitch/Stub.kt": "class Stub\n",
    "rcheevos-api/src/main/java/me/magnum/rcheevos-api/Stub.kt": "class Stub\n",
}
# Every file melonDS's scanner lists as unread holds the marker; one the tree doesn't already hold is a stub.
FILES.update({entry.path: MARKED for entry in melonds.SPEC.unread if entry.path not in FILES})

SCREEN_KEYS = {
    "theme", "enable_rewind", "rewind_period", "rom_search_dirs", "rom_cache_max_size", "use_rom_dir", "sram_dir",
    "save_state_location", "enable_jit", "use_custom_bios", "bios_dir", "dsi_bios_dir", "firmware_settings_nickname",
    "firmware_settings_language", "firmware_settings_colour", "internal_mac_address", "github_check_for_updates",
}
CODE_KEYS = {"rom_sorting_mode", "rom_sorting_order", "input_layout_id", "ra_username", "ra_token", "ra_hash_library_last_updated", "last_version"}
BIND_KEYS = {
    "A", "B", "X", "Y", "LEFT", "RIGHT", "UP", "DOWN", "L", "R", "START", "SELECT",
    "HINGE", "PAUSE", "FAST_FORWARD", "MICROPHONE", "RESET", "SWAP_SCREENS", "QUICK_SAVE", "QUICK_LOAD", "REWIND",
}
GITHUB_KEYS = {"github_check_for_updates", "github_updates_last_check", "github_updates_skip_version"}
