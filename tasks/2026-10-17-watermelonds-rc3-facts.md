# WatermelonDS 0.8.0.rc3: source facts for the scanner update (read-only, Opus)

## Status: Done
Started: ~2026-10-17 21:55 CDT · Updated: 2026-10-17 22:07 CDT
Facts F1–F11 below, quoted from rc3 `9bd6a0db59f944cda961e1df7f6e692eb6d4e65b`, compared with rc2 `6f716d7`. Extends
`tasks/2026-10-17-watermelonds-rc3-measurement.md`; doesn't repeat it.

Method: every `app/src/**` `.kt`/`.java`/`.xml` file of both commits was copied out with `git show` only, into
`<the session's scratchpad>/rc3facts/{rc2,rc3}/`
(883 and 910 files), plus the four build files under `…/rc3facts/build/`. Comparisons are `cmp` and `diff` on
those copies. The tag scan is `…/rc3facts/scripts/tags.py`. Quotes are verbatim, with the line numbers `cat -n`
gives. Paths are relative to the repository root. `P` = `app/src/main/java/me/magnum/melonds/`.

Labels: **quoted** = source text. **Derived** = my reading of the source or of a library default, not seen on a
device.

---

## F1. The DSi profile model and storage

The class is `DSiProfile` (capital S). It is **new at rc3**: the file doesn't exist at rc2.

`P/domain/model/DSiProfile.kt:1–22` (whole file)
```kotlin
package me.magnum.melonds.domain.model

import android.os.Parcelable
import kotlinx.parcelize.Parcelize
import kotlinx.serialization.Serializable

@Parcelize
@Serializable
data class DSiProfile(val id: String, val name: String, val directoryUri: String) : Parcelable

@Serializable
data class DSiProfileSettings(
    val profiles: List<DSiProfile> = emptyList(),
    val defaultProfileId: String? = null,
) {
    fun resolve(profileId: String? = null): DSiProfile? = profiles.find { it.id == (profileId ?: defaultProfileId) }

    fun without(profileId: String) = copy(
        profiles = profiles.filterNot { it.id == profileId },
        defaultProfileId = defaultProfileId.takeUnless { it == profileId },
    )
}
```

**JSON library:** kotlinx.serialization (`kotlinx.serialization.json.Json`, repository :27). The repository's `json`
is the app's singleton:

`P/di/AppModule.kt:57–64`
```kotlin
    @Provides
    @Singleton
    fun provideJson(): Json {
        return Json {
            ignoreUnknownKeys = true
            explicitNulls = false
        }
    }
```

**JSON shape (derived).** `dsi_profiles` holds one JSON **object**, not an array. Its field names are the property
names, since there is no `@SerialName`: `{"profiles":[{"id":…,"name":…,"directoryUri":…}],"defaultProfileId":…}`.
`encodeDefaults` keeps the library default (false), so a field equal to its default is left out:
- no profiles and no default gives `{}`, which is what the migration writes on a device with no `dsi_bios_dir`;
- one migrated profile gives `{"profiles":[{"id":"<uuid>","name":"Current DSi setup","directoryUri":"<tree uri>"}],"defaultProfileId":"<uuid>"}`;
- after the default is cleared (`clearBiosDirectories`, or removing the default profile) it gives `{"profiles":[…]}`.
`id` must be a canonical UUID string (`saveDsiProfile` :618), and `name` must not be blank (:619). `directoryUri` is
the picked tree URI's `toString()`. In the preferences XML it is an ordinary `<string name="dsi_profiles">` whose
quotes are XML-escaped (derived).

**The active profile** is `defaultProfileId` **inside the same JSON**. No other key stores it. A ROM can override it
with `dsiProfileId` in its `RomConfig`, which is stored in `rom_data.json` (Spec `beyond`). `getDsiProfile()` with no
argument resolves `defaultProfileId`, so a null default means no DSi folder, even when profiles exist.

`P/domain/repositories/SettingsRepository.kt:19–26`
```kotlin
    suspend fun getEmulatorConfiguration(dsiProfile: DSiProfile? = getDsiProfile()): EmulatorConfiguration
    suspend fun getEmulatorConfiguration(romConfig: RomConfig, dsiProfile: DSiProfile? = getDsiProfile(romConfig.dsiProfileId)): EmulatorConfiguration
    fun getDsiProfileSettings(): DSiProfileSettings
    fun observeDsiProfileSettings(): Flow<DSiProfileSettings>
    fun getDsiProfile(profileId: String? = null): DSiProfile? = getDsiProfileSettings().resolve(profileId)
    fun saveDsiProfile(profile: DSiProfile)
    fun removeDsiProfile(profileId: String)
    fun setDefaultDsiProfile(profileId: String?)
```

`P/impl/dtos/rom/RomConfigDto.kt:47–48` (Gson, in `rom_data.json`)
```kotlin
    @SerializedName("dsiProfileId")
    val dsiProfileId: String? = null,
```

**Repository functions.** `P/impl/SharedPreferencesSettingsRepository.kt:195–199`: the migration runs in `init` on every start.
```kotlin
    init {
        preferences.registerOnSharedPreferenceChangeListener(this)
        setDefaultThemeIfRequired()
        setDefaultMacAddressIfRequired()
        migrateDsiProfileIfRequired()
```

`P/impl/SharedPreferencesSettingsRepository.kt:592–649`
```kotlin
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
        return runCatching { json.decodeFromString<DSiProfileSettings>(value) }
            .onFailure { Log.w(TAG, "Unable to read DSi profiles", it) }
            .getOrDefault(DSiProfileSettings())
    }

    override fun observeDsiProfileSettings(): Flow<DSiProfileSettings> =
        getOrCreatePreferenceSharedFlow("dsi_profiles") { getDsiProfileSettings() }

    @Synchronized
    override fun saveDsiProfile(profile: DSiProfile) {
        require(UUID.fromString(profile.id).toString() == profile.id)
        require(profile.name.isNotBlank())
        val current = getDsiProfileSettings()
        val profiles = current.profiles.toMutableList()
        val index = profiles.indexOfFirst { it.id == profile.id }
        if (index < 0) profiles.add(profile) else profiles[index] = profile
        writeDsiProfileSettings(current.copy(profiles = profiles, defaultProfileId = current.defaultProfileId ?: profile.id.takeIf { current.profiles.isEmpty() }))
    }

    @Synchronized
    override fun removeDsiProfile(profileId: String) {
        writeDsiProfileSettings(getDsiProfileSettings().without(profileId))
    }

    @Synchronized
    override fun setDefaultDsiProfile(profileId: String?) {
        val current = getDsiProfileSettings()
        require(profileId == null || current.profiles.any { it.id == profileId })
        writeDsiProfileSettings(current.copy(defaultProfileId = profileId))
    }

    private fun writeDsiProfileSettings(settings: DSiProfileSettings) {
        preferences.edit { putString("dsi_profiles", json.encodeToString(DSiProfileSettings.serializer(), settings)) }
    }

    override fun clearBiosDirectories() {
        preferences.edit {
            remove("bios_dir")
            remove("dsi_bios_dir")
        }
        setDefaultDsiProfile(null)
    }
```
(`clearBiosDirectories` has one caller: `P/ui/common/rom/EmulatorLaunchValidationViewModel.kt:90`.)

The emulator reads the folder from the profile it is handed. The `"dsi_bios_dir"` at :330 is only a label passed to
`getTreeDocument`. `P/impl/SharedPreferencesSettingsRepository.kt:319–330`
```kotlin
    override suspend fun getEmulatorConfiguration(dsiProfile: DSiProfile?): EmulatorConfiguration {
        val consoleType = getDefaultConsoleType()
        val useCustomBios = useCustomBios()
        val dsBiosDirUri = getDsBiosDirectory()
        val dsiBiosDirUri = dsiProfile?.directoryUri?.toUri()

        if ((consoleType == ConsoleType.DS && useCustomBios && dsBiosDirUri == null) || (consoleType == ConsoleType.DSi && (dsBiosDirUri == null || dsiBiosDirUri == null))) {
            Log.w(TAG, "BIOS directory preference is incomplete; load will fail gracefully if custom BIOS is required")
        }

        val dsDirDocument = getTreeDocument(dsBiosDirUri, "bios_dir")
        val dsiDirDocument = getTreeDocument(dsiBiosDirUri, "dsi_bios_dir")
```

`setDsiBiosDirectory` (:1760–1763, quoted in F5) writes into the default profile. It is declared
(`SettingsRepository.kt:179`) but **nothing calls it** at rc3: `grep` across every exported rc3 file finds only the
declaration and the implementation.

**What this means for a writer (derived):**
- `dsi_bios_dir` still takes effect, but only when `dsi_profiles` is absent at the next app start: the migration
  turns it into one profile, names it "Current DSi setup", and makes it the default.
- The migration writes `dsi_profiles` on every start, `{}` included, so after rc3 has run once a write to
  `dsi_bios_dir` changes nothing.
- `SettingsBackupManager.kt:50` adds `"dsi_profiles"` to `EXCLUDED_PREF_KEYS`, beside `dsi_bios_dir` and `bios_dir`.
  The mirror neither writes nor restores it.

Strings, from `app/src/main/res/values/strings.xml:1182–1183`:
```xml
    <string name="dsi_profiles">DSi profiles</string>
    <string name="dsi_profile_initial">Current DSi setup</string>
```

## F2. How a DSi folder is picked at rc3

`pref_custom_firmware.xml`'s `dsi_profiles` row has **no `android:fragment` or `app:fragment`**. It is a plain
`Preference`, and code handles its click. The fragment that shows the screen is opened from
`app/src/main/res/xml/pref_system.xml:13–16`:
```xml
    <Preference
            android:title="@string/custom_bios_firmware"
            app:iconSpaceReserved="false"
            android:fragment="me.magnum.melonds.ui.settings.fragments.CustomFirmwarePreferencesFragment" />
```

**The pick:** a plain picker launched in code, not a `StoragePickerPreference`, and with no `app:consoleType`. The
grant is persisted, but only after the verifier calls the folder VALID for DSi. The picker opens at the current
default profile's folder. The row's dialog lists profiles and offers Add, Set as default, Rename and Remove.

`P/ui/settings/fragments/CustomFirmwarePreferencesFragment.kt:41–69` (changed at rc3; rc2 had
`findPreference<BiosDirectoryPickerPreference>("dsi_bios_dir")` and `helper.setupStoragePickerPreference(dsiBiosDirPreference)` at :33, :36)
```kotlin
    private val profilePicker = registerForActivityResult(DirectoryPickerContract(Permission.READ_WRITE)) { uri ->
        if (uri != null) {
            lifecycleScope.launch {
                val valid = withContext(Dispatchers.IO) {
                    runCatching {
                        val status = viewModel.getConsoleConfigurationDirectoryStatus(ConsoleType.DSi, uri)
                        if (status.status != ConfigurationDirResult.Status.VALID) return@runCatching false
                        uriPermissionManager.persistDirectoryPermissions(uri, Permission.READ_WRITE)
                        true
                    }.getOrDefault(false)
                }
                if (valid) {
                    editProfileName(DSiProfile(UUID.randomUUID().toString(), "", uri.toString()))
                } else {
                    AlertDialog.Builder(requireContext()).setMessage(R.string.dsi_incorrect_bios_dir_info).setPositiveButton(R.string.ok, null).show()
                }
            }
        }
    }

    override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {
        setPreferencesFromResource(R.xml.pref_custom_firmware, rootKey)
        val consoleTypePreference = findPreference<ListPreference>("console_type")!!
        val dsBiosDirPreference = findPreference<BiosDirectoryPickerPreference>("bios_dir")!!
        findPreference<Preference>("dsi_profiles")!!.setOnPreferenceClickListener {
            showProfiles()
            true
        }
        updateProfileSummary()
```

`P/ui/settings/fragments/CustomFirmwarePreferencesFragment.kt:108–123`
```kotlin
    private fun updateProfileSummary() {
        findPreference<Preference>("dsi_profiles")?.summary = settingsRepository.getDsiProfile()?.name ?: getString(R.string.not_set)
    }

    private fun showProfiles() {
        val profiles = settingsRepository.getDsiProfileSettings()
        val labels = profiles.profiles.map {
            if (it.id == profiles.defaultProfileId) getString(R.string.dsi_profile_default_name, it.name) else it.name
        }
        AlertDialog.Builder(requireContext())
            .setTitle(R.string.dsi_profiles)
            .setItems(labels.toTypedArray()) { _, index -> showProfileActions(profiles.profiles[index]) }
            .setPositiveButton(R.string.dsi_profile_add) { _, _ -> profilePicker.launch(settingsRepository.getDsiBiosDirectory()) }
            .setNegativeButton(R.string.cancel, null)
            .show()
    }
```

`P/ui/settings/fragments/CustomFirmwarePreferencesFragment.kt:158–167`: the profile is saved once its name is
confirmed. Cancelling the name dialog leaves the grant persisted but no profile saved (derived).
```kotlin
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val name = input.text.toString().trim()
                if (name.isNotEmpty()) {
                    settingsRepository.saveDsiProfile(profile.copy(name = name))
                    updateProfileSummary()
                    dialog.dismiss()
                }
            }
        }
```

The picker and the grant are the same files the Spec's `grant_tokens` already pin; both are byte-identical to rc2.
`P/common/contracts/DirectoryPickerContract.kt:20–24`
```kotlin
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
        intent.addFlags(
            permissions.toFlags() or
            Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION or
            Intent.FLAG_GRANT_PREFIX_URI_PERMISSION
```
`P/common/UriPermissionManager.kt:8–11`
```kotlin
    fun persistDirectoryPermissions(directoryUri: Uri, permission: Permission) {
        val flags = permission.toFlags()
        context.contentResolver.takePersistableUriPermission(directoryUri, flags)
    }
```

The picker's validity check, `P/ui/settings/viewmodel/CustomFirmwareViewModel.kt:20–22` (identical to rc2), goes
through the verifier's DSi table only, not the DS prerequisite:
```kotlin
    fun getConsoleConfigurationDirectoryStatus(consoleType: ConsoleType, directory: Uri?): ConfigurationDirResult {
        return configurationDirectoryVerifier.checkConsoleConfigurationDirectory(consoleType, directory)
    }
```

`app/src/main/res/xml/pref_custom_firmware.xml:1–46` at rc3, in full. The file ends without a newline; rc2's has one.
```xml
<?xml version="1.0" encoding="utf-8"?>
<PreferenceScreen
        xmlns:android="http://schemas.android.com/apk/res/android"
        xmlns:app="http://schemas.android.com/apk/res-auto">

    <SwitchPreference
            android:key="use_custom_bios"
            android:title="@string/use_custom_bios"
            android:summary="@string/custom_bios_firmware_description"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <SwitchPreference
            android:key="show_bios"
            android:title="@string/show_boot_screen"
            app:iconSpaceReserved="false"
            android:defaultValue="false"
            android:dependency="use_custom_bios" />

    <ListPreference
            android:key="console_type"
            android:title="@string/console_type"
            android:summary="%s"
            app:iconSpaceReserved="false"
            android:entries="@array/console_type_options"
            android:entryValues="@array/console_type_values"
            android:defaultValue="ds" />

    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="bios_dir"
            android:title="@string/bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="ds" />

    <Preference
            android:key="dsi_profiles"
            android:title="@string/dsi_profiles"
            app:iconSpaceReserved="false" />

    <SwitchPreference
            android:key="custom_randomize_mac_address"
            android:title="@string/randomize_mac_address"
            android:summary="@string/randomize_mac_address_summary"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />
</PreferenceScreen>
```

`diff` rc2 → rc3 (the only hunk):
```diff
35,39c35,38
<     <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
<             android:key="dsi_bios_dir"
<             android:title="@string/dsi_bios_directory"
<             app:iconSpaceReserved="false"
<             app:consoleType="dsi" />
---
>     <Preference
>             android:key="dsi_profiles"
>             android:title="@string/dsi_profiles"
>             app:iconSpaceReserved="false" />
```

**Reader consequence (derived from `android.py`):** `screen_keys` skips the `dsi_profiles` row, because `kind` gives
`None` for a plain `Preference` (android.py:299) and it has no default. `code_keys` takes `dsi_profiles` as a code
key: `string`, no default (:607 `getString`, :640 `putString`). `bios()`'s token
`preferences.getStringSet("dsi_bios_dir", null)` (android.py:809) **still matches**, now at the migration's line
:601, not a getter. Its picker check fails (android.py:811–812), as the measurement says.

## F3. The DS (not DSi) BIOS pick and the verifier

The DS picker is unchanged: it is still a screen element with `app:consoleType="ds"`.
`app/src/main/res/xml/pref_custom_firmware.xml:29–33`
```xml
    <me.magnum.melonds.ui.settings.preferences.BiosDirectoryPickerPreference
            android:key="bios_dir"
            android:title="@string/bios_directory"
            app:iconSpaceReserved="false"
            app:consoleType="ds" />
```
`BiosDirectoryPickerPreference.kt` is byte-identical to rc2.

`P/impl/FileSystemConfigurationDirectoryVerifier.kt` has the same name at rc3 and is **byte-identical to rc2**. Both
tables are still there, at `:126–140`:
```kotlin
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
```

What changed is its abstract parent. `P/domain/services/ConfigurationDirectoryVerifier.kt:15–23` at rc3 takes a
profile:
```kotlin
    fun checkDsiConfigurationDirectory(profile: DSiProfile? = settingsRepository.getDsiProfile()): ConfigurationDirResult {
        // DSi requires the DS custom BIOS and firmware to be configured
        val dsiConfigurationResult = checkDsiConfigurationDirectory(profile?.directoryUri?.toUri())
        return if (dsiConfigurationResult.status != ConfigurationDirResult.Status.VALID) {
            dsiConfigurationResult
        } else {
            checkDsConfigurationDirectory()
        }
    }
```
At rc2, `:13–15`:
```kotlin
    fun checkDsiConfigurationDirectory(): ConfigurationDirResult {
        // DSi requires the DS custom BIOS and firmware to be configured
        val dsiConfigurationResult = checkDsiConfigurationDirectory(settingsRepository.getDsiBiosDirectory())
```

## F4. `AndroidRAUserProfileStore.kt` at rc3

The file is 88 lines (80 at rc2). `P/common/retroachievements/AndroidRAUserProfileStore.kt:1–88`, the whole file:
```kotlin
package me.magnum.melonds.common.retroachievements

import android.content.SharedPreferences
import androidx.core.content.edit
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import me.magnum.rcheevosapi.RAUserProfileStore
import me.magnum.rcheevosapi.model.RAUserProfile

class AndroidRAUserProfileStore(private val sharedPreferences: SharedPreferences) : RAUserProfileStore {

    private val profileMutex = Mutex()
    private val profileFlow = MutableStateFlow(readProfile())

    private companion object {
        const val USERNAME_KEY = "ra_profile_username"
        const val SCORE_KEY = "ra_profile_score"
        const val SOFTCORE_SCORE_KEY = "ra_profile_softcore_score"
    }

    override fun observeUserProfile() = profileFlow.asStateFlow()

    override suspend fun getUserProfile(): RAUserProfile? = withContext(Dispatchers.IO) {
        profileMutex.withLock { readProfile() }
    }

    override suspend fun storeUserProfile(profile: RAUserProfile) = withContext(Dispatchers.IO) {
        profileMutex.withLock {
            writeProfile(profile)
        }
    }

    override suspend fun updateUserScores(
        username: String,
        score: Long,
        softcoreScore: Long,
    ) = withContext(Dispatchers.IO) {
        profileMutex.withLock {
            val currentProfile = readProfile()
            if (currentProfile?.username != username) {
                return@withLock
            }

            writeProfile(currentProfile.copy(score = score, softcoreScore = softcoreScore))
        }
    }

    override suspend fun clearUserProfile() = withContext(Dispatchers.IO) {
        profileMutex.withLock {
            sharedPreferences.edit {
                remove(USERNAME_KEY)
                remove(SCORE_KEY)
                remove(SOFTCORE_SCORE_KEY)
            }
            profileFlow.value = null
        }
    }

    private fun writeProfile(profile: RAUserProfile) {
        sharedPreferences.edit {
            putString(USERNAME_KEY, profile.username)
            putLong(SCORE_KEY, profile.score)
            putLong(SOFTCORE_SCORE_KEY, profile.softcoreScore)
        }
        profileFlow.value = profile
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
```

`diff` rc2 → rc3: rc2's :76–77 `score = sharedPreferences.getLong(SCORE_KEY, 0),` and
`softcoreScore = sharedPreferences.getLong(SOFTCORE_SCORE_KEY, 0),` became calls to `readScore`, and :80–87 were
added. The store gets the default file: `P/di/RAModule.kt:59–60` `fun provideRAUserProfileStore(sharedPreferences: SharedPreferences)`,
unqualified (RAModule is identical to rc2).

**Why the fallback exists (derived):** the mirror restore writes a whole number as `putInt` unless its key is in
`LONG_PREF_KEYS` (`SettingsBackupManager.kt:60–66, 273–277, 349–353`), and `ra_profile_score` and
`ra_profile_softcore_score` aren't in it. So a restored score can come back as an Int.

**What the reader needs (derived from android.py):**
- **Where it stops now.** `_FUN` (android.py:87) matches :81 with the parameters `key: String`. `_body_end` runs past
  :83 `    } catch (_: ClassCastException) {`, a `}` line that reopens a brace, and ends at :87 `    }`. The body
  (:82–87) holds `_CALL`s and `readScore` isn't in `KNOWN_HELPERS`, so android.py:464 raises at :81.
- **What the body reads.** `getLong(key, 0L)`, which is `_KINDS["Long"]` = `int`, default literal `0L` → "0";
  fallback `getInt(key, 0)`, also `int`, "0". Both read the parameter, so `_no_named_key` passes.
- **What it writes.** `putLong(key, score)`: the same key, the same file, kind `int`. It is a type migration on read,
  not a new key.
- **The call sites** are :76 `            score = readScore(SCORE_KEY),` and :77
  `            softcoreScore = readScore(SOFTCORE_SCORE_KEY),`. That is **one argument**, a constant from the file's
  own companion. `_HELPER_CALL` (android.py:89) requires two arguments, `(key, Enum.CONST)`, so a `KNOWN_HELPERS`
  entry alone would make :76 fail at android.py:485–487.
- **So the rule needs a one-argument helper shape whose kind and default are fixed by the rule: `int`, "0".** A
  body token that pins it, verbatim: `sharedPreferences.getLong(key, 0L)`. Add `getInt(key, 0)` if the fallback
  should be pinned too.
- **Result.** It gives what rc2 recorded from `getLong(SCORE_KEY, 0)`: `ra_profile_score` and
  `ra_profile_softcore_score`, `int`, default "0", in the default file. `ra_profile_username` is still read
  directly, at :73.

## F5. `SharedPreferencesSettingsRepository.kt` at rc3 (1979 lines; 1908 at rc2)

`P/impl/SharedPreferencesSettingsRepository.kt:592–615` (595–612 with 3 lines of context)
```kotlin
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
        return runCatching { json.decodeFromString<DSiProfileSettings>(value) }
            .onFailure { Log.w(TAG, "Unable to read DSi profiles", it) }
            .getOrDefault(DSiProfileSettings())
    }

    override fun observeDsiProfileSettings(): Flow<DSiProfileSettings> =
        getOrCreatePreferenceSharedFlow("dsi_profiles") { getDsiProfileSettings() }

```

`P/impl/SharedPreferencesSettingsRepository.kt:1752–1771` (1755–1768 with 3 lines of context)
```kotlin
    }

    override fun setDsBiosDirectory(directoryUri: Uri) {
        preferences.edit {
            putStringSet("bios_dir", setOf(directoryUri.toString()))
        }
    }

    override fun setDsiBiosDirectory(directoryUri: Uri) {
        val profile = getDsiProfile()
        saveDsiProfile(DSiProfile(profile?.id ?: UUID.randomUUID().toString(), profile?.name ?: context.getString(me.magnum.melonds.R.string.dsi_profile_initial), directoryUri.toString()))
    }

    override fun addRomSearchDirectory(directoryUri: Uri) {
        preferences.edit {
            val existingDirectories = preferences.getStringSet("rom_search_dirs", emptySet())?.toMutableSet() ?: mutableSetOf()
            existingDirectories.add(directoryUri.toString())
            putStringSet("rom_search_dirs", existingDirectories)
        }
    }
```
These are the only two `context.getString(` sites in the file: `grep` finds `R.string` only at :602 and :1762. Both
fail `_GETTER` the same way: the first argument, `me.magnum.melonds.R.string.dsi_profile_initial`, is followed by
`)`, not `,`.

`P/impl/SharedPreferencesSettingsRepository.kt:365–375`
```kotlin
                imageSize = getDldiSdCardImageSize(),
                folderSync = isDldiSdCardEnabled() && getDldiSdCardDirectory() != null,
                folderPath = File(context.filesDir, "dldi/sync").absolutePath,
            ),
            muteOnFastForward = isMuteOnFastForwardEnabled(),
            lowLatencyEnabled = preferences.getBoolean("video_low_latency", false),
            rtcOffsetMinutes = preferences.getInt("rtc_offset_minutes", 0).coerceIn(-1440, 1440),
            wfcSettingsPath = preferences.getString("wfc_settings_file", null),
        )
    }

```

`P/impl/SharedPreferencesSettingsRepository.kt:1625–1640`
```kotlin

    override fun observeControllerConfiguration(): StateFlow<ControllerConfiguration> {
        return controllerConfiguration
    }

    override fun getLayoutCycleIds(): Set<UUID>? {
        return preferences.getStringSet("input_cycle_layout_ids", null)?.mapNotNull {
            runCatching { UUID.fromString(it) }.getOrNull()
        }?.toSet()
    }

    override fun getSelectedLayoutId(): UUID {
        val id = preferences.getString("input_layout_id", null)
        return id?.let { UUID.fromString(it) } ?: LayoutConfiguration.DEFAULT_ID
    }

```

Every `getStringSet(` and `putStringSet(` line at rc3: 13 lines, 9 keys. The rc2 line is shown where one maps.

| rc3 line | call | key | rc2 |
|---|---|---|---|
| 478 | `getStringSet(…, emptySet())` | `rom_search_dirs` | 468 |
| 484 | `putStringSet(…, null)` | `rom_search_dirs` | 474 |
| 593 | `getStringSet(…, null)` | `bios_dir` | 573 |
| 601 | `getStringSet(…, null)` (migration) | `dsi_bios_dir` | 578 (the getter) |
| 656 | `getStringSet(…, null)` | `system_dldi_sd_card_dir` | 594 |
| 896 | `getStringSet(…, null)` | `video_retroarch_shader_root` | 834 |
| 1486 | `getStringSet(…, null)` | `dsi_camera_static_image` | 1424 |
| 1569 | `getStringSet(…, null)` | `sram_dir` | 1507 |
| 1574 | `getStringSet(…, null)` | `screenshot_directory` | new |
| 1631 | `getStringSet(…, null)` | `input_cycle_layout_ids` | new |
| 1756 | `putStringSet(…, setOf(…))` | `bios_dir` | 1684 |
| 1767 | `getStringSet(…, emptySet())` | `rom_search_dirs` | 1696 |
| 1769 | `putStringSet(…, existingDirectories)` | `rom_search_dirs` | 1698 |

Gone at rc3: rc2's :1690 `putStringSet("dsi_bios_dir", setOf(directoryUri.toString()))`.

**Reader consequence (derived from android.py):** :1631 records `input_cycle_layout_ids` with
`_KINDS["StringSet"]` = `picker_uri` (android.py:96). `_record` then checks it against the screen's kind with
`compatible()` (android.py:419–420; the check is at :600), which accepts only equal kinds or `enum` and `string`. So whatever kind
the schema decision gives `MultiSelectListPreference` must agree with what a `getStringSet` read records here, or
this line raises "read as picker_uri, but its screen stores …".

## F6. The four sweep files at rc3

**`P/impl/FreedrenoSettings.kt:1–32`** (new at rc3; whole file). Its one caller is
`P/MelonDSApplication.kt:50` `me.magnum.melonds.impl.FreedrenoSettings.applyAtStartup(base)`.
```kotlin
package me.magnum.melonds.impl

import android.content.Context
import android.system.Os
import android.util.Log
import androidx.preference.PreferenceManager

object FreedrenoSettings {
    val variables = listOf("FD_DEV_FEATURES", "TU_DEBUG", "FD_MESA_DEBUG")

    fun preferenceKey(variable: String) = "video_freedreno_${variable.lowercase(java.util.Locale.ROOT)}"

    fun isValid(value: String): Boolean = value.length <= 2048 && value.all { it in ' '..'~' }

    fun applyAtStartup(context: Context) {
        if (!AdrenoVulkanDriverSupport.isSupported(context)) return
        val preferences = PreferenceManager.getDefaultSharedPreferences(context)
        for (variable in variables) {
            val value = (preferences.all[preferenceKey(variable)] as? String).orEmpty().trim()
            if (!isValid(value)) {
                Log.w("FreedrenoSettings", "Ignoring invalid $variable")
                continue
            }
            runCatching {
                if (value.isEmpty()) Os.unsetenv(variable) else Os.setenv(variable, value, true)
                Log.i("FreedrenoSettings", "$variable=${Os.getenv(variable) ?: "<driver default>"}")
            }.onFailure {
                Log.w("FreedrenoSettings", "Could not configure $variable", it)
            }
        }
    }
}
```
Its first marker is :17 (`getDefaultSharedPreferences`). It has no `_CALL`: the reads go through `preferences.all[…]`.

**`P/ui/settings/fragments/FreedrenoRestartDialog.kt:1–57`** (new at rc3; whole file). Its one caller is
`VideoPreferencesFragment.kt:380` (quoted below).
```kotlin
package me.magnum.melonds.ui.settings.fragments

import android.app.Dialog
import android.os.Bundle
import androidx.appcompat.app.AlertDialog
import androidx.core.os.bundleOf
import androidx.fragment.app.DialogFragment
import androidx.lifecycle.lifecycleScope
import androidx.preference.PreferenceManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import me.magnum.melonds.R
import me.magnum.melonds.ui.settings.RestartAppActivity

class FreedrenoRestartDialog : DialogFragment() {
    companion object {
        private const val KEY = "preference_key"
        private const val VALUE = "preference_value"

        fun create(key: String, value: String) = FreedrenoRestartDialog().apply {
            arguments = bundleOf(KEY to key, VALUE to value)
        }
    }

    override fun onCreateDialog(savedInstanceState: Bundle?): Dialog {
        isCancelable = false
        return AlertDialog.Builder(requireContext())
            .setTitle(R.string.freedreno_settings)
            .setMessage(R.string.freedreno_restart)
            .setPositiveButton(R.string.freedreno_restart_button, null)
            .create()
    }

    override fun onStart() {
        super.onStart()
        val dialog = requireDialog() as AlertDialog
        val button = dialog.getButton(AlertDialog.BUTTON_POSITIVE)
        button.setOnClickListener {
            button.isEnabled = false
            val preferences = PreferenceManager.getDefaultSharedPreferences(requireContext())
            val key = requireArguments().getString(KEY)!!
            val value = requireArguments().getString(VALUE)!!
            lifecycleScope.launch {
                val saved = withContext(Dispatchers.IO) {
                    preferences.edit().putString(key, value).commit()
                }
                if (saved) {
                    RestartAppActivity.restart(requireActivity())
                } else {
                    dialog.setMessage(getString(R.string.freedreno_save_failed))
                    button.isEnabled = true
                }
            }
        }
    }
}
```

Its caller, `P/ui/settings/fragments/VideoPreferencesFragment.kt:363–387`. The `EditTextPreference`'s change listener
returns `false`, so the element never persists the value itself: the dialog writes it.
```kotlin
    private fun setupFreedrenoSettingsSubScreen() {
        preferenceScreen.isEnabled =
            me.magnum.melonds.impl.AdrenoVulkanDriverSupport.isSupported(requireContext()) &&
            !requireActivity().intent.getBooleanExtra(SettingsActivity.KEY_IN_GAME, false)
        for (variable in me.magnum.melonds.impl.FreedrenoSettings.variables) {
            findPreference<EditTextPreference>(
                me.magnum.melonds.impl.FreedrenoSettings.preferenceKey(variable),
            )?.apply {
                summaryProvider = Preference.SummaryProvider<EditTextPreference> {
                    it.text?.takeIf { value -> value.isNotBlank() } ?: getString(R.string.freedreno_default)
                }
                setOnBindEditTextListener { it.setSingleLine(true) }
                setOnPreferenceChangeListener { _, value ->
                    val nextValue = value as String
                    if (!me.magnum.melonds.impl.FreedrenoSettings.isValid(nextValue)) {
                        Toast.makeText(requireContext(), R.string.freedreno_invalid, Toast.LENGTH_LONG).show()
                    } else if (nextValue.trim() != text.orEmpty().trim()) {
                        FreedrenoRestartDialog.create(key, nextValue.trim())
                            .show(childFragmentManager, "freedreno_restart")
                    }
                    false
                }
            }
        }
    }
```

**`P/ui/settings/fragments/FirmwarePreferencesFragment.kt:1–95`** (whole file; 27 lines at rc2, with no
SharedPreferences and no calls; rc3 adds :38–66 and `prepareWfcFile`).
```kotlin
package me.magnum.melonds.ui.settings.fragments

import android.content.Context
import android.net.Uri
import android.os.Bundle
import androidx.appcompat.app.AlertDialog
import androidx.core.content.edit
import androidx.documentfile.provider.DocumentFile
import androidx.lifecycle.lifecycleScope
import androidx.preference.Preference
import androidx.preference.PreferenceManager
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import androidx.preference.PreferenceFragmentCompat
import dagger.hilt.android.AndroidEntryPoint
import me.magnum.melonds.R
import me.magnum.melonds.common.DirectoryAccessValidator
import me.magnum.melonds.common.UriPermissionManager
import me.magnum.melonds.ui.settings.PreferenceFragmentHelper
import me.magnum.melonds.ui.settings.PreferenceFragmentTitleProvider
import me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
import javax.inject.Inject

@AndroidEntryPoint
class FirmwarePreferencesFragment : BasePreferenceFragment(), PreferenceFragmentTitleProvider {
    private val helper by lazy { PreferenceFragmentHelper(this, uriPermissionManager, directoryAccessValidator) }
    @Inject lateinit var uriPermissionManager: UriPermissionManager
    @Inject lateinit var directoryAccessValidator: DirectoryAccessValidator

    override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {
        setPreferencesFromResource(R.xml.pref_internal_firmware_settings, rootKey)
        helper.bindPreferenceSummaryToValue(findPreference("firmware_settings_birthday"))
        helper.bindPreferenceSummaryToValue(findPreference("internal_mac_address"))

        hideDependentsWhenInactive("internal_randomize_mac_address", "internal_mac_address", showWhenChecked = false)
        val storagePreference = findPreference<StoragePickerPreference>("wfc_settings_dir")!!
        helper.setupStoragePickerPreference(storagePreference) { uri, persistDirectory ->
            val context = requireContext().applicationContext
            lifecycleScope.launch {
                storagePreference.isEnabled = false
                val result = withContext(Dispatchers.IO) { runCatching { prepareWfcFile(context, uri) } }
                if (!isAdded) return@launch
                storagePreference.isEnabled = true
                result.onSuccess { file ->
                    persistDirectory()
                    PreferenceManager.getDefaultSharedPreferences(context).edit {
                        putString("wfc_settings_file", file.toString())
                    }
                }.onFailure {
                    AlertDialog.Builder(requireContext())
                        .setTitle(R.string.error_invalid_directory)
                        .setMessage(R.string.wfc_settings_error)
                        .setPositiveButton(R.string.ok, null)
                        .show()
                }
            }
        }
        findPreference<Preference>("wfc_settings_reset")!!.setOnPreferenceClickListener {
            PreferenceManager.getDefaultSharedPreferences(requireContext()).edit {
                remove("wfc_settings_file")
            }
            storagePreference.updatePersistedDirectories(emptySet())
            true
        }

    }

    private fun prepareWfcFile(context: Context, uri: Uri): Uri {
        val directory = requireNotNull(DocumentFile.fromTreeUri(context, uri))
        require(directory.isDirectory && directory.canWrite())
        val existing = directory.findFile("wfcsettings.bin")
        if (existing != null) {
            require(existing.isFile && existing.canRead() && existing.canWrite())
            require(existing.length() == 0L || existing.length() == 2304L)
            return existing.uri
        }
        val internal = File(context.filesDir, "wfcsettings.bin")
        val initial = if (internal.exists()) {
            require(internal.length() == 2304L)
            internal.inputStream().use { input ->
                ByteArray(2304).also { bytes ->
                    java.io.DataInputStream(input).readFully(bytes)
                    require(input.read() == -1)
                }
            }
        } else byteArrayOf()
        val file = requireNotNull(directory.createFile("application/octet-stream", "wfcsettings.bin"))
        require(file.name == "wfcsettings.bin")
        requireNotNull(context.contentResolver.openOutputStream(file.uri, "wt")).use { it.write(initial) }
        return file.uri
    }

    override fun getTitle() = getString(R.string.internal_firmware_settings)
}
```
`PreferenceFragmentHelper.kt` and `StoragePickerPreference.kt` are byte-identical to rc2. The callback overload of
`setupStoragePickerPreference` and `updatePersistedDirectories` already existed there. `wfc_settings_file` holds the
**document URI** of `wfcsettings.bin` (`file.uri.toString()` via `file.toString()` on a `Uri`), not a path. The
repository passes it on as `wfcSettingsPath` (:372). That reading is derived from the types: `prepareWfcFile`
returns `Uri`.

**`P/ui/settings/fragments/SystemPreferencesFragment.kt`** is 288 lines (225 at rc2), so only the
preference-touching lines are quoted. `clockPreference` is bound to `rtc_offset_minutes` at :132.

`:42`
```kotlin
    private lateinit var clockPreference: Preference
```
`:130–138`
```kotlin
    override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {
        setPreferencesFromResource(R.xml.pref_system, rootKey)
        clockPreference = findPreference("rtc_offset_minutes")!!
        updateClockPreference()
        clockPreference.setOnPreferenceClickListener {
            showClockPicker()
            true
        }
        clockPreference.sharedPreferences?.registerOnSharedPreferenceChangeListener(sharedPreferenceChangeListener)
```
`:198–207`
```kotlin
    override fun onDestroy() {
        clockPreference.sharedPreferences?.unregisterOnSharedPreferenceChangeListener(sharedPreferenceChangeListener)
        super.onDestroy()
    }

    private val sharedPreferenceChangeListener = android.content.SharedPreferences.OnSharedPreferenceChangeListener { _, key ->
        if (key == "ra_hardcore_enabled" || key == clockPreference.key) {
            updateClockPreference()
        }
    }
```
`:253–287`
```kotlin
    private fun updateClockPreference() {
        val preferences = PreferenceManager.getDefaultSharedPreferences(requireContext())
        val hardcoreEnabled = preferences.getBoolean("ra_hardcore_enabled", false)
        val offset = preferences.getInt(clockPreference.key, 0).coerceIn(-1440, 1440)
        clockPreference.isEnabled = !hardcoreEnabled
        clockPreference.summary = when {
            hardcoreEnabled -> getString(R.string.emulated_clock_hardcore)
            offset == 0 -> getString(R.string.emulated_clock_device)
            else -> getString(
                R.string.emulated_clock_offset,
                String.format(Locale.getDefault(), "%s%02d:%02d", if (offset > 0) "+" else "−", abs(offset) / 60, abs(offset) % 60),
            )
        }
    }

    private fun showClockPicker() {
        val preferences = PreferenceManager.getDefaultSharedPreferences(requireContext())
        val clock = Calendar.getInstance().apply {
            add(Calendar.MINUTE, preferences.getInt(clockPreference.key, 0).coerceIn(-1440, 1440))
        }
        val dialog = TimePickerDialog(
            requireContext(),
            { _, hour, minute ->
                val now = Calendar.getInstance()
                val offset = hour * 60 + minute - now.get(Calendar.HOUR_OF_DAY) * 60 - now.get(Calendar.MINUTE)
                preferences.edit().putInt(clockPreference.key, offset).apply()
            },
            clock.get(Calendar.HOUR_OF_DAY), clock.get(Calendar.MINUTE), DateFormat.is24HourFormat(requireContext()),
        )
        dialog.setTitle(R.string.emulated_clock)
        dialog.setButton(TimePickerDialog.BUTTON_NEUTRAL, getString(R.string.emulated_clock_reset)) { _, _ ->
            preferences.edit().putInt(clockPreference.key, 0).apply()
        }
        dialog.show()
    }
```
Its `_CALL`s: :255 `getBoolean("ra_hardcore_enabled", …)`; :256 and :271 `getInt(clockPreference.key, 0)`; :278
`putInt(clockPreference.key, offset)`; :284 `putInt(clockPreference.key, 0)`. Lines :259, :260, :261 and :283 are
`getString(R.string…)` with no receiver dot: `_CALL` needs `.get`, so they don't match. The values written are
whole minutes, clamped to −1440…1440 on read (derived).

## F7. `InputPreferencesFragment.kt` at rc3

The file is 92 lines (68 at rc2), so this quotes 30–92. The rc2 → rc3 diff adds only imports, the
`layoutsRepository` inject (:29), :38–46 and :80–88. Line :90 (`getString(softInputBehaviourPreference.key, …)`) is
unchanged from rc2.

`P/ui/settings/fragments/InputPreferencesFragment.kt:30–92`
```kotlin

    private lateinit var softInputBehaviourPreference: SoftwareInputBehaviourPreference

    override fun getTitle() = getString(R.string.input)

    override fun onCreatePreferences(savedInstanceState: Bundle?, rootKey: String?) {
        setPreferencesFromResource(R.xml.pref_input, rootKey)
        softInputBehaviourPreference = findPreference("soft_input_behaviour")!!
        val cycleLayoutsPreference = findPreference<MultiSelectListPreference>("input_cycle_layout_ids")!!
        cycleLayoutsPreference.isPersistent = false
        cycleLayoutsPreference.setOnPreferenceChangeListener { _, value ->
            @Suppress("UNCHECKED_CAST")
            val selectedIds = value as Set<String>
            cycleLayoutsPreference.sharedPreferences?.edit()
                ?.putStringSet(cycleLayoutsPreference.key, selectedIds)?.apply()
            true
        }
        val touchVibratePreference = findPreference<SwitchPreference>("input_touch_haptic_feedback_enabled")!!
        val vibrationStrengthPreference = findPreference<SeekBarPreference>("input_touch_haptic_feedback_strength")!!
        val keyMappingPreference = findPreference<InGameLockedPreference>("input_key_mapping")!!
        val layoutsPreference = findPreference<InGameLockedPreference>("input_layouts")!!
        keyMappingPreference.isInGameLocked = requireActivity().intent.getBooleanExtra(SettingsActivity.KEY_LOCK_INPUT_MAPPING, false)
        keyMappingPreference.inGameLockedMessageRes = R.string.cannot_change_use_rom_settings
        layoutsPreference.isInGameLocked = requireActivity().intent.getBooleanExtra(SettingsActivity.KEY_LOCK_INPUT_LAYOUT, false)
        layoutsPreference.inGameLockedMessageRes = R.string.cannot_change_use_rom_settings

        if (!vibrator.supportsVibration()) {
            touchVibratePreference.isVisible = false
        }
        vibrationStrengthPreference.isVisible = false

        vibrationStrengthPreference.setOnPreferenceChangeListener { _, newValue ->
            val strength = newValue as Int
            vibrator.performTouchHapticFeedback(strength)
            true
        }
        keyMappingPreference.setOnPreferenceClickListener {
            val intent = InputSetupActivity.getGlobalIntent(requireContext())
            startActivity(intent)
            true
        }
        layoutsPreference.setOnPreferenceClickListener {
            val intent = Intent(requireContext(), LayoutListActivity::class.java)
            startActivity(intent)
            true
        }
    }

    override fun onResume() {
        super.onResume()
        lifecycleScope.launch {
            val layouts = layoutsRepository.getLayouts().first().filter { it.id != null }
            val preference = findPreference<MultiSelectListPreference>("input_cycle_layout_ids") ?: return@launch
            val ids = layouts.map { it.id.toString() }.toTypedArray()
            preference.entries = layouts.map { it.name ?: getString(R.string.custom_layout_default_name) }.toTypedArray()
            preference.entryValues = ids
            preference.values = preference.sharedPreferences
                ?.getStringSet(preference.key, null)?.intersect(ids.toSet()) ?: ids.toSet()
        }
        // Set proper value for soft input behaviour preference since the value is not updated when returning from the fragment
        softInputBehaviourPreference.value = softInputBehaviourPreference.sharedPreferences?.getString(softInputBehaviourPreference.key, "hide_system_buttons_when_controller_connected")
    }
}
```

**Derived.** The element is `isPersistent = false` in code (:39), but the XML has no `android:persistent="false"`.
`screen_keys` reads only the XML (android.py:344), so it treats the element as stored. The listener writes the key
itself (:43–44), so in practice the key is stored anyway. Saving an empty selection writes an empty set, and the
summary string says "No selection disables cycling". An absent key means every layout (:87–88).

## F8. The changed screens

String values are from `app/src/main/res/values/strings.xml` at rc3. Each was absent at rc2 unless noted.

**`app/src/main/res/xml/pref_input.xml:16–24`** (element :18–22)
```xml
        app:iconSpaceReserved="false" />

    <MultiSelectListPreference
        android:key="input_cycle_layout_ids"
        android:title="@string/cycle_layouts"
        android:summary="@string/cycle_layouts_summary"
        app:iconSpaceReserved="false" />

    <me.magnum.melonds.ui.settings.preferences.SoftwareInputBehaviourPreference
```
- title `cycle_layouts` (strings :1150) = "Layouts for cycling"
- summary `cycle_layouts_summary` (:1151) = "Choose the layouts used by the Cycle layout shortcut, in library order. No selection disables cycling."
- defaultValue: none; entries and entryValues: none

**`app/src/main/res/xml/pref_roms.xml:31–40`** (element :33–38)
```xml
            android:defaultValue="grid" />

    <SwitchPreference
            android:key="rom_covers_enabled"
            android:title="@string/rom_covers_enabled"
            android:summary="@string/rom_covers_enabled_summary"
            app:iconSpaceReserved="false"
            android:defaultValue="true" />

    <SwitchPreference
```
- title `rom_covers_enabled` (:237) = "Use cover art in ROM library"
- summary `rom_covers_enabled_summary` (:238) = "Turn off to show native DS/DSi icons. Individual game icon choices take priority."
- defaultValue `true`. The repository reads it at :522 `getBoolean("rom_covers_enabled", true)`.
- The same file also gains a trailing newline at its end; nothing else changed.

**`app/src/main/res/xml/pref_general.xml:54–64`** (element :56–62)
```xml
            android:defaultValue="false" />

    <me.magnum.melonds.ui.settings.preferences.StoragePickerPreference
            android:key="screenshot_directory"
            android:title="@string/screenshot_directory"
            app:iconSpaceReserved="false"
            app:type="directory"
            app:permissions="read_write"
            app:persistPermissions="true" />

    <Preference
```
- title `screenshot_directory` (:1168) = "Screenshot folder"
- no summary; no defaultValue
- The repository reads it at :1574 `getStringSet("screenshot_directory", null)?.firstOrNull()?.toUri()`.

The same file adds a second element that isn't in the caller's list. `pref_general.xml:75–81` at rc3:
```xml
    <SwitchPreference
            android:key="use_alt_app_icon"
            android:title="@string/use_alt_app_icon"
            android:summary="@string/use_alt_app_icon_summary"
            android:persistent="false"
            android:order="2147483646"
            app:iconSpaceReserved="false" />
```
It is `persistent="false"` with no default, so `screen_keys` skips it before reading its title. Its strings are in a
**new file that reap's `Resources` doesn't read**, `app/src/main/res/values/brand.xml:5–6`:
`<string name="use_alt_app_icon">Use alt app icon</string>` and
`<string name="use_alt_app_icon_summary">Use the alternate launcher icon and opening animation.</string>`. No other
screen string is outside the four files `Resources` reads: every `@string/` on every rc3 screen was checked.

**`app/src/main/res/xml/pref_system.xml:16–30`** (element :18–23, plus the new `rtc_offset_minutes` row :25–28)
```xml
            android:fragment="me.magnum.melonds.ui.settings.fragments.CustomFirmwarePreferencesFragment" />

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
```
- `sync_rtc_on_resume`:
  - title (:1141) = "Sync clock when returning to the game"
  - summary (:1142) = "Update the emulated clock after returning from sleep or another app, keeping any custom clock offset."
  - defaultValue `true`; the repository reads it at :442 `getBoolean("sync_rtc_on_resume", true)`.
- `rtc_offset_minutes`:
  - title `emulated_clock` (:1143) = "Emulated clock"
  - no summary in the XML (code sets it); no defaultValue
  - It is a plain `Preference`, so `screen_keys` skips it and it is typed from code.

**`app/src/main/res/xml/pref_system.xml:59–68`** (element :61–66; the key is unchanged, the strings changed)
```xml
            android:defaultValue="false" />

    <SwitchPreference
            android:key="system_app_log_file_enabled"
            android:title="@string/system_app_log_file_enabled"
            android:summary="@string/system_app_log_file_enabled_summary"
            app:iconSpaceReserved="false"
            android:defaultValue="false" />

    <SwitchPreference
```
- title `system_app_log_file_enabled` (rc3 :325) = "WatermelonDS Log" (rc2 :322 "Write app log to ROM folder")
- summary `system_app_log_file_enabled_summary` (rc3 :326) = "Creates WatermelonDS.txt in the first ROM folder and records app, native, and core logcat lines for debugging. Enable only while reproducing an issue." (rc2 :323 "Creates melonDualLog.log in the first ROM folder …", the rest the same)
- defaultValue `false`
- The log file's name changed with it, `melonDualLog.log` → `WatermelonDS.txt`. That is storage in the ROM folder
  (derived from the summary string; the code that writes it wasn't read).

**`app/src/main/res/xml/pref_video.xml:143–152`** (element :145–150)
```xml
            app:iconSpaceReserved="false">

        <me.magnum.melonds.ui.settings.preferences.InGameLockedSwitchPreference
                android:key="video_low_latency"
                android:title="@string/video_low_latency"
                android:summary="@string/video_low_latency_summary"
                app:iconSpaceReserved="false"
                android:defaultValue="false" />

        <SwitchPreference
```
- title (:1135) = "Low latency"
- summary (:1136) = "Prioritizes control response. May reduce performance and smoothness. Applies when starting a game."
- defaultValue `false`; the repository reads it at :370 `getBoolean("video_low_latency", false)`.
- `InGameLockedSwitchPreference` is first used on a screen at rc3. Its class is identical to rc2 and extends
  `SwitchPreference` (`InGameLockedSwitchPreference.kt:13` `) : SwitchPreference(context, attrs, defStyleAttr) {`),
  so `custom_kind` resolves it to `bool` through `_PARENT`.

**`app/src/main/res/xml/pref_video.xml:187–216`** (elements :197–201, :203–207, :209–213, inside the new
non-persistent `PreferenceScreen` :189–214)
```xml
                app:iconSpaceReserved="false" />

        <PreferenceScreen
                android:key="video_freedreno_settings"
                android:layout="@layout/watermelon_preference"
                android:title="@string/freedreno_settings"
                android:summary="@string/freedreno_summary"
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

        <Preference
```
- Container: title `freedreno_settings` (:1172) = "Freedreno settings"; summary `freedreno_summary` (:1173) = "Advanced Turnip/Freedreno options. Leave empty for driver defaults. Changes require an app restart. Unsupported options may be ignored by your driver."
- :198 `video_freedreno_fd_dev_features`: title `freedreno_name_fd_dev_features` (:1177, `translatable="false"`) = "FD_DEV_FEATURES"; defaultValue `""`
- :204 `video_freedreno_tu_debug`: title `freedreno_name_tu_debug` (:1178) = "TU_DEBUG"; defaultValue `""`
- :210 `video_freedreno_fd_mesa_debug`: title `freedreno_name_fd_mesa_debug` (:1179) = "FD_MESA_DEBUG"; defaultValue `""`
- None of the three has a summary attribute; code sets a `summaryProvider`.

**`app/src/main/res/xml/pref_internal_firmware_settings.xml:55–74`** (all new at rc3; the full elements, including
the unkeyed header row and the `wfc_settings_reset` row)
```xml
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
```
- Header: title `wfc_settings_title` (:1161) = "Nintendo WFC settings"; summary `wfc_settings_summary` (:1162) = "With built-in firmware, store wfcsettings.bin in a folder you can sync with a PC. An existing file is kept; an empty folder receives your current profile. Set the same MAC address on both emulators and sync only while both are closed. Changes apply the next time you launch a game."
- `wfc_settings_dir`: title `wfc_settings_directory` (:1163) = "WFC settings folder"; no summary; no defaultValue
- `wfc_settings_reset`: title `wfc_settings_use_internal` (:1164) = "Use app storage for WFC"; summary `wfc_settings_reset_summary` (:1165) = "Return to the previous internal profile. Files in the selected folder are kept."; no defaultValue. It is a plain row, so it stores nothing.

## F9. Element tags reap's `kind` doesn't know

The case set is every `app/src/*/res/xml*/*.xml` at rc3: 20 files (2 in `gitHub`, 18 in `main`; no `xml-v*`
folder). The tags were scanned by `…/rc3facts/scripts/tags.py`.

**Preference screens: 1 unknown tag, in 1 element.**

| tag | file:line | key |
|---|---|---|
| `MultiSelectListPreference` | `app/src/main/res/xml/pref_input.xml:18` (key on :19) | `input_cycle_layout_ids` |

rc2 has 0. Every dotted custom tag on an rc3 screen is a class that already existed at rc2:
- `BiosDirectoryPickerPreference`, `StoragePickerPreference` ×7 (new uses: `screenshot_directory`, `wfc_settings_dir`)
- `InGameLockedPreference` ×2, `InGameLockedListPreference` ×3, `InGameLockedSwitchPreference` ×1 (new use)
- `SoftwareInputBehaviourPreference`, `FirmwareBirthdayPreference`, `FirmwareColourPickerPreference`
- `MacAddressPreference` (changed at rc3: still `persistString`, now validated in the dialog)
- `RetroAchievementsProfilePreference` (a Spec row class)

Of the preference classes in `P/ui/settings/preferences/`, only `MacAddressPreference.kt` differs from rc2.

**Non-screen XML in the same folders.** None of these is reached from `pref_main`, and all are identical in kind to
rc2:
- `file_paths.xml` and `provider_paths.xml` (`paths`, `cache`, `external`)
- `game_mode_config.xml` (`game`)
- `network_security_config.xml` (`network`, `domain`, `debug`, `trust`, `certificates`)
- `scene_activity_emulator.xml` (`MotionScene`, `ConstraintSet`, `Constraint`, `PropertySet`, `Transition`)

## F10. The Spec's code files, rc2 → rc3

Compared with `cmp` on the `show` copies. These are the 12 `code_files` in `watermelonds.py`:

| file | rc2 → rc3 |
|---|---|
| `P/impl/SharedPreferencesSettingsRepository.kt` | **changed** (1908 → 1979 lines) |
| `P/common/retroachievements/AndroidRAUserAuthStore.kt` | same |
| `P/common/retroachievements/AndroidRAUserProfileStore.kt` | **changed** (80 → 88) |
| `P/impl/AndroidRetroAchievementsRepository.kt` | **changed** (961 → 964) |
| `P/common/retroachievements/RetroAchievementsEndpointProvider.kt` | same |
| `P/migrations/Migrator.kt` | same |
| `P/impl/RetroArchShaderLibraryManager.kt` | same |
| `P/impl/SettingsBackupManager.kt` | **changed** (536 → 537) |
| `P/debug/DebugCommandStateStore.kt` | same |
| `P/impl/retroachievements/offline/HardcoreOfflineLossTracker.kt` | same |
| `app/src/gitHubProd/java/me/magnum/melonds/github/repositories/GitHubProdUpdatesRepository.kt` | same |
| `app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt` | same |

**4 changed.** Their getter, setter and helper lines follow.

**`SharedPreferencesSettingsRepository.kt`.** Added at rc3 (rc3 line numbers):
```kotlin
370:            lowLatencyEnabled = preferences.getBoolean("video_low_latency", false),
371:            rtcOffsetMinutes = preferences.getInt("rtc_offset_minutes", 0).coerceIn(-1440, 1440),
372:            wfcSettingsPath = preferences.getString("wfc_settings_file", null),
442:        return preferences.getBoolean("sync_rtc_on_resume", true)
522:        return preferences.getBoolean("rom_covers_enabled", true)
601:        val directory = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
602:        val profile = directory?.let { DSiProfile(UUID.randomUUID().toString(), context.getString(me.magnum.melonds.R.string.dsi_profile_initial), it) }
607:        val value = preferences.getString("dsi_profiles", null) ?: return DSiProfileSettings()
640:        preferences.edit { putString("dsi_profiles", json.encodeToString(DSiProfileSettings.serializer(), settings)) }
1574:        return preferences.getStringSet("screenshot_directory", null)?.firstOrNull()?.toUri()
1631:        return preferences.getStringSet("input_cycle_layout_ids", null)?.mapNotNull {
1762:        saveDsiProfile(DSiProfile(profile?.id ?: UUID.randomUUID().toString(), profile?.name ?: context.getString(me.magnum.melonds.R.string.dsi_profile_initial), directoryUri.toString()))
```
:601 is rc2's :578 getter line, moved into the migration. :602 and :1762 are the `_CALL` false positives.

Removed (rc2 line numbers):
```kotlin
578:        val dirPreference = preferences.getStringSet("dsi_bios_dir", null)?.firstOrNull()
1690:            putStringSet("dsi_bios_dir", setOf(directoryUri.toString()))
```
rc2's :578 survives as rc3's :601, so the net loss is the `putStringSet` only.

Other preference-adjacent lines added, which `_CALL` doesn't see:
- :526 `getOrCreatePreferenceSharedFlow("rom_covers_enabled") {`
- :600 `if (preferences.contains("dsi_profiles")) return`
- :614 `getOrCreatePreferenceSharedFlow("dsi_profiles") { getDsiProfileSettings() }`
- :648 `setDefaultDsiProfile(null)`

No new function takes `key: String`.

**`AndroidRAUserProfileStore.kt`.** Removed: rc2's :76 `score = sharedPreferences.getLong(SCORE_KEY, 0),` and :77
`softcoreScore = sharedPreferences.getLong(SOFTCORE_SCORE_KEY, 0),`. Added: rc3's :76–77 `readScore(…)` calls, and
:81–87 `readScore(key: String)` with `getLong(key, 0L)`, `getInt(key, 0)` and `putLong(key, score)`. F4 has the full
text.

**`AndroidRetroAchievementsRepository.kt`.** It has no getter, setter or helper lines. The whole diff:
```diff
26a27
> import me.magnum.melonds.domain.model.retroachievements.RomCoverIcon
83c84
<     override fun observeKnownAchievementHashes() = retroAchievementsDao.observeAllGameHashes()
---
>     override fun observeKnownAchievementHashes() = retroAchievementsDao.observeGameHashesWithAchievements()
86c87,89
<         .map { rows -> rows.associate { it.hash to it.iconUrl } }
---
>         .map { rows ->
>             rows.associate { it.hash to RomCoverIcon(it.iconUrl, it.hasAchievements) }
>         }
```

**`SettingsBackupManager.kt`.** It has no getter, setter or helper lines. The whole diff adds one entry to
`EXCLUDED_PREF_KEYS`:
```diff
49a50
>             "dsi_profiles",
```
`SettingsBackupManager.kt:45–52` at rc3:
```kotlin
        private val EXCLUDED_PREF_KEYS = setOf(
            "ra_token",
            "rom_search_dirs",
            "bios_dir",
            "dsi_bios_dir",
            "dsi_profiles",
            SETTINGS_MIRROR_FALLBACK_URI,
        )
```
The three skipped functions are textually unchanged, since the file's only change is this line.

**The other files the scan reads.**
- Unchanged: `GitHubConstants.kt`, `GitHubProdModule.kt`, `AppModule.kt`, `FileSystemRomsRepository.kt`,
  `SramProvider.kt`, `BiosDirectoryPickerPreference.kt`, `FileSystemConfigurationDirectoryVerifier.kt`,
  `DirectoryPickerContract.kt`, `UriPermissionManager.kt`, `PreferenceFragmentHelper.kt`, `arrays.xml`, both
  `strings_theme.xml`, `app/build.gradle.kts`, `.github/workflows/release.yaml`, `settings.gradle.kts`.
- Changed, with their tokens still present: `RomListViewModel.kt` (:318 `persistDirectoryPermissions(`, :319
  `addRomSearchDirectory(`), `InputProcessor.kt` (:81 `controllerConfiguration.keyToInput(keyEvent.keyCode)`), and
  `strings.xml` (F8).
- `buildSrc/src/main/kotlin/AppConfig.kt` changes only `versionCode = 40` → `41` and `versionName = "0.8.0.rc2"` →
  `"0.8.0.rc3"` (:7–8).

## F11. `ReleaseStateCommandReceiver.kt` at rc3

`app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt` is **byte-identical to rc2**
(`cmp` exit 0, 1518 lines). Its constants and calls did not change.

Its key constants (:1323–1338) and calls (:51, :108 reads; :112–387 and :580 writes) are as rc2's stored scan
records them. None names a key rc3 changed: no `dsi_bios_dir`, `dsi_profiles`, or any of the 12 new keys.
`DebugCommandEntryPoint.kt` is unread in the Spec. M1 found it unchanged, and it is not among the 4 changed unread
files.
