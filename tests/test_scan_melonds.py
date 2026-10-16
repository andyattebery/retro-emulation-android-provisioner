import pytest

from reap.appdata import Alternative, BiosFile, Condition, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.scan.apps import SCANNERS, melonds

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
) : SettingsRepository {

    companion object {
        private const val CONTROLLER_CONFIG_FILE = "controller_config.json"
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

FILES = {
    melonds.APP_CONFIG: APP_CONFIG_KT,
    melonds.GRADLE: GRADLE_KTS,
    melonds.WORKFLOW: WORKFLOW,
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
    FRAGMENTS + "GeneralPreferencesFragment.kt": fragment("GeneralPreferencesFragment", "pref_general", "        addPreferencesFromResource(R.xml.pref_general_updates)\n"),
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
    melonds.PICKER_CONTRACT: PICKER_CONTRACT_KT,
    melonds.PERMISSIONS: PERMISSIONS_KT,
    melonds.PREFERENCE_HELPER: HELPER_KT,
    melonds.ROM_LIST: ROM_LIST_KT,
    melonds.ROMS_REPOSITORY: ROMS_REPOSITORY_KT,
    melonds.SRAM: SRAM_KT,
    melonds.VERIFIER: VERIFIER_KT,
    melonds.INPUT_PROCESSOR: INPUT_PROCESSOR_KT,
}

SCREEN_KEYS = {
    "theme", "enable_rewind", "rewind_period", "rom_search_dirs", "rom_cache_max_size", "use_rom_dir", "sram_dir",
    "save_state_location", "enable_jit", "use_custom_bios", "bios_dir", "dsi_bios_dir", "firmware_settings_nickname",
    "firmware_settings_language", "firmware_settings_colour", "internal_mac_address", "github_check_for_updates",
}
CODE_KEYS = {"rom_sorting_mode", "rom_sorting_order", "input_layout_id", "ra_username", "ra_token", "ra_hash_library_last_updated", "last_version"}
GITHUB_KEYS = {"github_check_for_updates", "github_updates_last_check", "github_updates_skip_version"}


def tree(files=None):
    files = FILES if files is None else files

    def read(path):
        if path not in files:
            raise ScanError(f"{path}: no such file")
        return files[path]

    return read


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


def test_a_screen_key_without_an_xml_default_takes_the_codes_literal():
    assert key(melonds.scan(tree()), "firmware_settings_colour") == Key(PREFS, ("firmware_settings_colour",), "int", "0", label="Favourite colour")


def test_screens_are_found_from_the_main_screen_through_fragments_and_includes():
    scan = melonds.scan(tree())
    assert key(scan, "rewind_period").default == "10"  # pref_rewind, through ms_includedPrefScreen
    assert key(scan, "use_custom_bios").default == "false"  # pref_custom_firmware, through pref_system's app:fragment row
    assert key(scan, "github_check_for_updates").default == "true"  # pref_general_updates, through addPreferencesFromResource
    files = edit(XML + "pref_system.xml", 'android:fragment="me.magnum.melonds.ui.settings.fragments.FirmwarePreferencesFragment"', 'android:fragment="me.magnum.melonds.ui.settings.fragments.SystemPreferencesFragment"')
    assert key(melonds.scan(tree(files)), "firmware_settings_nickname").label is None  # unreached screen: only the repository's getter names it


def test_a_github_screen_replaces_mains_of_the_same_name():
    scan = melonds.scan(tree(without(GITHUB_XML + "pref_general_updates.xml")))
    assert "github_check_for_updates" not in names(scan)
    assert "github_check_for_updates" in names(scan, GITHUB)  # the code still reads it from the second file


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


def test_an_app_fragment_is_followed():
    assert 'app:fragment="me.magnum.melonds.ui.settings.fragments.CustomFirmwarePreferencesFragment"' in PREF_SYSTEM
    scan = melonds.scan(tree())
    assert key(scan, "use_custom_bios") == Key(PREFS, ("use_custom_bios",), "bool", "false", label="Use custom BIOS/firmware")
    assert scan.where[key_item(PREFS, ("bios_dir",))] == f"{XML}pref_custom_firmware.xml:12"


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


def test_a_custom_preference_class_is_read_for_what_it_persists():
    scan = melonds.scan(tree())
    assert key(scan, "dsi_bios_dir").type == "picker_uri"  # BiosDirectoryPickerPreference extends StoragePickerPreference
    assert key(scan, "firmware_settings_colour").type == "int"
    files = edit(PREFERENCES + "MacAddressPreference.kt", "persistString(address)", "store(address)")
    with pytest.raises(ScanError, match=r"pref_internal_firmware_settings\.xml: .*MacAddressPreference \(.*MacAddressPreference\.kt\) persists nothing this scanner knows"):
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


def test_a_key_named_by_a_constant_resolves_and_an_unknown_one_is_a_scanner_problem():
    files = edit(melonds.RA_AUTH, "putString(USERNAME_KEY, userAuth.username)", "putString(userKey(), userAuth.username)")
    with pytest.raises(ScanError, match=r"AndroidRAUserAuthStore\.kt:12: the key is userKey"):
        melonds.scan(tree(files))
    files = edit(melonds.RA_AUTH, "putString(USERNAME_KEY, userAuth.username)", "putString(usernameKey, userAuth.username)")
    with pytest.raises(ScanError, match=r"AndroidRAUserAuthStore\.kt:12: the key is usernameKey, which isn't a string literal or constant"):
        melonds.scan(tree(files))


def test_every_call_on_a_line_is_read():
    files = edit(
        melonds.REPOSITORY,
        'preferences.getString("rom_sorting_mode", "alphabetically")!!',
        '(preferences.getString("rom_sorting_mode", "alphabetically") ?: preferences.getString("old_sorting_mode", "by_name"))!!',
    )
    scan = melonds.scan(tree(files))
    assert key(scan, "rom_sorting_mode") == Key(PREFS, ("rom_sorting_mode",), "string", "alphabetically")  # its own default, not the line's tail
    assert key(scan, "old_sorting_mode") == Key(PREFS, ("old_sorting_mode",), "string", "by_name")
    assert scan.where[key_item(PREFS, ("old_sorting_mode",))] == f"{melonds.REPOSITORY}:66"


def test_a_second_call_on_a_line_with_an_unknown_key_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getString("input_layout_id", null)', 'preferences.getString("input_layout_id", null) ?: preferences.getString(otherKey(), null)')
    with pytest.raises(ScanError, match=r"SharedPreferencesSettingsRepository\.kt:115: the key is otherKey\(\), which isn't a string literal or constant"):
        melonds.scan(tree(files))


def test_a_float_call_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getString("input_layout_id", null)', 'preferences.getFloat("speed_factor", 1.0f)')
    with pytest.raises(ScanError, match=r'SharedPreferencesSettingsRepository\.kt:115: getFloat names "speed_factor", a Float key, which this scanner doesn\'t type'):
        melonds.scan(tree(files))


def test_a_code_type_that_disagrees_with_the_screen_is_a_scanner_problem():
    files = edit(melonds.REPOSITORY, 'preferences.getString("theme", "light")!!', 'preferences.getInt("theme", 1)')
    with pytest.raises(ScanError, match="theme is read as int, but its screen stores enum"):
        melonds.scan(tree(files))
    files = edit(melonds.RA_AUTH, "sharedPreferences.getString(TOKEN_KEY, null)", "sharedPreferences.getInt(TOKEN_KEY, 0)")
    with pytest.raises(ScanError, match="ra_token is read as int and elsewhere as string"):
        melonds.scan(tree(files))


def test_a_computed_code_default_is_none():
    files = edit(melonds.REPOSITORY, 'preferences.getString("rom_sorting_mode", "alphabetically")!!', 'preferences.getString("rom_sorting_mode", defaultSortingMode)!!')
    assert key(melonds.scan(tree(files)), "rom_sorting_mode").default is None


def test_secrets():
    scan = melonds.scan(tree())
    assert {k.key[0] for k in scan.facts.keys if k.secret} == {"ra_token", "ra_username", "firmware_settings_nickname"}
    assert melonds.is_secret("ra_token") and not melonds.is_secret("internal_mac_address")


def test_the_preference_files_are_private_places():
    scan = melonds.scan(tree())
    assert scan.facts.places[PREFS] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{PREFS}"),))
    assert scan.where[place_item(PREFS)] == f"{melonds.APP_MODULE}:7"
    assert scan.where[place_item(GITHUB)] == f"{melonds.GITHUB_MODULE}:6"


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
    assert scan.where[place_item("saves")] == f"{melonds.REPOSITORY}:88"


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
    with pytest.raises(ScanError, match=r"SharedPreferencesSettingsRepository\.kt:89: the saves rule's ROM branch no longer returns getRomParentDirectory\(rom\)"):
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
    assert scan.where[place_item("states")] == f"{melonds.REPOSITORY}:99"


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
    with pytest.raises(ScanError, match="SramProvider.kt: no such file"):
        melonds.scan(tree(without(melonds.SRAM)))
    with pytest.raises(ScanError, match=r"pref_save_files\.xml: no such screen"):
        melonds.scan(tree(without(XML + "pref_save_files.xml")))


def test_the_places_are_exactly_seven_and_there_is_no_data_place():
    scan = melonds.scan(tree())
    assert set(scan.facts.places) == {"bios_ds", "bios_dsi", PREFS, GITHUB, "roms", "saves", "states"}
    assert scan.facts.systems is None


def test_where_covers_every_fact():
    scan = melonds.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(k.file, k.key) for k in scan.facts.keys}
    assert set(scan.where) == expected
    assert len(scan.facts.keys) == 27 and len(scan.facts.places) == 7
