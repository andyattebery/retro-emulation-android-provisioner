import json

import pytest

from reap.appdata import Alternative, BiosFile, Condition, Input, Key, Mover, Place, key_item, place_item
from reap.errors import ScanError
from reap.net import Http
from reap.pack.fetch import PACK_API
from reap.scan.apps import SCANNERS, melonds, melondsfamily, watermelonds
from reap.scan.tree import DictTree
from tests import melonds_tree as base
from tests.fakenet import FakeWeb
from tests.melonds_tree import LISTENER, MARKED

PREFS = "me.magnum.melondualds_preferences.xml"
GITHUB = "preferences-github.xml"
DEBUG = "debug_command_state.xml"
TRACKER = "hardcore_offline_loss_tracker.xml"
MULTIPLAYER = "watermelon_multiplayer.xml"
XML = base.XML
GITHUB_XML = base.GITHUB_XML
FRAGMENTS = base.FRAGMENTS
PREFERENCES = base.PREFERENCES

# The fork's tree is melonDS's with these files replaced or added.

APP_CONFIG_KT = base.APP_CONFIG_KT.replace('versionName = "2.0.1"', 'versionName = "0.8.1"')
GRADLE_KTS = base.GRADLE_KTS.replace('applicationId = "me.magnum.melonds"', 'applicationId = "me.magnum.melondualds"')
WORKFLOW = base.WORKFLOW.replace("./gradlew :app:assembleGitHubProdRelease", "./gradlew :app:regenerateVulkanSpirv :app:assembleGitHubProdRelease")

PREF_MAIN = base.PREF_MAIN.replace(
    "</PreferenceScreen>\n",
    """\
    <Preference
            android:key="settings_home_video"
            android:title="@string/category_video"
            android:layout="@layout/preference_main_card"
            android:fragment="me.magnum.melonds.ui.settings.fragments.VideoPreferencesFragment" />
    <Preference
            android:key="settings_home_input"
            android:title="@string/input"
            android:layout="@layout/preference_main_card"
            android:fragment="me.magnum.melonds.ui.settings.fragments.InputPreferencesFragment" />
    <Preference
            android:key="settings_home_retroachievements"
            android:title="@string/retroachievements"
            android:layout="@layout/preference_main_card"
            android:fragment="me.magnum.melonds.ui.settings.fragments.RetroAchievementsPreferencesFragment" />
</PreferenceScreen>
""",
)

PREF_VIDEO = base.HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.InGameLockedListPreference
            android:key="video_renderer"
            android:title="@string/renderer"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/video_renderer_options"
            android:entryValues="@array/video_renderer_values"
            android:defaultValue="software"/>

    <SwitchPreference
            android:key="enable_threaded_rendering"
            android:title="@string/threaded_rendering"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />

    <Preference
            android:key="video_retroarch_shader_source"
            android:title="@string/video_retroarch_shader_source_title"
            app:iconSpaceReserved="false"
            android:persistent="false" />

    <ListPreference
            android:key="video_retroarch_shader_preset"
            android:title="@string/video_retroarch_shader_preset_title"
            app:iconSpaceReserved="false" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="video_retroarch_shader_root"
            android:title="@string/video_retroarch_shader_root_title"
            app:iconSpaceReserved="false"
            app:selection="single"
            app:type="directory"
            app:permissions="read"
            app:persistPermissions="true" />

    <me.magnum.melonds.ui.settings.preferences.InGameLockedSwitchPreference
            android:key="video_low_latency"
            android:title="@string/video_low_latency"
            android:summary="@string/video_low_latency_summary"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <PreferenceScreen
            android:key="video_freedreno_settings"
            android:title="@string/freedreno_settings"
            android:persistent="false"
            app:iconSpaceReserved="false">

        <EditTextPreference
                android:key="video_freedreno_fd_dev_features"
                android:title="@string/freedreno_name_fd_dev_features"
                android:defaultValue=""
                app:iconSpaceReserved="false" />

        <EditTextPreference
                android:key="video_freedreno_tu_debug"
                android:title="@string/freedreno_name_tu_debug"
                android:defaultValue=""
                app:iconSpaceReserved="false" />

        <EditTextPreference
                android:key="video_freedreno_fd_mesa_debug"
                android:title="@string/freedreno_name_fd_mesa_debug"
                android:defaultValue=""
                app:iconSpaceReserved="false" />
    </PreferenceScreen>
</PreferenceScreen>
"""

PREF_INPUT = base.HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.InGameLockedPreference
            android:key="input_key_mapping"
            android:title="@string/key_mapping"
            app:iconSpaceReserved="false" />

    <MultiSelectListPreference
        android:key="input_cycle_layout_ids"
        android:title="@string/cycle_layouts"
        android:summary="@string/cycle_layouts_summary"
        app:iconSpaceReserved="false" />
</PreferenceScreen>
"""

PREF_RETROACHIEVEMENTS = base.HEAD + """\
    <me.magnum.melonds.ui.settings.preferences.RetroAchievementsProfilePreference
        android:key="ra_profile"
        app:iconSpaceReserved="false" />

    <SwitchPreference
        android:key="ra_enabled"
        android:title="@string/ra_enabled"
        app:iconSpaceReserved="false"
        android:defaultValue="false" />

    <SwitchPreference
        android:key="ra_loss_alerts"
        android:title="@string/ra_loss_alerts"
        android:persistent="false"
        app:iconSpaceReserved="false" />

    <SwitchPreference
        android:key="ra_hardcore_enabled"
        android:title="@string/ra_hardcore"
        app:iconSpaceReserved="false"
        android:defaultValue="false" />
</PreferenceScreen>
"""

PREF_SYSTEM = base.PREF_SYSTEM.replace(
    "</PreferenceScreen>\n",
    """\

    <SwitchPreference
            android:key="sync_rtc_on_resume"
            android:title="@string/sync_rtc_on_resume"
            android:summary="@string/sync_rtc_on_resume_summary"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />

    <Preference
            android:key="rtc_offset_minutes"
            android:title="@string/emulated_clock"
            app:iconSpaceReserved="false" />

    <SwitchPreference
            android:key="system_dldi_sd_card_enabled"
            android:title="@string/system_dldi_sd_card_enabled"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="system_dldi_sd_card_dir"
            android:title="@string/system_dldi_sd_card_dir"
            app:iconSpaceReserved="false"
            app:selection="single"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <SwitchPreference
            android:key="save_internal_config_as_file"
            android:title="@string/save_internal_config_as_file"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />
</PreferenceScreen>
""",
)

PREF_GENERAL = base.PREF_GENERAL.replace(
    "</PreferenceScreen>\n",
    """\

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="screenshot_directory"
            android:title="@string/screenshot_directory"
            app:iconSpaceReserved="false"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />
</PreferenceScreen>
""",
)

PREF_ROMS = base.PREF_ROMS.replace(
    "</PreferenceScreen>\n",
    """\

    <SwitchPreference
            android:key="rom_covers_enabled"
            android:title="@string/rom_covers_enabled"
            android:summary="@string/rom_covers_enabled_summary"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />
</PreferenceScreen>
""",
)

# rc3 picks the DSi folder from a profiles dialog the row's click opens, not on the screen.
PREF_CUSTOM_FIRMWARE = base.PREF_CUSTOM_FIRMWARE.replace(
    """\
    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="dsi_bios_dir"
            android:title="@string/dsi_bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="dsi" />
""",
    """\
    <Preference
            android:key="dsi_profiles"
            android:title="@string/dsi_profiles"
            app:iconSpaceReserved="false" />
""",
)

PREF_FIRMWARE = base.PREF_FIRMWARE.replace(
    "</PreferenceScreen>\n",
    """\

    <Preference
            android:title="@string/wfc_settings_title"
            android:summary="@string/wfc_settings_summary"
            android:selectable="false"
            app:iconSpaceReserved="false" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="wfc_settings_dir"
            android:title="@string/wfc_settings_directory"
            app:iconSpaceReserved="false"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <Preference
            android:key="wfc_settings_reset"
            android:title="@string/wfc_settings_use_internal"
            android:summary="@string/wfc_settings_reset_summary"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
""",
)

PREF_SAVE_FILES = base.PREF_SAVE_FILES.replace(
    "</PreferenceScreen>\n",
    """\

    <SwitchPreference
            android:key="save_file_use_srm_extension"
            android:title="@string/save_file_use_srm_extension"
            android:defaultValue="false"
            app:iconSpaceReserved="false" />
</PreferenceScreen>
""",
)

PREF_UPDATES_GITHUB = base.PREF_UPDATES_GITHUB.replace(
    "</PreferenceScreen>\n",
    """\

    <ListPreference
        android:key="github_update_channel"
        android:title="@string/update_channel_title"
        android:summary="%s"
        android:entries="@array/update_channel_options"
        android:entryValues="@array/update_channel_values"
        android:defaultValue="stable_and_prerelease"
        app:iconSpaceReserved="false"
        app:dependency="github_check_for_updates" />
</PreferenceScreen>
""",
)

ARRAYS_XML = base.ARRAYS_XML.replace(
    "</resources>\n",
    """\
    <string-array name="video_renderer_values">
        <item>software</item>
        <item>opengl</item>
        <item>vulkan</item>
        <item>compute</item>
    </string-array>
    <string-array name="update_channel_values">
        <item>stable</item>
        <item>stable_and_prerelease</item>
    </string-array>
</resources>
""",
)

STRINGS_XML = base.STRINGS_XML.replace(
    "</resources>\n",
    """\
    <string name="category_video">Video</string>
    <string name="input">Input</string>
    <string name="retroachievements">RetroAchievements</string>
    <string name="renderer">Renderer</string>
    <string name="threaded_rendering">Threaded rendering</string>
    <string name="video_retroarch_shader_source_title">Shader source</string>
    <string name="video_retroarch_shader_preset_title">Shader preset</string>
    <string name="video_retroarch_shader_root_title">Shader folder</string>
    <string name="key_mapping">Key mapping</string>
    <string name="ra_enabled">Enable RetroAchievements</string>
    <string name="ra_hardcore">Hardcore mode</string>
    <string name="system_dldi_sd_card_enabled">DLDI SD card</string>
    <string name="system_dldi_sd_card_dir">DLDI SD card folder</string>
    <string name="save_internal_config_as_file">Save internal config as a file</string>
    <string name="save_file_use_srm_extension">Use .srm extension</string>
    <string name="update_channel_title">Update channel</string>
    <string name="cycle_layouts">Layouts for cycling</string>
    <string name="cycle_layouts_summary">Choose the layouts used by the Cycle layout shortcut, in library order. No selection disables cycling.</string>
    <string name="rom_covers_enabled">Use cover art in ROM library</string>
    <string name="rom_covers_enabled_summary">Turn off to show native DS/DSi icons. Individual game icon choices take priority.</string>
    <string name="screenshot_directory">Screenshot folder</string>
    <string name="sync_rtc_on_resume">Sync clock when returning to the game</string>
    <string name="sync_rtc_on_resume_summary">Update the emulated clock after returning from sleep or another app, keeping any custom clock offset.</string>
    <string name="emulated_clock">Emulated clock</string>
    <string name="video_low_latency">Low latency</string>
    <string name="video_low_latency_summary">Prioritizes control response. May reduce performance and smoothness. Applies when starting a game.</string>
    <string name="freedreno_settings">Freedreno settings</string>
    <string name="freedreno_name_fd_dev_features">FD_DEV_FEATURES</string>
    <string name="freedreno_name_tu_debug">TU_DEBUG</string>
    <string name="freedreno_name_fd_mesa_debug">FD_MESA_DEBUG</string>
    <string name="wfc_settings_title">Nintendo WFC settings</string>
    <string name="wfc_settings_summary">With built-in firmware, store wfcsettings.bin in a folder you can sync with a PC. An existing file is kept; an empty folder receives your current profile. Set the same MAC address on both emulators and sync only while both are closed. Changes apply the next time you launch a game.</string>
    <string name="wfc_settings_directory">WFC settings folder</string>
    <string name="wfc_settings_use_internal">Use app storage for WFC</string>
    <string name="wfc_settings_reset_summary">Return to the previous internal profile. Files in the selected folder are kept.</string>
    <string name="dsi_profiles">DSi profiles</string>
    <string-array name="video_renderer_options">
        <item>Software</item>
        <item>OpenGL</item>
        <item>Vulkan</item>
        <item>Compute</item>
    </string-array>
    <string-array name="update_channel_options">
        <item>Stable</item>
        <item>Stable and pre-release</item>
    </string-array>
</resources>
""",
)

LOCKED_LIST_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedListPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = androidx.preference.R.attr.dialogPreferenceStyle,
) : ListPreference(context, attrs, defStyleAttr) {
    var isInGameLocked: Boolean = false
}
"""

LOCKED_SWITCH_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedSwitchPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
    defStyleAttr: Int = androidx.preference.R.attr.switchPreferenceStyle,
) : SwitchPreference(context, attrs, defStyleAttr) {
    var isInGameLocked: Boolean = false
}
"""

LOCKED_ROW_KT = """\
package me.magnum.melonds.ui.settings.preferences

class InGameLockedPreference @JvmOverloads constructor(
    context: Context,
    attrs: AttributeSet? = null,
) : Preference(context, attrs) {
    var isInGameLocked: Boolean = false
}
"""

RA_PROFILE_PREFERENCE_KT = """\
package me.magnum.melonds.ui.settings.preferences

class RetroAchievementsProfilePreference(context: Context, attrs: AttributeSet?) : Preference(context, attrs) {
    init {
        isSelectable = false
        isVisible = false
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
        private const val KEY_DUAL_SCREEN_PRESET = "dual_screen_preset"
    }

    private inline fun <reified T> getEnumPreference(key: String, default: T): T where T : Enum<T> {
        val value = preferences.getString(key, default.name.lowercase()) ?: return default
        return runCatching { enumValueOfIgnoreCase<T>(value) }.getOrDefault(default)
    }

    private fun getTreeDocument(uri: Uri?, key: String): DocumentFile? {
        if (uri == null) {
            return null
        }
        return runCatching { DocumentFile.fromTreeUri(context, uri) }.onFailure { Log.w(TAG, "Could not access $key=$uri", it) }.getOrNull()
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
        return getEnumPreference("theme", Theme.LIGHT)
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

    override suspend fun getEmulatorConfiguration(dsiProfile: DSiProfile?): EmulatorConfiguration {
        return EmulatorConfiguration(
            lowLatencyEnabled = preferences.getBoolean("video_low_latency", false),
            rtcOffsetMinutes = preferences.getInt("rtc_offset_minutes", 0).coerceIn(-1440, 1440),
            wfcSettingsPath = preferences.getString("wfc_settings_file", null),
        )
    }

    override fun isRtcSyncOnResumeEnabled(): Boolean {
        return preferences.getBoolean("sync_rtc_on_resume", true)
    }

    override fun isRomCoverEnabled(): Boolean {
        return preferences.getBoolean("rom_covers_enabled", true)
    }

    override fun useCustomBios(): Boolean {
        return preferences.getBoolean("use_custom_bios", false)
    }

    override fun getDsBiosDirectory(): Uri? {
        val dirPreference = preferences.getStringSet("bios_dir", null)?.firstOrNull()
        return dirPreference?.toUri()
    }

    override fun getDsiBiosDirectory(): Uri? = getDsiProfile()?.directoryUri?.toUri()

    private fun migrateDsiProfileIfRequired() {
        if (preferences.contains("dsi_profiles")) return
        val directory = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
        val profile = directory?.let { DSiProfile(UUID.randomUUID().toString(), context.getString(me.magnum.melonds.R.string.dsi_profile_initial), it) }
        writeDsiProfileSettings(DSiProfileSettings(listOfNotNull(profile), profile?.id))
    }

    override fun getDsiProfileSettings(): DSiProfileSettings {
        val value = preferences.getString("dsi_profiles", null) ?: return DSiProfileSettings()
        return runCatching { json.decodeFromString<DSiProfileSettings>(value) }.getOrDefault(DSiProfileSettings())
    }

    private fun writeDsiProfileSettings(settings: DSiProfileSettings) {
        preferences.edit { putString("dsi_profiles", json.encodeToString(DSiProfileSettings.serializer(), settings)) }
    }

    override fun getScreenshotDirectory(): Uri? {
        return preferences.getStringSet("screenshot_directory", null)?.firstOrNull()?.toUri()
    }

    override fun getLayoutCycleIds(): Set<UUID>? {
        return preferences.getStringSet("input_cycle_layout_ids", null)?.mapNotNull { runCatching { UUID.fromString(it) }.getOrNull() }?.toSet()
    }

    override fun isJitEnabled(): Boolean {
        val defaultJitEnabled = Build.SUPPORTED_64_BIT_ABIS.isNotEmpty()
        return preferences.getBoolean("enable_jit", defaultJitEnabled)
    }

    override fun getCurrentVideoRenderer(): VideoRenderer {
        val videoRendererPreference = preferences.getString("video_renderer", "software")!!
        return VideoRenderer.valueOf(videoRendererPreference.uppercase())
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

    override fun useSrmExtensionForSaveFiles(): Boolean {
        return preferences.getBoolean("save_file_use_srm_extension", false)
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
        return getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)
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

    override fun getDualScreenPreset(): DualScreenPreset {
        return getEnumPreference(KEY_DUAL_SCREEN_PRESET, DualScreenPreset.OFF)
    }

    private fun observeRetroArchShaderLibraryVersion(): Flow<Long> {
        return getOrCreatePreferenceSharedFlow(RetroArchShaderLibraryManager.KEY_LIBRARY_VERSION) {
            preferences.getLong(RetroArchShaderLibraryManager.KEY_LIBRARY_VERSION, 0L)
        }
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

    override fun setDualScreenPreset(preset: DualScreenPreset) {
        preferences.edit {
            putString(KEY_DUAL_SCREEN_PRESET, preset.name.lowercase())
        }
    }

    private fun getRomParentDirectory(rom: Rom): Uri {
        return rom.parentTreeUri?.let {
            uriHandler.getUriTreeDocument(rom.parentTreeUri)?.uri
        } ?: throw Exception("Could not determine ROMs parent document")
    }
}
"""

GITHUB_MODULE_KT = """\
package me.magnum.melonds.di

object GitHubProdModule {
    @Provides
    @Singleton
    fun provideUpdatesRepository(
        @ApplicationContext context: Context,
        gitHubApi: GitHubApi,
        sharedPreferences: SharedPreferences,
    ): UpdatesRepository {
        val statePreferences = context.getSharedPreferences("preferences-github", Context.MODE_PRIVATE)
        return GitHubProdUpdatesRepository(context, gitHubApi, sharedPreferences, statePreferences)
    }
}
"""

UPDATES_KT = """\
package me.magnum.melonds.github.repositories

import me.magnum.melonds.github.PREF_KEY_GITHUB_CHECK_FOR_UPDATES
import me.magnum.melonds.github.PREF_KEY_GITHUB_UPDATE_CHANNEL

class GitHubProdUpdatesRepository(
    private val context: Context,
    private val api: GitHubApi,
    private val settingsPreferences: SharedPreferences,
    private val statePreferences: SharedPreferences,
) : UpdatesRepository {
    companion object {
        private const val KEY_SKIP_VERSION = "github_updates_skip_version"
        private const val KEY_LAST_UPDATE_CHECK = "github_updates_last_check"
    }

    override suspend fun checkNewUpdate(): Result<AppUpdate?> {
        val skippedVersion = Version.parseOrNull(
            statePreferences.getString(KEY_SKIP_VERSION, null),
        )
        val channel = GitHubUpdateChannel.fromPreference(
            settingsPreferences.getString(
                PREF_KEY_GITHUB_UPDATE_CHANNEL,
                GitHubUpdateChannel.STABLE_AND_PRERELEASE.preferenceValue,
            ),
        )
        return select(skippedVersion, channel)
    }

    override fun skipUpdate(update: AppUpdate) {
        statePreferences.edit {
            putString(KEY_SKIP_VERSION, update.newVersion.toString())
        }
    }

    private fun shouldCheckUpdates(): Boolean {
        return GitHubUpdateCheckPolicy.shouldCheckProduction(
            enabled = settingsPreferences.getBoolean(PREF_KEY_GITHUB_CHECK_FOR_UPDATES, true),
            lastCheckMillis = statePreferences.getLong(KEY_LAST_UPDATE_CHECK, -1L),
        )
    }

    private fun updateLastUpdateCheckTime() {
        statePreferences.edit {
            putLong(KEY_LAST_UPDATE_CHECK, nowMillis())
        }
    }
}
"""

GITHUB_CONSTANTS_KT = base.GITHUB_CONSTANTS_KT + 'const val PREF_KEY_GITHUB_UPDATE_CHANNEL = "github_update_channel"\n'

SRAM_KT = """\
package me.magnum.melonds.impl.emulator

class SramProvider(private val settingsRepository: SettingsRepository) {
    fun getSramForRom(rom: Rom, saveDirectory: Uri? = null): Uri {
        val rootDirUri = saveDirectory ?: settingsRepository.getSaveFileDirectory(rom)
        val romFileName = romDocument?.name ?: throw SramLoadException("Cannot determine SRAM file name")
        val extension = if (settingsRepository.useSrmExtensionForSaveFiles()) "srm" else "sav"
        val sramFileName = romFileName.replaceAfterLast('.', extension, "$romFileName.$extension")
        return rootDocument.findFile(sramFileName)?.uri ?: throw SramLoadException("no save")
    }
}
"""

ROMS_REPOSITORY_KT = """\
package me.magnum.melonds.impl

class FileSystemRomsRepository : RomsRepository {
    private suspend fun frontendLibrary(waitForScan: Boolean): FrontendLibrary {
        val directories = settingsRepository.getRomSearchDirectories().filter { directory ->
            hasPersistedReadPermission(directory) &&
                runCatching { uriHandler.getUriTreeDocument(directory)?.canRead() == true }.getOrDefault(false)
        }
        return FrontendLibrary(directories, romSnapshot())
    }

    private fun readRomInConfiguredTree(documentId: String, directories: List<Uri>): Rom? {
        val directory = directories.firstOrNull { documentId.startsWith(it.rootId) } ?: return null
        val parentUri = DocumentsContract.buildDocumentUriUsingTree(directory, parentId)
        return romFileProcessorFactory.getFileRomProcessorForDocument(document)?.getRomFromUri(uri, parentUri)
    }

    override suspend fun getRomAtUri(uri: Uri): Rom? = withContext(Dispatchers.IO) {
        romFileProcessorFactory.getFileRomProcessorForDocument(uri)
            ?.getRomFromUri(uri, null)
    }

    private fun enqueueRomMetadata(rom: Rom): Deferred<Rom?>? {
        return metadataLoader.request(rom.uri to version) {
            romFileProcessorFactory.getFileRomProcessorForFileName(rom.fileName)
                ?.getRomFromUri(rom.uri, rom.parentTreeUri)
        }
    }

    private suspend fun processDirectory(directoryUri: Uri, collector: FlowCollector<Rom>) {
        for (fileState in updatedFiles) {
            val rom = Rom(
                name = fileState.name.substringBeforeLast('.'),
                uri = fileState.uri,
                parentTreeUri = fileState.parentUri,
                metadataPending = true,
            )
            collector.emit(rom)
        }
    }

    private fun collectFiles(currentDirectoryUri: Uri, accumulator: MutableList<DirectoryFileState>) {
        accumulator.add(
            DirectoryFileState(
                uri = fileUri,
                parentUri = currentDirectoryUri,
                name = name,
            )
        )
    }
}
"""

VIEW_MODEL_KT = """\
package me.magnum.melonds.ui.emulator

class EmulatorViewModel(private val settingsRepository: SettingsRepository) : ViewModel() {
    private fun launchEmulator(args: LaunchArgs) {
        when (args) {
            is LaunchArgs.RomUri -> loadFrontendRom { romsRepository.getFrontendRomAtUri(args.uri) }
            is LaunchArgs.RomPath -> loadFrontendRom { romsRepository.getFrontendRomAtPath(args.path) }
        }
    }

    private fun frontendRomLaunchState(lookup: FrontendRomLookup): EmulatorState {
        val message = when (lookup) {
            is FrontendRomLookup.Found -> {
                val saveDirectory = if (settingsRepository.saveNextToRomFile()) {
                    lookup.rom.parentTreeUri
                } else {
                    settingsRepository.getSaveFileDirectory()
                }
                if (saveDirectory != null) return EmulatorState.ValidatingRom(lookup.rom, saveDirectory)
                context.getString(R.string.frontend_save_missing_directory)
            }
        }
        return EmulatorState.FrontendSaveSelectionRequired(message)
    }
}
"""

# 0.8.1's new classes that keep preferences: the loss-alerts switch, the single-panel preset and the multiplayer room's.
APPLICATION_KT = """\
package me.magnum.melonds

class MelonDSApplication : Application(), Configuration.Provider {
    companion object {
        const val LOSS_ALERTS_KEY = "ra_loss_alerts"
    }

    @Inject lateinit var preferences: SharedPreferences

    override fun onCreate() {
        if (!preferences.contains(LOSS_ALERTS_KEY)) {
            preferences.edit().putBoolean(LOSS_ALERTS_KEY, previouslyAllowed).apply()
        }
    }

    fun recoverUnexpectedHardcoreOfflineLossIfNeeded() {
        if (!preferences.getBoolean(LOSS_ALERTS_KEY, false)) return
    }
}
"""

LOSS_ALERTS = """\
        preferenceManager.sharedPreferences?.edit()?.putBoolean(MelonDSApplication.LOSS_ALERTS_KEY, enabled)?.apply()
        lossAlerts.isChecked = preferenceManager.sharedPreferences?.getBoolean(MelonDSApplication.LOSS_ALERTS_KEY, false) == true
"""

PANEL_PRESET_KT = """\
package me.magnum.melonds.impl.layout

class SinglePanelPresetPreference @Inject constructor(
    private val preferences: SharedPreferences,
) {
    internal fun edit() {
        preferences.edit { putString(KEY, encoded.toString()) }
    }

    private fun read(): SinglePanelPresetState {
        val stored = JSONObject(preferences.getString(KEY, "{}") ?: "{}")
    }

    private companion object {
        const val KEY = "single_panel_screen_preset_options"
    }
}
"""

MP_SESSION_KT = """\
package me.magnum.melonds.multiplayer

object MultiplayerSession {
    private fun mac(context: Context): ByteArray {
        val preferences = context.getSharedPreferences("watermelon_multiplayer", Context.MODE_PRIVATE)
        val stored = preferences.getString("mac", null)
        check(preferences.edit().putString("mac", bytes.joinToString("")).commit())
        return bytes
    }
}
"""

MP_ACTIVITY_KT = """\
package me.magnum.melonds.multiplayer

class MultiplayerActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        val preferences = getSharedPreferences("watermelon_multiplayer", Context.MODE_PRIVATE)
        val actions = MultiplayerActions(
            permissionPrompted = { preferences.getBoolean("permission_prompted", false) },
            markPermissionPrompted = { preferences.edit().putBoolean("permission_prompted", true).apply() },
        )
    }
}
"""

MP_NETWORK_KT = """\
package me.magnum.melonds.multiplayer

object MultiplayerDirectNetwork {
    suspend fun create(context: Context, code: String) {
        val preferences = withContext(Dispatchers.IO) {
            application.getSharedPreferences("watermelon_multiplayer", Context.MODE_PRIVATE)
        }
        val previousName = withContext(Dispatchers.IO) { preferences.getString("direct_network_name", null) }
        check(preferences.edit().putString("direct_network_name", pending.name).commit()) {
            "Could not remember the direct network"
        }
    }
}
"""

MP_PROFILE_KT = """\
package me.magnum.melonds.multiplayer

data class MultiplayerProfile(val nickname: String, val symbol: String) {
    companion object {
        fun load(context: Context): MultiplayerProfile {
            val preferences = PreferenceManager.getDefaultSharedPreferences(context.applicationContext)
            return MultiplayerProfile(
                nickname = preferences.getString("firmware_settings_nickname", "Player").orEmpty().take(NICKNAME_LENGTH),
                symbol = context.applicationContext.getSharedPreferences("watermelon_multiplayer", Context.MODE_PRIVATE)
                    .getString("symbol", "star").takeIf { it in SYMBOLS }.orEmpty(),
            )
        }

        fun save(context: Context, profile: MultiplayerProfile): Boolean {
            val saved = PreferenceManager.getDefaultSharedPreferences(context.applicationContext).edit()
                .putString("firmware_settings_nickname", nickname)
                .commit()
            return saved && context.applicationContext.getSharedPreferences("watermelon_multiplayer", Context.MODE_PRIVATE)
                .edit().putString("symbol", profile.symbol.takeIf { it in SYMBOLS }.orEmpty()).commit()
        }
    }
}
"""

RA_PROFILE_KT = """\
package me.magnum.melonds.common.retroachievements

class AndroidRAUserProfileStore(private val sharedPreferences: SharedPreferences) : RAUserProfileStore {

    private companion object {
        const val USERNAME_KEY = "ra_profile_username"
        const val SCORE_KEY = "ra_profile_score"
        const val SOFTCORE_SCORE_KEY = "ra_profile_softcore_score"
    }

    private fun writeProfile(profile: RAUserProfile) {
        sharedPreferences.edit {
            putString(USERNAME_KEY, profile.username)
            putLong(SCORE_KEY, profile.score)
            putLong(SOFTCORE_SCORE_KEY, profile.softcoreScore)
        }
    }

    private fun readProfile(): RAUserProfile? {
        val username = sharedPreferences.getString(USERNAME_KEY, null) ?: return null
        return RAUserProfile(
            username = username,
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

RA_ENDPOINT_KT = """\
package me.magnum.melonds.common.retroachievements

object RetroAchievementsEndpointStorage {
    const val OFFICIAL_CLIENT_HOST = "https://retroachievements.org"

    const val KEY_BACKEND = "ra_offline_backend"
    const val KEY_EXTERNAL_ACTIVE = "ra_offline_proxy_external_active"
    const val KEY_PROXY_CLIENT_HOST = "ra_offline_proxy_client_host"
    const val KEY_GENERATION = "ra_endpoint_generation"
    const val KEY_HARDCORE = "ra_hardcore_enabled"
    const val KEY_OFFLINE_SOFTCORE_ENABLED = "ra_offline_softcore_enabled"

    private const val KEY_HARDCORE_RESTORE_PENDING = "ra_proxy_hardcore_restore_pending"

    fun migrate(preferences: SharedPreferences) {
        if (!preferences.contains(KEY_BACKEND)) {
            preferences.edit()
                .putString(KEY_BACKEND, RetroAchievementsOfflineBackend.BUILT_IN.preferenceValue)
                .commit()
        }
    }

    fun snapshot(preferences: SharedPreferences): Snapshot {
        val backend = preferences.getString(KEY_BACKEND, RetroAchievementsOfflineBackend.BUILT_IN.preferenceValue)
        val externalActive = preferences.getBoolean(KEY_EXTERNAL_ACTIVE, false)
        val proxyHost = preferences.getString(KEY_PROXY_CLIENT_HOST, null)
        val builtInEnabled = preferences.getBoolean(KEY_OFFLINE_SOFTCORE_ENABLED, true)
        return Snapshot(backend, externalActive, proxyHost, builtInEnabled, preferences.getLong(KEY_GENERATION, 0L))
    }

    fun activate(preferences: SharedPreferences, host: Host) {
        val editor = preferences.edit()
            .putBoolean(KEY_EXTERNAL_ACTIVE, true)
            .putString(KEY_PROXY_CLIENT_HOST, host.clientHost)
            .putLong(KEY_GENERATION, nextGeneration(preferences))
        if (preferences.getBoolean(KEY_HARDCORE, false)) {
            editor
                .putBoolean(KEY_HARDCORE_RESTORE_PENDING, true)
                .putBoolean(KEY_HARDCORE, false)
        }
        editor.apply()
    }

    private fun nextGeneration(preferences: SharedPreferences): Long {
        return preferences.getLong(KEY_GENERATION, 0L) + 1
    }
}
"""

SHADER_LIBRARY_KT = """\
package me.magnum.melonds.impl

class RetroArchShaderLibraryManager(private val context: Context, private val preferences: SharedPreferences) {
    companion object {
        const val KEY_LIBRARY_VERSION = "video_retroarch_shader_library_version"
    }

    private fun recordInstall() {
        preferences.edit()
            .putLong(KEY_LIBRARY_VERSION, System.currentTimeMillis())
            .apply()
    }
}
"""

BACKUP_MANAGER_KT = """\
package me.magnum.melonds.impl

class SettingsBackupManager(private val context: Context, private val preferences: SharedPreferences) {
    companion object {
        private const val SETTINGS_MIRROR_FALLBACK_URI = "settings_mirror_fallback_uri"
        private const val SETTINGS_MIRROR_ENABLED = "save_internal_config_as_file"
    }

    fun isMirrorEnabled(): Boolean {
        return preferences.getBoolean(SETTINGS_MIRROR_ENABLED, false)
    }

    fun rememberMirrorFallback(treeUri: Uri) {
        preferences.edit().putString(SETTINGS_MIRROR_FALLBACK_URI, treeUri.toString()).apply()
    }

    private fun getConfiguredMirrorDirectory(): Uri? {
        if (!preferences.getBoolean("use_rom_dir", true)) {
            preferences.getStringSet("sram_dir", null)?.firstOrNull()?.let { return it.toUri() }
        }
        preferences.getString(SETTINGS_MIRROR_FALLBACK_URI, null)?.let { return it.toUri() }
        return preferences.getStringSet("rom_search_dirs", null)?.firstOrNull()?.toUri()
    }

    suspend fun restore(treeUri: Uri) {
        val root = DocumentFile.fromTreeUri(context, treeUri) ?: return
        val settingsDoc = root.findFile("settings.json") ?: return
        restoreSettingsJson(JSONObject(settingsDoc.readText()))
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

DEBUG_STATE_KT = """\
package me.magnum.melonds.debug

internal object DebugCommandStateStore {
    private const val PREFERENCES_NAME = "debug_command_state"
    private const val KEY_LAST_ROM_URI = "last_rom_uri"

    fun onEmulatorActivitySeen(context: Context, activity: EmulatorActivity) {
        val romUri = activity.intent?.data ?: return
        context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE).edit(commit = true) {
            putString(KEY_LAST_ROM_URI, romUri.toString())
        }
    }

    fun getLastRomUri(context: Context): Uri? {
        val uri = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)
            .getString(KEY_LAST_ROM_URI, null)
            ?: return null
        return Uri.parse(uri)
    }
}
"""

TRACKER_KT = """\
package me.magnum.melonds.impl.retroachievements.offline

class HardcoreOfflineLossTracker @Inject constructor(@ApplicationContext context: Context) {
    private val sharedPreferences = context.getSharedPreferences(PREFERENCES_NAME, Context.MODE_PRIVATE)

    fun markPendingSubmissions(userId: String, contentId: String, gameTitle: String, achievementCount: Int, leaderboardCount: Int) {
        sharedPreferences.edit()
            .putString(KEY_USER_ID, userId)
            .putString(KEY_CONTENT_ID, contentId)
            .putString(KEY_GAME_TITLE, gameTitle)
            .putInt(KEY_ACHIEVEMENT_COUNT, achievementCount)
            .putInt(KEY_LEADERBOARD_COUNT, leaderboardCount)
            .commit()
    }

    private fun peekPendingUnlocks(): PendingHardcoreUnlockLoss? {
        val userId = sharedPreferences.getString(KEY_USER_ID, null) ?: return null
        val contentId = sharedPreferences.getString(KEY_CONTENT_ID, null) ?: return null
        val gameTitle = sharedPreferences.getString(KEY_GAME_TITLE, null).orEmpty().ifBlank { contentId }
        return PendingHardcoreUnlockLoss(
            userId = userId,
            contentId = contentId,
            gameTitle = gameTitle,
            achievementCount = sharedPreferences.getInt(KEY_ACHIEVEMENT_COUNT, 0),
            leaderboardCount = sharedPreferences.getInt(KEY_LEADERBOARD_COUNT, 0),
        )
    }

    private companion object {
        private const val PREFERENCES_NAME = "hardcore_offline_loss_tracker"
        private const val KEY_USER_ID = "user_id"
        private const val KEY_CONTENT_ID = "content_id"
        private const val KEY_GAME_TITLE = "game_title"
        private const val KEY_ACHIEVEMENT_COUNT = "achievement_count"
        private const val KEY_LEADERBOARD_COUNT = "leaderboard_count"
    }
}
"""

RECEIVER_KT = """\
package me.magnum.melonds.debug

class ReleaseStateCommandReceiver : BroadcastReceiver() {
    private suspend fun handleIntent(context: Context, intent: Intent) {
        val entryPoint = DebugCommandEntryPoint.resolve(context)
        val toolsEnabled = entryPoint.sharedPreferences().getBoolean(KEY_RENDERER_DEBUG_TOOLS_ENABLED, false)
    }

    private fun handleSetRenderer(
        entryPoint: DebugCommandEntryPoint,
        intent: Intent,
    ) {
        val preferences = entryPoint.sharedPreferences()
        val legacyFastPathPreference =
            preferences.getBoolean(KEY_VULKAN_FASTPATH_ENABLED, false)
        preferences.edit(commit = true) {
            putString(KEY_VIDEO_RENDERER, renderer.name.lowercase(Locale.US))
        }
    }

    private fun handleSetFrameskip(entryPoint: DebugCommandEntryPoint, intent: Intent) {
        val manualValue = intent.getIntExtra(EXTRA_MANUAL_VALUE, -1)
        entryPoint.sharedPreferences().edit(commit = true) {
            putString(KEY_FRAMESKIP_MODE, mode)
            putBoolean(KEY_RENDERER_DEBUG_LATCH_TRACE_ENABLED, it)
        }
    }

    companion object {
        private const val KEY_RENDERER_DEBUG_TOOLS_ENABLED = "video_renderer_debug_tools_enabled"
        private const val KEY_VIDEO_RENDERER = "video_renderer"
        private const val KEY_VULKAN_FASTPATH_ENABLED = "video_vulkan_fastpath_enabled"
        private const val KEY_FRAMESKIP_MODE = "frameskip_mode"
        private const val EXTRA_MANUAL_VALUE = "manual_value"
        private const val KEY_RENDERER_DEBUG_LATCH_TRACE_ENABLED =
            "video_renderer_debug_latch_trace_enabled"
    }
}
"""
SETTINGS_KTS = 'rootProject.name = "WatermelonDS"\ninclude(":app")\ninclude(":common")\ninclude(":masterswitch")\ninclude(":rcheevos-api")\n'

# rc3's DSi pick: the dsi_profiles row opens a dialog whose Add launches the picker the fragment registers, which
# persists the grant and saves the folder as a profile.
PROFILE_PICKER = """\
        findPreference<Preference>("dsi_profiles")!!.setOnPreferenceClickListener {
            showProfiles()
            true
        }
"""
PICKER_FIELD = """\
    private val profilePicker = registerForActivityResult(DirectoryPickerContract(Permission.READ_WRITE)) { uri ->
        if (uri != null) {
            uriPermissionManager.persistDirectoryPermissions(uri, Permission.READ_WRITE)
            editProfileName(DSiProfile(UUID.randomUUID().toString(), "", uri.toString()))
        }
    }

"""

FILES = {
    **base.FILES,
    melonds.APP_CONFIG: APP_CONFIG_KT,
    melonds.GRADLE: GRADLE_KTS,
    melonds.WORKFLOW: WORKFLOW,
    melondsfamily.SETTINGS: SETTINGS_KTS,
    XML + "pref_main.xml": PREF_MAIN,
    XML + "pref_video.xml": PREF_VIDEO,
    XML + "pref_input.xml": PREF_INPUT,
    XML + "pref_retroachievements.xml": PREF_RETROACHIEVEMENTS,
    XML + "pref_system.xml": PREF_SYSTEM,
    XML + "pref_save_files.xml": PREF_SAVE_FILES,
    XML + "pref_general.xml": PREF_GENERAL,
    XML + "pref_roms.xml": PREF_ROMS,
    XML + "pref_custom_firmware.xml": PREF_CUSTOM_FIRMWARE,
    XML + "pref_internal_firmware_settings.xml": PREF_FIRMWARE,
    GITHUB_XML + "pref_general_updates.xml": PREF_UPDATES_GITHUB,
    FRAGMENTS + "VideoPreferencesFragment.kt": base.fragment("VideoPreferencesFragment", "pref_video", LISTENER),
    FRAGMENTS + "InputPreferencesFragment.kt": base.fragment("InputPreferencesFragment", "pref_input", LISTENER),
    FRAGMENTS + "RetroAchievementsPreferencesFragment.kt": base.fragment("RetroAchievementsPreferencesFragment", "pref_retroachievements", LOSS_ALERTS),
    FRAGMENTS + "CustomFirmwarePreferencesFragment.kt": base.fragment("CustomFirmwarePreferencesFragment", "pref_custom_firmware", PROFILE_PICKER).replace(
        "    override fun onCreatePreferences", PICKER_FIELD + "    override fun onCreatePreferences"
    ),
    # rc3's four new marked files, each a stub with its real first marked line.
    melonds.PKG + "impl/FreedrenoSettings.kt": "package me.magnum.melonds.impl\n\nobject FreedrenoSettings {\n    fun applyAtStartup(context: Context) {\n        val preferences = PreferenceManager.getDefaultSharedPreferences(context)\n    }\n}\n",
    FRAGMENTS + "FreedrenoRestartDialog.kt": "package me.magnum.melonds.ui.settings.fragments\n\nclass FreedrenoRestartDialog : DialogFragment() {\n    fun save() {\n        val preferences = PreferenceManager.getDefaultSharedPreferences(requireContext())\n    }\n}\n",
    FRAGMENTS + "FirmwarePreferencesFragment.kt": base.fragment(
        "FirmwarePreferencesFragment", "pref_internal_firmware_settings", '        PreferenceManager.getDefaultSharedPreferences(context).edit {\n            putString("wfc_settings_file", file.toString())\n        }\n'
    ),
    FRAGMENTS + "SystemPreferencesFragment.kt": base.fragment("SystemPreferencesFragment", "pref_system", "        clockPreference.sharedPreferences?.registerOnSharedPreferenceChangeListener(sharedPreferenceChangeListener)\n"),
    melonds.ARRAYS: ARRAYS_XML,
    melonds.STRINGS: STRINGS_XML,
    PREFERENCES + "InGameLockedListPreference.kt": LOCKED_LIST_KT,
    PREFERENCES + "InGameLockedSwitchPreference.kt": LOCKED_SWITCH_KT,
    PREFERENCES + "InGameLockedPreference.kt": LOCKED_ROW_KT,
    PREFERENCES + "RetroAchievementsProfilePreference.kt": RA_PROFILE_PREFERENCE_KT,
    melonds.REPOSITORY: REPOSITORY_KT,
    melonds.GITHUB_MODULE: GITHUB_MODULE_KT,
    melonds.UPDATES: UPDATES_KT,
    melonds.GITHUB_CONSTANTS: GITHUB_CONSTANTS_KT,
    melonds.SRAM: SRAM_KT,
    melonds.ROMS_REPOSITORY: ROMS_REPOSITORY_KT,
    watermelonds.RA_PROFILE: RA_PROFILE_KT,
    watermelonds.RA_ENDPOINT: RA_ENDPOINT_KT,
    watermelonds.SHADER_LIBRARY: SHADER_LIBRARY_KT,
    watermelonds.BACKUP_MANAGER: BACKUP_MANAGER_KT,
    watermelonds.DEBUG_STATE: DEBUG_STATE_KT,
    watermelonds.TRACKER: TRACKER_KT,
    watermelonds.RECEIVER: RECEIVER_KT,
    watermelonds.VIEW_MODEL: VIEW_MODEL_KT,
    watermelonds.APPLICATION: APPLICATION_KT,
    watermelonds.PANEL_PRESET: PANEL_PRESET_KT,
    watermelonds.MP_SESSION: MP_SESSION_KT,
    watermelonds.MP_ACTIVITY: MP_ACTIVITY_KT,
    watermelonds.MP_NETWORK: MP_NETWORK_KT,
    watermelonds.MP_PROFILE: MP_PROFILE_KT,
}
# Every file the fork's scanner lists as unread holds the marker; one the tree doesn't already hold is a stub.
FILES.update({entry.path: MARKED for entry in watermelonds.SPEC.unread if entry.path not in FILES})

# dsi_bios_dir is no screen's at rc3: only the DSi-profile migration reads it.
SCREEN_KEYS = (base.SCREEN_KEYS - {"dsi_bios_dir"}) | {
    "video_renderer", "enable_threaded_rendering", "video_retroarch_shader_preset", "video_retroarch_shader_root",
    "ra_enabled", "ra_hardcore_enabled", "system_dldi_sd_card_enabled", "system_dldi_sd_card_dir",
    "save_internal_config_as_file", "save_file_use_srm_extension", "github_update_channel",
    "input_cycle_layout_ids", "rom_covers_enabled", "screenshot_directory", "sync_rtc_on_resume", "video_low_latency",
    "video_freedreno_fd_dev_features", "video_freedreno_tu_debug", "video_freedreno_fd_mesa_debug", "wfc_settings_dir",
}
CODE_KEYS = base.CODE_KEYS | {
    "dual_screen_preset", "video_retroarch_shader_library_version", "ra_profile_username", "ra_profile_score",
    "ra_profile_softcore_score", "ra_offline_backend", "ra_offline_proxy_external_active", "ra_offline_proxy_client_host",
    "ra_endpoint_generation", "ra_offline_softcore_enabled", "ra_proxy_hardcore_restore_pending", "settings_mirror_fallback_uri",
    "video_vulkan_fastpath_enabled", "video_renderer_debug_tools_enabled", "frameskip_mode", "video_renderer_debug_latch_trace_enabled",
    "dsi_bios_dir", "dsi_profiles", "rtc_offset_minutes", "wfc_settings_file",
    "ra_loss_alerts", "single_panel_screen_preset_options",
}
GITHUB_KEYS = {"github_updates_last_check", "github_updates_skip_version"}
DEBUG_KEYS = {"last_rom_uri"}
TRACKER_KEYS = {"user_id", "content_id", "game_title", "achievement_count", "leaderboard_count"}
MULTIPLAYER_KEYS = {"mac", "symbol", "permission_prompted", "direct_network_name"}


def tree(files=None):
    files = FILES if files is None else files
    return DictTree(files)


def edit(path, old, new):
    files = dict(FILES)
    assert files[path].count(old) == 1, (path, old)
    files[path] = files[path].replace(old, new)
    return files


def key(scan, name, file=PREFS):
    return next(k for k in scan.facts.keys if k.file == file and k.key == (name,))


def names(scan, file=PREFS):
    return {k.key[0] for k in scan.facts.keys if k.file == file}


class Tags:
    def __init__(self, names):
        self.names = names

    def tags(self, url):
        return {name: f"{name}-commit" for name in self.names}


# --- the release rule ----------------------------------------------------------------------------------

RELEASES_URL = "https://api.github.com/repos/SapphireRhodonite/WatermelonDS/releases?per_page=100"
PACK_FILE = "https://example.invalid/obtainium-emulation-pack-v8.0.1.json"
ENTRY = {
    "id": "me.magnum.melondualds",
    "name": "WatermelonDS",
    "url": "https://github.com/SapphireRhodonite/WatermelonDS",
    "overrideSource": "GitHub",
    "additionalSettings": json.dumps({"includePrereleases": False, "fallbackToOlderReleases": True, "sortMethodChoice": "date"}),
    "allowIdChange": True,
}


def github_release(tag, date, prerelease=False):
    return {"tag_name": tag, "name": tag, "published_at": date, "prerelease": prerelease, "draft": False, "assets": [{"name": f"WatermelonDS-{tag}.apk", "browser_download_url": f"https://example.invalid/{tag}.apk"}]}


def web(releases):
    pages = {
        f"{PACK_API}/releases/latest": json.dumps({"tag_name": "v8.0.1", "assets": [{"name": "obtainium-emulation-pack-v8.0.1.json", "browser_download_url": PACK_FILE}]}),
        PACK_FILE: json.dumps({"apps": [ENTRY]}),
        RELEASES_URL: json.dumps(releases),
    }
    return Http(transport=FakeWeb(pages))


def test_the_scanner_is_registered():
    assert SCANNERS["watermelonds"] is watermelonds
    assert watermelonds.SOURCE == "https://github.com/SapphireRhodonite/WatermelonDS.git"
    assert watermelonds.PACK_ID == "me.magnum.melondualds"


def test_newest_takes_a_final_release_over_the_candidates_before_it(tmp_path):
    releases = [github_release("0.8.1", "2026-12-16T05:58:49Z"), github_release("0.8.0", "2026-11-27T07:57:22Z"), github_release("0.8.0.rc4", "2026-11-19T16:33:12Z"), github_release("0.8.0.rc3", "2026-10-17T02:18:41Z")]
    release = watermelonds.newest(Tags(["0.8.0.rc3", "0.8.0.rc4", "0.8.0", "0.8.1"]), web(releases), tmp_path)
    assert (release.name, release.commit) == ("0.8.1", "0.8.1-commit")


def test_newest_is_the_packs_github_pick(tmp_path):
    releases = [github_release("0.7.0", "2026-06-01T00:00:00Z"), github_release("0.8.0.rc2", "2026-09-25T09:25:00Z"), github_release("0.7.0.rc5", "2026-05-01T00:00:00Z", prerelease=True)]
    release = watermelonds.newest(Tags(["0.7.0", "0.7.0.rc5", "0.8.0.rc2"]), web(releases), tmp_path)
    assert (release.name, release.ref, release.commit) == ("0.8.0.rc2", "refs/tags/0.8.0.rc2", "0.8.0.rc2-commit")


# --- the scan on the made-up tree ----------------------------------------------------------------------


def test_the_places_are_exactly_ten_and_there_is_no_data_place():
    scan = watermelonds.scan(tree())
    assert set(scan.facts.places) == {"bios_ds", "bios_dsi", PREFS, GITHUB, DEBUG, TRACKER, MULTIPLAYER, "roms", "saves", "states"}
    assert scan.facts.systems is None


def test_the_five_preference_files_are_private_places():
    scan = watermelonds.scan(tree())
    for name, module in ((PREFS, melonds.APP_MODULE), (GITHUB, melonds.GITHUB_MODULE), (DEBUG, watermelonds.DEBUG_STATE), (TRACKER, watermelonds.TRACKER), (MULTIPLAYER, watermelonds.MP_SESSION)):
        assert scan.facts.places[name] == Place("file", format="preferences", keys_from="own", at=(Alternative("private", f"shared_prefs/{name}"),))
        assert scan.where[place_item(name)].startswith(f"{module}:")
    assert scan.where[place_item(DEBUG)] == f"{watermelonds.DEBUG_STATE}:9"
    assert scan.where[place_item(TRACKER)] == f"{watermelonds.TRACKER}:4"


def test_screen_and_code_keys_land_in_their_files():
    scan = watermelonds.scan(tree())
    assert names(scan) == SCREEN_KEYS | CODE_KEYS
    assert names(scan, GITHUB) == GITHUB_KEYS
    assert names(scan, DEBUG) == DEBUG_KEYS
    assert names(scan, TRACKER) == TRACKER_KEYS
    assert names(scan, MULTIPLAYER) == MULTIPLAYER_KEYS
    assert len(scan.facts.keys) == 77 and len(scan.facts.places) == 10


def test_0_8_1s_keys_land_with_their_types():
    scan = watermelonds.scan(tree())
    assert key(scan, "ra_loss_alerts") == Key(PREFS, ("ra_loss_alerts",), "bool", "false")  # its switch isn't persistent: the code keeps it
    assert key(scan, "single_panel_screen_preset_options") == Key(PREFS, ("single_panel_screen_preset_options",), "string", "{}")
    assert key(scan, "mac", MULTIPLAYER) == Key(MULTIPLAYER, ("mac",), "string")
    assert key(scan, "symbol", MULTIPLAYER) == Key(MULTIPLAYER, ("symbol",), "string", "star")
    assert key(scan, "permission_prompted", MULTIPLAYER) == Key(MULTIPLAYER, ("permission_prompted",), "bool", "false")
    assert key(scan, "direct_network_name", MULTIPLAYER) == Key(MULTIPLAYER, ("direct_network_name",), "string")
    assert "symbol" not in names(scan) and "firmware_settings_nickname" not in names(scan, MULTIPLAYER)


def test_two_classes_that_open_different_multiplayer_files_are_a_scanner_problem():
    files = edit(watermelonds.MP_NETWORK, '"watermelon_multiplayer"', '"watermelon_network"')
    with pytest.raises(ScanError, match=r"MultiplayerDirectNetwork\.kt: opens watermelon_network\.xml, not watermelon_multiplayer\.xml"):
        watermelonds.scan(tree(files))


def test_rc3_keys_land_with_their_types():
    scan = watermelonds.scan(tree())
    assert key(scan, "input_cycle_layout_ids") == Key(PREFS, ("input_cycle_layout_ids",), "string_set", label="Layouts for cycling")
    assert key(scan, "dsi_profiles") == Key(PREFS, ("dsi_profiles",), "string")
    assert key(scan, "dsi_bios_dir") == Key(PREFS, ("dsi_bios_dir",), "string_set")
    assert key(scan, "rtc_offset_minutes") == Key(PREFS, ("rtc_offset_minutes",), "int", "0")
    assert key(scan, "wfc_settings_file") == Key(PREFS, ("wfc_settings_file",), "string")
    assert key(scan, "screenshot_directory").type == "picker_uri" and key(scan, "wfc_settings_dir").type == "picker_uri"
    assert key(scan, "video_freedreno_tu_debug") == Key(PREFS, ("video_freedreno_tu_debug",), "string", "", label="TU_DEBUG")
    assert key(scan, "ra_profile_score") == Key(PREFS, ("ra_profile_score",), "int", "0")


def test_the_github_state_file_holds_two_keys():
    scan = watermelonds.scan(tree())
    assert key(scan, "github_updates_last_check", GITHUB) == Key(GITHUB, ("github_updates_last_check",), "int", "-1")
    assert key(scan, "github_updates_skip_version", GITHUB) == Key(GITHUB, ("github_updates_skip_version",), "string")
    assert key(scan, "github_check_for_updates") == Key(PREFS, ("github_check_for_updates",), "bool", "true", label="Check for updates")
    assert key(scan, "github_update_channel").values == (("stable", "Stable"), ("stable_and_prerelease", "Stable and pre-release"))
    assert "github_check_for_updates" not in names(scan, GITHUB) and "github_update_channel" not in names(scan, GITHUB)


def test_the_forks_screen_shapes_are_typed():
    scan = watermelonds.scan(tree())
    renderer = key(scan, "video_renderer")
    assert (renderer.type, renderer.default, renderer.label) == ("enum", "software", "Renderer")
    assert renderer.values == (("software", "Software"), ("opengl", "OpenGL"), ("vulkan", "Vulkan"), ("compute", "Compute"))
    assert key(scan, "video_retroarch_shader_preset") == Key(PREFS, ("video_retroarch_shader_preset",), "string", label="Shader preset")
    assert key(scan, "video_retroarch_shader_root") == Key(PREFS, ("video_retroarch_shader_root",), "picker_uri", label="Shader folder")
    for row in ("video_retroarch_shader_source", "input_key_mapping", "ra_profile", "settings_home_video"):
        assert row not in names(scan)


def test_a_row_class_that_starts_persisting_is_a_scanner_problem():
    files = edit(PREFERENCES + "InGameLockedPreference.kt", "    var isInGameLocked: Boolean = false\n", "    override fun onClick() {\n        persistBoolean(true)\n    }\n")
    with pytest.raises(ScanError, match="InGameLockedPreference is listed as a row that stores nothing, but it persists a value"):
        watermelonds.scan(tree(files))


def test_the_enum_helper_gives_code_defaults():
    scan = watermelonds.scan(tree())
    assert key(scan, "theme").default == "light"  # the screen's; the helper's Theme.LIGHT agrees
    assert key(scan, "save_state_location").default == "save_dir"
    assert key(scan, "dual_screen_preset") == Key(PREFS, ("dual_screen_preset",), "string", "off")
    files = edit(melonds.REPOSITORY, 'getEnumPreference("theme", Theme.LIGHT)', "getEnumPreference(themeKey(), Theme.LIGHT)")
    with pytest.raises(ScanError, match=r"SharedPreferencesSettingsRepository\.kt:\d+: the key is themeKey\(\)"):
        watermelonds.scan(tree(files))


def test_a_constant_named_through_the_shader_library_resolves():
    scan = watermelonds.scan(tree())
    assert key(scan, "video_retroarch_shader_library_version") == Key(PREFS, ("video_retroarch_shader_library_version",), "int", "0")
    assert scan.where[key_item(PREFS, ("video_retroarch_shader_library_version",))].startswith(f"{melonds.REPOSITORY}:")


def test_the_retroachievements_stores_keys():
    scan = watermelonds.scan(tree())
    assert key(scan, "ra_profile_username") == Key(PREFS, ("ra_profile_username",), "string", secret=True)
    assert key(scan, "ra_profile_score") == Key(PREFS, ("ra_profile_score",), "int", "0")
    assert key(scan, "ra_offline_backend") == Key(PREFS, ("ra_offline_backend",), "string")  # a computed default is none
    assert key(scan, "ra_offline_proxy_external_active") == Key(PREFS, ("ra_offline_proxy_external_active",), "bool", "false")
    assert key(scan, "ra_offline_softcore_enabled") == Key(PREFS, ("ra_offline_softcore_enabled",), "bool", "true")
    assert key(scan, "ra_endpoint_generation") == Key(PREFS, ("ra_endpoint_generation",), "int", "0")
    assert key(scan, "ra_hardcore_enabled") == Key(PREFS, ("ra_hardcore_enabled",), "bool", "false", label="Hardcore mode")
    assert key(scan, "user_id", TRACKER) == Key(TRACKER, ("user_id",), "string", secret=True)
    assert key(scan, "achievement_count", TRACKER) == Key(TRACKER, ("achievement_count",), "int", "0")
    assert key(scan, "last_rom_uri", DEBUG) == Key(DEBUG, ("last_rom_uri",), "string")


def test_the_mirrors_restore_is_skipped_by_name():
    scan = watermelonds.scan(tree())
    assert key(scan, "settings_mirror_fallback_uri") == Key(PREFS, ("settings_mirror_fallback_uri",), "string")
    files = edit(watermelonds.BACKUP_MANAGER, "    private fun restoreSettingsJson(json: JSONObject) {", "    private fun restoreSettings(json: JSONObject) {")
    with pytest.raises(ScanError, match="the key is key, which isn't a string literal or constant"):
        watermelonds.scan(tree(files))
    files = edit(watermelonds.BACKUP_MANAGER, "    private fun createCheatsJson(): JSONObject {\n        cursor.use {\n            row.put(column, it.getLong(columnIndex))\n        }\n    }\n", "")
    with pytest.raises(ScanError, match=r"SettingsBackupManager\.kt: no function createCheatsJson to skip"):
        watermelonds.scan(tree(files))


def test_secrets():
    scan = watermelonds.scan(tree())
    assert {(k.file, k.key[0]) for k in scan.facts.keys if k.secret} == {(PREFS, "ra_token"), (PREFS, "ra_username"), (PREFS, "ra_profile_username"), (PREFS, "firmware_settings_nickname"), (TRACKER, "user_id")}
    assert watermelonds.is_secret("user_id") and not watermelonds.is_secret("content_id")


def test_the_rom_saves_and_states_places_are_melonds_shapes():
    scan = watermelonds.scan(tree())
    assert scan.facts.places["roms"] == Place("folder", purpose="roms", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),))
    assert scan.facts.places["saves"] == Place(
        "folder",
        purpose="saves",
        at=(Alternative("beside_rom", when="in_roms"), Alternative("app_external", "saves")),
        moved_by=(Mover("picker", kept="grant", needs=(Condition(PREFS, ("use_rom_dir",), "false"),)),),
    )
    assert scan.facts.places["states"] == Place("folder", purpose="states", at=(Alternative("saves"),), moved_by=(Mover("preference", name="save_state_location"),))


def test_the_forks_save_tokens_are_pinned():
    files = edit(melonds.SRAM, 'val extension = if (settingsRepository.useSrmExtensionForSaveFiles()) "srm" else "sav"', 'val extension = settingsRepository.saveExtension()')
    with pytest.raises(ScanError, match="the save file's extension no longer has"):
        watermelonds.scan(tree(files))
    files = edit(melonds.ROMS_REPOSITORY, "parentTreeUri = fileState.parentUri", "parentTreeUri = directoryUri")
    with pytest.raises(ScanError, match="a scanned ROM no longer has"):
        watermelonds.scan(tree(files))
    files = edit(melonds.ROMS_REPOSITORY, "getRomFromUri(rom.uri, rom.parentTreeUri)", "getRomFromUri(rom.uri, null)")
    with pytest.raises(ScanError, match="a scanned ROM's details no longer has"):
        watermelonds.scan(tree(files))
    files = edit(melonds.REPOSITORY, 'getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)', 'getEnumPreference("save_state_location", SaveStateLocation.ROM_DIR)')
    with pytest.raises(ScanError, match="the states rule no longer has"):
        watermelonds.scan(tree(files))


def test_a_frontends_launch_is_pinned_to_the_picked_folders_and_the_saves_rule():
    for path, old, new, problem in (
        (melonds.ROMS_REPOSITORY, "getRomFromUri(uri, parentUri)", "getRomFromUri(uri, uri)", "a ROM a frontend launches no longer has"),
        (melonds.ROMS_REPOSITORY, "hasPersistedReadPermission(directory) &&", "", "a ROM a frontend launches no longer has"),
        (watermelonds.VIEW_MODEL, "romsRepository.getFrontendRomAtUri(args.uri)", "romsRepository.getRomAtUri(args.uri)", "a frontend's launch no longer has"),
        (watermelonds.VIEW_MODEL, "lookup.rom.parentTreeUri", "context.getExternalFilesDir(null)", "a frontend's saves no longer has"),
        (melonds.SRAM, "saveDirectory ?: settingsRepository.getSaveFileDirectory(rom)", "saveDirectory", "the save folder no longer has"),
    ):
        with pytest.raises(ScanError, match=problem):
            watermelonds.scan(tree(edit(path, old, new)))


def test_the_two_bios_folders_are_melonds():
    scan = watermelonds.scan(tree())
    picker = (Mover("picker", kept="grant"),)
    assert scan.facts.places["bios_ds"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=picker,
        holds=(BiosFile("bios7.bin", (0x4000,)), BiosFile("bios9.bin", (0x1000,)), BiosFile("firmware.bin", (0x20000, 0x40000, 0x80000))),
    )
    assert scan.facts.places["bios_dsi"].marker == "nand.bin"


def test_the_dsi_folder_is_picked_from_the_profiles_dialog_and_kept_in_the_grant_table():
    scan = watermelonds.scan(tree())
    assert scan.facts.places["bios_dsi"] == Place(
        "folder", purpose="bios", at=(Alternative("none"),), moved_by=(Mover("picker", kept="grant"),), marker="nand.bin",
        holds=(BiosFile("bios7.bin", (0x10000,)), BiosFile("bios9.bin", (0x10000,)), BiosFile("firmware.bin", (0x20000,)), BiosFile("nand.bin")),
    )
    assert scan.where[place_item("bios_dsi")].startswith(f"{melonds.VERIFIER}:")


def test_the_dsi_pick_still_reads_in_its_screen_shape():
    files = dict(FILES)
    files[XML + "pref_custom_firmware.xml"] = base.PREF_CUSTOM_FIRMWARE
    files[FRAGMENTS + "CustomFirmwarePreferencesFragment.kt"] = base.fragment("CustomFirmwarePreferencesFragment", "pref_custom_firmware")
    scan = watermelonds.scan(tree(files))
    assert scan.facts.places["bios_dsi"].marker == "nand.bin"
    assert key(scan, "dsi_bios_dir").type == "picker_uri"


def test_a_profile_pick_without_its_launch_or_grant_is_a_scanner_problem():
    files = edit(FRAGMENTS + "CustomFirmwarePreferencesFragment.kt", "DirectoryPickerContract(", "SomeOtherContract(")
    with pytest.raises(ScanError, match=r"CustomFirmwarePreferencesFragment\.kt: no screen picks the DSi BIOS folder \(app:consoleType\), and this fragment doesn't launch its picker \(DirectoryPickerContract\)"):
        watermelonds.scan(tree(files))
    files = edit(FRAGMENTS + "CustomFirmwarePreferencesFragment.kt", "persistDirectoryPermissions(uri", "forget(uri")
    with pytest.raises(ScanError, match=r"CustomFirmwarePreferencesFragment\.kt: the DSi profile picker doesn't persist its grant"):
        watermelonds.scan(tree(files))


def test_the_dsi_profiles_getter_is_needed():
    files = edit(melonds.REPOSITORY, 'preferences.getString("dsi_profiles", null)', "profiles()")
    with pytest.raises(ScanError, match="the DSi profiles' getter no longer has"):
        watermelonds.scan(tree(files))
    with pytest.raises(ValueError, match="bios_dsi: a profile pick names its fragment and its key, or neither"):
        melondsfamily.BiosPick("DSi", "bios_dsi", "dsi_bios_dir", profile="Fragment.kt")


def test_build_version_and_input():
    scan = watermelonds.scan(tree())
    assert (scan.facts.build.package, scan.facts.build.flavor, scan.facts.build.target_sdk) == ("me.magnum.melondualds", "gitHubProd", 36)
    assert scan.facts.version == "0.8.1"
    assert scan.facts.input == Input("by_keycode", None)


def test_where_covers_every_fact():
    scan = watermelonds.scan(tree())
    expected = {"build", "version", "input"} | {place_item(name) for name in scan.facts.places} | {key_item(k.file, k.key) for k in scan.facts.keys}
    assert set(scan.where) == expected


def test_the_release_receiver_is_read():
    scan = watermelonds.scan(tree())
    assert key(scan, "video_vulkan_fastpath_enabled") == Key(PREFS, ("video_vulkan_fastpath_enabled",), "bool", "false")
    assert scan.where[key_item(PREFS, ("video_vulkan_fastpath_enabled",))].startswith(f"{watermelonds.RECEIVER}:")
    assert key(scan, "video_renderer_debug_latch_trace_enabled").type == "bool"  # the two-line constant resolves


def test_the_sweep_is_quiet_on_the_made_up_tree_and_every_unread_file_is_marked():
    watermelonds.scan(tree())
    for entry in watermelonds.SPEC.unread:
        assert "sharedpreferences" in FILES[entry.path].lower(), entry.path


def test_a_class_that_keeps_settings_in_a_data_store_is_a_scanner_problem():
    files = dict(FILES)
    files[melondsfamily.PKG + "impl/NewStore.kt"] = "package me.magnum.melonds.impl\n\nclass NewStore : PreferenceDataStore() {\n}\n"
    with pytest.raises(ScanError, match=r"impl/NewStore\.kt:3 touches preferencedatastore"):
        watermelonds.scan(tree(files))


def test_a_new_class_touching_preferences_is_a_scanner_problem():
    files = dict(FILES)
    files[melondsfamily.PKG + "impl/NewStore.kt"] = MARKED
    with pytest.raises(ScanError, match=r"impl/NewStore\.kt:3 touches sharedpreferences"):
        watermelonds.scan(tree(files))
    files = dict(FILES)
    files["app/src/debug/java/me/magnum/melonds/debug/Tool.kt"] = MARKED
    watermelonds.scan(tree(files))


def test_a_new_source_set_is_a_scanner_problem():
    files = dict(FILES)
    files["app/src/playStoreNightly/java/me/magnum/melonds/N.kt"] = "class N\n"
    with pytest.raises(ScanError, match="app/src/playStoreNightly is a source set this scanner names neither"):
        watermelonds.scan(tree(files))
