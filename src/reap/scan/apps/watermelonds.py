"""WatermelonDS's scanner: its keys and places, read from SapphireRhodonite/WatermelonDS's source with the readers
in reap.scan.apps.melondsfamily, which melonDS-android and this fork share, over the generic ones in
reap.scan.apps.android.

WatermelonDS is melonDS's fork for dual-screen handhelds, with its own releases. Besides melonDS's files it reads
the RetroAchievements profile store and endpoint storage, the RetroArch shader library, the settings mirror's
manager (its restore takes its keys from the mirror or backup file and its cheats export reads a database cursor,
and both are skipped by name), the application class and the RetroAchievements screen's fragment (the loss-alerts
switch, which its screen doesn't store), the single-panel preset, and three small private preferences files: the
debug command state store's, the hardcore offline loss tracker's and the multiplayer room's, which four classes open.
Its save-state rule goes through a getEnumPreference helper, and its save file may be .srm. Its ROM scan lists a
folder's files first, each with its parent folder, and reads each ROM's details later. A ROM a frontend launches is
looked for in the picked ROM folders only, and its save folder is chosen by the same rule in the emulator's view model.
The DSi BIOS folder is picked from the DSi-profiles dialog, not on a screen, and kept in the grant table and as a
profile's directoryUri in the dsi_profiles JSON string. Its release is the
one the pack installs: GitHub's prerelease flag, not the tag's name, tells 0.8.0.rc3 (a release) from 0.7.0.rcN
(prereleases), so the rule is the pack's pick through the GitHub API. The release receiver
(debug.ReleaseStateCommandReceiver) is a code file: its writes and reads name keys by its own constants. The mirror
file melonDualDS.opts, the per-ROM .opts, the DLDI SD folder, the shader root, the screenshot folder, the WFC
settings folder, the free-keyed shader_compile_times.xml and the wfcsettings.bin the app creates in the picked WFC
folder are not places, recorded in `beyond` where they are storage. Nor is the per-ROM rom_data.json, which the fork
keeps from melonDS, and which holds a ROM's own binds here. The private binds file controller_config.json is a place,
read as melonDS's is; the fork also keeps the Slot-2 analog stick's axes in it, which the scanner leaves alone.
"""

from __future__ import annotations

from pathlib import Path

from reap.appdata import Scan
from reap.net import Http
from reap.scan.apps import melondsfamily
from reap.scan.apps.android import CodeFile, Unread
from reap.scan.apps.melondsfamily import (
    BACKUP_MANAGER,
    BIOS_PICKER,
    GITHUB_CONSTANTS,
    GITHUB_MODULE,
    JAVA,
    MIGRATOR,
    PERMISSIONS,
    PICKER_CONTRACT,
    PKG,
    PREFERENCE_HELPER,
    RA_AUTH,
    RA_REPOSITORY,
    REPOSITORY,
    ROM_LIST,
    ROMS_REPOSITORY,
    UPDATES,
    BiosPick,
    Spec,
)
from reap.scan.gitcache import GitCache
from reap.scan.release import Release, pack_release
from reap.scan.tree import Tree

SOURCE = "https://github.com/SapphireRhodonite/WatermelonDS.git"
PACK_ID = "me.magnum.melondualds"
FLAVOR = "gitHubProd"
RA_PROFILE = PKG + "common/retroachievements/AndroidRAUserProfileStore.kt"
RA_ENDPOINT = PKG + "common/retroachievements/RetroAchievementsEndpointProvider.kt"
SHADER_LIBRARY = PKG + "impl/RetroArchShaderLibraryManager.kt"
DEBUG_STATE = PKG + "debug/DebugCommandStateStore.kt"
TRACKER = PKG + "impl/retroachievements/offline/HardcoreOfflineLossTracker.kt"
APPLICATION = PKG + "MelonDSApplication.kt"
RA_FRAGMENT = PKG + "ui/settings/fragments/RetroAchievementsPreferencesFragment.kt"
PANEL_PRESET = PKG + "impl/layout/SinglePanelPresetPreference.kt"
MP_SESSION = PKG + "multiplayer/MultiplayerSession.kt"
MP_ACTIVITY = PKG + "multiplayer/MultiplayerActivity.kt"
MP_NETWORK = PKG + "multiplayer/MultiplayerDirectNetwork.kt"
MP_PROFILE = PKG + "multiplayer/MultiplayerProfile.kt"
VIEW_MODEL = PKG + "ui/emulator/EmulatorViewModel.kt"
RECEIVER = "app/src/release/java/me/magnum/melonds/debug/ReleaseStateCommandReceiver.kt"
CUSTOM_FIRMWARE_FRAGMENT = PKG + "ui/settings/fragments/CustomFirmwarePreferencesFragment.kt"
SECRETS = frozenset({"ra_token", "ra_username", "ra_profile_username", "firmware_settings_nickname", "user_id"})

SPEC = Spec(
    source=SOURCE,
    flavor=FLAVOR,
    named_files=((GITHUB_MODULE, "github"), (DEBUG_STATE, "debug"), (TRACKER, "tracker"), (MP_ACTIVITY, "multiplayer"), (MP_NETWORK, "multiplayer"), (MP_SESSION, "multiplayer")),
    code_files=(
        CodeFile(REPOSITORY),
        CodeFile(RA_AUTH),
        CodeFile(RA_PROFILE),
        CodeFile(RA_REPOSITORY),
        CodeFile(RA_ENDPOINT),
        CodeFile(MIGRATOR),
        CodeFile(SHADER_LIBRARY),
        # restoreSettingsJson writes whatever keys the mirror or backup file holds; createCheatsJson reads a database cursor.
        CodeFile(BACKUP_MANAGER, skip=("restoreSettingsJson", "createCheatsJson")),
        CodeFile(APPLICATION),
        CodeFile(RA_FRAGMENT),
        CodeFile(PANEL_PRESET),
        CodeFile(DEBUG_STATE, "debug"),
        CodeFile(TRACKER, "tracker"),
        CodeFile(MP_SESSION, "multiplayer"),
        CodeFile(MP_ACTIVITY, "multiplayer"),
        CodeFile(MP_NETWORK, "multiplayer"),
        # the player's name, message, colour and birthday are the default file's firmware keys; the symbol is chained on the call that opens the multiplayer file
        CodeFile(MP_PROFILE, receivers=(("preferences", "default"),)),
        CodeFile(UPDATES, receivers=(("settingsPreferences", "default"), ("statePreferences", "github"))),
        # the release receiver: its 13 writes on 12 keys and its 2 reads name keys by its own constants
        CodeFile(RECEIVER),
    ),
    constants_from=((GITHUB_CONSTANTS, None), (SHADER_LIBRARY, "RetroArchShaderLibraryManager"), (APPLICATION, "MelonDSApplication")),
    # The tokens the saves and states places rest on (docs/topics/scanning.md, melonDS's cases, kept by the fork).
    saves_tokens=(
        'preferences.getBoolean("use_rom_dir", true)',
        'preferences.getStringSet("sram_dir", null)',
        "if (!saveNextToRomFile() && getSaveFileDirectory() != null) {",
        "if (rom.parentTreeUri != null) {",
        'File(externalFilesDir, "saves")',
        "uriHandler.getUriTreeDocument(rom.parentTreeUri)",  # getRomParentDirectory: the ROM's own folder
    ),
    rom_branch="if (rom.parentTreeUri != null) {",  # the next line must be the ROM branch's getRomParentDirectory(rom)
    states_tokens=(
        'getEnumPreference("save_state_location", SaveStateLocation.SAVE_DIR)',  # the fork reads it through its enum helper
        "SaveStateLocation.SAVE_DIR -> getSaveFileDirectory(rom)",
        'File(context.getExternalFilesDir(null), "savestates")',
    ),
    rom_tokens=(
        ("getRomFromUri(uri, null)", "a ROM opened by URI"),
        ("parentTreeUri = fileState.parentUri", "a scanned ROM"),
        ("getRomFromUri(rom.uri, rom.parentTreeUri)", "a scanned ROM's details"),
        ("parentUri = currentDirectoryUri", "a scanned ROM's folder"),
    ),
    # A frontend's launch: the ROM is looked for in the picked, still granted ROM folders, and saves by the saves rule.
    frontend_tokens=(
        (ROMS_REPOSITORY, "hasPersistedReadPermission(directory) &&", "a ROM a frontend launches"),
        (ROMS_REPOSITORY, "getRomFromUri(uri, parentUri)", "a ROM a frontend launches"),
        (VIEW_MODEL, "loadFrontendRom { romsRepository.getFrontendRomAtUri(args.uri) }", "a frontend's launch"),
        (VIEW_MODEL, "val saveDirectory = if (settingsRepository.saveNextToRomFile()) {", "a frontend's saves"),
        (VIEW_MODEL, "lookup.rom.parentTreeUri", "a frontend's saves"),
    ),
    sram_tokens=(
        ("saveDirectory ?: settingsRepository.getSaveFileDirectory(rom)", "the save folder"),
        ('val extension = if (settingsRepository.useSrmExtensionForSaveFiles()) "srm" else "sav"', "the save file's extension"),
        ("replaceAfterLast('.', extension, \"$romFileName.$extension\")", "the save file's name"),
    ),
    # Every pick goes through the picker and persists its grant: the readable copy of the pick (kept: grant).
    grant_tokens=(
        (PICKER_CONTRACT, "Intent.ACTION_OPEN_DOCUMENT_TREE", "the folder picker"),
        (PICKER_CONTRACT, "Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION", "the folder picker"),
        (PERMISSIONS, "takePersistableUriPermission(", "the grant"),
        (PREFERENCE_HELPER, "persistDirectoryPermissions(", "a screen's pick"),
        (ROM_LIST, "persistDirectoryPermissions(", "the ROM list's pick"),
        (ROM_LIST, "addRomSearchDirectory(", "the ROM list's pick"),
        (BIOS_PICKER, "persistPermissions = true", "the BIOS picker"),
    ),
    # The DSi folder is picked from the DSi-profiles dialog, kept in the dsi_profiles JSON.
    bios_places=(
        BiosPick("DS", "bios_ds", "bios_dir"),
        BiosPick("DSi", "bios_dsi", "dsi_bios_dir", profile=CUSTOM_FIRMWARE_FRAGMENT, profile_key="dsi_profiles"),
    ),
    secrets=SECRETS,
    # Rows the fork draws with its own classes: a locked settings row and the RetroAchievements profile card.
    row_classes=(
        "me.magnum.melonds.ui.settings.preferences.InGameLockedPreference",
        "me.magnum.melonds.ui.settings.preferences.RetroAchievementsProfilePreference",
    ),
    built=("main", "gitHub", "prod", "gitHubProd", "release"),
    unbuilt=("androidTest", "debug", "gitHubNightly", "nightly", "playStore", "playStoreProd", "test"),
    markers=("sharedpreferences", "preferencedatastore"),
    unread=(
        Unread(PKG + "debug/DebugCommandEntryPoint.kt", "hands the default file to the release receiver"),
        Unread(PKG + "di/MelonModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/MigrationModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "di/RAModule.kt", "wiring: which preferences file each class receives; a pin for later"),
        Unread(PKG + "impl/FreedrenoSettings.kt", "reads the three video_freedreno keys, which pref_video declares, by computed names through preferences.all, at startup"),
        Unread(PKG + "impl/ShaderCompileTimeStore.kt", "a free-keyed file, not a place"),
        Unread(PKG + "migrations/Migration34to35.kt", "a one-time upgrade step: renames input_show_soft to soft_input_behaviour"),
        Unread(PKG + "migrations/Migration40to41.kt", "a one-time upgrade step: trims ra_username"),
        Unread(PKG + "migrations/Migration6to7.kt", "a one-time upgrade step: resets bios_dir, rom_search_dirs and sram_dir to empty sets"),
        Unread(PKG + "ui/settings/PreferenceFragmentHelper.kt", "reads any bound element and writes picks through the element's key; names no key"),
        Unread(PKG + "ui/settings/fragments/FirmwarePreferencesFragment.kt", "a screen fragment: it writes wfc_settings_file, a key the repository reads, after the WFC folder pick, and removes it on reset"),
        Unread(PKG + "ui/settings/fragments/FreedrenoRestartDialog.kt", "writes the video_freedreno key its arguments carry, which pref_video declares"),
        Unread(PKG + "ui/settings/fragments/GeneralPreferencesFragment.kt", "a screen fragment: it reads by keys its screens declare, and ra_hardcore_enabled, a key another screen declares, and writes none"),
        Unread(PKG + "ui/settings/fragments/InputPreferencesFragment.kt", "a screen fragment: it writes input_cycle_layout_ids, a key its screen declares, through the element, and reads by keys its screens declare"),
        Unread(PKG + "ui/settings/fragments/SystemPreferencesFragment.kt", "a screen fragment: it reads and writes rtc_offset_minutes, a key the repository reads, through its element's key, and reads ra_hardcore_enabled, a key another screen declares"),
        Unread(PKG + "ui/settings/fragments/VideoPreferencesFragment.kt", "a screen fragment: it writes video_retroarch_shader_source, a key the repository reads, and keys its screens declare (the DS Lite presets set the shader's)"),
        Unread(JAVA + "me/magnum/melondualds/RetroAchievementsHostOverrideReceiver.kt", "delegates to the endpoint storage, which is read"),
    ),
    beyond=(
        "slot2AnalogMapping in controller_config.json, the Slot-2 analog stick's axes and dead zone",
        "rom_data.json, the per-ROM settings with a ROM's own binds, and the per-ROM .opts files",
        "shader_compile_times.xml, free-keyed",
        "melonDualDS.opts, the settings mirror, written from the default file while save_internal_config_as_file is on",
        "wfcsettings.bin in the picked WFC folder, which the app creates and reads itself",
    ),
)
BEYOND = SPEC.beyond


def newest(cache: GitCache, http: Http | None = None, pack_dir: Path | None = None) -> Release:
    """The release the pack installs for me.magnum.melondualds, as Obtainium picks it, at its tag's commit. The
    pack is cached under var/cache/packs beside the source caches, where `reap pack` keeps it."""
    return pack_release(cache, SOURCE, PACK_ID, http or Http(), pack_dir or cache.root.parent / "cache" / "packs")


def is_secret(name: str) -> bool:
    """The RetroAchievements token, user name, profile name and account id, and the DS nickname other players see."""
    return name in SECRETS


def scan(tree: Tree) -> Scan:
    return melondsfamily.scan(SPEC, tree)
